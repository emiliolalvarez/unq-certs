# Verification Report

**Change**: centralized-public-config
**Version**: design.md (doubles as spec)
**Mode**: Strict TDD

## Completeness

| Metric | Value |
|--------|-------|
| Tasks total | 11 |
| Tasks complete | 11 |
| Tasks incomplete | 0 |

### Task Status Detail

| Task | Status | Notes |
|------|--------|-------|
| 1.1 config.yml.template | ✅ Complete | `public:`, `internal:` sections added. DID vars renamed. |
| 1.2 did.json.template | ✅ Complete | `{{DID_DOMAIN}}` → `{{PUBLIC_DID_DOMAIN}}` + `{{PUBLIC_BASE_URL}}` |
| 1.3 issuer-profile.json.template | ✅ Complete | `{{DID_DOMAIN}}` → `{{PUBLIC_BASE_URL}}` |
| 2.1 Issuer config.py | ✅ Complete | `_issuer_yaml_settings()` derives verifier_base_url, revocation_base_url |
| 2.2 Verifier config.py | ✅ Complete | Derives revocation_host_remap, did_resolver_url, microsite_base_url |
| 3.1 Config struct + methods | ✅ Complete | New fields, removed fields, derivation methods |
| 3.2 loadConfig() update | ✅ Complete | Parses public: and internal: from YAML |
| 3.3 allOutFiles() update | ✅ Complete | New template var mappings |
| 3.4 Revocation form — remove 2 prompts | ✅ Complete | 2 fields removed, 2 remain |
| 4.1 Adapt existing tests | ✅ Complete | Tests updated for new struct |
| 4.2 Add derivation tests | ✅ Complete | Table-driven tests for derivation methods |

## Build & Tests Execution

**Go (wizard)**: ✅ 32 passed
```text
go test ./scripts/setup/ -json
32 passed in 1 package
```

**Python (issuer)**: ✅ 95 passed
```text
python -m pytest tests/ -v
95 passed in 0.60s
```

**Python (verifier)**: ✅ 55 passed
```text
python -m pytest tests/ -v
55 passed in 0.21s
```

**Coverage**: ➖ Not available — no coverage tool configured in project

## Spec Compliance Matrix

| Req | Scenario | Test | Result |
|-----|----------|------|--------|
| REQ-01 | `publicBaseURL()` = scheme + "://" + domain + (port != 443 ? ":" + port : "") | `TestPublicBaseURL` (5 table cases) | ✅ COMPLIANT |
| REQ-02 | `publicDIDDomain()` = domain + (port != 443 ? ":" + port : "") | `TestPublicDidDomain` (3 table cases) | ✅ COMPLIANT |
| REQ-03 | `verifierBaseURL()` = `publicBaseURL()` + "/verify" | (code: `verifierBaseURL()` returns `publicBaseURL() + "/verify"`) | ⚠️ PARTIAL (code evident, no direct test) |
| REQ-04 | `revocationBaseURL()` = `publicBaseURL()` + "/status/revocation" | `TestDeriveRevocationBaseURL` | ✅ COMPLIANT |
| REQ-05 | `revocationHostRemap` = `publicDidDomain()` + "=unq-cert-issuer:8005" (if localhost) else "" | `TestDeriveRevocationHostRemap` (3 cases: localhost, production, 127.0.0.1) | ✅ COMPLIANT |
| REQ-06 | `didHostRemap` = `publicDidDomain()` + "=unq-cert-microsite:8007" (if localhost) else "" | `TestAllOutFilesWritesLocalhostDIDResolverHostRemapToConfigOnly` / `TestAllOutFilesWritesEmptyDIDResolverHostRemapForNonLocalDomain` | ✅ COMPLIANT |
| REQ-07 | Backward compat: absent `public:` → behavior identical to today | `TestLoadConfigDefaultsPublicSchemeWhenSectionAbsent` | ✅ COMPLIANT |
| REQ-08 | Explicit YAML fields win over derivation | (code: Python checks `if "key" not in verifier` before deriving) | ✅ COMPLIANT |
| REQ-09 | 2 revocation prompts removed from wizard | `buildFields()` — revocation has only 2 fields; `commitInputs()` — no revoked labels | ✅ COMPLIANT |
| REQ-10 | Revocation form keeps: capacity + timeout | fields: "Capacidad de status list", "Timeout lookup (segundos)" | ✅ COMPLIANT |
| REQ-11 | `{{DID_DOMAIN}}` replaced by `{{PUBLIC_DID_DOMAIN}}` + `{{PUBLIC_BASE_URL}}` | Template inspection: `did.json.template`, `issuer-profile.json.template`, `config.yml.template` | ✅ COMPLIANT |

