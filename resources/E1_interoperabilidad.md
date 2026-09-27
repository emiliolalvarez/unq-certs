# E1 — Interoperabilidad con el ecosistema Blockcerts

> Experimento que sustenta el capítulo 16 (Parte III — Resultados) y contrasta la **H1** de la propuesta:
> *"Es posible desarrollar una implementación propia y homogénea del estándar Blockcerts v3 que no reutilice el código de los módulos upstream y que, sin embargo, produzca credenciales verificables por herramientas Blockcerts de terceros."*
>
> Criterio de contrastación: un certificado emitido por `unq-cert-issuer` debe superar la verificación de las herramientas de referencia, y el verificador propio debe validar certificados emitidos por el `cert-issuer` original.

Son **dos direcciones independientes**, y este informe cubre ambas. Se midieron en ese orden porque la primera solo requería material ya existente, mientras que la segunda exigió levantar el verificador de referencia.

**Estado: H1 confirmada en ambas direcciones.** El resultado y su lectura están en §5 bis.

---

## 1. Material

El stack upstream de la Fase 1 se conserva en `/Users/emilio/Documents/UNQ/CertTools/repo/cert-tools-unq-docker`, rama `master`, con los cuatro servicios originales (`cert-tools`, `cert-issuer`, `blockcerts-verifier`, `did-resolver`) fijados a commits específicos.

Ese repositorio conserva además **seis certificados firmados por el `cert-issuer` original**, anclados en Ethereum Sepolia. No hizo falta levantar el stack para la dirección aquí medida.

### 1.1. Diferencia estructural observada

| | Certificado upstream | Certificado propio |
|---|---|---|
| `@context` | idéntico, incluye `blockcerts/v3.1` | ídem |
| `type` | `[VerifiableCredential, BlockcertsCredential]` | ídem |
| `proof.cryptosuite` | `merkle-proof-2019` | ídem |
| **`credentialStatus`** | **ausente** | presente (`StatusList2021Entry`) |

La ausencia de `credentialStatus` confirma empíricamente lo afirmado en §6.c de la propuesta: **el ecosistema original no implementa el mecanismo de revocación**, aunque el estándar lo especifique.

---

## 2. Resultado: el verificador propio rechaza un certificado Blockcerts legítimo

Verificación directa, vía `POST /v1/verify`:

```
VEREDICTO: INVÁLIDO

  s01      OK  Parse certificate
  s02      OK  Resolve DID
  s03   FALLA  Check revocation  — No revocation status defined
  s04..s15  omitidos (10 pasos)  — Skipped: depends on Check revocation
```

**Falsación directa de H1 en esta dirección.** El verificador no solo rechaza el certificado: al omitir diez pasos, el informe **no permite siquiera determinar si el documento es criptográficamente íntegro**.

### 2.1. Causa: dos defectos que se componen

**Defecto 1 — ausencia de `credentialStatus` tratada como fallo.** En `unq-cert-verifier/src/unq_cert_verifier/steps/s12_check_revocation.py:39-41`:

```python
status = ctx.certificate.get("credentialStatus")
if status is None:
    return StepResult(name=STEP_NAME, status=StepStatus.FAIL,
                      message="No revocation status defined")
```

`credentialStatus` es **opcional** en el modelo W3C Verifiable Credentials. Un certificado que no lo declara simplemente no es revocable — un estado válido, no un error. El resultado correcto sería aprobar el paso consignando que no hay mecanismo de revocación declarado.

**Defecto 2 — la revocación como compuerta de todo lo demás.** En `verifier.py:79-95`, diez de los quince pasos declaran `"Check revocation"` entre sus dependencias. El comentario del código lo muestra como decisión deliberada: `# Identity + early status gate`.

La intención —si está revocado, no seguir— confunde dos cosas distintas: un certificado revocado **sigue siendo criptográficamente válido**, solo dejó de estar vigente. Y la compuerta convierte cualquier error en ese paso en una pérdida total de diagnóstico.

