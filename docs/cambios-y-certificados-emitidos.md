# Qué cambios invalidan certificados ya emitidos

Un certificado emitido queda **anclado de forma inmutable**: su hash está en la
blockchain y no se puede recalcular. Eso convierte a ciertos cambios en el
sistema en operaciones retroactivas sobre miles de documentos que ya están en
manos de sus titulares.

Este documento clasifica los cambios por su efecto sobre lo ya emitido, para
poder anticiparlo **antes** de hacerlos.

---

## La pregunta que hay que hacerse

> ¿Este cambio altera algo que entró en el hash anclado, o altera cómo se
> recalcula ese hash al verificar?

Si la respuesta es sí, el cambio es retroactivo. Si no, los certificados
existentes no se ven afectados.

Conviene distinguir tres categorías, porque sus consecuencias son muy distintas.

---

## A — Invalidan retroactivamente

**Los certificados existentes dejan de verificar.** Son los cambios peligrosos:
el sistema sigue funcionando para lo nuevo mientras lo ya emitido se rompe en
silencio, y suele descubrirse cuando alguien intenta verificar.

| Cambio | Por qué rompe |
|---|---|
| **Versión de la biblioteca de canonicalización** (`pyld`) | Versiones distintas producen N-Quads distintos para el mismo documento. El hash recalculado deja de coincidir con el anclado |
| **Algoritmo de canonicalización o de hash** | Ídem |
| **Reemplazar la clave del `verificationMethod`** en el documento DID | La dirección derivada deja de coincidir con la que firmó la transacción |
| **Mover el DID del emisor** a otro dominio sin dejar el anterior resoluble | Los certificados apuntan al DID viejo; si no resuelve, no hay clave pública |
| **Cambiar la estructura de la URL de la lista de revocación** | `statusListCredential` viaja dentro del certificado y apunta a la URL vieja |
| **Achicar una lista de revocación** | Los índices por encima de la nueva capacidad quedan fuera de rango |

> **Precedente real.** En junio de 2026 el verificador tenía `pyld 3.x` y el
> issuer `2.0.4`. Todos los certificados recién emitidos fallaban en "Compare
> hashes" porque ambas versiones canonicalizan distinto el contexto
> `blockcerts/v3.1`. Se detectó en producción, no en los tests: el certificado
> de prueba usaba `blockcerts/v3` sin `credentialStatus` y daba el mismo hash en
> ambas versiones. Corregido fijando `pyld>=2.0,<3.0` en ambos servicios, con
> una prueba de estabilidad de hash entre servicios.

**Mitigación:** fijar las versiones de canonicalización en todos los servicios,
y tener una prueba que compruebe que issuer y verifier producen el mismo hash
sobre un certificado **representativo del de producción** —no un fixture
simplificado—.

---

## B — No invalidan, pero el defecto queda grabado

**Los certificados existentes siguen verificando con nuestro sistema**, porque
cada uno lleva su propio `@context` y su propia estructura, y canonicaliza como
siempre lo hizo. Pero conservan la carencia que el cambio corrige, y **solo se
subsana reemitiendo**.

| Cambio | Qué queda sin corregir en lo ya emitido |
|---|---|
| **Agregar un contexto al `@context` de la plantilla** | Los términos que ese contexto define siguen fuera del hash anclado |
| **Agregar o quitar campos del certificado** | Los certificados viejos conservan la estructura anterior |
| **Cambiar la forma del bloque `credentialStatus`** | Ídem |

> **Precedente real.** Hasta el 2026-09-25 la plantilla no declaraba
> `https://w3id.org/vc/status-list/2021/v1`, de modo que `credentialStatus`
> quedaba fuera del hash. Los certificados anteriores **siguen verificando
> 15/15 con `unq-cert-verifier`**, pero:
>
> - las herramientas Blockcerts los rechazan al canonicalizar;
> - el vínculo con su casilla de revocación **no tiene protección
>   criptográfica**: pueden reapuntarse a una lista ajena conservando una prueba
>   de Merkle válida.
>
> No es reparable. Requiere reemisión.

**Lo importante de esta categoría:** el síntoma es invisible desde adentro. Si
emisor y verificador propios comparten el mismo malentendido, los hashes
coinciden y nada parece anómalo. Solo se revela al verificar con una
implementación ajena.

---

## C — Seguros, y benefician a lo ya emitido

**Los certificados existentes se benefician sin reemitir.** Son cambios sobre
lo que se genera o se sirve en el momento de la consulta, no sobre lo anclado.

| Cambio | Por qué es seguro |
|---|---|
| **Cryptosuite de firma de la lista de revocación** | La lista se construye y firma en cada consulta; no hay firma almacenada |
| **Agrandar una lista de revocación** | Las posiciones de los bits son absolutas; ampliar solo añade ceros al final |
| **Agregar `publicKey` al issuer profile** | Es un archivo servido, no parte del certificado |
| **Cabeceras CORS, TLS, dominios de servicio** | Configuración del despliegue |
| **Lógica de los pasos del verificador** | No toca lo anclado |
| **Agregar un `verificationMethod` nuevo al DID** sin quitar el anterior | Los certificados viejos siguen resolviendo el suyo |

---

## Lista de comprobación antes de un cambio

1. ¿Toca el `@context`, la estructura del certificado o algún campo que el
   issuer escribe **antes** de canonicalizar? → **categoría B**, requiere
   reemisión para que lo viejo se beneficie.
2. ¿Toca la canonicalización, el hashing, la clave del emisor o alguna URL que
   viaja **dentro** del certificado? → **categoría A**, rompe lo ya emitido.
3. ¿Toca algo que se genera o se sirve en el momento de la consulta? →
   **categoría C**, seguro.

Ante la duda, la prueba decisiva es concreta: **verificar un certificado emitido
antes del cambio, después de aplicarlo.** Con nuestro verificador y, si el
cambio toca interoperabilidad, también con `cert-verifier-js`.

---

## Por qué conviene reemitir aunque no sea obligatorio

Un certificado de categoría B sigue siendo válido para nuestro sistema, pero
tiene menos valor del que aparenta: no es verificable por terceros, que es
precisamente para lo que existe una credencial verificable. Un egresado que lo
presente ante un empleador con herramientas estándar obtendrá un rechazo.

La decisión de reemitir es institucional, no técnica, pero el costo es acotado:
una transacción de anclaje por lote, con el gas que la red aprovisione.