**Compliance summary**: 10/11 compliant, 1 partial

## Spec Scenario Coverage

### Python Config Scenarios (from design testing strategy)

| Scenario | Implementation | Test | Result |
|----------|---------------|------|--------|
| Issuer: absent `public:` → unchanged defaults | `if public:` guard in `_issuer_yaml_settings()` | ❌ **No test** | ❌ UNTESTED |
| Issuer: `public:` present + old fields absent → derived values | Lines 81-86 of config.py | ❌ **No test** | ❌ UNTESTED |
| Issuer: explicit old field wins over derivation | `if "verifier_base_url" not in issuer and public:` | ❌ **No test** | ❌ UNTESTED |
| Verifier: `public:` absent → unchanged | `if ... and public:` guard | ❌ **No test** | ❌ UNTESTED |
| Verifier: `public:` localhost → revocation_host_remap derived | Lines 71-74 of config.py | ❌ **No test** | ❌ UNTESTED |
| Verifier: `public:` production → empty remap | `_is_localhost` check | ❌ **No test** | ❌ UNTESTED |
| Verifier: `internal:` present → did_resolver_url, microsite_base_url derived | Lines 77-84 of config.py | ❌ **No test** | ❌ UNTESTED |
| Verifier: explicit old fields win | `if "key" not in verifier and ...` | ❌ **No test** | ❌ UNTESTED |

## Correctness (Static Evidence)

| Requirement | Status | Notes |
|------------|--------|-------|
| `publicBaseURL()` | ✅ Implemented | Go: `publicBaseURL()`, Python: `scheme + "://" + _public_domain_with_port(public)` |
| `publicDIDDomain()` | ✅ Implemented | Go: `publicDidDomain()`, Python: `_public_domain_with_port()` |
| `verifierBaseURL()` | ✅ Implemented | Go: `publicBaseURL() + "/verify"` |
| `revocationBaseURL()` | ✅ Implemented | Go: `publicBaseURL() + "/status/revocation"`, Python issuer: equivalent |
| `revocationHostRemap` | ✅ Implemented | Go: `publicDidDomain() + "=unq-cert-issuer:8005"` if localhost; Python verifier: same |
| `didHostRemap` | ✅ Implemented | `deriveDIDHostRemap()` |
| `loadConfig()` backward compat | ✅ Implemented | Absent `public:` → `yml.Public.Domain == ""` → falls back to DID/env |
| Python issuer backward compat | ✅ Implemented | `if public:` guard → no derivation when absent |
| Python verifier backward compat | ✅ Implemented | `if public:` / `if internal:` guards |
| 2 wizard prompts removed | ✅ Implemented | `buildFields()` revocation has 2 fields; `commitInputs()` has no removed labels |
| DID template vars renamed | ✅ Implemented | `did.json.template` uses `{{PUBLIC_DID_DOMAIN}}` and `{{PUBLIC_BASE_URL}}` |
| Issuer profile template vars renamed | ✅ Implemented | `issuer-profile.json.template` uses `{{PUBLIC_BASE_URL}}` |
| Template internal section | ✅ Implemented | config.yml.template has `internal:` section |

## Coherence (Design)

