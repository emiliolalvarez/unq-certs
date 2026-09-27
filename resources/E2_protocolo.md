# E2 — Protocolo de medición: BFA frente a Ethereum Sepolia

> Experimento que sustenta el capítulo 17 (Parte III — Resultados) y contrasta la **H2** de la propuesta:
> *"La Blockchain Federal Argentina es una red de anclaje técnicamente viable para credenciales académicas emitidas por una universidad pública, equivalente en garantías a una red Ethereum pública para este caso de uso, y sin costo de adquisición de gas para la institución emisora."*
>
> *(Redacción vigente de la propuesta. Una versión anterior de este informe citaba «sin costo por transacción», que es la redacción previa a la corrección de la propuesta.)*  *""*
>
> Criterio de contrastación declarado: completar el ciclo de emisión, anclaje, consulta on-chain y verificación de un lote de certificados sobre BFA, y documentar comparativamente **costo, latencia de confirmación y disponibilidad de consulta** frente a Ethereum Sepolia.

---

## 1. Qué determina el diseño

Tres hechos del código, verificados antes de diseñar:

**La transacción de anclaje es idéntica en ambas redes.** `create_transaction.py` arma un *self-send* de valor cero cuyo campo `data` es la raíz de Merkle (32 bytes). Mismo emisor, mismo receptor, misma carga. Eso hace que las redes sean directamente comparables: la única variable es la red.

**Solo la raíz va a la cadena, sin importar el tamaño del lote.** El gas consumido es prácticamente constante —≈21.000 de base más el costo de 32 bytes de datos— para un lote de 1 o de 500 certificados. De ahí se desprende la predicción central del experimento.

**La confirmación se detecta por sondeo cada 5 segundos.** `wait_confirmation.py` hace `time.sleep(5)` entre consultas del receipt. Esto **cuantiza la latencia observada** en múltiplos de 5 s. Hay que medir las dos latencias por separado.

**El consumidor espera a llenar el lote.** `consumer.py` drena hasta `batch_size` mensajes dentro de `batch_timeout` —por defecto 10 y 30 s—. El bucle sale apenas se llena el lote, pero si se envían menos mensajes que `batch_size`, espera el timeout completo por mensajes que nunca llegan. **Esa espera es configuración, no red**, y contamina cualquier comparación entre cadenas si no se controla.

> **Detectado en la prueba de humo.** Un lote de 1 certificado con la configuración por defecto arrojó 34,48 s entre envío e inclusión en bloque: ≈30 s de espera de cola más ≈4,5 s de anclaje real. Por eso la variable se llama `submit_to_block_s` y no "latencia de cadena", y por eso cada corrida registra `consumer_batch_size` y `consumer_batch_timeout`.

**Configuración obligatoria para las corridas.** En `config.yml`, sección `issuer`:

```yaml
issuer:
  batch_size: 100       # ≥ que el lote más grande a medir
  batch_timeout: 2.0    # acota la espera residual de los lotes chicos
```

Con `batch_size` ≥ N el lote se llena de inmediato y el timeout no dispara. Requiere reiniciar el issuer.

---

## 2. Hipótesis operativas

| # | Predicción | Cómo se falsa |
|---|---|---|
| **P1** | El gas consumido es independiente del tamaño del lote | Si crece con el lote, la afirmación del anclaje por lotes es falsa |
| **P2** | El costo por credencial decae hiperbólicamente con el tamaño del lote | Si no decae, el diseño por lotes no aporta |
| **P3** | El gas se consume en ambas redes, pero el **costo de adquisición** para la institución es nulo en BFA, que lo aprovisiona a las cuentas registradas | Si la UNQ tuviera que comprar gas para operar en BFA, la ventaja institucional desaparece |
| **P4** | La latencia de confirmación de BFA es menor o comparable a la de Sepolia | Si BFA fuera mucho más lenta, sería un costo a declarar |
| **P5** | La latencia observada por el sistema está dominada por el sondeo de 5 s, no por la cadena | Si no, el sondeo no es el cuello de botella |
| **P6** | El procesamiento previo al anclaje (canonicalizar, hashear, construir el árbol) no crece de forma apreciable con el tamaño del lote | Si `submit_to_block` creciera con el lote, el cuello estaría en el pre-procesamiento local |

P5 es un resultado sobre **nuestra implementación**, no sobre las redes. Vale reportarlo igual: es una limitación propia detectada por la medición, y su corrección es trabajo futuro identificado.

