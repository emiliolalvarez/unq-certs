# Design: Centralized Public Config

## Technical Approach

Introduce `public:` and `internal:` sections at the top of `config.yml`. The
wizard derives all URL fields (`verifier_base_url`, `revocation_base_url`,
`revocation_host_remap`, DID references) from `public: {scheme, domain, port}`.
The Python config loaders add derivation functions that compute old-style fields
from the new sections. When `public:` or `internal:` are absent, behavior is
identical to today. Explicit YAML values in old keys still win over derivation.

## Architecture Decisions

| Option | Tradeoffs | Decision |
|--------|-----------|----------|
| Template keeps all placeholders vs removes some | Keep: fewer template changes, derivable fields still in YAML. Remove: cleaner template but breaks backward compat for absent `public:` | **Derivation via Python loaders, template retains placeholders for derived values** |
| `revocation_host_remap` always in template vs conditional | Always: simpler template, empty value for non-localhost. Conditional: template changes per env | **Always in template** (empty when non-localhost, filled when localhost) |
| `internal:` section values as template vars vs hardcoded | Hardcoded: less wizard work. Template vars: single source of truth | **Template vars** (`{{INTERNAL_DID_RESOLVER}}` etc.) so docker-compose changes propagate automatically |
| DID template placeholder name | `{{DID_DOMAIN}}` kept vs renamed | **Renamed**: `{{PUBLIC_DID_DOMAIN}}` (no-scheme for did:web), `{{PUBLIC_BASE_URL}}` (full URL). Clearer semantics. |
| Port in URL derivation | Always include vs omit 443 | **Omit 443**: standard URL convention. Include on any other port. |

## URL Derivation Rules

```
publicBaseURL()      = scheme + "://" + domain + (port != 443 ? ":" + port : "")
publicDIDDomain()    = domain + (port != 443 ? ":" + port : "")     // no scheme
verifierBaseURL()    = publicBaseURL() + "/verify"
revocationBaseURL()  = publicBaseURL() + "/status/revocation"
revocationHostRemap  = publicDIDDomain() + "=unq-cert-issuer:8005"   // if isLocalhostDomain()
                       ""                                            // otherwise
didHostRemap         = publicDIDDomain() + "=unq-cert-microsite:8007"  // if isLocalhostDomain()
                       ""                                             // otherwise
```

## config.yml.template Structure

```yaml
# Top‑level additions
public:
  scheme: "{{PUBLIC_SCHEME}}"
  domain: "{{PUBLIC_DOMAIN}}"
  port: {{PUBLIC_PORT}}

internal:
  did_resolver: "{{INTERNAL_DID_RESOLVER}}"
  microsite: "{{INTERNAL_MICROSITE}}"
  issuer: "{{INTERNAL_ISSUER}}"

# Modified sections
blockchain:
  verification_method: "did:web:{{PUBLIC_DID_DOMAIN}}#key-1"

tools:
  issuer_id: "did:web:{{PUBLIC_DID_DOMAIN}}"

issuer:
  verifier_base_url: "{{VERIFIER_BASE_URL}}"
  revocation_list_capacity: {{REVOCATION_LIST_CAPACITY}}
  revocation_base_url: "{{REVOCATION_BASE_URL}}"

verifier:
  did_resolver_url: "https://{{INTERNAL_DID_RESOLVER}}/1.0/identifiers"
  microsite_base_url: "https://{{INTERNAL_MICROSITE}}"
  revocation_timeout_seconds: {{REVOCATION_TIMEOUT_SECONDS}}
  revocation_host_remap: "{{REVOCATION_HOST_REMAP}}"

did_resolver:
  allowed_domains:
    - "{{PUBLIC_DID_DOMAIN}}"
  host_remap:
{{DID_HOST_REMAP_YAML}}
```

## Docker Service Name Defaults

| Internal Key | Default | Container Name |
|---|---|---|
| `internal.did_resolver` | `unq-did-resolver:8080` | `unq-did-resolver` |
| `internal.microsite` | `unq-cert-microsite:8007` | `unq-cert-microsite` |
| `internal.issuer` | `unq-cert-issuer:8005` | `unq-cert-issuer` |

## Template File Changes

### shared/did/did.json.template

