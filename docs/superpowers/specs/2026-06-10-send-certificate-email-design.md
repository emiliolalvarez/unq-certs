# Enviar certificado emitido por email

## Contexto

En la página `/certificates` del microsite (listado persistente de certificados
emitidos, `unq-cert-microsite/frontend/src/pages/CertificatesPage.tsx`), cada
fila tiene una columna "Acciones" (`ActionIcons.tsx`) con botones para:
descargar JSON, descargar PDF, verificar y revocar.

Se quiere agregar un botón más: permitir ingresar un email y enviar a esa
dirección el certificado correspondiente (PDF adjunto + link de verificación).

Actualmente no existe ninguna infraestructura de envío de email en el proyecto.

## Alcance

- Nuevo endpoint backend en `unq-cert-issuer` para enviar el email.
- Configuración SMTP genérica (host/puerto/usuario/clave por variables de entorno).
- Nuevo botón en `ActionIcons.tsx` que pide el email y dispara el envío.
- Tests del nuevo endpoint y del módulo de envío de mails.

Fuera de alcance: plantillas HTML elaboradas para el cuerpo del mail, reintentos
automáticos, cola de envíos, registro de envíos en base de datos, servicio
Mailhog para desarrollo.

## Backend

### Endpoint

`POST /v1/microsite/certificates/{cert_id}/send-email`

Agregado en `unq-cert-issuer/src/unq_cert_issuer/microsite_routes.py` (mismo
archivo que ya expone `/json`, `/pdf` y `/verify-url` para certificados, por lo
que reutiliza `CertificateRepository`, `_normalize_uuid_v4`,
`_extract_uid_from_cert_body` y `settings.verifier_base_url` /
`settings.signed_certs_dir`).

Request body:

```json
{ "email": "destinatario@ejemplo.com" }
```

Validado con `pydantic.EmailStr` (requiere agregar la dependencia
`email-validator`).

Flujo:

1. Si `settings.smtp_host` está vacío → `503 {"detail": "Email sending is not configured"}`.
2. `repo.get_by_id(cert_id)` → si `None`, `404 "Certificate not found"`.
3. `uid = cert.filename.replace(".json", "")`.
4. `pdf_path = Path(settings.signed_certs_dir) / f"{uid}.pdf"` → si no existe,
   `404 "PDF not found"`.
5. `body = repo.get_body_by_id(cert_id)` para obtener:
   - `recipient_name = body["credentialSubject"]["name"]`
   - `degree_name = body["name"]`
6. Resolver el uid normalizado para el link de verificación, igual que en
   `get_verify_url`: si `_normalize_uuid_v4(uid)` es `None`, intentar
   `_extract_uid_from_cert_body(body)`. Si tampoco hay uid válido →
   `422 "Certificate does not contain a valid UUID for verifier link"`.
7. `verify_url = f"{settings.verifier_base_url}?uid={uid_normalizado}"`.
8. Enviar el email vía `mailer.send_certificate_email(...)` ejecutado con
   `fastapi.concurrency.run_in_threadpool` (smtplib es bloqueante).
9. Si el envío SMTP falla (excepción de `smtplib`/`OSError`) → `502
   "Could not send email"`.
10. Éxito → `200 {"status": "ok", "sent_to": email}`.

### Módulo `mailer.py`

Nuevo archivo `unq-cert-issuer/src/unq_cert_issuer/mailer.py`:

```python
def send_certificate_email(
    settings: IssuerSettings,
    to_email: str,
    recipient_name: str,
    degree_name: str,
    pdf_path: Path,
    verify_url: str,
) -> None:
    ...
```

- Construye un `email.message.EmailMessage`:
  - `Subject`: `f"Tu certificado: {degree_name}"` (o genérico si vacío).
  - `From`: `formataddr((settings.smtp_from_name, settings.smtp_from_address))`.
  - `To`: `to_email`.
  - Cuerpo de texto plano: saludo con `recipient_name`, mención del título
    `degree_name`, y el `verify_url` para validar el certificado online.
  - Adjunto: el PDF en `pdf_path`, `maintype="application"`,
    `subtype="pdf"`, `filename=f"{uid}.pdf"`.
- Conexión SMTP:
  - `smtplib.SMTP(settings.smtp_host, settings.smtp_port)`.
  - Si `settings.smtp_use_tls` → `starttls()`.
  - Si `settings.smtp_user` no vacío → `login(smtp_user, smtp_password)`.
  - `send_message(msg)`.

### Configuración

`config.yml` — nueva sección de nivel superior (no secreta):