Por separado, cada defecto sería menor. Juntos hacen que **el verificador rechace toda credencial Blockcerts que no use StatusList2021**, categoría que incluye la totalidad de la salida de la implementación de referencia.

---

## 3. Aislamiento: ¿es solo eso, o hay incompatibilidad de fondo?

Se reejecutó la verificación del mismo certificado eliminando únicamente la compuerta de revocación, sin tocar ningún otro paso.

**Primera corrida — 11/14 OK.** Único fallo:

```
Fetch transaction — Proof anchor chain_id mismatch: proof=11155111 verifier=99118822
```

El certificado está anclado en Sepolia y el verificador apuntaba a BFA: configuración, no interoperabilidad.

**Segunda corrida, apuntando a Sepolia — 13/14 OK:**

| Paso | Resultado |
|---|---|
| Parse certificate | OK |
| Resolve DID | OK |
| Decode proof | OK |
| Compute local hash | OK |
| **Compare hashes** | **OK** |
| **Verify Merkle proof** | **OK** |
| **Fetch transaction** | **OK** |
| **Verify on-chain anchor** | **OK** |
| Extract public key | OK |
| Derive Ethereum address | OK |
| Compare issuer address | FALLA |
| Ensure verification method validity | OK |
| Verify validity start date | OK |
| Check expiration | OK |

Los cuatro pasos destacados son **el núcleo de la interoperabilidad criptográfica**:

- `Compare hashes` aprueba: nuestra canonicalización URDNA2015 más SHA-256 reproduce **exactamente** el hash que calculó el `cert-issuer` original. Es la prueba más exigente de compatibilidad, porque cualquier divergencia de un solo carácter en la normalización del grafo RDF lo haría fallar.
- `Verify Merkle proof` aprueba: nuestra implementación del árbol valida una prueba de inclusión generada por el código upstream.
- `Fetch transaction` y `Verify on-chain anchor` aprueban: el anclaje se resuelve y se corresponde.

### 3.1. El fallo restante es un artefacto del entorno

```
Compare issuer address — Address mismatch: derived=0x6cc5dd38…
```

Ambos proyectos usan el **mismo identificador DID**, `did:web:localhost:8007#key-1`, con **claves distintas**:

| Entorno | `publicKeyJwk.x` (prefijo) | Dirección derivada |
|---|---|---|
| Fase 1 (upstream) | `Aw9s7HjIUOALhDDw…` | `0x8f64F436d9c0806A7662df1541a47e5fF3E36923` |
| Actual (propio) | `qJYQiJCKZa5fkW4d…` | `0x6CC5Dd38Cd72413dC5227760b0c7405EB6885C6e` |

Como el microsite sirve hoy el documento DID del proyecto actual, la resolución devuelve la clave equivocada para un certificado de la Fase 1. La dirección derivada de la clave upstream, `0x8f64F4…`, **coincide con la dirección emisora de la Fase 1** documentada en `MERKLE_PROOF.md:114`.

Es una colisión de identificadores entre dos entornos de prueba que comparten `localhost:8007`, **no una incompatibilidad de protocolo**. Sirviendo el documento DID correspondiente, la verificación sería completa.

---

## 4. Conclusión de la dirección A

**La interoperabilidad criptográfica está demostrada en esta dirección.** El verificador propio valida correctamente un certificado emitido por la implementación de referencia: reproduce su hash canónico, valida su prueba de Merkle y confirma su anclaje on-chain.

**Pero el sistema tal como está desplegado la rechaza**, por dos defectos propios ajenos al estándar. La distinción importa para el informe:

> La implementación es interoperable a nivel de protocolo. El verificador, tal como está configurado, no lo es. La diferencia es de política de validación, no de compatibilidad criptográfica.

### 4.1. Corrección identificada

Dos cambios acotados, ambos en el verificador:

1. En `s12_check_revocation.py`, tratar la ausencia de `credentialStatus` como aprobación con mensaje informativo, no como fallo.
2. En `verifier.py`, retirar `"Check revocation"` de las dependencias de los diez pasos donde no corresponde. Las dependencias legítimas son de datos —`Compare hashes` requiere `Decode proof` y `Compute local hash`— y deben conservarse.