---

## 3. Variables

**Independientes**
- Red: `BFA` (nodo de la UNQ) y `Sepolia`
- Tamaño de lote: 1, 10, 50, 100 certificados

**Dependientes**
- `gas_used` — del receipt
- `gas_price` efectivo — del receipt
- `costo_nativo` = `gas_used × gas_price`
- `costo_adquisicion_equivalente` — el mismo gas valuado a precios de referencia de Ethereum mainnet: cuantifica lo que la institución **tendría que comprar** en una red pública y no compra en BFA. Es la magnitud que da sentido a la comparación
- `latencia_cadena` = `timestamp_bloque − t_submit`
- `latencia_observada` = `t_visible − t_submit`, donde `t_visible` es cuando el certificado aparece emitido vía API
- `rpc_latencia` y `rpc_error_rate` — sobre consultas de solo lectura

**Controladas**
- Misma plantilla de certificado y mismos datos sintéticos en todas las corridas
- Misma máquina, misma conexión
- Corridas intercaladas entre redes, para que la congestión momentánea de Sepolia no se concentre en una sola condición

---

## 4. Instrumentación necesaria

**Ninguna modificación al pipeline de producción.** Todo se obtiene desde afuera:

| Dato | Origen |
|---|---|
| `t_submit` | Reloj del script, al hacer POST del lote |
| `t_visible` | Sondeo del API de certificados emitidos hasta que aparecen los N |
| `tx_hash`, `chain_id` | API de certificados emitidos (ya se persisten) |
| `gas_used`, `gas_price`, `block_number` | `eth_getTransactionReceipt` contra el RPC |
| `timestamp_bloque` | `eth_getBlockByNumber` |
| `rpc_latencia`, `rpc_error_rate` | Muestreo de `eth_blockNumber` y `eth_getTransactionByHash` |

Medir el `timestamp` del bloque, y no el momento en que nuestro código se entera, es lo que permite separar la latencia real de la cadena del artefacto de sondeo.

---

## 5. Procedimiento

**Preparación**
1. Base de datos limpia, para no sesgar con emisiones previas.
2. Fijar `batch_size` y `batch_timeout` del consumidor de modo que el lote se procese completo en una sola transacción. Con `batch_timeout` por defecto de 30 s y lotes grandes, conviene subir el timeout para que no se parta el lote.
3. Registrar la configuración exacta de cada corrida: `chain_id`, `rpc_url`, `gas_limit`, `gas_price_gwei`, versión del repo (`git rev-parse HEAD`).

**Por cada combinación (red × tamaño de lote)**
4. Emitir el lote de certificados sintéticos y anotar `t_submit`.
5. Sondear el API hasta que los N certificados figuren emitidos; anotar `t_visible`.
6. Recuperar `tx_hash` y consultar receipt y bloque.
7. Repetir **10 veces** por combinación. La latencia varía; un solo valor no dice nada.

**Verificación del ciclo completo (lo que H2 exige además del costo)**
8. Tomar un certificado de cada red y verificarlo de punta a punta con `unq-cert-verifier`, guardando el reporte de los 15 pasos como evidencia.

**Disponibilidad**
9. Muestrear ambos RPC durante una ventana prolongada, registrando tiempo de respuesta y errores.
10. Consignar si existe explorador de bloques público para cada red: hace a la verificabilidad por terceros, que es el punto del trabajo.

---

## 6. Salidas

- `resources/e2/mediciones.csv` — una fila por corrida, con todas las variables
- `resources/e2/configuracion.json` — configuración exacta de cada condición
- `resources/e2/verificaciones/` — reportes de verificación de punta a punta
- Tablas y gráficos para el capítulo 17: costo por credencial según tamaño de lote, distribución de latencias por red, disponibilidad del RPC

---

## 6 bis. Hallazgos de la prueba de humo (2026-09-02, BFA)

Corrida única, lote de 1, configuración por defecto. Sirvió para validar el instrumento, no como dato.

