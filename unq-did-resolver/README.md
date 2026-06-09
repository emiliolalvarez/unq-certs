# unq-did-resolver

Resolvedor `did:web` compatible con formato Universal Resolver.

## Rol en la arquitectura

- Recibe DIDs `did:web:*` y resuelve el DID Document via HTTPS.
- Lo utiliza `unq-cert-verifier` durante validacion de identidad del emisor.
- Lee su configuración estructural desde `did_resolver` en `config.yml`.

## Endpoint principal

- `GET /1.0/identifiers/:did`

## Configuración relevante

- `did_resolver.allowed_domains`: dominios habilitados para resolver. El match incluye puerto.
- `did_resolver.host_remap`: lista `{from, to}` para mapear host publico -> host interno Docker cuando aplica.
- `did_resolver.fetch_tls_reject_unauthorized`: usar `false` con certificados self-signed del stack local.
