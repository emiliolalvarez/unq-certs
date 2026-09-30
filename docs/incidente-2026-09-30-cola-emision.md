# Incidente del 30 de septiembre de 2026 — diagnóstico y plan de corrección

**Sistema:** `u26-microcredenciales`, despliegue de `/home/mtixeira/unq-certs`
**Imagen en ejecución:** `unq-certs-unq-cert-issuer`, construida el 2026-09-23 16:36 UTC
**Alcance del diagnóstico:** solo lectura. No se modificó nada en el servidor.

---

## 1. Resumen

El síntoma reportado —«no se pueden emitir certificados»— corresponde a **tres problemas distintos y encadenados**. Uno ya fue resuelto en el servidor, otro bloquea la emisión ahora mismo, y el tercero no bloquea nada: por eso es el más peligroso.

| # | Problema | Efecto | Estado |
|:--|:---------------------------------------------|:-----------------------------------------|:-------------|
| 1 | La clave privada del emisor no estaba en su ruta | El pipeline falla al firmar | ✅ Resuelto |
| 2 | El reintento publica en un formato obsoleto | Bloquea toda la emisión | ❌ Abierto |
| 3 | `public.domain` vacío: el DID del emisor es inválido | Emite certificados que **solo verifica nuestro propio verificador** | ❌ Abierto |

> **Lo más importante de este informe:** el problema 3 **no produce ningún error, y nuestro propio verificador lo aprueba**. El sistema informa éxito en cada paso, de punta a punta, y aun así emite certificados que una herramienta Blockcerts de terceros no puede verificar — de forma **irreversible**, porque el emisor queda dentro del hash anclado.
>
> Por eso el orden de las correcciones no es indiferente: destrabar la emisión antes de corregir el dominio produce daño permanente que ninguna prueba interna va a señalar.

---

## 2. Qué pasó, en orden

| Hora (UTC) | Suceso |
|:-----------|:---------------------------------------------------------------|
| 22:45:28 | Se genera un certificado para un egresado |
| 22:46:02 | El pipeline falla al firmar: no encuentra la clave privada |
| ~22:52 | Aparece el archivo de clave privada — alguien lo corrige |
| 22:54 | Se recrea el contenedor del emisor |
| después | Se aprieta **reintentar**, y ahí empieza el bloqueo actual |

La falla original y la que bloquea ahora **no son la misma**. Por eso purgar la cola no alcanzó.

---

## 3. Plan de corrección, en orden de aplicación

El orden importa y está justificado en la sección 4. Cada paso indica si es bloqueante para el siguiente.

### Paso 1 — Medir el alcance del daño *(solo lectura, hacer antes que nada)*

Antes de tocar la configuración conviene saber cuántos certificados quedaron con el emisor inválido, porque después del arreglo no se distinguirán por fecha.

```sql
SELECT
  JSON_UNQUOTE(JSON_EXTRACT(body, '$.issuer')) AS issuer,
  COUNT(*)     AS cantidad,
  MIN(created_at) AS primero,
  MAX(created_at) AS ultimo
FROM issued_certificates
GROUP BY issuer
ORDER BY primero;
```

Esa consulta da la lista completa de emisores usados y desde cuándo. Los que no lleven el dominio institucional son los que hay que reemitir.

Guardar el resultado. Es la base del paso 7.

### Paso 2 — Corregir el dominio *(bloqueante: nada más puede avanzar sin esto)*

1. En `config.yml`, completar el dominio institucional:

   ```yaml
   public:
     scheme: "https"
     domain: "microcredenciales.unq.edu.ar"
     port: 8007
   ```

2. Comprobar que el valor derivado quedó bien:

   ```yaml
   tools:
     issuer_id: "did:web:microcredenciales.unq.edu.ar"
   ```

3. Comprobar que **coincide** con el método de verificación, que hoy ya es correcto:

   ```yaml
   blockchain:
     verification_method: "did:web:microcredenciales.unq.edu.ar#key-1"
   ```

> Si el sistema se publica detrás de un proxy inverso en el puerto 443, el dominio va **sin puerto**. Si se publica en el 8007, el puerto forma parte del identificador. Esta decisión hay que tomarla ahora, porque el identificador queda dentro de cada certificado y después no se puede cambiar.

### Paso 3 — Regenerar los documentos de identidad *(bloqueante)*

**No alcanza con cambiar el `config.yml`.** Los documentos publicados ya tienen el valor malformado escrito adentro:

```json
"id": "did:web::8007"
"id": "did:web::8007#key-1"
```

Hay que regenerar `shared/did/did.json` y `shared/did/issuer-profile.json` desde sus plantillas, con el asistente de configuración, y verificar que ambos declaren el dominio real.