### 4.2. Corrección 1 aplicada y validada (2026-09-22)

Se aplicó la primera corrección, siguiendo TDD:

1. **RED** — se reemplazó `test_s12_no_revocation` (que exigía `FAIL`) por `test_s12_no_credential_status_passes`, y se agregó `test_s12_malformed_credential_status_still_fails` para fijar que *declarar mal* el campo sigue siendo error, aunque *no declararlo* no lo sea. El primero falló como correspondía.
2. **GREEN** — `s12_check_revocation.py` devuelve ahora `PASS` con el mensaje *"No revocation mechanism declared — credential is not revocable"*. Suite completa del verificador: **64 tests, sin regresiones**.

Resultado sobre el certificado upstream, ya contra el servicio desplegado:

```
  s03      OK  Check revocation  — No revocation mechanism declared — credential is not revocable
  s06      OK  Compare hashes
  s07      OK  Verify Merkle proof
  s08   FALLA  Fetch transaction — Proof anchor chain_id mismatch: proof=11155111 verifier=99118822
  s09 omitido  Verify on-chain anchor  — Skipped: depends on Fetch transaction
  s12 omitido  Compare issuer address  — Skipped: depends on Fetch transaction
```

**Doce pasos aprueban.** El único fallo es de configuración —el verificador apunta a BFA y el certificado está anclado en Sepolia— y las dos omisiones son ahora **correctas**: dependen de `Fetch transaction`, que es una dependencia de datos legítima. El sistema de dependencias funciona como fue diseñado una vez retirada la compuerta espuria.

La interoperabilidad criptográfica queda así demostrada **contra el sistema desplegado**, no solo en un experimento aislado.

### 4.3. Corrección 2, pendiente

La compuerta de revocación sobre los otros diez pasos **sigue vigente**. Ya no afecta a los certificados sin `credentialStatus`, pero mantiene el problema original para un certificado **efectivamente revocado**: el informe pierde todo diagnóstico sobre su integridad criptográfica. Es una decisión de diseño a revisar por separado, documentada en `E2_protocolo.md` §6 quater.

> **Nota sobre la evidencia de E2.** Las mediciones de E2 se realizaron antes de esta corrección y reflejan el comportamiento previo. Están fechadas y documentadas; la corrección es posterior y no las invalida.

---

## 4.4. Prueba fiel: reconstrucción completa del entorno (2026-09-23)

Las corridas anteriores dejaban dos fallos atribuibles al entorno, no al protocolo. Se reconstruyeron ambas condiciones para obtener una verificación sin salvedades:

1. **Cadena**: `config.yml` apuntado temporalmente a Sepolia (`chain: ethereum`, `chain_id: 11155111`), que es donde están anclados los certificados de la Fase 1.
2. **Identidad del emisor**: el microsite pasó a servir el documento DID de la Fase 1. Ambos proyectos usan `did:web:localhost:8007`, de modo que servir el documento que corresponde al certificado bajo prueba **reconstruye lo que ocurriría si ese emisor estuviera publicado en su propio dominio** — que es la situación real, no una concesión.

Se respaldaron `config.yml`, `did.json` e `issuer-profile.json` en `resources/e1/backup/` y se restauraron al terminar.

### Resultado

```
VEREDICTO: VÁLIDO | 14/15 aprobados

  s01     OK  Parse certificate          s09     OK  Verify on-chain anchor
  s02     OK  Resolve DID                s10     OK  Extract public key
  s03    n/a  Check revocation           s11     OK  Derive Ethereum address
  s04     OK  Decode proof               s12     OK  Compare issuer address
  s05     OK  Compute local hash         s13     OK  Ensure VM validity
  s06     OK  Compare hashes             s14     OK  Verify validity start date
  s07     OK  Verify Merkle proof        s15     OK  Check expiration
  s08     OK  Fetch transaction
```

