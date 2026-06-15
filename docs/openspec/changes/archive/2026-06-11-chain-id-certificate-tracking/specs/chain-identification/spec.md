# Chain Identification Specification

## Purpose

Replace unreliable `chain_type` string comparison with numeric `chain_id` comparison to determine whether a certificate belongs to the currently configured blockchain. String labels (`"bfa"`, `"ethereum_sepolia"`) can change or have case mismatches; `chain_id` is universally unique and stable per blockchain.

## Requirements

### Requirement: DB Migration — chain_id column

The system MUST add a nullable `chain_id INT` column to the `issued_certificates` table.

Existing rows MUST retain `NULL` in this column. The migration MUST be additive (no data loss, no column removal).

#### Scenario: Migration adds column to existing table

- GIVEN the `issued_certificates` table exists without a `chain_id` column
- WHEN migration `0004_add_chain_id` runs
- THEN the column `chain_id INT NULL` is added after `chain_type`
- AND existing rows have `NULL` in the new column

#### Scenario: Migration is idempotent

- GIVEN migration `0004_add_chain_id` has already been applied
- WHEN `run_migrations()` is called again
- THEN the migration is skipped via `schema_migrations` version check
- AND no error occurs

### Requirement: Insert stores chain_id

`_insert_raw()`, `CertificateRepository.insert()`, and `insert_certificate()` MUST accept a `chain_id: int` parameter and persist it alongside `chain_type`.

`PersistToDbAction` MUST pass `context.config.chain_id` when storing.

#### Scenario: New certificate stores chain_id

- GIVEN a valid certificate payload with `chain_type = "ethereum_sepolia"` and `chain_id = 11155111`
- WHEN `PersistToDbAction.execute()` runs and calls `insert_certificate()`
- THEN the row in `issued_certificates` has `chain_id = 11155111` and `chain_type = "ethereum_sepolia"`

### Requirement: API returns chain_id per certificate

`CertificateSummaryDTO` MUST include `chain_id: int | None`. `CertificateListResponse` MUST include `current_chain_id: int`.

The `list_page()` query and `_row_to_summary()` mapper MUST select the `chain_id` column.

The `list_certificates()` route MUST populate `chain_id` per DTO and set `current_chain_id` from `settings.chain_id`.

#### Scenario: List endpoint returns chain_id fields

- GIVEN the issuer is configured with `chain_id = 11155111`
- WHEN `GET /v1/microsite/certificates` is called
- THEN each item in the response has a `chain_id` field
- AND the response has `current_chain_id = 11155111`

#### Scenario: Certificate with NULL chain_id is returned

- GIVEN a certificate exists with `chain_id = NULL` in the database
- WHEN `list_certificates()` maps it to a DTO
- THEN `chain_id` in the serialized response is `null`

### Requirement: Frontend compares by chain_id

The frontend MUST expose `currentChainId` from `useCertificatesPagination` and use `chain_id !== currentChainId` to determine if a certificate belongs to a different chain, replacing the previous `chain_type` comparison.

`CertificateSummary` MUST include `chain_id: number | null`. `CertificateListResponse` MUST include `current_chain_id: number`.

`ActionIcons` MUST receive `disabled={isOtherChain}` where `isOtherChain` is based on the numeric `chain_id` comparison.

#### Scenario: Certificate matches current chain

- GIVEN a certificate with `chain_id = 11155111` and `currentChainId = 11155111`
- WHEN the table renders the certificate row
- THEN `isOtherChain` is `false`
- AND the row has full opacity
- AND `ActionIcons` is NOT disabled

#### Scenario: Certificate is from a different chain

- GIVEN a certificate with `chain_id = 1` and `currentChainId = 11155111`
- WHEN the table renders the certificate row
- THEN `isOtherChain` is `true`
- AND the row has reduced opacity and muted styling
- AND `ActionIcons` receives `disabled={true}`

#### Scenario: Certificate has NULL chain_id

- GIVEN a certificate with `chain_id = null` and `currentChainId = 11155111`
- WHEN the table renders the certificate row
- THEN `isOtherChain` is `true` (null !== 11155111)
- AND actions are disabled for the certificate

#### Scenario: Frontend hook exposes currentChainId

- GIVEN a successful response from `GET /v1/microsite/certificates`
- WHEN `useCertificatesPagination` processes the response
- THEN it stores `data.current_chain_id` as `currentChainId`
- AND `currentChainId` is returned in the hook's interface