Comprobación rápida, desde afuera:

```bash
curl -s https://microcredenciales.unq.edu.ar/.well-known/did.json | grep -o '"id": *"[^"]*"'
curl -s https://microcredenciales.unq.edu.ar/issuer-profile.json  | head
```

### Paso 4 — Emitir un certificado de prueba y verificarlo de punta a punta *(bloqueante)*

**Antes de destrabar la cola y antes de habilitar la emisión real.** Es el único paso que confirma que los pasos 2 y 3 quedaron bien, y cuesta un certificado.

Debe cumplirse todo esto:

- El certificado emitido declara `issuer` con el dominio real.
- Su `proof.verificationMethod` declara **el mismo** dominio.
- El verificador lo aprueba **completo**, sin pasos en fallo.

**Y no alcanza con nuestro verificador.** Como se explica en 5.3, el nuestro ignora el campo `issuer` y aprueba igual. La comprobación que sirve es mirar el certificado emitido y confirmar que `issuer` y `proof.verificationMethod` declaran el mismo dominio real; si además se lo puede pasar por una herramienta Blockcerts de terceros, mejor.

### Paso 5 — Destrabar la cola

Con la configuración ya correcta:

1. Purgar `unsigned_certificates` de los mensajes envenenados.
2. Reiniciar el emisor.
3. Confirmar que hay **un consumidor registrado**:

   ```bash
   rabbitmqctl list_queues name messages messages_ready messages_unacknowledged consumers
   ```

   `unsigned_certificates` debe mostrar `consumers = 1` y, en reposo, cero mensajes.

> **Mientras no se aplique el paso 6, no usar el botón de reintentar.** Vuelve a romper la cola. Si un certificado falla, reemitirlo desde cero.

### Paso 6 — Corregir el código *(requiere reconstruir la imagen)*

Son dos cambios independientes y conviene que vayan juntos en el mismo despliegue.

**6.a — Que el reintento publique en el formato vigente.** En `unq_cert_issuer/routes.py`:

```python
cert_body = _json.loads(cert_body_raw)
cert_body["_retry_nonce"] = nonce

envelope = {
    "area_id": pending.area_id,                  # ver paso 7
    "issued_by_username": pending.issued_by_username,
    "cert": cert_body,
}
await request.app.state.consumer.republish(_json.dumps(envelope, ensure_ascii=False))
```

Conviene además **renombrar `republish(cert_body)`** a `republish_envelope(envelope)`, o tiparlo. El nombre actual invita justamente al error que se cometió: sugiere que recibe un certificado cuando el consumidor espera un envoltorio.

**6.b — Que un mensaje mal formado no tumbe el consumidor.** En `unq_cert_issuer/consumer.py`, aplicar al envoltorio incompleto el mismo tratamiento que ya existe para el JSON mal formado:

```python
if not isinstance(envelope, dict) or "cert" not in envelope:
    logger.error("Mensaje sin 'cert', se mueve a la cola de fallidos: %r", message.body[:200])
    await self._publish_single_failed(message, "Envelope sin clave 'cert'")
    await message.ack()
    return
```

`_publish_failed_messages` hoy trabaja sobre lotes, así que hace falta una variante para un mensaje suelto que todavía no pudo convertirse en `IncomingCertificate`.

El criterio general que conviene fijar: **un mensaje que el consumidor no puede interpretar es un problema de ese mensaje, no del servicio.** Debe salir de la cola, quedar registrado, y no afectar a los demás.

### Paso 7 — Preservar el área y el usuario emisor en los reintentos

`pending_fingerprints` guarda `fingerprint`, `uid`, `recipient_name`, `cert_body`, `last_retry_at` y `retry_nonce`. **No guarda `area_id` ni `issued_by_username`.**

Como el consumidor los lee con `.get()`, un certificado reemitido por reintento se emitirá con área y usuario en nulo, **en silencio**. Hace falta:

1. Una migración que agregue ambas columnas a `pending_fingerprints`.
2. Que `unq-cert-tools` las persista junto con `cert_body`.
3. Que el paso 6.a las lea de ahí en lugar de dejarlas en nulo.

Puede ir en el mismo despliegue que el paso 6 o en el siguiente, pero antes de que el reintento se use en producción.

### Paso 8 — Reemitir los certificados afectados

Con todo lo anterior aplicado y verificado, reemitir los certificados que el paso 1 identificó como emitidos con el DID inválido.

No son reparables: el campo `issuer` entra en la canonicalización y de ahí al hash anclado en la cadena. Modificar el documento invalida la prueba.