El único paso no aprobado es el `n/a` de revocación, que es el comportamiento correcto: el certificado no declara `credentialStatus` porque la implementación de referencia no implementa revocación.

**Repetido sobre los seis certificados upstream disponibles: los seis VÁLIDOS, 14/15, resultado idéntico.** No depende de un caso particular.

### Alcance de lo demostrado

Todos los pasos que constituyen la verificación Blockcerts aprueban contra un certificado que nuestro código no produjo:

| Garantía | Paso | Qué prueba |
|---|---|---|
| Integridad documental | `Compare hashes` | Nuestra canonicalización URDNA2015 + SHA-256 reproduce exactamente el hash del `cert-issuer` original |
| Inclusión en el lote | `Verify Merkle proof` | Nuestro árbol valida una prueba generada por el código upstream |
| Inmutabilidad | `Fetch transaction`, `Verify on-chain anchor` | El anclaje se resuelve y se corresponde con la raíz |
| Identidad del emisor | `Extract public key`, `Derive Ethereum address`, `Compare issuer address` | La clave del documento DID deriva en la dirección que firmó la transacción |
| Vigencia | `Verify validity start date`, `Check expiration` | Las fechas se interpretan igual |

**H1 queda confirmada en esta dirección, sin salvedades.** La implementación propia verifica correctamente certificados Blockcerts emitidos por la implementación de referencia.

---

## 5. Dirección B: certificado propio verificado por herramientas Blockcerts

Es la dirección que la H1 enuncia textualmente —*"produzca credenciales verificables por herramientas Blockcerts de terceros"*— y la que importa institucionalmente: un egresado presenta su título ante un empleador que usa el verificador estándar.

### 5.1. Montaje

Se levantó `blockcerts-verifier` del stack de la Fase 1 (`repo/cert-tools-unq-docker`, commit `4443fa2`), que incorpora `cert-verifier-js ^6.35.1`. La verificación se ejecutó de dos formas independientes:

- **Por biblioteca**, invocando `cert-verifier-js` 6.35.1 desde Node. Requiere un *shim* de `globalThis.self` y `globalThis.crypto`, porque el paquete publica el bundle de navegador.
- **Por interfaz web**, en `https://localhost:8002`, con el certificado comprimido con zlib y codificado en base64url en la query string.

Como el `did-resolver` del stack viejo hace un `fetch` plano —sin remapeo de host ni tolerancia a TLS autofirmado—, se apuntó `DID_RESOLVER_URL` al resolvedor propio. Es legítimo: ese parámetro existe para configurarlo, y **el objeto bajo prueba es el verificador, no el resolvedor**.

> **Alcance, para declarar con precisión.** Se usó la implementación de referencia **ejecutada localmente**, no un servicio operado por terceros: `blockcerts.org` responde 502 y `verify.blockcerts.org` no resuelve. La biblioteca es la oficial y el código está fijado a un commit, de modo que el resultado es técnicamente equivalente — pero no corresponde presentarlo como *"validado por un tercero independiente"*.

### 5.2. Los cinco defectos, en el orden en que se revelaron

Los dos primeros se anticiparon **leyendo el código** de `cert-verifier-js` antes de ejecutar nada. Los tres restantes solo aparecieron al ejecutar, y cada uno exigió un método distinto.

#### Defecto 1 — Cryptosuite no reconocido *(leyendo código)*

La lista de revocación se firmaba con `ethereum-personal-sign-2023`, que no figura entre los siete suites que `cert-verifier-js` soporta. Como la sola presencia de `credentialStatus` dispara la verificación completa de la lista, **todo certificado nuestro era rechazado**, con independencia de su propia corrección.

Migrado a `EcdsaSecp256k1Signature2019`: misma curva, misma clave, y `pyld` ya era dependencia. La decisión original se había justificado frente a `merkle-proof-2019` —correctamente, la lista no se ancla— pero sin evaluar el suite estándar de firma directa que cumplía el mismo requisito y además era interoperable.

#### Defecto 2 — Lista por debajo de la longitud mínima *(leyendo código)*

