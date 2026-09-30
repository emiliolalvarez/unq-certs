# Incidente: la emisión de certificados queda bloqueada

**Fecha:** 30 de septiembre de 2026
**Sistema:** `u26-microcredenciales`, despliegue de `/home/mtixeira/unq-certs`
**Imagen en ejecución:** `unq-certs-unq-cert-issuer`, construida el 2026-09-23 16:36 UTC
**Alcance del diagnóstico:** solo lectura. No se modificó nada en el servidor.

---

## Resumen

La emisión se bloquea porque **el botón de reintento publica los mensajes en un formato que el consumidor no sabe leer**. Cada vez que alguien reintenta un certificado pendiente, se deposita en la cola un mensaje que hace fallar al consumidor del emisor con `KeyError: 'cert'`.

Purgar la cola no resuelve nada: el primer reintento posterior vuelve a generar el mensaje defectuoso.

Hay dos defectos, y conviene tratarlos por separado:

1. **El de fondo:** el camino de reintento publica en un formato obsoleto.
2. **El que lo vuelve catastrófico:** un mensaje mal formado no se descarta, sino que tumba al consumidor entero y deja la emisión caída por completo.

---

## Por qué falla

### El formato del mensaje tiene dos variantes y una está desactualizada

El consumidor espera un **envoltorio** que contenga el certificado junto con el área y el usuario emisor:

```python
# unq_cert_issuer/consumer.py:56
item = IncomingCertificate(
    cert=envelope["cert"],
    area_id=envelope.get("area_id"),
    issued_by_username=envelope.get("issued_by_username"),
)
```

`unq-cert-tools` lo publica correctamente cuando se emite por primera vez:

```python
# unq_cert_tools/routes.py:266
envelope = {
    "area_id": identity.area_id,
    "issued_by_username": identity.username,
    "cert": cert,
}
```

Pero el **reintento no lo envuelve**. Lee de la base el certificado pelado y lo publica tal cual:

```python
# unq_cert_issuer/routes.py:407-410
cert_body = _json.loads(cert_body_raw)     # ← certificado pelado
cert_body["_retry_nonce"] = nonce
await request.app.state.consumer.republish(_json.dumps(cert_body, ensure_ascii=False))
```

```python
# unq_cert_issuer/consumer.py:133
async def republish(self, cert_body: str) -> None:
    await self._channel.default_exchange.publish(
        aio_pika.Message(body=cert_body.encode("utf-8"), ...),
        routing_key=self._settings.rabbitmq_queue,   # ← cola principal, sin envolver
    )
```

El origen del desajuste está en la base: `pending_fingerprints.cert_body` guarda el **certificado pelado**, no el envoltorio. `unq-cert-tools` envuelve al publicar pero persiste sin envolver:

```python
# unq_cert_tools/routes.py:282
queued_metadata.append({
    "fingerprint": fingerprint,
    "uid": cert_uuid,
    "recipient_name": recipient_name,
    "cert_body": cert,        # ← pelado
})
```

De modo que el reintento es fiel a lo que hay en la base y, por eso mismo, incompatible con lo que el consumidor espera.

### Un mensaje malo tumba el servicio entero

En `_on_message` hay dos caminos de error y solo uno está cubierto:

| Situación | Qué ocurre |
|:----------------------------|:-------------------------------------------|
| JSON mal formado | Se registra, se hace **ack** y el consumidor sigue |
| Envoltorio sin `cert` | **Lanza la excepción**: ni ack, ni descarte, ni cola de fallidos |

La excepción sale de `_on_message`, la tarea de `aio_pika` termina —*«Task exception was never retrieved»*— y el procesamiento se detiene. El mensaje nunca se confirma, así que permanece en la cola.

El resultado es que **un solo mensaje defectuoso deja la emisión caída de forma permanente**, y los certificados correctos se acumulan detrás sin ser procesados.

---

## Evidencia

**Antes de purgar la cola:**

```
name                     messages  ready  unacked  consumers
unsigned_certificates          11     11        0          0
```

Once mensajes y **ningún consumidor**: el procesamiento estaba muerto.

**Después de purgar y reiniciar:**

```
unsigned_certificates           1      0        1          1
unsigned_certificates_failed    1      1        0          0
```

Y en el registro del emisor, el mismo error reaparece inmediatamente después del arranque:

```
INFO:     Application startup complete.
...
  File "/usr/local/lib/python3.11/site-packages/unq_cert_issuer/consumer.py", line 57, in _on_message
    cert=envelope["cert"],
KeyError: 'cert'
```

