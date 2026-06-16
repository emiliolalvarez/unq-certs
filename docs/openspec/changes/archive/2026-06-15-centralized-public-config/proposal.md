# Proposal: Centralized Public Config

## Intent

The setup wizard asks for 3 separate URL-ish values (verifier_base_url, revocation_base_url, revocation_host_remap) that are all derivable from a single `scheme + domain + port` triplet. Same for internal Docker URLs scattered across service configs. This creates redundant prompts, manual misconfiguration risk, and makes production vs localhost setups harder than they should be. Centralize: one `public:` section, one optional `internal:` section, derive everything else.

## Scope

### In Scope
- Add `public:` (scheme, domain, port) and optional `internal:` (per-service) to `config.yml.template`
- Derive `verifier_base_url`, `revocation_base_url`, `did:web`, `issuer-profile` URLs from `public:`
- Derive `did_resolver_url`, `microsite_base_url`, `revocation_host_remap`, `did_host_remap` from `internal:`
- Simplify wizard: remove 3 fields (revocation_base_url, revocation_host_remap, verifier_base_url)
- Update `did.json.template` and `issuer-profile.json.template` to use `{{PUBLIC_BASE_URL}}`
- Update `IssuerSettings` and `VerifierSettings` config.py to add new properties
- Backward compatibility: if `public:` absent, old behavior prevails

### Out of Scope
- Changing how secrets are stored (still .env)
- Refactoring the wizard's full-form flow or UI
- Centralizing non-public/non-internal config (blockchain, mysql, rabbitmq stay as-is)

## Capabilities

### New Capabilities
None — pure config refactor, no new spec-level behavior.

### Modified Capabilities
None — existing service contracts (issuing, verifying, resolving) are unchanged.

## Approach

1. **config.yml.template**: Add `public: {scheme: "https", domain: "", port: 443}` and `internal: {did_resolver: "unq-did-resolver:8080", microsite: "unq-cert-microsite:8007", issuer: "unq-cert-issuer:8005"}`. Port defaults to 443 (omitted from URLs).
2. **Wizard** (`scripts/setup/main.go`): Remove `RevocationBaseURL`, `RevocationHostRemap` fields/inputs. Add auto-derivation on save:
   - `verifierBaseURL = scheme + domain[:port] + "/verify"`
   - `revocationBaseURL = scheme + domain[:port] + "/status/revocation"` (via issuer internal: when localhost)
   - `revocationHostRemap = only when isLocalhostDomain()`
3. **Python configs**: Add `_derive_public_urls()` / `_derive_internal_urls()` in `_issuer_yaml_settings()` and `_verifier_yaml_settings()`. Explicit old-style fields still win (env / YAML explicit > derivation).
4. **Templates**: Replace `https://{{DID_DOMAIN}}` with `{{PUBLIC_BASE_URL}}` in JSON templates.
5. **Tests**: Add derivation tests, remove tests for removed wizard fields.

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `config.yml.template` | Modified | Add `public:`, `internal:` sections |
| `scripts/setup/main.go` | Modified | Remove 3 wizard fields, add derivation |
| `scripts/setup/main_test.go` | Modified | Add derivation tests, remove obsolete tests |
| `unq-cert-issuer/.../config.py` | Modified | Add derived URL properties |
| `unq-cert-verifier/.../config.py` | Modified | Add derived URL properties |
| `shared/did/did.json.template` | Modified | Use `{{PUBLIC_BASE_URL}}` |
| `shared/did/issuer-profile.json.template` | Modified | Use `{{PUBLIC_BASE_URL}}` |

## Key Decisions

- `public.port` optional (default 443, omitted from URL when 443)
- `internal:` defaults match `docker-compose.yml` container names
- Explicit YAML values in `issuer.verifier_base_url`, `verifier.did_resolver_url` etc. still win over derivation
- `revocation_host_remap` only derived when `isLocalhostDomain()` is true
- Template placeholder changes from `{{DID_DOMAIN}}` → `{{PUBLIC_BASE_URL}}` includes scheme

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Backward compat break if `public:` absent | Low | Explicit check: if absent, skip all derivation |
| Public URL derivation wrong for non-443 ports | Low | Port appended only if not 443; tested |
| Wizard forgets to derive on save | Low | Derivation happens in `allOutFiles()` before template render |

## Rollback Plan

Revert `config.yml` to old format (keep explicit fields). Old fields still take precedence so just removing `public:` and `internal:` sections restores old behavior without code revert.

## Dependencies

None — this is fully internal refactor with no external service changes.

## Success Criteria

- [ ] `make setup` flow produces a valid `config.yml` with all URLs correct given only `public.domain`
- [ ] `public:` absent → all existing configs load without error
- [ ] Explicit old-style fields override derived values in both issuer and verifier
- [ ] All existing tests pass without modification
- [ ] `did.json` and `issuer-profile.json` render correct absolute URLs