`MINIMUM_STATUS_LIST_LENGTH = 131072`. Nuestra capacidad era 100.000, y el verificador rechaza listas más cortas sin siquiera leerlas, por la exigencia de privacidad de rebaño de la especificación W3C.

#### Defecto 3 — `credentialStatus` fuera del hash anclado *(ejecutando la biblioteca)*

Primera ejecución real. Falla en el tercer paso:

```
success  Asserting proof purpose
success  Getting transaction ID
failure  Computing local hash
         ← Found unmapped fields during JSON-LD normalization:
           StatusList2021Entry, statusListCredential, statusListIndex, statusPurpose
```

El `@context` del certificado no declaraba `https://w3id.org/vc/status-list/2021/v1`. JSON-LD descarta los términos no mapeados durante la canonicalización, y las dos implementaciones difieren en cómo: **`jsonld.js` aborta; `pyld` los descarta en silencio**.

Esa asimetría es lo que lo mantuvo oculto, y lo que lo convierte en **una vulnerabilidad y no solo en un problema de compatibilidad**. Al descartarse en silencio, `credentialStatus` nunca entró en el hash anclado. Demostrado sobre el mismo certificado:

```
índice 3562, lista propia          → 9f8a05cba63270a2…3f59eeab
índice 99999, lista de un atacante → 9f8a05cba63270a2…3f59eeab   (idéntico)
```

Un certificado **revocado** puede reapuntarse a una lista controlada por un atacante conservando una prueba de Merkle válida. Nuestro verificador lo daría por vigente.

Ninguna suite de tests propia podía encontrarlo: emisor y verificador descartaban los mismos términos, los hashes coincidían y nada parecía anómalo.

#### Defecto 4 — Issuer profile sin `publicKey` *(ejecutando la biblioteca)*

Corregido el `@context` y reemitido, la verificación avanza hasta el noveno paso:

```
success  Checking Receipt
failure  Parsing issuer keys
         ← Unable to parse JSON out of issuer identification data
```

`parseIssuerKeys` lee `publicKey` o `publicKeys` del perfil del emisor y falla al recorrer un array indefinido. Nuestro perfil no lo declaraba porque `unq-cert-verifier` obtiene la clave resolviendo el documento DID y nunca consulta ese campo. El perfil de la Fase 1 sí lo tenía.

#### Defecto 5 — Lista de revocación sin CORS *(solo desde un navegador)*

Con los cuatro anteriores corregidos, la **verificación por biblioteca dio `success`**. Pero la interfaz web falló:

```
Error: No status list could be found at the specified URL for
'statusListCredential': https://localhost:8007/status/revocation/1
```

El mensaje es engañoso: el endpoint respondía 200. Lo que faltaba era `Access-Control-Allow-Origin`. Un verificador de terceros corre **en el navegador del usuario**, en otro origen, y el navegador bloqueaba la lectura. `did.json` e `issuer-profile.json` ya enviaban la cabecera; `/status/revocation/` no.

Es invisible a `curl`, a la biblioteca ejecutada desde Node y a toda la suite de tests: los tres ignoran CORS.

### 5.3. Resultado

Tras las cinco correcciones, un certificado emitido de nuevo y anclado en Sepolia:

```
success  Asserting proof purpose        success  Checking Revoked Status
success  Getting transaction ID           ↳ Credential Secp256k1 signature successfully verified
success  Computing local hash           success  Verifying Validity Start Date
success  Fetching remote hash           success  Checking Expiration Date
success  Comparing hashes               success  Deriving Issuing Address from Public Key
success  Checking Merkle Root           success  Ensuring Verification Method Validity
success  Checking Receipt               success  Comparing addresses
success  Parsing issuer keys

══ RESULTADO: success ══   "This is a valid certificate."
```

Confirmado también en la interfaz web de `blockcerts-verifier`.

El paso `Checking Revoked Status` es el que más importa: **la implementación de referencia validó la firma de nuestra lista de revocación**, lo que cierra el círculo del defecto 1.

### 5.4. Contraste: un certificado anterior a las correcciones