- `did:web:{{DID_DOMAIN}}` → `did:web:{{PUBLIC_DID_DOMAIN}}`
- `https://{{DID_DOMAIN}}/` → `{{PUBLIC_BASE_URL}}/`

### shared/did/issuer-profile.json.template

- `https://{{DID_DOMAIN}}/issuer-profile.json` → `{{PUBLIC_BASE_URL}}/issuer-profile.json`
- `https://{{DID_DOMAIN}}` → `{{PUBLIC_BASE_URL}}`

## Python Config Backward Compatibility

### Issuer (`unq-cert-issuer/.../config.py`)

`_issuer_yaml_settings()` gains a derivation step after reading YAML:

```
1. Read config.yml as today
2. If `public:` section present and explicit `verifier_base_url` absent from `issuer:`:
     derive verifier_base_url from publicBaseURL() + "/verify"
3. If `public:` section present and explicit `revocation_base_url` absent from `issuer:`:
     derive revocation_base_url from publicBaseURL() + "/status/revocation"
4. If `public:` absent: return as‑is (backward compat)
```

Priority: explicit YAML > derivation from `public:` > hardcoded default.

### Verifier (`unq-cert-verifier/.../config.py`)

`_verifier_yaml_settings()` gains:

```
1. Read config.yml as today
2. If `public:` present, derive revocation_host_remap:
     isLocalhost(public.domain) → "publicDID=unq-cert-issuer:8005"
     else → ""
   Only if explicit revocation_host_remap absent from `verifier:` section
3. If `internal:` present, derive did_resolver_url and microsite_base_url:
     use internal.did_resolver and internal.microsite
   Only if explicit values absent from `verifier:` section
4. If `public:` / `internal:` absent: return as‑is
```

## Wizard Changes

### New Config Struct Fields

```go
type Config struct {
    // Existing
    BaseDomain    string  // maps to public.domain
    MicrositePort string  // maps to public.port

    // New — internal service defaults (not prompted, set from internal defaults)
    InternalDIDResolver string
    InternalMicrosite   string
    InternalIssuer      string

    // Removed
    // RevocationBaseURL   string   → derived
    // RevocationHostRemap string   → derived
}
```

### loadConfig() Changes

- Parse `public:` and `internal:` sections from existing config.yml via `stackConfig` struct additions
- Fallback: absent sections → current behavior
- Load internal defaults from docker-compose or hardcode `unq-did-resolver:8080` etc.

### Prompts Removed

| Label | Reason |
|---|---|
| "Base URL de revocación" | Derived from `public:` |
| "Remap host revocación" | Derived from `public:` domain + `internal: issuer` |

Revocation form keeps: "Capacidad de status list", "Timeout lookup".

### Template Variable Mapping

| Placeholder | New/Old | Source |
|---|---|---|
| `{{PUBLIC_SCHEME}}` | New | `cfg.PublicScheme` ("https") |
| `{{PUBLIC_DOMAIN}}` | New | `cfg.BaseDomain` |
| `{{PUBLIC_PORT}}` | New | `cfg.MicrositePort` (default "443") |
| `{{PUBLIC_DID_DOMAIN}}` | Renamed | `publicDIDDomain()` (was `didDomain()`) |
| `{{PUBLIC_BASE_URL}}` | New | `publicBaseURL()` |
| `{{INTERNAL_DID_RESOLVER}}` | New | `cfg.InternalDIDResolver` |
| `{{INTERNAL_MICROSITE}}` | New | `cfg.InternalMicrosite` |
| `{{INTERNAL_ISSUER}}` | New | `cfg.InternalIssuer` |
| `{{VERIFIER_BASE_URL}}` | Kept | Derived from `publicBaseURL() + "/verify"` |
| `{{REVOCATION_BASE_URL}}` | Kept | Derived from `publicBaseURL() + "/status/revocation"` |
| `{{REVOCATION_HOST_REMAP}}` | Kept | Derived from localhost check |
| `{{DID_HOST_REMAP_YAML}}` | Kept | Same derivation (already exists) |

## Data Flow