| Observación | Consecuencia |
|---|---|
| `gas_used = 23176` | Consistente con 21.000 de base más 32 bytes de datos. Confirma que solo la raíz va a la cadena |
| `gas_price = 1 gwei`, **no cero** | Por ser una red Ethereum, BFA consume gas como cualquier otra, y la dirección emisora necesita saldo —de ahí la acción `ensure_balance`—. Lo que hace que se hable de transacciones "gratuitas" es que **BFA aprovisiona el gas a las cuentas registradas**: la institución no lo compra. La propuesta dice en §7.6 que las transacciones "no tienen costo", lo cual es ambiguo. **Reformular a que el costo de adquisición es nulo porque la red provee el gas a sus miembros** |
| `submit_to_block = 34,48 s` | Dominado por la espera de cola, no por la red. Ver arriba |
| `polling_overhead = 0,84 s` | **P5 no se sostiene con lotes llenos**: el sondeo de 5 s no dominó. Habrá que confirmarlo con la configuración corregida |

---

## 6 ter. Campaña BFA — COMPLETA (2026-09-02)

### Datos — campaña completa (20 corridas, 5 por tamaño)

| lote | n | gas | tx | gwei/cert | submit→block | observed | post-bloque |
|---:|--:|---:|--:|---:|---:|---:|---:|
| 1 | 5 | 23.176 | 1 | 23.176 | 6,88 s | 12,89 s | 4,09 s |
| 10 | 5 | 23.176 | 1 | 2.318 | 5,69 s | 8,70 s | 4,74 s |
| 50 | 5 | 23.176 | 1 | 464 | 5,97 s | 16,15 s | 8,63 s |
| 100 | 5 | 23.176 | 1 | 232 | 4,91 s | 11,86 s | 7,78 s |

Valores: mediana de 5 repeticiones. Cuenta emisora recargada con 1 ETH el 2026-09-02.

### Hallazgos

**P1 confirmada en toda la escala.** El gas es exactamente 23.176 para lotes de 1 a 100, y siempre se emite **una sola transacción**. Solo la raíz de Merkle va a la cadena, con independencia del tamaño del lote.

**P2 confirmada con precisión.** El costo por credencial cae 23.176 → 2.318 → 464 → 232 gwei: un factor de 100 exacto para un lote 100 veces mayor. Decaimiento hiperbólico, tal como predice el anclaje por lotes.

**P5 confirmada.** El tiempo entre la inclusión en bloque y la visibilidad se mantiene entre 4 y 9 s en todo el rango, dominado por el sondeo de 5 s de `wait_confirmation` y no por el trabajo por certificado. **El sistema escala bien**: el trabajo posterior al anclaje no crece de forma apreciable con el tamaño del lote.

> **Corrección de un análisis previo.** Una versión anterior de este documento afirmaba, a partir de **una sola corrida** de lote 50 que arrojó 152 s post-bloque, que el sistema era O(n) en latencia. Con 5 repeticiones la mediana es 8,63 s, y el lote de 100 da 7,78 s. Aquel valor fue atípico —probablemente la corrida en que se agotaba el gas—. La conclusión estructural extraída de un punto único era **incorrecta**, y es justamente el error que las repeticiones del protocolo previenen.

**El procesamiento previo al anclaje es despreciable frente a la cadena.** Cabía esperar que canonicalizar en URDNA2015, hashear y construir el árbol de Merkle para 100 documentos dominara el tiempo total. **Los datos lo refutan**: `submit_to_block` no crece con el lote —la mediana incluso baja de 6,88 s en lotes de 1 a 4,91 s en lotes de 100—.

Medición directa dentro del contenedor del issuer, usando su propio *document loader*:

| lote | canonicalización + hash | interacción con la cadena | % local |
|---:|---:|---:|---:|
| 1 | 0,001 s | 6,88 s | 0,0 % |
| 10 | 0,007 s | 5,69 s | 0,1 % |
| 50 | 0,034 s | 5,97 s | 0,6 % |
| 100 | 0,069 s | 4,91 s | 1,4 % |

En régimen, canonicalizar y hashear cuesta **0,69 ms por certificado**. El procesamiento local representa a lo sumo el **1,4 %** del tiempo total; el 98,6 % restante es esperar a que la red produzca un bloque.

### Desglose del procesamiento local por etapa

Medición dentro del contenedor del issuer, con su propio *document loader*:

| lote | canonicalización | hash | Merkle | **total** | ms/cert |
|---:|---:|---:|---:|---:|---:|
| 1 | 1,0 ms | 0,01 ms | 0,00 ms | **1,0 ms** | 1,00 |
| 10 | 7,9 ms | 0,01 ms | 0,02 ms | **7,9 ms** | 0,79 |
| 50 | 31,0 ms | 0,03 ms | 0,02 ms | **31,0 ms** | 0,62 |
| 100 | 48,9 ms | 0,05 ms | 0,04 ms | **49,0 ms** | 0,49 |
| 500 | 229,9 ms | 0,24 ms | 0,19 ms | **230,3 ms** | 0,46 |

