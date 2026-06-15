# Proposal: Chain-ID Certificate Tracking

## Intent

Replace unreliable `chain_type` string comparison with numeric `chain_id` comparison to determine whether a certificate belongs to the currently configured blockchain. String labels (`"bfa"`, `"ethereum_sepolia"`) can change or have case mismatches; `chain_id` is universally unique and stable per blockchain.

## Scope

### In Scope
- DB migration: add `chain_id INT` column to `issued_certificates`
- Backend `_insert_raw()`: accept and store `chain_id`
- `PersistToDbAction`: pass `context.config.chain_id` when persisting
- `CertificateRepository`: select `chain_id` in all queries
- `CertificateSummaryDTO`: add `chain_id: int | None`
- `CertificateListResponse`: add `current_chain_id: int`
- Frontend types: add `chain_id` and `current_chain_id`
- Frontend comparison: `chain_id !== currentChainId` instead of `chain_type`
- Frontend hook: expose `currentChainId`

### Out of Scope
- Backfilling `chain_id` for existing rows (NULL is acceptable — shown as other-chain)
- Removing `chain_type` column (kept for backward compat)
- Verifier service changes

## Capabilities

### New Capabilities
- `chain-identification`: Stable numeric chain identification for cross-chain certificate display. Covers storing, returning, and comparing `chain_id` end-to-end.

### Modified Capabilities
None — no existing specs yet.

## Approach

1. Add migration `0004_add_chain_id` — `ALTER TABLE issued_certificates ADD COLUMN chain_id INT NULL AFTER chain_type`
2. Update `_insert_raw()`, `CertificateRepository.insert()`, and SQL to accept/store `chain_id`
3. Update `PersistToDbAction` to pass `context.config.chain_id`
4. Update all SELECT queries (`list_page`, `get_by_id`) and `_row_to_summary()` to include `chain_id`
5. Add `chain_id` to `CertificateSummaryDTO` and `current_chain_id` to `CertificateListResponse`
6. Populate in `list_certificates()` route
7. Update frontend types, hook, and table comparison

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `db/migrations.py` | Modified | Migration 0004 — add `chain_id` column |
| `db/connection.py` | Modified | `_insert_raw()` add `chain_id` param |
| `actions/persist_to_db.py` | Modified | Pass `chain_id` to insert |
| `db/repositories/certificate_repository.py` | Modified | Dataclass, insert, queries, row mapper |
| `microsite_models.py` | Modified | DTO + response model |
| `microsite_routes.py` | Modified | Populate new fields |
| `frontend/src/types.ts` | Modified | `chain_id`, `current_chain_id` fields |
| `frontend/src/hooks/useCertificatesPagination.ts` | Modified | Return `currentChainId` |
| `frontend/src/components/CertificatesTable.tsx` | Modified | Compare by `chain_id` |

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Existing rows get NULL `chain_id` | High | Correct — NULL means "other chain", shown disabled |
| Migration failure on large table | Low | Additive nullable INT is fast in MySQL |
| Frontend null comparison | Low | Guard: `cert.chain_id == null \|\| cert.chain_id !== currentChainId` |

## Rollback Plan

1. Revert frontend comparison to `chain_type !== currentChain`
2. Deploy previous backend image (without migration 0004)
3. Migration 0004 is additive only — no data loss on rollback

## Dependencies

- MySQL write access for migration
- Config must have `chain_id` set (already present in `IssuerSettings`)

## Success Criteria

- [ ] New certificates store correct `chain_id` matching the configured chain
- [ ] API returns `chain_id` per item and `current_chain_id`
- [ ] Frontend disables actions on certs whose `chain_id` doesn't match `current_chain_id`
- [ ] Existing certificates with NULL `chain_id` appear disabled
- [ ] All existing tests pass