```
Wizard input (domain, port)
         │
         ▼
  allOutFiles() ──derives──► publicBaseURL, publicDIDDomain,
         │                   verifierBaseURL, revocationBaseURL,
         │                   revocationHostRemap, didHostRemap
         ▼
  writeFromTemplate(config.yml.template)
         │
         ▼
  config.yml (has public:, internal:, and all derived fields)
         │
         ├──► Issuer _issuer_yaml_settings()
         │        └── explicit YAML wins, else derivation from public:
         │              └── verifier_base_url, revocation_base_url
         │
         └──► Verifier _verifier_yaml_settings()
                  └── explicit wins, else derivation from public: + internal:
                        └── did_resolver_url, microsite_base_url,
                            revocation_host_remap
```

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `config.yml.template` | Modify | Add `public:`, `internal:` sections. Rename `{{DID_DOMAIN}}` → `{{PUBLIC_DID_DOMAIN}}`. Add `{{PUBLIC_BASE_URL}}`, `{{PUBLIC_SCHEME}}`, `{{PUBLIC_DOMAIN}}`, `{{PUBLIC_PORT}}`, `{{INTERNAL_*}}` placeholders. `verifier.did_resolver_url` and `verifier.microsite_base_url` use internal template vars. |
| `shared/did/did.json.template` | Modify | `did:web:{{DID_DOMAIN}}` → `did:web:{{PUBLIC_DID_DOMAIN}}` (3 places). `https://{{DID_DOMAIN}}` → `{{PUBLIC_BASE_URL}}` (serviceEndpoint). |
| `shared/did/issuer-profile.json.template` | Modify | `https://{{DID_DOMAIN}}` → `{{PUBLIC_BASE_URL}}` in `id` and `url` fields (2 places). |
| `scripts/setup/main.go` | Modify | Remove `RevocationBaseURL`/`RevocationHostRemap` from `Config`. Add `PublicScheme`, `Internal*` fields. Add `publicBaseURL()` method. Add `deriveRevocationBaseURL()`, `deriveRevocationHostRemap()` helpers. Update `allOutFiles()` with new template vars. Remove 2 revocation form fields. Update `loadConfig()` to parse new YAML sections. Update `stackConfig` struct. |
| `scripts/setup/main_test.go` | Modify | Remove tests for removed revocation fields. Add tests for derivation: `revocation_base_url` derived from public, `revocation_host_remap` derived when localhost, backward compat when `public:` absent. |
| `unq-cert-issuer/src/unq_cert_issuer/config.py` | Modify | Add `_derive_public_urls(data)` helper in `_issuer_yaml_settings()`. Derives `verifier_base_url`, `revocation_base_url` from `public:` section when explicit values absent. |
| `unq-cert-verifier/src/unq_cert_verifier/config.py` | Modify | Add `_derive_from_public(data)` and `_derive_from_internal(data)` helpers in `_verifier_yaml_settings()`. Derives `did_resolver_url`, `microsite_base_url`, `revocation_host_remap` from `public:`/`internal:` sections when explicit values absent. |

## Testing Strategy

| Layer | What | Approach |
|-------|------|----------|
| Unit (Go) | Derivation: `publicBaseURL()` with port 443 (omitted), non‑443, scheme override | Test table with expected output |
| Unit (Go) | `revocationHostRemap` localhost vs production | Test `isLocalhostDomain` + derivation |
| Unit (Go) | Backward compat: config.yml without `public:` loads same Config | Test `loadConfig()` with old‑format YAML |
| Unit (Python) | Issuer: absent `public:` → unchanged defaults | Test `_issuer_yaml_settings()` |
| Unit (Python) | Issuer: `public:` present, old fields absent → derived values | Test with mock YAML |
| Unit (Python) | Issuer: explicit old field wins over derivation | Test priority |
| Unit (Python) | Verifier: `internal:` derivations for did_resolver_url, microsite | Test with mock YAML |
| E2E | `make setup` → valid config.yml with correct URLs | Manual / scripted |

## Migration / Rollout

No migration required. Old config.yml files without `public:`/`internal:` sections
work identically. New configs produced by the wizard will have the new sections.
Rollback: remove `public:` and `internal:` from config.yml, add old explicit
fields back. No code revert needed.

## Open Questions

- [ ] Should `internal:` values be user-editable in the wizard (advanced section)
      or purely derived from docker-compose? **Decision: hidden defaults, not prompted.**
- [ ] Does unq-cert-microsite nginx proxy `/status/revocation` to the issuer?
      If not, the derived revocation URL may 404. **Needs verification.**