Ambos certificados se verificaron **contra el mismo entorno ya corregido** —misma lista, mismo issuer profile, mismo CORS—:

| Certificado | `@context` con status-list | `cert-verifier-js` | `unq-cert-verifier` |
|---|---|---|---|
| Anterior a las correcciones | no | **failure** — *unmapped fields* | **VÁLIDO 15/15** |
| Posterior | sí | **success** | **VÁLIDO 15/15** |

El contraste aísla con precisión qué es reparable:

- Los defectos **1, 2, 4 y 5** son del despliegue. Se corrigen una vez y benefician a todos los certificados, incluidos los ya emitidos.
- El defecto **3 viaja dentro de cada certificado**, en el `@context` que quedó dentro del hash anclado. Solo se corrige **reemitiendo**.

Que el certificado viejo siga verificando 15/15 con nuestro propio verificador es exactamente el síntoma del problema: **nunca fue interoperable, y desde adentro no se nota**.

---

## 5 bis. Conclusión para H1

**La hipótesis se confirma en ambas direcciones.**

| Dirección | Resultado |
|---|---|
| Certificado del `cert-issuer` original → `unq-cert-verifier` | 6 de 6 válidos, 14/15 pasos |
| Certificado de `unq-cert-issuer` → `cert-verifier-js` 6.35.1 | `success` |

Pero el valor del experimento no está en la confirmación, sino en **lo que hizo falta para llegar a ella**. La implementación no era interoperable al comenzar, y los cinco obstáculos exigieron métodos de detección crecientes en realismo:

| # | Defecto | Método que lo reveló |
|---|---|---|
| 1 | Cryptosuite no reconocido | Leer el código ajeno |
| 2 | Lista demasiado corta | Leer el código ajeno |
| 3 | `credentialStatus` fuera del hash | Ejecutar la biblioteca |
| 4 | Issuer profile sin `publicKey` | Ejecutar la biblioteca |
| 5 | Lista sin CORS | Ejecutar en un navegador, desde otro origen |

De ahí la afirmación central del capítulo:

> **La interoperabilidad no se verifica leyendo especificaciones: se verifica ejecutando contra una implementación ajena.** Tres de los cinco defectos —incluida una vulnerabilidad— eran indetectables para cualquier prueba propia, porque emisor y verificador compartían el mismo malentendido en cada caso.

Esto no es una crítica a la suite de 217 pruebas del proyecto: es una limitación estructural de la autovalidación. Un sistema que solo se prueba contra sí mismo puede ser internamente consistente y externamente incompatible sin que nada lo delate.

### Consecuencia pendiente

**Todo certificado emitido antes de las correcciones debe reemitirse.** El defecto no es reparable: el hash está anclado y cualquier modificación del documento lo invalida, de modo que el vínculo con la casilla de revocación no puede adquirir protección criptográfica sin emitir de nuevo. La cantidad no altera la conclusión —el efecto sobre cada certificado es el mismo—, pero se consigna por ser el dato de la campaña.

Contados en la base el 2026-09-26: **2.815 en total, 2.814 anteriores a las correcciones**.

| Fecha | Emitidos |
|---|---|
| 2026-08-28 | 3 |
| 2026-09-02 | 907 |
| 2026-09-03 | 1.158 |
| 2026-09-04 | 746 |
| 2026-09-25 | 1 (posterior a las correcciones) |

Los tres días de septiembre son la ventana de la campaña de medición de E2. Sumando `certs_requested` en los archivos de `resources/e2/` dan 2.108; el resto corresponde a corridas descartadas o interrumpidas —la de gas agotado, las anteriores a las correcciones del instrumento—.

**El sistema no emitió ninguna credencial institucional**, de modo que la reemisión no tiene costo: no hay egresados con un título afectado. Es una circunstancia afortunada, no una atenuante — el defecto habría alcanzado a cada credencial si el sistema hubiera entrado en producción antes de este experimento.

