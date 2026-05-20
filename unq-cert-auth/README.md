# unq-cert-auth

Servicio de autenticacion/autorizacion del microsite.

## Rol en la arquitectura

- Emite y valida sesion JWT en cookie `unq_session`.
- Expone `/v1/auth/*` para login, logout y gestion de usuarios.
- Es consumido por `unq-cert-microsite` mediante `auth_request` para proteger rutas privadas.
- Persiste usuarios en MySQL (tabla `users`).

## Endpoints principales

- `POST /v1/auth/login`
- `POST /v1/auth/logout`
- `GET /v1/auth/me`
- `GET /v1/auth/users` (admin)
- `POST /v1/auth/users` (admin, excepto bootstrap inicial)
- `DELETE /v1/auth/users/{id}` (admin)
- `PATCH /v1/auth/users/{id}/password` (self-or-admin)
- `GET /health`

## Usuario admin inicial

```bash
docker compose run --rm --build unq-cert-auth python -m unq_cert_auth.bootstrap_admin --username admin
```