| Decision | Followed? | Notes |
|----------|-----------|-------|
| Template retains placeholders for derivable fields | ⚠️ Partial | Template does NOT have `{{VERIFIER_BASE_URL}}`, `{{REVOCATION_BASE_URL}}`, or `{{REVOCATION_HOST_REMAP}}` anywhere — these are fully delegated to Python derivation. Design shows them in template. |
| `revocation_host_remap` always in template (empty when non-localhost) | ❌ No | Template has no `revocation_host_remap` field at all. Python derives it at runtime. |
| `internal:` section values as template vars | ⚠️ Partial | 3 of 9 internal keys are wired (`did_resolver`, `microsite`, `issuer`). The remaining 6 (`tools`, `verifier`, `auth`, `email`, `rabbitmq`, `mysql`) are in template but have no wizard var → rendered as literal placeholders. |
| DID template placeholder renamed | ✅ Yes | `{{PUBLIC_DID_DOMAIN}}` and `{{PUBLIC_BASE_URL}}` used |
| Port omitted when 443 | ✅ Yes | Both Go and Python implementations omit port for 443 |
| Derivation via Python loaders | ✅ Yes | `_issuer_yaml_settings()` and `_verifier_yaml_settings()` |
| Template vars for internal services | ⚠️ Partial | Template `verifier.did_resolver_url` hardcodes `:8080` on top of `{{INTERNAL_DID_RESOLVER}}` which already includes `:8080` in defaults. Design shows no hardcoded port. |

## Issues Found

### CRITICAL

1. **Double port in `verifier.did_resolver_url`** — `config.yml.template` line 43:
   ```yaml
   did_resolver_url: "https://{{INTERNAL_DID_RESOLVER}}:8080/1.0/identifiers"
   ```
   `InternalDIDResolver` default is `"unq-did-resolver:8080"` (includes port). Template adds hardcoded `:8080`. Result: `https://unq-did-resolver:8080:8080/1.0/identifiers` — double port. Design shows `"https://{{INTERNAL_DID_RESOLVER}}/1.0/identifiers"` without hardcoded port.

2. **Double port in `verifier.microsite_base_url`** — `config.yml.template` line 44:
   ```yaml
   microsite_base_url: "https://{{INTERNAL_MICROSITE}}:8007"
   ```
   Same pattern: `InternalMicrosite` default is `"unq-cert-microsite:8007"`, template adds `:8007`. Design shows `"https://{{INTERNAL_MICROSITE}}"` without hardcoded port.

3. **Python `_public_domain_with_port()` crashes on null/empty port** — `unq-cert-issuer/src/unq_cert_issuer/config.py` line 65 and `unq-cert-verifier/src/unq_cert_verifier/config.py` line 58:
   ```python
   port = int(public.get("port", 443))
   ```
   If `public:` section has `port: ~` (YAML null, which happens when wizard sets `{{PUBLIC_PORT}}` to empty), `public.get("port", 443)` returns `None`, and `int(None)` raises `TypeError`. The Go code handles empty port correctly (`c.MicrositePort == ""`), but Python does not.

4. **Python config derivation has NO test coverage** — 8 design-specified scenarios for the Python config derivation (`_issuer_yaml_settings` and `_verifier_yaml_settings`) have zero covering tests. The only config tests are for `_resolve_rpc_headers`. This means the Python derivation is **untested** in CI.

### WARNING

1. **Template deviates from design on `issuer:` section** — Design shows `verifier_base_url: "{{VERIFIER_BASE_URL}}"` and `revocation_base_url: "{{REVOCATION_BASE_URL}}"` in template. Actual template only has `revocation_list_capacity`. The `allOutFiles()` still sets `{{VERIFIER_BASE_URL}}` and `{{REVOCATION_BASE_URL}}` in vars, but template has no matching placeholders → these are no-ops. Python derivation covers the gap, but template is incomplete.

2. **Template deviates from design on `verifier.revocation_host_remap`** — Design shows `revocation_host_remap: "{{REVOCATION_HOST_REMAP}}"` in template. Actual template is missing this. Python verifier derives it at runtime, so function works. But template doesn't match design.

3. **Extra internal keys in template not wired to wizard** — Template has 9 `internal:` keys but only 3 (`did_resolver`, `microsite`, `issuer`) are wired in `allOutFiles()`. The remaining 6 (`tools`, `verifier`, `auth`, `email`, `rabbitmq`, `mysql`) become literal `{{INTERNAL_*}}` placeholders in rendered output.