> **Corrección.** Una versión anterior de este informe afirmaba «unos 3.500 certificados» y presentaba la reemisión como una decisión institucional a tomar. La cifra no tenía respaldo —nunca se contó— y el encuadre era erróneo por partida doble: no son credenciales institucionales, y la reemisión no es una decisión sino la única corrección posible. Queda consignado porque el error se propagó al plan de la tesina y al capítulo 16 antes de detectarse.

Lo que el resultado sí deja es una regla de operación: existe una clase de cambios cuyo efecto no alcanza a lo ya emitido, y hay que conocerla **antes** de emitir en producción. Esa clasificación está en `docs/cambios-y-certificados-emitidos.md` y es un producto del experimento.

---

## 5 ter. El costo de interoperabilidad de anclar en BFA

La verificación de la dirección B se hizo sobre un certificado anclado en **Sepolia**. Esa elección no fue casual: un certificado anclado en **BFA no es verificable hoy por una herramienta Blockcerts estándar**, y conviene precisar por qué, porque toca la relación entre H1 y H2.

### El certificado no es el problema

Todo lo que define la interoperabilidad a nivel de protocolo —canonicalización URDNA2015, hash, árbol de Merkle, resolución DID, firma de la lista de revocación— **ya quedó demostrado**. Un certificado anclado en BFA es idéntico a uno anclado en Sepolia salvo en un campo del *anchor*: el identificador de cadena.

Lo que falta no está en el documento sino en la **infraestructura de consulta**: el verificador necesita leer la transacción de anclaje, y no tiene forma de llegar a la red BFA.

### Tres barreras, verificadas

| # | Barrera | ¿Configurable? |
|---|---|---|
| 1 | `SupportedChains` es un enum cerrado —`Bitcoin, Ethmain, Ethropst, Ethrinkeby, Ethgoerli, Ethsepolia, Mocknet, Regtest, Testnet`—. **BFA no figura** | **No.** Requiere modificar la biblioteca |
| 2 | Ningún explorador público conoce BFA. Etherscan resuelve por `chainId` pero no la incluye; BlockCypher solo cubre `eth/main` y un testnet que no es Sepolia | **Parcialmente.** `ExplorerAPI` acepta `apiType: "rpc"`, `chainType: "evm"` y una `serviceURL` arbitraria, de modo que un nodo BFA podría declararse a mano |
| 3 | El nodo BFA exige `X-Access-Token`: devuelve **401** sin él (verificado). El parser RPC genérico de la biblioteca hace un POST plano, sin cabeceras personalizadas | **No.** Requiere modificar la biblioteca |

La segunda barrera es salvable por configuración. La primera y la tercera no.

### Un matiz que también afecta a Sepolia

Aun sobre Sepolia, la verificación **depende de que el verificador tenga configurada una clave de Etherscan**. Comprobado sobre el mismo certificado:

| Configuración | Resultado |
|---|---|
| Con clave de Etherscan | `success` |
| Sin clave | **`failure` — "Could not confirm transaction data"** |

Sin clave, Etherscan rechaza la consulta y la biblioteca cae a BlockCypher, que no cubre Sepolia. La verificación llega intacta hasta el anclaje y se corta ahí.

Es decir: **la verificabilidad no es una propiedad solo del certificado, sino también del despliegue de quien verifica.** Sobre redes distintas de Ethereum mainnet, un verificador sin configurar no alcanza.

### No es insalvable: es una contribución upstream identificada

Ninguna de las tres barreras es una limitación del estándar ni del diseño del sistema. Son ausencias en una biblioteca de código abierto, subsanables mediante *pull requests* a los repositorios de `blockchain-certificates` —el mismo mecanismo que ya se utilizó en la Fase 1 para los parches de compatibilidad de `cert-issuer`—:

1. **Incorporar BFA a `SupportedChains`**, en sus modalidades de producción y de pruebas, con sus identificadores de cadena.
2. **Permitir cabeceras personalizadas en el explorador RPC.** Es la pieza de mayor valor general: hoy la biblioteca no puede consultar **ningún** nodo que requiera autenticación, lo cual es habitual en despliegues institucionales. La mejora no es específica de BFA — es la misma capacidad que `unq-cert-issuer` resolvió con su sección `rpc_headers`.
3. **Registrar un explorador por defecto para BFA**, si llega a existir uno público.

