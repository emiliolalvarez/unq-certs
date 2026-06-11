# Tasks: Chain-ID Certificate Tracking

## Review Workload Forecast

| Field | Value |
|-------|-------|
| Estimated changed lines | ~80 |
| 400-line budget risk | Low |
| Chained PRs recommended | No |
| Suggested split | Single PR |
| Delivery strategy | ask-on-risk |
| Chain strategy | pending |

Decision needed before apply: Yes
Chained PRs recommended: No
Chain strategy: pending
400-line budget risk: Low

## Phase 1: Database and Persistence Backend

- [x] 1.1 Add migration `0004_add_chain_id` to `db/migrations.py` — `ALTER TABLE issued_certificates ADD COLUMN chain_id INT NULL` (preceding existing pattern)
- [x] 1.2 Add `chain_id: int` param to `_insert_raw()` in `db/connection.py`; update SQL INSERT and params tuple
- [x] 1.3 Add `chain_id: int` param to `insert_certificate()` shim in `db/__init__.py` and forward to `CertificateRepository.insert()`
- [x] 1.4 Add `chain_id: int | None` field to `CertificateSummary` dataclass; add column to INSERT and SELECT SQL in `certificate_repository.py`; update `insert()` signature; include in `_row_to_summary()`

## Phase 2: Backend API Wiring

- [x] 2.1 Pass `chain_id=context.config.chain_id` to `insert_certificate()` in `actions/persist_to_db.py`
- [x] 2.2 Add `chain_id: int | None` to `CertificateSummaryDTO` and `current_chain_id: int` to `CertificateListResponse` in `microsite_models.py`
- [x] 2.3 Map `item.chain_id` to DTO and pass `settings.chain_id` as `current_chain_id` in the list endpoint in `microsite_routes.py`

## Phase 3: Frontend

- [x] 3.1 Add `chain_id: number | null` to `CertificateSummary` and `current_chain_id: number` to `CertificateListResponse` in `frontend/src/types.ts`
- [x] 3.2 Add `currentChainId` to `useCertificatesPagination.ts` (state, setter, return interface)
- [x] 3.3 Replace `currentChain` prop with `currentChainId` in `CertificatesTable.tsx`; change comparison to `cert.chain_id !== currentChainId`
- [x] 3.4 Update `CertificatesPage.tsx` destructuring and prop pass from `currentChain` to `currentChainId`

## Phase 4: Testing

- [x] 4.1 Update `test_certificate_repository.py` — fix params index assertion for chain_id shift
- [x] 4.2 Update `test_persist_to_db_action.py` — existing test passes without changes (chain_id is optional kwarg)
- [x] 4.3 Update `test_microsite_api.py` — add `chain` and `chain_id` to `_make_settings()` mock
- [x] 4.4 Update `test_migrations.py` — assert 0004 is applied when all previous exist
