# Incidente: la emisión de certificados queda bloqueada

**Fecha:** 30 de septiembre de 2026
**Sistema:** `u26-microcredenciales`, despliegue de `/home/mtixeira/unq-certs`
**Imagen en ejecución:** `unq-certs-unq-cert-issuer`, construida el 2026-09-23 16:36 UTC
**Alcance del diagnóstico:** solo lectura. No se modificó nada en el servidor.

---

## Resumen

No es un problema sino **tres**, encadenados. Uno ya está resuelto, otro bloquea la emisión ahora mismo, y el tercero —el más grave— no bloquea nada y por eso puede pasar inadvertido: **hace que todo certificado que se emita sea imposible de verificar, de forma irreversible.**

| # | Problema | Estado |
|:--|:---------------------------------------------------------|:------------------------|
| 1 | La clave privada del emisor no estaba en su ruta | ✅ Resuelto ~22:52 |
| 2 | El botón de reintento publica en un formato obsoleto | ❌ Bloquea la emisión |
| 3 | `public.domain` está vacío: el DID del emisor es inválido | ❌ **Daño irreversible** |

**Recomendación inmediata: no destrabar la emisión hasta corregir el problema 3.** Si se destraba antes, cada certificado emitido nacerá roto y no podrá repararse: habrá que reemitirlo.

---

## Qué pasó, en orden

| Hora (UTC) | Suceso |
|:-----------|:--------------------------------------------------------------|
| 22:45:28 | Se genera un certificado para un egresado |
| 22:46:02 | El pipeline falla al firmar: no encuentra la clave privada |
| ~22:52 | Aparece el archivo de clave privada — alguien lo corrige |
| 22:54 | Se recrea el contenedor del emisor |
| después | Alguien aprieta **reintentar**, y ahí empieza el bloqueo actual |

La secuencia explica por qué el síntoma cambió de forma: la falla original y la que bloquea ahora **no son la misma**.

---

## Problema 1 — La clave privada no estaba (resuelto)

La falla original, registrada en la cola de fallidos:

```
PipelineError(action='sign_transaction',
  message="[Errno 21] Is a directory: '/workspace/unq-cert-issuer/pk_issuer.txt'")
```

El emisor intentó leer la clave privada y encontró **un directorio**. La causa es conocida en Docker: cuando el origen de un montaje de archivo no existe, el demonio crea un directorio vacío en ambos extremos.

```
bind /home/mtixeira/unq-certs/shared/private/pk_issuer.txt
  -> /workspace/unq-cert-issuer/pk_issuer.txt
```

**Ya está corregido.** Dentro del contenedor hay ahora un archivo regular de 67 bytes con fecha 22:52, dos minutos antes de que se recreara el contenedor.

Vale dejar anotado que el fallo fue oportuno: sin clave, el pipeline se detiene antes de firmar y ningún certificado llega a la cadena. Comparado con el problema 3, esta falla es la benigna.

---

## Problema 2 — El reintento publica en un formato obsoleto (bloquea ahora)

Es razonable que se haya apretado reintentar: el certificado había fallado. Pero ese camino tiene un defecto propio.

El consumidor espera un **envoltorio** con el certificado adentro:

```python
# unq_cert_issuer/consumer.py:56
item = IncomingCertificate(
    cert=envelope["cert"],
    area_id=envelope.get("area_id"),
    issued_by_username=envelope.get("issued_by_username"),
)
```

`unq-cert-tools` lo publica así en la emisión normal. El **reintento no**: lee de la base el certificado pelado y lo publica tal cual.

```python
# unq_cert_issuer/routes.py:407-410
cert_body = _json.loads(cert_body_raw)     # ← certificado pelado
cert_body["_retry_nonce"] = nonce
await request.app.state.consumer.republish(_json.dumps(cert_body, ensure_ascii=False))
```

El origen del desajuste está en la base: `pending_fingerprints.cert_body` guarda el certificado **sin envolver**, porque `unq-cert-tools` envuelve al publicar pero persiste sin envolver. El reintento es fiel a la base y, por eso mismo, incompatible con el consumidor.