Tres lecturas:

1. **La canonicalización URDNA2015 es prácticamente todo el costo local** — más del 99 %. El hashing SHA-256 y la construcción del árbol de Merkle son irrelevantes: 0,24 ms y 0,19 ms para 500 certificados.
2. **El crecimiento es lineal con leve mejora por escala**: el costo por certificado baja de 1,00 a 0,46 ms entre lotes de 1 y 500, por amortización de la sobrecarga fija.
3. **Ni siquiera 500 certificados mueven la aguja**: 230 ms frente a ~5 s de cadena, un 4,4 %.

### El caché de contextos

La primera canonicalización de cada proceso cuesta **~670-840 ms**; las siguientes, **~0,5-1 ms**. Un factor de ~1.000. Esa diferencia no es cómputo: es la descarga por HTTP de los contextos JSON-LD remotos que declara el certificado (`w3.org/2018/credentials/v1`, `w3id.org/blockcerts/v3.1`).

`unq-cert-issuer/src/unq_cert_issuer/actions/canonicalize.py` resuelve esto con un *document loader* propio que consulta tres niveles en orden:

| Nivel | Mecanismo | Alcance | Costo |
|---|---|---|---|
| 1 | `_CONTEXT_CACHE`, diccionario a nivel de módulo | Toda la vida del proceso, entre lotes | ~0 |
| 2 | Archivo en `context_cache_dir` (`contexts/`), nombre derivado de la URL | Sobrevive a reinicios | lectura de disco |
| 3 | Descarga HTTP con `requests_document_loader` | Último recurso | ~700 ms |

Lo obtenido en el nivel 3 se promueve al nivel 1, de modo que **cada contexto se descarga una sola vez por proceso**. `unq-cert-verifier/src/unq_cert_verifier/canonicalize.py` replica el patrón.

Esto explica por qué el procesamiento local es despreciable en régimen: un lote de 100 paga ~700 ms **una vez**, tras el arranque del servicio, y a partir de ahí 49 ms por lote.

> **Observación: el nivel 2 no está poblado.** El directorio `contexts/` del contenedor está vacío —solo un `.gitkeep`—. El loader **lee** de disco si encuentra el archivo, pero **nunca lo escribe**: lo descargado se guarda solo en memoria. En la práctica funciona únicamente el nivel 1, y **cada reinicio del issuer vuelve a pagar la descarga**. Además, `contexts/` no está montado como volumen en `docker-compose.yml`, así que aun poblado no sobreviviría a una recreación del contenedor.
>
> Consecuencias: la primera emisión tras cada reinicio depende de que `w3.org` y `w3id.org` respondan. Si están caídos, esa emisión falla —ocurrió durante estas mediciones—. Precargar los contextos en la imagen, o escribirlos en disco al descargarlos, eliminaría esa dependencia externa. Mejora identificada, no bloqueante.

**Regla de gas previa a Istanbul.** Los valores ajustan exactamente a 68 gas por byte de calldata no nulo: `23.176 = 21.000 + 32×68`, y una corrida con un byte nulo dio `23.112 = 21.000 + 31×68 + 4`. Ethereum moderno cobra 16 por byte no nulo desde EIP-2028 (Istanbul, 2019). **El nodo BFA opera con un conjunto de reglas EVM anterior a Istanbul**: la misma transacción consume un 7,7 % más de gas que en Ethereum actual. No altera la conclusión —BFA aprovisiona el gas— pero es un dato preciso y verificable sobre la red.

**Umbral de saldo no portable.** `min_balance_wei` es un valor absoluto fijo (0,0001 ETH, `config.py:130`) que no se deriva del costo real de la transacción. En BFA equivale a ~4,3 anclajes; en Ethereum mainnet, con precios de gas normales, no alcanzaría para uno solo y el sistema quedaría bloqueado sin diagnóstico claro. Expresarlo como "N anclajes de margen" lo haría independiente de la cadena. Observación de diseño para el capítulo correspondiente.

**El aprovisionamiento de gas difiere entre testnet y mainnet.**

- *Observado directamente*: en la **testnet** de BFA el gas **no se repone automáticamente**. La cuenta emisora se agotó durante esta campaña y hubo que solicitar reposición a soporte técnico.
- *Referido, sin confirmar*: en **mainnet** el aprovisionamiento a las cuentas registradas sería automático.

