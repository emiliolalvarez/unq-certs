# unq-cert-issuer

Servicio de emision y anclaje blockchain de certificados Blockcerts.

## Rol en la arquitectura

- Consume certificados unsigned desde RabbitMQ.
- Ejecuta pipeline de emision (hash, Merkle, firma, broadcast, confirmacion, proof).
- Persiste metadatos y cuerpo firmado en MySQL (`issued_certificates`).
- Asigna y persiste `credentialStatus` (lista/indice) para revocacion off-chain.
- Genera PDF con QR de verificacion (`VERIFIER_BASE_URL?uid=<uuid>`).
- Expone APIs para microsite (`/v1/microsite/*`) y endpoints de operacion.

## Dependencias de infraestructura

- RabbitMQ (cola `unsigned_certificates`)
- MySQL
- RPC Ethereum (Sepolia/BFA)

## Endpoints clave

- `POST /v1/certificates/sign`
- `POST /v1/certificates/{id}/revoke`
- `GET /status/revocation/{list_number}`
- `GET /v1/microsite/certificates`
- `GET /v1/microsite/certs/{uid}`
- `GET /v1/microsite/certificates/{id}/json`
- `GET /v1/microsite/certificates/{id}/pdf`
- `GET /v1/microsite/certificates/{id}/verify-url`
- `GET /health`

## Revocacion (V1)

- Cada certificado emitido recibe un `credentialStatus` con:
  - `statusListCredential`: URL de lista (ej: `/status/revocation/1`)
  - `statusListIndex`: indice asignado para ese certificado
- El estado inicial es `active` (`status_id=0`).
- Al revocar, el estado pasa a `revoked` (`status_id=1`) sin modificar el anclaje on-chain.

Variables de entorno relevantes:

- `UNQ_ISSUER_REVOCATION_LIST_CAPACITY` (default `100000`)
- `UNQ_ISSUER_REVOCATION_BASE_URL` (default `https://localhost:8005/status/revocation`)

La clave privada no se configura en el YAML del servicio. Docker Compose monta el
archivo local definido por `PRIVATE_KEY_HOST_PATH` en la ruta interna fija
`/workspace/unq-cert-issuer/pk_issuer.txt`, que es la única ruta que lee el
issuer.