### Por qué un solo mensaje deja el servicio caído

En `_on_message` hay dos caminos de error y solo uno está cubierto:

| Situación | Qué ocurre |
|:----------------------|:-------------------------------------------|
| JSON mal formado | Se registra, se hace **ack**, el consumidor sigue |
| Envoltorio sin `cert` | **Lanza la excepción**: ni ack, ni descarte, ni cola de fallidos |

La excepción sale de `_on_message`, la tarea de `aio_pika` termina y el procesamiento se detiene. El mensaje nunca se confirma y permanece en la cola.

Por eso **purgar la cola no alcanzó**: el primer reintento posterior volvió a generar el mensaje defectuoso.

---

## Problema 3 — El DID del emisor es inválido (daño irreversible)

Este no produce ningún error. Los certificados se emiten, se firman y se anclan con normalidad. Pero **ninguno se puede verificar, y no hay forma de repararlos**.

En el `config.yml` vigente, el dominio público está vacío:

```yaml
public:
  scheme: "https"
  domain: ""          # ← vacío
  port: 8007
```

Todo lo que se deriva de ahí queda malformado:

```yaml
tools:
  issuer_id: "did:web::8007"        # ← falta el dominio
```

Y el documento DID publicado, generado desde esa misma configuración, también:

```json
"id": "did:web::8007"
"id": "did:web::8007#key-1"
```

Mientras tanto, el método de verificación **sí** está bien, porque se escribió a mano en otra sección:

```yaml
blockchain:
  verification_method: "did:web:microcredenciales.unq.edu.ar#key-1"
```

### Qué le pasa a un certificado emitido así

El documento queda con **dos identidades de emisor distintas e incompatibles**:

| Campo | Valor |
|:-----------------------------|:---------------------------------------------|
| `issuer` | `did:web::8007` |
| `proof.verificationMethod` | `did:web:microcredenciales.unq.edu.ar#key-1` |

Al verificar, el resolvedor obtiene el documento DID del dominio real y encuentra adentro la clave declarada como `did:web::8007#key-1`, que no coincide con la que la prueba referencia. Los pasos de extracción de la clave pública y de validación del método de verificación fallan.

**Y no es reparable.** El campo `issuer` entra en la canonicalización, y por lo tanto en el hash que se ancla en la cadena. Corregir la configuración arregla los certificados futuros; los ya emitidos con esta configuración solo se arreglan **reemitiéndolos**.

Conviene revisar cuántos certificados se emitieron desde que el dominio quedó vacío:

```sql
SELECT id, created_at, JSON_UNQUOTE(JSON_EXTRACT(body, '$.issuer')) AS issuer
FROM issued_certificates
ORDER BY id DESC
LIMIT 50;
```

### Dos anomalías más en el mismo certificado

Aparecieron al leer el mensaje de la cola de fallidos y conviene verificarlas:

**El prefijo de la clave del destinatario está duplicado:**

```json
"credentialSubject": {
  "id": "ecdsa-koblitz-pubkey:ecdsa-koblitz-pubkey:msBCHdwaQ7N2ypBYupkp6uNxtr9Pg76imj"
}
```

Sugiere que el prefijo se agrega en dos lugares, o que viene ya incluido en el dato de entrada y se vuelve a anteponer.

**El contenido visual no corresponde al titular:**

```json
"credentialSubject": { "name": "Esteban Morkel" },
"display": { "content": "<div>José Tifón - Lic. en Informática - 9.75</div>" }
```

Puede ser un dato de prueba, pero si ocurriera en una emisión real, el PDF mostraría el nombre de otra persona.

---

## Cómo lo solucionaría

### Primero: corregir el dominio, antes de destrabar nada

1. Poner el dominio institucional en `public.domain` del `config.yml`.
2. **Regenerar `did.json` e `issuer-profile.json`** desde las plantillas, con el asistente de configuración. No alcanza con cambiar el `config.yml`: los documentos publicados ya tienen el valor malformado adentro.
3. Comprobar que `tools.issuer_id` y `blockchain.verification_method` **coinciden en el dominio**.
4. Emitir un certificado de prueba y **verificarlo de punta a punta** antes de habilitar la emisión real.