```yaml
email:
  smtp_host: ""
  smtp_port: 587
  smtp_use_tls: true
  from_address: "no-reply@unq.edu.ar"
  from_name: "Universidad Nacional de Quilmes"
```

`_issuer_yaml_settings()` en `config.py` mapea `email.*` a los campos del
issuer:
- `email.smtp_host` → `smtp_host`
- `email.smtp_port` → `smtp_port`
- `email.smtp_use_tls` → `smtp_use_tls`
- `email.from_address` → `smtp_from_address`
- `email.from_name` → `smtp_from_name`

Nuevos campos en `IssuerSettings`:

```python
smtp_host: str = ""
smtp_port: int = 587
smtp_use_tls: bool = True
smtp_from_address: str = ""
smtp_from_name: str = "Universidad Nacional de Quilmes"
smtp_user: str = ""
smtp_password: str = ""
```

`.env` / `.env.sample` / `.env.template` — nuevas variables (secretas):

```
# SMTP (envío de certificados por email)
SMTP_USER=""
SMTP_PASSWORD=""
```

`docker-compose.yml` — en `unq-cert-issuer.environment`, agregar:

```yaml
UNQ_ISSUER_SMTP_USER: "${SMTP_USER:-}"
UNQ_ISSUER_SMTP_PASSWORD: "${SMTP_PASSWORD:-}"
```

(`UNQ_CONFIG_PATH`/volume de `config.yml` ya está montado, así que la sección
`email:` queda disponible automáticamente.)

### Dependencias

- `unq-cert-issuer/pyproject.toml`: agregar `email-validator>=2.0,<3.0` a
  `dependencies`.
- `unq-cert-issuer/requirements.lock`: agregar `email-validator` y su
  dependencia `dnspython` con versiones fijas.

### Nginx

Sin cambios. `location /v1/microsite { proxy_pass https://unq-cert-issuer:8005; ... }`
en `unq-cert-microsite/nginx.conf` es un prefix match que ya cubre
`POST /v1/microsite/certificates/{id}/send-email`.

## Frontend

### `api/certificates.ts`

Nueva función:

```ts
export async function sendCertificateEmail(id: number, email: string): Promise<void> {
  const res = await fetch(`/v1/microsite/certificates/${id}/send-email`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email }),
  })
  if (!res.ok) {
    const data = await res.json().catch(() => null) as { detail?: string } | null
    throw new Error(typeof data?.detail === 'string' ? data.detail : `Error ${res.status}`)
  }
}
```

### `ActionIcons.tsx`

Nuevo botón ✉️ junto a los existentes (descargar JSON/PDF, verificar, revocar).
Sigue el mismo patrón que `handleRevoke` (que usa `window.confirm`):

```ts
const handleSendEmail = async () => {
  if (sendingEmail) return
  const email = window.prompt('Ingresá el email del destinatario:')
  if (!email) return
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    alert('Email inválido')
    return
  }
  setSendingEmail(true)
  try {
    await sendCertificateEmail(certId, email)
    alert(`Certificado enviado a ${email}`)
  } catch (err) {
    alert(`No se pudo enviar el email: ${String(err)}`)
  } finally {
    setSendingEmail(false)
  }
}
```

Botón con ícono ✉️ (estilo `iconBtnStyle`/`disabledBtnStyle` igual que el de
revocar), `title="Enviar por email"`, deshabilitado mientras `sendingEmail`.

## Testing

- `unq-cert-issuer/tests/test_mailer.py`: testea `send_certificate_email` con
  `smtplib.SMTP` mockeado — verifica `From`/`To`/`Subject`, adjunto PDF,
  `starttls()` y `login()` llamados según config.
- `unq-cert-issuer/tests/test_microsite_api.py`: agregar casos para
  `POST /v1/microsite/certificates/{id}/send-email`:
  - éxito (200, mailer mockeado)
  - certificado inexistente (404)
  - PDF inexistente (404)
  - SMTP no configurado (`smtp_host=""`) (503)
  - email inválido en el body (422, validación de pydantic)
  - certificado sin uid válido para link de verificación (422)

## No-obvio / decisiones

- El envío es síncrono desde la perspectiva del usuario: el botón espera la
  respuesta del endpoint (que a su vez espera que el SMTP responda). No hay
  cola ni reintentos — si falla, el usuario ve el error y puede reintentar.
- No se persiste un registro de "email enviado" en la base de datos — está
  fuera de alcance.
- El endpoint vive en `microsite_routes.py` (no en `routes.py` como `/revoke`)
  porque reutiliza directamente los helpers de uid/verify-url ya definidos ahí,
  y porque `/v1/microsite/*` ya está proxeado sin necesidad de tocar nginx.