### Paso 9 — Cerrar las anomalías menores

Dos cosas observadas en el certificado que quedó en la cola de fallidos, que conviene verificar aunque no bloqueen:

**Prefijo duplicado en el identificador del destinatario:**

```json
"credentialSubject": {
  "id": "ecdsa-koblitz-pubkey:ecdsa-koblitz-pubkey:msBCHdwaQ7N2ypBYupkp6uNxtr9Pg76imj"
}
```

Sugiere que el prefijo se antepone en dos lugares, o que ya viene incluido en el dato de entrada.

**El contenido visual no corresponde al titular:**

```json
"credentialSubject": { "name": "Esteban Morkel" },
"display": { "content": "<div>José Tifón - Lic. en Informática - 9.75</div>" }
```

Puede ser un dato de prueba. Si ocurriera en una emisión real, el PDF mostraría el nombre de otra persona.

---

## 4. Por qué ese orden

| Paso | Por qué va ahí |
|:-----|:----------------------------------------------------------------|
| 1 antes que 2 | Después de corregir el dominio, los certificados afectados dejan de distinguirse por configuración. Hay que inventariarlos antes |
| 2 y 3 antes que 5 | Destrabar la emisión con el dominio vacío produce certificados irreparables. **Es el punto crítico del plan** |
| 3 no se puede saltear | `config.yml` alimenta las plantillas, pero los documentos ya generados conservan el valor viejo |
| 4 antes que 5 | Confirma con evidencia que 2 y 3 quedaron bien. Cuesta un certificado y evita reemitir un lote entero |
| 5 antes que 6 | Destraba la operación de inmediato, sin esperar a un despliegue. El costo es no poder usar reintentar hasta el paso 6 |
| 6 antes que 7 | 6 destraba el reintento; 7 mejora lo que ese reintento conserva |
| 8 al final | Reemitir antes de tener todo correcto produce certificados que habrá que volver a reemitir |

Los pasos **1 a 5 no requieren tocar código** y pueden aplicarse hoy. Los pasos 6 y 7 requieren reconstruir la imagen.

---

## 5. Diagnóstico detallado

### 5.1 Problema 1 — La clave privada no estaba *(resuelto)*

Registrado en el bloque `_failure` del mensaje que quedó en la cola de fallidos:

```
PipelineError(action='sign_transaction',
  message="[Errno 21] Is a directory: '/workspace/unq-cert-issuer/pk_issuer.txt'")
```

El emisor intentó leer la clave privada y encontró **un directorio**. Es el comportamiento conocido de Docker: cuando el origen de un montaje de archivo no existe, el demonio crea un directorio vacío en ambos extremos.

```
bind /home/mtixeira/unq-certs/shared/private/pk_issuer.txt
  -> /workspace/unq-cert-issuer/pk_issuer.txt
```

**Ya está corregido**: dentro del contenedor hay ahora un archivo regular de 67 bytes con fecha 22:52.

Vale registrar que esta falla fue benigna: sin clave, el pipeline se detiene **antes** de firmar, y ningún certificado llega a la cadena.

### 5.2 Problema 2 — El reintento publica en un formato obsoleto

El consumidor espera un envoltorio con el certificado adentro:

```python
# unq_cert_issuer/consumer.py:56
item = IncomingCertificate(
    cert=envelope["cert"],
    area_id=envelope.get("area_id"),
    issued_by_username=envelope.get("issued_by_username"),
)
```

`unq-cert-tools` lo publica así en la emisión normal. El reintento **no**:

```python
# unq_cert_issuer/routes.py:407-410
cert_body = _json.loads(cert_body_raw)     # ← certificado pelado
cert_body["_retry_nonce"] = nonce
await request.app.state.consumer.republish(_json.dumps(cert_body, ensure_ascii=False))
```

El origen del desajuste está en la base: `pending_fingerprints.cert_body` guarda el certificado **sin envolver**, porque `unq-cert-tools` envuelve al publicar pero persiste sin envolver. El reintento es fiel a la base y por eso mismo incompatible con el consumidor.

**Por qué un solo mensaje deja el servicio caído.** En `_on_message` hay dos caminos de error y solo uno está cubierto:

| Situación | Qué ocurre |
|:----------------------|:-------------------------------------------|
| JSON mal formado | Se registra, se hace **ack**, el consumidor sigue |
| Envoltorio sin `cert` | **Lanza la excepción**: ni ack, ni descarte, ni cola de fallidos |

La excepción sale de `_on_message`, la tarea de `aio_pika` termina —*«Task exception was never retrieved»*— y el procesamiento se detiene. El mensaje nunca se confirma y permanece en la cola.