### Segundo: que el reintento publique en el formato vigente

En `unq_cert_issuer/routes.py`, armar el envoltorio antes de republicar:

```python
cert_body = _json.loads(cert_body_raw)
cert_body["_retry_nonce"] = nonce

envelope = {
    "area_id": pending.area_id,                   # ver el punto siguiente
    "issued_by_username": pending.issued_by_username,
    "cert": cert_body,
}
await request.app.state.consumer.republish(_json.dumps(envelope, ensure_ascii=False))
```

Conviene además **renombrar `republish(cert_body)`** a algo como `republish_envelope(envelope)`, o tiparlo. El nombre actual invita justamente al error que se cometió.

### Tercero: que un mensaje mal formado no tumbe el consumidor

El tratamiento correcto ya existe unas líneas más arriba, para el JSON mal formado: registrar, mandar a la cola de fallidos y hacer ack.

```python
if not isinstance(envelope, dict) or "cert" not in envelope:
    logger.error("Mensaje sin 'cert', se mueve a la cola de fallidos: %r", message.body[:200])
    await self._publish_single_failed(message, "Envelope sin clave 'cert'")
    await message.ack()
    return
```

`_publish_failed_messages` hoy trabaja sobre lotes, así que hace falta una variante para un mensaje suelto que aún no pudo convertirse en `IncomingCertificate`.

El criterio general: **un mensaje que el consumidor no puede interpretar es un problema de ese mensaje, no del servicio.** Debe salir de la cola, quedar registrado, y no afectar a los demás.

### Cuarto: que el reintento no pierda el área ni el usuario emisor

`pending_fingerprints` guarda `fingerprint`, `uid`, `recipient_name`, `cert_body`, `last_retry_at` y `retry_nonce`. **No guarda `area_id` ni `issued_by_username`.**

Como el consumidor los lee con `.get()`, un certificado reemitido por reintento se emitirá con área y usuario en nulo, **en silencio**. Si esos datos hacen a la trazabilidad institucional, conviene agregar las columnas en la misma migración.

### Alternativa de fondo, a considerar

La causa última del problema 2 es que **el mensaje se guarda en un formato y se publica en otro**. Persistir en `cert_body` el envoltorio completo eliminaría la clase entera de defecto: el reintento sería releer y republicar, sin transformación. Es más invasivo —hay que migrar las filas existentes— pero deja un solo formato de mensaje en vez de dos.

---

## Cómo verificar que quedó resuelto

1. **El dominio.** Emitir un certificado y comprobar que su `issuer` y su `proof.verificationMethod` declaran el mismo dominio real, y que el verificador lo aprueba de punta a punta.
2. **El consumidor.** `rabbitmqctl list_queues name messages messages_ready messages_unacknowledged consumers` debe mostrar 1 consumidor en `unsigned_certificates` y, en reposo, cero mensajes.
3. **El reintento**, que es el camino que falla hoy: dejar un certificado pendiente, apretar reintentar, y comprobar que se emite en lugar de atascarse.
4. **La contención.** Publicar a mano un mensaje deliberadamente mal formado y confirmar que aparece en `unsigned_certificates_failed` **y el consumidor sigue vivo**.

Los puntos 1 y 3 son los que ninguna prueba automatizada cubre hoy, y son los dos que habrían detectado este incidente.

---

## Nota sobre el método

Los tres problemas comparten un rasgo y vale registrarlo: **ninguno lo habría detectado una prueba del servicio afectado**. El primero es de montaje, el segundo es un desacuerdo entre dos servicios sobre el formato del mensaje, y el tercero es de configuración. Los tres viven en las junturas.

El tercero además **no produce ningún error**: el sistema informa éxito en cada paso y emite certificados que nadie puede verificar. Es el más caro de los tres precisamente porque no se queja.