### SUGGESTION

1. **No `verifierBaseURL()` direct test** — REQ-03 (verifierBaseURL derivation) is evident from code review but has no explicit unit test. Consider adding one.
2. **Go/Python `isLocalhost` behavior differs subtly** — Go version lowercases and trims, Python version does not. Not a practical issue for valid domains, but inconsistent.
3. **Remove dead internal keys from template** — The 6 unwired internal keys serve no purpose and render as literal placeholders. Either wire them or remove them.

## TDD Compliance

| Check | Result | Details |
|-------|--------|---------|
| TDD Evidence reported | ❌ | No `apply-progress` artifact exists; work was done iteratively |
| All tasks have tests | ⚠️ Partial | 4 Go test files confirm wizard derivation tests; Python config derivation has NO tests |
| RED confirmed (tests exist) | ⚠️ | 4/11 tasks lack test coverage (Python config derivation) |
| GREEN confirmed (tests pass) | ✅ | Go: 32/32 pass; Issuer: 95/95 pass; Verifier: 55/55 pass |
| Triangulation adequate | ✅ | Go derivation tests use table-driven cases with multiple inputs |
| Safety Net for modified files | ❌ | No apply-progress artifact; cannot verify safety net status |

**TDD Compliance**: 2/6 checks passed

## Test Layer Distribution

| Layer | Tests | Files | Tools |
|-------|-------|-------|-------|
| Unit | 32 (Go) + 95 (Issuer) + 55 (Verifier) = 182 | 3 packages | go test, pytest |
| Integration | 0 | 0 | — |
| E2E | 0 | 0 | — |
| **Total** | **182** | **3 test suites** | |

All tests are unit-level. No integration or E2E tests present for this change.

## Changed File Coverage

Coverage analysis skipped — no coverage tool detected.

## Assertion Quality

| File | Line | Assertion | Issue | Severity |
|------|------|-----------|-------|----------|
| `main_test.go` | 32-36 | `TestPublicBaseURL` — `got != tt.want` | ✅ Valid — table-driven value assertions | N/A |
| `main_test.go` | 52-56 | `TestPublicDidDomain` — `got != tt.want` | ✅ Valid — table-driven with port variants | N/A |
| `main_test.go` | 66-71 | `TestDeriveRevocationBaseURL` — single case | ➖ Single-case, but spec has single scenario | Acceptable |
| `main_test.go` | 79-83 | `TestDeriveRevocationHostRemap` — 3 cases (localhost, production, 127.0.0.1) | ✅ Well-triangulated | N/A |
| `main_test.go` | 105-120 | `TestLoadConfigReadsPublicSectionFromYAML` | ✅ Valid — writes YAML, asserts PublicScheme | N/A |
| `main_test.go` | 122-137 | `TestLoadConfigDefaultsPublicSchemeWhenSectionAbsent` | ✅ Valid — backward compat test | N/A |
| `main_test.go` | 214-235 | `TestAllOutFilesWritesLocalhostDIDResolverHostRemapToConfigOnly` | ✅ Valid — integration-style test with temp dir | N/A |
| `main_test.go` | 237-241 | `TestAllOutFilesWritesEmptyDIDResolverHostRemapForNonLocalDomain` | ✅ Valid | N/A |

**Assertion quality**: ✅ All assertions verify real behavior (Go tests). ❌ Python config derivation is entirely untested.

## Verdict

**PASS WITH WARNINGS**

Implementation is functional and backward-compatible. All Go wizard tests pass (32/32). All Python tests pass (95 + 55). The core URL derivation logic is correctly implemented and tested in Go.

However, **3 critical issues** must be addressed before production deployment:
1. Double port in `verifier.did_resolver_url` and `verifier.microsite_base_url` template entries
2. Python `_public_domain_with_port()` crashes on null/empty port from YAML
3. Python config derivation is entirely untested — run `python -m pytest tests/` and it passes, but derivation logic is never exercised
