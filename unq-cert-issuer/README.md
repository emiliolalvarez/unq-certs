# unq-cert-issuer

Servicio de emision y anclaje blockchain de certificados Blockcerts.

## Rol en la arquitectura

- Consume certificados unsigned desde RabbitMQ.
- Ejecuta pipeline de emision (hash, Merkle, firma, broadcast, confirmacion, proof).
- Persiste metadatos y cuerpo firmado en MySQL (`issued_certificates`).
- Genera PDF con QR de verificacion (`VERIFIER_BASE_URL?uid=<uuid>`).
- Expone APIs para microsite (`/v1/microsite/*`) y endpoints de operacion.

## Dependencias de infraestructura

- RabbitMQ (cola `unsigned_certificates`)
- MySQL
- RPC Ethereum (Sepolia/BFA)

## Endpoints clave

- `POST /v1/certificates/sign`
- `GET /v1/microsite/certificates`
- `GET /v1/microsite/certs/{uid}`
- `GET /v1/microsite/certificates/{id}/json`
- `GET /v1/microsite/certificates/{id}/pdf`
- `GET /v1/microsite/certificates/{id}/verify-url`
- `GET /health`
