# unq-cert-verifier

Servicio de verificacion de certificados Blockcerts con UI web y API.

## Rol en la arquitectura

- Verifica certificados en 15 pasos (proof, anclaje on-chain, DID, validez).
- Obtiene certificados por UID desde microsite (`/v1/microsite/certs/{uid}`).
- Renderiza UI para verificacion manual y automatica por query `?uid=`.
- Se publica al usuario final a traves de `unq-cert-microsite` bajo `/verify`.

## Endpoints principales

- `GET /` (UI)
- `POST /v1/verify`
- `POST /v1/verify-encoded`
- `GET /v1/cert/{uid}`
- `GET /health`
