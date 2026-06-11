# Design: Chain-ID Certificate Tracking

## Technical Approach

Add a numeric `chain_id INT NULL` column to `issued_certificates`. Store the configured `chain_id` from `IssuerSettings` at persist time. Return it in the list API alongside `current_chain_id`. The frontend compares `chain_id !== currentChainId` instead of the unreliable `chain_type` string comparison. Old certs get `NULL` — shown as other-chain.

## Architecture Decisions

### Decision: Migration Strategy

| Option | Tradeoff | Decision |
|--------|----------|----------|
| New migration `0004_add_chain_id` | Idempotent, follows existing pattern | **Chosen** |
| Modify existing migration `0003` | Breaks idempotency for already-applied DBs | Rejected |

**Rationale**: Existing `run_migrations()` skips applied version keys. A new migration is additive, safe on already-provisioned DBs, and matches the established pattern in `MIGRATIONS` tuple.

### Decision: NULL Handling for Old Certs

**Choice**: Accept `NULL chain_id` for rows inserted before the migration. Frontend guard: `cert.chain_id == null || cert.chain_id !== currentChainId` → disabled.
**Alternatives**: Backfill all existing rows. Rejected — adds risk and scope with no user-facing benefit (they're all on one chain anyway).
**Rationale**: NULL correctly represents "unknown chain" and produces the same UI behavior as a mismatch.

### Decision: Where `chain_id` Flows

**Choice**: `IssuerSettings.chain_id` → `PipelineContext.config` → `PersistToDbAction` → `insert_certificate()` → `CertificateRepository.insert()` → SQL.
**Rationale**: `chain_id` is already in `IssuerSettings` (from `config.yml`). The pipeline context carries `config` as `Any`. No new config or context fields needed — just pass through the existing value.

## Data Flow

```
Config YAML
  └─ chain_id: 11155111
       └─ IssuerSettings.chain_id
            └─ PipelineContext.config.chain_id
                 └─ PersistToDbAction.execute()
                      └─ insert_certificate(body, ..., chain_id=config.chain_id)
                           └─ CertificateRepository.insert(chain_id=...)
                                └─ INSERT ... chain_id
                                           │
                                    SELECT queries ←─ _row_to_summary()
                                           │
                                    CertificateSummary.chain_id: int | None
                                           │
                                    CertificateSummaryDTO.chain_id: int | None
                                           │
                                    CertificateListResponse.current_chain_id: int
                                           │
                                    Frontend: chain_id !== currentChainId
```

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `unq-cert-issuer/src/unq_cert_issuer/db/migrations.py` | Modify | Add migration `0004_add_chain_id` — `ALTER TABLE issued_certificates ADD COLUMN chain_id INT NULL` |
| `unq-cert-issuer/src/unq_cert_issuer/db/connection.py` | Modify | Add `chain_id: int` param to `_insert_raw()`, include in SQL + params |
| `unq-cert-issuer/src/unq_cert_issuer/db/__init__.py` | Modify | Add `chain_id: int` param to `insert_certificate()` shim, pass to `repo.insert()` |
| `unq-cert-issuer/src/unq_cert_issuer/db/repositories/certificate_repository.py` | Modify | `CertificateSummary.chain_id: int \| None`; add `ic.chain_id` to SELECT in `list_page()` and `get_by_id()`; add `chain_id` to INSERT in `insert()`; map in `_row_to_summary()` |
| `unq-cert-issuer/src/unq_cert_issuer/microsite_models.py` | Modify | Add `chain_id: int \| None` to `CertificateSummaryDTO`; add `current_chain_id: int` to `CertificateListResponse` |
| `unq-cert-issuer/src/unq_cert_issuer/microsite_routes.py` | Modify | Pass `chain_id` to DTO builder; set `current_chain_id=settings.chain_id` in response |
| `unq-cert-issuer/src/unq_cert_issuer/actions/persist_to_db.py` | Modify | Pass `chain_id=context.config.chain_id` to `insert_certificate()` |
| `unq-cert-microsite/frontend/src/types.ts` | Modify | Add `chain_id: number \| null` to `CertificateSummary`; add `current_chain_id: number` to `CertificateListResponse` |
| `unq-cert-microsite/frontend/src/hooks/useCertificatesPagination.ts` | Modify | Add `currentChainId` to return type; read from API response |
| `unq-cert-microsite/frontend/src/components/CertificatesTable.tsx` | Modify | Replace `chain_type !== currentChain` with `chain_id !== currentChainId` (with null guard) |
| `unq-cert-microsite/frontend/src/pages/CertificatesPage.tsx` | Modify | Pass `currentChainId` to table component |

## Interfaces / Contracts

```python
# CertificateSummary dataclass — new field
@dataclass
class CertificateSummary:
    id: int
    created_at: datetime
    merkle_root: str | None
    tx_hash: str | None
    chain_type: str
    chain_id: int | None       # NEW
    filename: str
    recipient_name: str
    status_code: str = "active"

# DTO — new fields
class CertificateSummaryDTO(BaseModel):
    # ... existing fields ...
    chain_id: int | None       # NEW

class CertificateListResponse(BaseModel):
    items: list[CertificateSummaryDTO]
    next_cursor: int | None
    limit: int
    current_chain: str
    current_chain_id: int      # NEW
```

```typescript
// Frontend types — new fields
export interface CertificateSummary {
  // ... existing fields ...
  chain_id: number | null      // NEW
}

export interface CertificateListResponse {
  items: CertificateSummary[]
  next_cursor: number | null
  limit: number
  current_chain: string
  current_chain_id: number     // NEW
}
```

## Testing Strategy

| Layer | What to Test | Approach |
|-------|-------------|----------|
| Unit | Migration `0004_add_chain_id` runs and is idempotent | Extend `test_run_migrations_skips_previously_applied_versions` to include `0004` |
| Unit | `CertificateRepository.insert()` includes chain_id in SQL | Extend `test_insert_executes_correct_sql` — verify `chain_id` in params |
| Unit | `CertificateRepository.list_page()` returns chain_id in rows | Extend `_make_row` to include `chain_id`, verify in `_row_to_summary` output |
| Unit | `PersistToDbAction` passes chain_id | Extend `test_persist_to_db_binds_reserved_slot` — verify `insert_certificate` called with `chain_id` kwarg |
| Unit | API route populates `current_chain_id` | Extend `test_list_with_items` — check `current_chain_id` in response |
| Manual | Frontend comparison with NULL, matching, and non-matching chain_ids | Visual check in browser |

## Migration / Rollout

1. Deploy backend first — migration `0004` runs on `init_db()`, adds nullable column
2. Deploy frontend — starts comparing by `chain_id`
3. No downtime. Old rows with `NULL chain_id` appear disabled (correct)
4. Rollback: revert frontend comparison, deploy previous backend image. Migration is additive — no data loss

## Open Questions

None — all decisions are resolved in the proposal and confirmed against codebase.