**Evidencia.** Antes de purgar: 11 mensajes, **cero consumidores**. Después de purgar y reiniciar: 1 mensaje sin confirmar, 1 en la cola de fallidos, y el mismo `KeyError` inmediatamente después del arranque. Como la cola había sido purgada, **ese mensaje era nuevo**.

### 5.3 Problema 3 — El DID del emisor es inválido

En el `config.yml` vigente:

```yaml
public:
  domain: ""          # ← vacío
```

Y todo lo derivado queda malformado:

```yaml
tools:
  issuer_id: "did:web::8007"
```

El documento DID publicado, generado desde la misma configuración, también:

```json
"id": "did:web::8007"
"id": "did:web::8007#key-1"
```

Mientras que el método de verificación, escrito a mano en otra sección, **sí** es correcto:

```yaml
blockchain:
  verification_method: "did:web:microcredenciales.unq.edu.ar#key-1"
```

**Qué le pasa a un certificado emitido así.** Queda con dos identidades de emisor incompatibles:

| Campo | Valor |
|:---------------------------|:---------------------------------------------|
| `issuer` | `did:web::8007` |
| `proof.verificationMethod` | `did:web:microcredenciales.unq.edu.ar#key-1` |

Y acá viene lo incómodo: **nuestro propio verificador no lo nota.** Se comprobó sobre el código desplegado:

- `s08` resuelve el DID tomándolo de `proof.verificationMethod`, **no de `issuer`**, así que resuelve el dominio correcto y obtiene el documento.
- `s09` busca la clave con una coincidencia por identificador completo **o por fragmento**: `did:web::8007#key-1` termina en `key-1`, de modo que encuentra la clave igual.
- `s15` valida el método de verificación con el mismo criterio de fragmento, y también aprueba.
- Ningún paso del verificador lee el campo `issuer`.

De modo que un certificado con el emisor inválido **aprueba los quince pasos de nuestro verificador**. El defecto es invisible desde adentro.

Lo que sí rompe es la **verificación por terceros**. Una herramienta Blockcerts estándar sí usa el campo `issuer` —lo resuelve para obtener el perfil del emisor y sus claves— y con `did:web::8007` no llega a ninguna parte. El resolvedor del propio sistema lo confirma:

```
did:web::8007                          → 500  "Invalid URL"
did:web:microcredenciales.unq.edu.ar   → 200  documento completo
```

No se interpreta como una dirección local ni como nada: es un identificador que no se puede convertir en URL.

> **Salvedad.** Que nuestro verificador lo apruebe está comprobado sobre el código desplegado. Que una herramienta externa lo rechace se desprende de cómo esas herramientas usan el campo `issuer`, pero **no se probó contra `cert-verifier-js` en este incidente**. Conviene confirmarlo antes de dimensionar la reemisión.

**Y no es reparable.** El campo `issuer` entra en la canonicalización y por lo tanto en el hash que se ancla. Corregir la configuración arregla los certificados futuros; los ya emitidos solo se arreglan reemitiéndolos.

---

## 6. Sobre la verificación del diagnóstico

Todo el código citado se leyó **desde dentro de los contenedores en ejecución**, no desde un checkout:

- El emisor no tiene ningún montaje de código: solo datos, la clave privada, los certificados TLS y `config.yml`.
- El intérprete confirma que importó `/usr/local/lib/python3.11/site-packages/unq_cert_issuer/consumer.py`.
- El traceback en vivo señala ese mismo archivo y esa misma línea.

La imagen en ejecución fue construida el **2026-09-23**, mientras que el contenedor se recreó el 30 de septiembre: se reinició sin reconstruir, de modo que el código es el mismo que cuando empezó la falla.

---

## 7. Nota sobre el método

Los tres problemas comparten un rasgo: **ninguno lo habría detectado una prueba del servicio afectado**. El primero es de montaje, el segundo es un desacuerdo entre dos servicios sobre el formato del mensaje, y el tercero es de configuración. Los tres viven en las junturas.

El tercero, además, no produce ningún error **y nuestro propio verificador lo aprueba**, porque resuelve la identidad desde `proof.verificationMethod` y nunca lee el campo `issuer`. Es el más costoso de los tres precisamente porque no se queja: el sistema se está evaluando contra sus propios supuestos y por eso no puede ver que emite documentos que otros rechazarían.

De ahí las dos comprobaciones que conviene incorporar como rutina, y que hoy no existen:

1. **Emitir y verificar de punta a punta** después de cada cambio de configuración. Habría detectado el problema 3 de inmediato.
2. **Probar el camino de reintento**, no solo el de emisión. Habría detectado el problema 2.