La segunda es la más sólida como contribución, precisamente porque no es específica de un caso: resuelve una carencia general de la biblioteca.

> **Salvedad honesta.** Que las contribuciones sean técnicamente viables no garantiza que sean aceptadas: eso depende del criterio de los mantenedores de `blockchain-certificates` y de sus tiempos. Mientras no lo sean, la limitación subsiste y debe declararse como tal.
>
> **Antecedente favorable (verificado el 2026-09-27).** La vía está probada: el PR [#354](https://github.com/blockchain-certificates/cert-issuer/pull/354) de este mismo trabajo —las correcciones de compatibilidad con `web3.py` de la Fase 1, sobre `connectors.py`— se abrió el 2026-04-05 y lo incorporó un mantenedor el 2026-04-13, ocho días después.

### Consecuencia para las hipótesis

**H1 y H2 se sostienen, pero no describen el mismo despliegue.**

- **H1** afirma interoperabilidad con el ecosistema Blockcerts, y quedó demostrada sobre Sepolia.
- **H2** concluye que BFA es preferible como red de anclaje: costo equivalente, latencia más previsible, gas aprovisionado.

Ambas son ciertas. Pero **anclar en BFA hoy implica renunciar a la verificación por herramientas estándar**, hasta que exista soporte upstream o el verificador de terceros se configure explícitamente contra un nodo BFA autenticado.

Es una disyuntiva real que el trabajo debe declarar en lugar de disolver, y que forma parte del análisis de viabilidad institucional: la Universidad elige entre una red que le conviene operativamente y una que sus contrapartes pueden verificar sin configuración previa. La vía para eliminar la disyuntiva —las tres contribuciones— está identificada y es acotada.

---

## 6. Amenazas a la validez

| Amenaza | Tratamiento |
|---|---|
| Se verificó contra una instancia propia del verificador de referencia, no contra un servicio de terceros | Declarado en §5.1. `blockcerts.org` responde 502; la biblioteca es la oficial y el código está fijado a un commit |
| El verificador de referencia usó nuestro resolvedor DID | Declarado. `DID_RESOLVER_URL` es un parámetro de configuración previsto, y el objeto bajo prueba es el verificador |
| En la dirección A se verificó un solo certificado al principio | Se repitió sobre los seis disponibles, con resultado idéntico |
| La dirección A exigió reconstruir el entorno (cadena y documento DID) | Ambas condiciones declaradas en §4.4, con respaldos y restauración. Reconstruyen la situación real de un emisor publicado en su propio dominio |
| El pinneo del stack viejo podría diferir de lo leído en `master` | Verificado: `^6.35.1` resuelve a `6.38.1`, la última publicada; ambas son 6.x |
| Ejecutar `cert-verifier-js` desde Node requirió un *shim* de globales de navegador | Afecta al arranque del módulo, no a la lógica de verificación. El mismo resultado se confirmó en la interfaz web, sin *shim* |
| Los defectos los encontró y corrigió el mismo autor que escribió el sistema | Los cinco están documentados con el método que los reveló, incluida la vulnerabilidad. Las correcciones tienen pruebas que fallan contra el estado anterior |

---

## 7. Material de evidencia

| Artefacto | Ubicación |
|---|---|
| Reportes de verificación, dirección A | `resources/e1/upstream_*.json` |
| Certificado de prueba, dirección B | `b1936eb9-05d4-4ff1-8d42-e4c80b0c524d`, anclado en Sepolia |
| Correcciones | Commits `2095e2a`, `c4b09b5` y el patch en `resources/patches/` |
| Pruebas que fijan la vulnerabilidad | `unq-cert-issuer/tests/test_credential_status_is_hashed.py` |
| Clasificación de cambios retroactivos | `docs/cambios-y-certificados-emitidos.md` |
