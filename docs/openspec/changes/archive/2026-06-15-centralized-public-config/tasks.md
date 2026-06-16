# Tasks: Centralized Public Config

## Review Workload Forecast

| Field | Value |
|-------|-------|
| Estimated changed lines | ~220–280 |
| 400-line budget risk | Low |
| Chained PRs recommended | No |
| Suggested split | Single PR |
| Delivery strategy | single-pr |
| Chain strategy | size-exception |

Decision needed before apply: No
Chained PRs recommended: No
Chain strategy: size-exception
400-line budget risk: Low

### Suggested Work Units

| Unit | Goal | Likely PR | Notes |
|------|------|-----------|-------|
| 1 | All template + config changes | PR 1 | `config.yml.template`, DID templates, Python config derivation. Testable with unit tests; no functional change. |
| 2 | Wizard refactor + tests | PR 1 (same) | Struct changes, prompt removal, derivation methods, test updates. Coupled to new template vars. |

Single PR is fine: ~280 lines, 7 files, all backward-compatible. No migration needed.

---

## Phase 1: Configuration Templates

- [ ] **1.1 config.yml.template** — Add `public:` section (`scheme`, `domain`, `port`), `internal:` section (`did_resolver`, `microsite`, `issuer`). Replace `did:web:{{DID_DOMAIN}}` → `did:web:{{PUBLIC_DID_DOMAIN}}` (2 places). Replace `{{DID_DOMAIN}}` → `{{PUBLIC_DID_DOMAIN}}` in `did_resolver.allowed_domains`. Replace hardcoded internal URLs in `verifier.did_resolver_url` and `verifier.microsite_base_url` with `{{INTERNAL_DID_RESOLVER}}` and `{{INTERNAL_MICROSITE}}` template vars. Keep `{{VERIFIER_BASE_URL}}`, `{{REVOCATION_BASE_URL}}`, `{{REVOCATION_HOST_REMAP}}` in place.
  - **Depends on**: nothing
  - **Test**: Review rendered output. No automated test needed (template-only).

- [ ] **1.2 shared/did/did.json.template** — Replace `did:web:{{DID_DOMAIN}}` → `did:web:{{PUBLIC_DID_DOMAIN}}` (6 occurrences). Replace `"https://{{DID_DOMAIN}}/issuer-profile.json"` → `"{{PUBLIC_BASE_URL}}/issuer-profile.json"` in serviceEndpoint.
  - **Depends on**: nothing (can parallel with 1.1)
  - **Test**: Validate JSON template renders valid JSON.

- [ ] **1.3 shared/did/issuer-profile.json.template** — Replace `"https://{{DID_DOMAIN}}/issuer-profile.json"` → `"{{PUBLIC_BASE_URL}}/issuer-profile.json"` in `id`. Replace `"https://{{DID_DOMAIN}}"` → `"{{PUBLIC_BASE_URL}}"` in `url`.
  - **Depends on**: nothing (can parallel with 1.1, 1.2)
  - **Test**: Validate JSON template renders valid JSON.

## Phase 2: Python Configuration — Backward-Compatible Derivation

- [ ] **2.1 Issuer config.py** — Add `_derive_public_urls(data: dict) -> dict` helper in `_issuer_yaml_settings()`. Logic: if `data["public"]` exists AND `issuer.verifier_base_url` absent from YAML, derive `verifier_base_url = publicBaseURL() + "/verify"` into the issuer dict. Same for `revocation_base_url` → `"/status/revocation"`. If `public:` absent, return dict unchanged. Port omitted from URL when 443.
  - **Depends on**: 1.1 (template structure)
  - **Test**: Unit test with mock YAML dicts: (a) absent `public:` → unchanged defaults, (b) `public:` present + old fields absent → derived values, (c) explicit old field present → wins over derivation.

- [ ] **2.2 Verifier config.py** — Add `_derive_from_public(data)` and `_derive_from_internal(data)` helpers in `_verifier_yaml_settings()`. `_derive_from_public`: derives `revocation_host_remap` from `public.domain` if isLocalhostDomain (format: `"publicDID=unq-cert-issuer:8005"`) and explicit field absent. `_derive_from_internal`: derives `did_resolver_url` (`"https://" + internal.did_resolver + "/1.0/identifiers"`) and `microsite_base_url` (`"https://" + internal.microsite`) when internal section present and explicit values absent.
  - **Depends on**: 1.1
  - **Test**: Unit tests: (a) `public:` absent → unchanged, (b) `public:` localhost domain → revocation_host_remap derived, (c) `public:` production domain → empty remap, (d) `internal:` present → did_resolver_url and microsite_base_url derived, (e) explicit old fields win.

