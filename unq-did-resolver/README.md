# unq-did-resolver

Resolvedor `did:web` compatible con formato Universal Resolver.

## Rol en la arquitectura

- Recibe DIDs `did:web:*` y resuelve el DID Document via HTTPS.
- Lo utiliza `unq-cert-verifier` durante validacion de identidad del emisor.
- Acepta restriccion de dominios permitidos mediante `DID_WEB_ALLOWED_DOMAINS`.

## Endpoint principal

- `GET /1.0/identifiers/:did`

## Variables relevantes

- `DID_WEB_ALLOWED_DOMAINS`: dominios habilitados para resolver.
- `DID_WEB_HOST_REMAP`: mapeo host publico -> host interno Docker cuando aplica.