La distinción importa para H2. Si se confirma, la dependencia operativa que detectamos es un artefacto del entorno de pruebas y no de la red productiva, con lo cual **matiza el hallazgo sin debilitar la hipótesis**. Pero mientras no haya fuente, no puede afirmarse.

> **Pendiente de evidencia.** Solicitar a soporte técnico de BFA una descripción escrita del mecanismo de aprovisionamiento en mainnet —criterio de asignación, periodicidad, límites—. Convierte un comentario informal en fuente citable. Sin eso, el capítulo debe reportar únicamente lo observado en testnet y declarar el resto como no verificado.

---

## 6 quater. Verificación del ciclo completo (paso 8 del protocolo)

Certificado `b075aa26-d64b-4a73-9aeb-0c56e6ebcd7c`, emitido en BFA durante la campaña. Evidencia en `resources/e2/verificaciones/`.

**Antes de revocar — veredicto VÁLIDO, 15/15 pasos OK.** Cierra el ciclo que exige el criterio de contrastación de H2: emisión → anclaje en BFA → consulta on-chain → verificación. Duración de la verificación completa: ~2 s.

**Después de revocar — veredicto INVÁLIDO, 1 paso en fallo.** `POST /v1/certificates/{id}/revoke` devolvió 200 y la reverificación del mismo documento pasó a inválido, con "Check revocation" como único fallo. El ciclo de revocación funciona de extremo a extremo, sin transacción en la cadena.

### Hallazgo: dependencias del grafo de verificación mal declaradas

Al revocar, **10 de los 15 pasos quedaron omitidos** por depender de "Check revocation":

```
Check revocation                    pass -> fail
Compare hashes                      pass -> skip
Verify Merkle proof                 pass -> skip
Fetch transaction                   pass -> skip
Verify on-chain anchor              pass -> skip
Extract public key                  pass -> skip
Derive Ethereum address             pass -> skip
Compare issuer address              pass -> skip
Ensure verification method validity pass -> skip
Verify validity start date          pass -> skip
Check expiration                    pass -> skip
```

No es un efecto emergente: `unq-cert-verifier/src/unq_cert_verifier/verifier.py:85-91` declara `"Check revocation"` como dependencia explícita de esos diez pasos.

**Contradice el diseño documentado.** `AGENTS.md` establece que el runner *"does NOT stop at first error — skips dependent steps"*, cuya intención es que un fallo no impida diagnosticar el resto. Pero al depender casi todo de la revocación, el reporte de un certificado revocado **no permite saber si además está íntegro, bien anclado o correctamente firmado**. El verificador pierde la propiedad que lo distingue de una verificación con cortocircuito.

**La dependencia no se justifica semánticamente.** Comprobar un bit en una lista de estado no es requisito para recalcular un hash, validar una prueba de Merkle ni derivar una dirección desde una clave pública. Las dependencias legítimas son de datos —`Compare hashes` necesita `Decode proof` y `Compute local hash`—, y esas están correctamente declaradas. La de revocación parece un criterio de negocio ("si está revocado, lo demás da igual") codificado como dependencia técnica.

> **No se corrige ahora**: alteraría el comportamiento medido durante esta campaña. Queda como resultado del capítulo 17 y como mejora identificada. La corrección es acotada: quitar `"Check revocation"` de las siete declaraciones de `verifier.py:85-91` donde no corresponde.

### Disponibilidad de consulta

200 consultas consecutivas de la transacción de anclaje contra el nodo BFA de la UNQ, vía el endpoint público del sistema:

| Métrica | Valor |
|---|---:|
| Muestras | 200 |
| Errores | **0 (0,0 %)** |
| Latencia mediana | 90,6 ms |
| Latencia p95 | 111,1 ms |
| Latencia máxima | 221,1 ms |

Disponibilidad total y latencia estable —el p95 supera la mediana en apenas 20 ms—. La consulta de una credencial anclada es viable en línea, sin necesidad de caché.

Alcance: se mide el nodo BFA operado por la UNQ, no la red BFA en su conjunto. Datos en `resources/e2/disponibilidad.csv`.

**Explorador de bloques.** Pendiente de constatar si BFA ofrece un explorador público para la red de pruebas. Hace a la verificabilidad por terceros: un tercero sin acceso al nodo institucional debería poder confirmar la transacción de anclaje por su cuenta.