## Phase 3: Wizard Refactor

- [ ] **3.1 Config struct + stackConfig** — In `main.go`: Add `PublicScheme`, `InternalDIDResolver`, `InternalMicrosite`, `InternalIssuer` to `Config` struct. Remove `RevocationBaseURL`, `RevocationHostRemap`. Add `Public` and `Internal` sub-structs to `stackConfig` with `yaml` tags. Add `isLocalhostDomain()` (exists), `publicBaseURL()`, `publicDidDomain()`, `deriveVerifierBaseURL()`, `deriveRevocationBaseURL()`, `deriveRevocationHostRemap()`, `deriveDIDHostRemap()` methods (some exist, adapt). Port inclusion rule: omit when port is 443.
  - **Depends on**: 1.1
  - **Test**: `go test ./scripts/setup/` — add table tests for derivation methods.

- [ ] **3.2 loadConfig() update** — Parse `public:` and `internal:` from YAML via updated `stackConfig`. Map `public.domain` → `BaseDomain`, `public.scheme` → `PublicScheme`, `public.port` → `MicrositePort`. Set internal defaults from constants if YAML section absent. Remove old `RevocationBaseURL` and `RevocationHostRemap` loading. Remove `orDefault()` calls for removed fields.
  - **Depends on**: 3.1
  - **Test**: Existing test `TestLoadConfigReadsVerifierRevocationHostRemapFromYAML` → adapt to new struct. Add test: config without `public:` section loads same defaults.

- [ ] **3.3 allOutFiles() update** — Add template var mappings: `{{PUBLIC_SCHEME}}`, `{{PUBLIC_DOMAIN}}`, `{{PUBLIC_PORT}}`, `{{PUBLIC_BASE_URL}}`, `{{PUBLIC_DID_DOMAIN}}`, `{{INTERNAL_DID_RESOLVER}}`, `{{INTERNAL_MICROSITE}}`, `{{INTERNAL_ISSUER}}`. Derive `{{VERIFIER_BASE_URL}}` from `publicBaseURL() + "/verify"` instead of `cfg.RevocationBaseURL`. Derive `{{REVOCATION_BASE_URL}}` from `publicBaseURL() + "/status/revocation"`. Derive `{{REVOCATION_HOST_REMAP}}` from `deriveRevocationHostRemap()`. Update DID template vars: remove `{{DID_DOMAIN}}`, add `{{PUBLIC_DID_DOMAIN}}` and `{{PUBLIC_BASE_URL}}` to did.json and issuer-profile.json file entries.
  - **Depends on**: 3.1, 3.2
  - **Test**: Update `TestAllOutFilesWritesLocalhostDIDResolverHostRemapToConfigOnly` and `TestAllOutFilesWritesEmptyDIDResolverHostRemapForNonLocalDomain` to test new template vars.

- [ ] **3.4 Revocation form — remove 2 prompts** — In `buildFields()`, remove `RevocationBaseURL` (line 712) and `RevocationHostRemap` (line 713) field defs. In `commitInputs()`, remove the two label-to-field switch cases (lines 502-505). Revocation list capacity and timeout remain.
  - **Depends on**: 3.1, 3.3
  - **Test**: Update `formRevocation` tests to verify only 2 remaining fields. Visual check that form renders correctly.

## Phase 4: Wizard Tests

- [ ] **4.1 Adapt existing tests** — Update `TestLoadConfigReadsVerifierRevocationHostRemapFromYAML` → test reads new `public:` + `internal:` sections. Update vars references in `TestAllOutFilesWritesLocalhostDIDResolverHostRemapToConfigOnly` and `TestAllOutFilesWritesEmptyDIDResolverHostRemapForNonLocalDomain` to match new template var names.
  - **Depends on**: 3.2, 3.3

- [ ] **4.2 Add derivation tests** — Table-driven tests for: `publicBaseURL()` with port=443 (omitted), port=8443 (included), scheme=http; `publicDidDomain()` localhost:8005; `revocationHostRemap()` on localhost returns `"localhost:8005=unq-cert-issuer:8005"`, on production returns `""`; backward compat when `public:` absent in YAML.
  - **Depends on**: 3.1, 3.2