Como la cola había sido purgada, **ese mensaje es nuevo**: lo generó un reintento posterior.

> Los archivos citados se leyeron desde dentro de los contenedores en ejecución, no desde un checkout. El emisor no tiene ningún montaje de código —solo datos, clave, certificados TLS y `config.yml`—, el intérprete confirma que importó `/usr/local/lib/python3.11/site-packages/unq_cert_issuer/consumer.py`, y el traceback en vivo señala ese mismo archivo y esa misma línea.

---

## Cómo lo solucionaría

### 1. Que el reintento publique en el formato vigente

Es la corrección que destraba el problema. En `unq_cert_issuer/routes.py`, armar el envoltorio antes de republicar:

```python
cert_body = _json.loads(cert_body_raw)
cert_body["_retry_nonce"] = nonce

envelope = {
    "area_id": pending.area_id,                  # ver punto 3
    "issued_by_username": pending.issued_by_username,
    "cert": cert_body,
}
await request.app.state.consumer.republish(_json.dumps(envelope, ensure_ascii=False))
```

Conviene además **renombrar `republish(cert_body)` a algo como `republish_envelope(envelope)`**, o tipar el parámetro. El nombre actual invita justamente al error que se cometió: sugiere que recibe un certificado cuando el consumidor espera un envoltorio.

### 2. Que un mensaje mal formado no tumbe el consumidor

Es la corrección que evita que esto vuelva a ser una caída total. El tratamiento correcto ya está escrito unas líneas más arriba, para el JSON mal formado: **registrar, mandar a la cola de fallidos y hacer ack**.

```python
envelope = json.loads(message.body)   # ya cubierto por el except existente

if not isinstance(envelope, dict) or "cert" not in envelope:
    logger.error("Mensaje sin 'cert', se mueve a la cola de fallidos: %r", message.body[:200])
    await self._publish_single_failed(message, "Envelope sin clave 'cert'")
    await message.ack()
    return
```

`_publish_failed_messages` hoy trabaja sobre lotes (`messages`, `items`), así que hace falta una variante para un mensaje suelto que todavía no pudo convertirse en `IncomingCertificate`. Puede ser tan simple como publicar el cuerpo original más un bloque `_failure`.

El criterio general que conviene fijar: **un mensaje que el consumidor no puede interpretar es un problema de ese mensaje, no del servicio.** Debe salir de la cola, quedar registrado y no afectar a los demás.

### 3. Que el reintento no pierda el área ni el usuario emisor

`pending_fingerprints` guarda `fingerprint`, `uid`, `recipient_name`, `cert_body`, `last_retry_at` y `retry_nonce`. **No guarda `area_id` ni `issued_by_username`.**

Esto importa aunque se apliquen las dos correcciones anteriores: como el consumidor lee esos campos con `.get()`, un certificado reemitido por reintento se va a emitir con área y usuario en nulo, **en silencio**. Si esos datos hacen a la trazabilidad institucional, conviene agregar las dos columnas en la misma migración que acompañe este arreglo, y que `unq-cert-tools` las persista junto con `cert_body`.

### Alternativa de fondo, a considerar

La causa última es que **el mensaje se guarda en un formato y se publica en otro**. Persistir en `cert_body` el envoltorio completo en lugar del certificado pelado eliminaría la clase entera de defecto: el reintento sería releer y republicar, sin transformación. Es un cambio más invasivo —hay que migrar las filas existentes— pero deja el sistema con un solo formato de mensaje en vez de dos.

---

## Cómo verificar que quedó resuelto

1. Levantar con la imagen reconstruida y comprobar que el consumidor está registrado:

   ```
   rabbitmqctl list_queues name messages messages_ready messages_unacknowledged consumers
   ```

   `unsigned_certificates` debe mostrar **1 consumidor** y, en reposo, cero mensajes.

2. Emitir un certificado normal y confirmar que se procesa.

3. **Probar explícitamente el reintento**, que es el camino que falla hoy: dejar un certificado pendiente, apretar reintentar, y comprobar que se emite en lugar de quedar atascado.

4. Publicar a mano un mensaje deliberadamente mal formado en la cola y confirmar que **aparece en `unsigned_certificates_failed` y el consumidor sigue vivo**. Es la prueba de que el punto 2 quedó bien.

El paso 3 es el que ninguna prueba automatizada cubre hoy y el que habría detectado este incidente.