---

## 6 quinquies. Comparación BFA frente a Ethereum Sepolia

Tres campañas de 20 corridas (lotes de 1, 10, 50 y 100 × 5 repeticiones). Sepolia se midió con **dos proveedores RPC independientes** para separar lo atribuible a la red de lo atribuible al endpoint.

### Costo: equivalente

| Red | Gas por anclaje | Transacciones por lote |
|---|---:|---:|
| BFA (nodo UNQ) | 23.176 | 1 |
| Sepolia (publicnode) | 22.280 | 1 |
| Sepolia (Infura) | 22.280 | 1 |

El gas es determinista e idéntico entre proveedores, como corresponde: depende de las reglas de la cadena, no de por dónde se envía. La diferencia BFA/Sepolia (4,0 %) se explica íntegramente por el nivel de fork —BFA pre-Istanbul, Sepolia post-Pectra con EIP-7623—, documentado en `MERKLE_PROOF.md`.

**El costo no distingue a una red de la otra para este caso de uso.**

### Latencia: distribuciones incomparables

Tiempo entre el envío del lote y la inclusión en bloque, en segundos:

| Red / proveedor | n | mín | Q1 | mediana | Q3 | máx |
|---|--:|---:|---:|---:|---:|---:|
| BFA (nodo UNQ) | 20 | 2,97 | 4,91 | **5,89** | 7,41 | **8,90** |
| Sepolia (publicnode) | 16 | 6,47 | 7,73 | **11,25** | 12,90 | **48,88** |
| Sepolia (Infura) | 18 | 4,12 | 7,87 | **8,09** | 8,43 | **99,98** |

La mediana de Sepolia (8-11 s) es coherente con su tiempo de bloque, medido en **12,00 s** a partir de los timestamps de la cadena —magnitud independiente del RPC—. BFA, con bloques más frecuentes, mediana de 5,89 s.

**Lo relevante no es la mediana sino la dispersión.** El cociente entre el peor caso y el típico es de **1,5×** en BFA y de **12,4×** en Sepolia. En Infura, 16 de 18 corridas cayeron entre 4 y 11 s, y dos tardaron 70 y 100 s. Una red pública compartida introduce competencia por inclusión que una PoA institucional no tiene.

> **Advertencia estadística.** Con 16-18 muestras y valores tan dispersos, un percentil puntual como el p90 no es sólido: en la serie de Infura, según cómo se redondee el índice, el p90 salta de 11,03 s a 70,21 s por una sola posición. **Para el informe conviene publicar la serie completa o un diagrama de caja, no un percentil aislado.**

### Hipótesis descartada: el proveedor RPC no explica la dispersión

Se sospechó que la cola larga provenía del endpoint público gratuito. **Los datos lo refutan**: Infura mejora la mediana (8,09 s frente a 11,25 s) pero presenta un peor caso aún mayor (99,98 s frente a 48,88 s). Dos proveedores de naturaleza distinta —uno público gratuito, otro comercial— exhiben el mismo patrón, de modo que **la dispersión es una propiedad de Sepolia, no del endpoint**.

### Hallazgo principal: `tx_timeout` no es portable entre cadenas

Las corridas contabilizadas como fallidas (4 con publicnode, 2 con Infura) **no fallaron en la red**. Las transacciones se verificaron en la cadena: bloques 11623877, 11630808, 11630828 y 11630838, todas con `status: 1`.

El mecanismo real: `wait_confirmation.py` abandona la espera a los **120 s** (`config.py:129`, `tx_timeout`), umbral que la dispersión de Sepolia supera. Pero el envío ocurre en una acción anterior —`BroadcastTransaction`, con sus propios reintentos— y `send_raw_transaction` retorna apenas el nodo acepta la transacción en el mempool. **Cuando el timeout expira, la escritura ya se produjo y es irreversible.**

Consecuencias por cada ocurrencia:

- se **consume el gas**;
- la raíz de Merkle **queda anclada permanentemente** en la cadena;
- los certificados **no se persisten** y van a `unsigned_certificates_failed`.

Resulta un **anclaje huérfano**: una prueba criptográfica on-chain que no respalda ningún certificado emitido. Reprocesar esos mensajes ancla el mismo contenido por segunda vez y paga el gas otra vez.

