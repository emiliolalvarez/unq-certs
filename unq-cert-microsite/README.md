# unq-cert-microsite

Gateway web del sistema (nginx + SPA React).

## Rol en la arquitectura

- Punto de entrada unico para usuarios (`:8007` o dominio productivo).
- Sirve UI de carga/listado/operacion de certificados.
- Aplica autenticacion por `auth_request` con `unq-cert-auth`.
- Proxy inverso de servicios internos:
  - `/v1/auth/*` -> `unq-cert-auth`
  - `/v1/templates*`, `/v1/certificates/batch` -> `unq-cert-tools`
  - `/v1/microsite/*` -> `unq-cert-issuer`
  - `/verify*`, `/v1/cert/*`, `/v1/verify*`, `/static/*` -> `unq-cert-verifier`

## Notas de seguridad

- En produccion se recomienda exponer publicamente solo este servicio.
- Endpoints de verificacion publica (`/verify`, `/v1/cert/*`, `/static/*`) quedan sin auth para permitir validacion por QR.