Es el mismo patrón de portabilidad que `min_balance_wei`: **un valor absoluto calibrado contra una cadena rápida que falla en una cadena pública**. Con bloques de ~5 s en BFA, 120 s no se alcanzan nunca; con la dispersión de Sepolia, sí.

El defecto de diseño de fondo es que el sistema trata *"todavía no sé"* como *"falló"*. Correcciones posibles: derivar el timeout del tiempo de bloque de la cadena en lugar de fijarlo; y, ante expiración, dejar el lote en un estado de reconciliación pendiente en vez de descartarlo, ya que la transacción puede confirmarse después.

### Conclusión para H2

La hipótesis afirmaba que BFA es *"equivalente en garantías a una red Ethereum pública para este caso de uso"*. La evidencia la respalda y la precisa:

1. **En costo de gas son equivalentes** (4,0 % de diferencia, atribuible al nivel de fork).
2. **En previsibilidad, BFA es superior**: dispersión de 1,5× frente a 12,4×.
3. **En modelo de acceso al gas, BFA es cualitativamente distinta**: la red lo aprovisiona a las entidades registradas, sin necesidad de adquirir criptomoneda.

Para emisión institucional de credenciales —donde una persona espera que un trámite concluya— la previsibilidad pesa más que la latencia mediana. **Como red de anclaje, BFA no es solo viable: para este caso de uso es preferible.**

### El costo de interoperabilidad, que la elección arrastra

Esa conclusión es sobre el **anclaje**. Hay una contrapartida en la **verificación** que debe declararse junto a ella:

Un certificado anclado en BFA **no es verificable hoy por una herramienta Blockcerts estándar**. No por un problema del certificado —la interoperabilidad de protocolo está demostrada en E1— sino porque el verificador no puede consultar la red: `SupportedChains` es un enum cerrado que no incluye BFA, ningún explorador público la conoce, y el nodo institucional exige un token de acceso que el explorador RPC genérico de la biblioteca no sabe enviar (verificado: **401** sin él).

El detalle y la evidencia están en `E1_interoperabilidad.md` §5 ter.

**No es insalvable.** Las tres barreras son ausencias en una biblioteca de código abierto, subsanables por *pull request* a `blockchain-certificates` — la más valiosa es permitir cabeceras personalizadas en el explorador RPC, que no es específica de BFA y resuelve una carencia general. Que sean viables no garantiza que sean aceptadas y mientras tanto la limitación subsiste, pero la vía está probada: el PR #354 de este trabajo fue incorporado aguas arriba en ocho días.

**La disyuntiva, formulada con precisión:** la Universidad elige entre una red que le conviene operativamente —previsible, con gas aprovisionado— y una que sus contrapartes pueden verificar sin configuración previa. El trabajo la declara en lugar de disolverla, e identifica la vía para eliminarla.

> Alcance: se compara un nodo BFA dedicado de la UNQ contra Sepolia mediante dos proveedores públicos. No es una comparación entre redes en abstracto, sino entre las dos opciones de acceso realmente disponibles para la Universidad, que es la decisión que el trabajo debe fundamentar.

---

## 7. Amenazas a la validez

| Amenaza | Tratamiento |
|---|---|
| El nodo BFA es de la UNQ y Sepolia es una red pública: no compiten en igualdad | Declararlo. Se compara una red institucional dedicada contra una red pública compartida, que es exactamente la decisión real a tomar |
| Congestión momentánea de Sepolia | Corridas intercaladas y repetidas; reportar distribución, no promedio |
| Un solo nodo BFA no representa a la red BFA | Declarar el alcance: se mide el acceso disponible, no la red completa |
| El costo en Sepolia es en ETH de prueba, sin valor real | Por eso se reporta el **gas**, que es la magnitud física, y se valúa aparte a precios de referencia de mainnet |
| Muestra chica | 10 repeticiones por celda, y reportar dispersión |

---

## 8. Dependencia bloqueante

El experimento necesita **acceso a Sepolia**, que hoy no está configurado —`config.yml` apunta a BFA—. Hacen falta tres cosas:

1. Un endpoint RPC de Sepolia.
2. La dirección emisora `0x6CC5…5C6e` financiada con ETH de prueba, o bien otra dirección financiada. Los *faucets* de Sepolia suelen exigir saldo en mainnet o autenticación, y tienen demora.
3. Confirmar que la clave privada del emisor sirve para ambas redes.

Sin esto solo se puede medir BFA, que da la mitad del capítulo. **Es lo que más conviene destrabar primero.**
