Te dejo una **revisión editorial + técnica** (correcciones de ortografía/consistencia) y una **versión reescrita** del borrador para que quede más “informe final” (más claro, con mejor hilo y menos repetición). Mantengo tu contenido, pero lo ordeno y ajusto afirmaciones para que queden defendibles.

---

## Observaciones principales (para mejorar el informe)

* **Errores de tipeo**: *proeycto, posiblitar, basdos, generadosno, Serivicio, verficación*, etc.
* **Consistencia de nombres**: usar “**Blockcerts**” (no “BLOCKCERTS”) salvo en títulos; y “**blockcerts-verifier**”, “**cert-issuer**”, “**cert-tools**” siempre igual.
* **Alcance**: está bien, pero conviene declarar explícitamente qué incluye el “flujo completo”: *authoring → emisión/anclaje → verificación* (y qué queda fuera: wallet).
* **Afirmaciones técnicas**: donde hablás de v3, VC y MerkleProof2019, conviene citar la documentación del repo (o de Blockcerts) para que sea sólido. ([GitHub][1])
* **Troubleshooting**: “librería `w3`” probablemente sea **web3.py**; además, el cambio camelCase→snake_case aplica a varios *kwargs/atributos* según versión (no necesariamente “métodos”). ([web3py.readthedocs.io][2])

---

## Versión reescrita (lista para pegar como informe)

# Implementación de Blockcerts para la Universidad Nacional de Quilmes

## 1. Introducción

El objetivo de este trabajo es **continuar y consolidar** la implementación iniciada por el equipo de la **Universidad Nacional de Quilmes (UNQ)** del framework **Blockcerts** ([https://www.blockcerts.org](https://www.blockcerts.org)), con foco en habilitar un **flujo completo de emisión y verificación** de credenciales digitales.

**Blockcerts** es un estándar abierto (y un ecosistema de software open-source) para **crear, emitir, visualizar y verificar credenciales** (por ejemplo: títulos académicos, certificaciones profesionales, licencias, etc.) cuyo **anclaje criptográfico** se registra en una blockchain. ([Blockcerts][3])
En su versión moderna, Blockcerts **se alinea con W3C Verifiable Credentials** y utiliza un esquema de prueba basado en **MerkleProof2019** para vincular credenciales con transacciones on-chain. ([GitHub][1])

### Alcance

El alcance de este desarrollo es **posibilitar la configuración y ejecución de un flujo end-to-end**:

1. **Creación** de credenciales “unsigned” (sin `proof`) a partir de CSV + template.
2. **Emisión / anclaje** en blockchain y generación de credenciales “signed” (con `proof`).
3. **Verificación** de credenciales firmadas mediante interfaz web.

> Fuera de alcance de este trabajo práctico: integración y pruebas completas con billetera (*Blockcerts Wallet*), y evaluación funcional completa del rol de la clave pública del receptor en ese componente.

---

## 2. Estructura del proyecto (Cert-Tools-UNQ)

La solución se organiza en tres servicios principales, basados en los módulos del ecosistema **blockchain-certificates**:

```
cert-tools-unq/
├── cert-tools
├── cert-issuer
└── blockcerts-verifier
```

### 2.1. Servicio `cert-tools`

Responsable de la **generación de credenciales “unsigned”** (JSON-LD) compatibles con el flujo de Blockcerts v3: crea un certificado por cada fila de un CSV, aplicando un template y un mapeo de campos.

* **Entradas**: CSV (roster), template, configuración (`conf.ini`).
* **Salida**: batch de credenciales en JSON (una por fila), sin `proof`, que luego serán procesadas por `cert-issuer`.

El CSV debe contener, como mínimo: `name`, `pubkey`, `identity`. ([GitHub][4])

### 2.2. Servicio `cert-issuer`

Responsable de la **emisión**: toma credenciales “unsigned”, construye el esquema de prueba, **ancla el batch en blockchain** y produce credenciales “signed” (con `proof`).

Según la documentación del proyecto, Blockcerts v3 se apoya en W3C Verifiable Credentials y firma utilizando **MerkleProof2019**; opcionalmente puede integrarse el uso de **DIDs** (por ejemplo, `did:web`) para respaldar el método de verificación del emisor. ([GitHub][1])

### 2.3. Servicio `blockcerts-verifier`

Proporciona una **interfaz web** para verificar certificados firmados, apoyándose en la librería de verificación utilizada por el ecosistema (p. ej. `cert-verifier-js`). ([Blockcerts][3])

A grandes rasgos, al cargar un certificado firmado:

* valida formato/estructura,
* valida integridad (que el JSON no fue modificado),
* verifica el anclaje on-chain consultando un explorer/API,
* informa el resultado (válido / inválido, y la etapa de falla).

Para consultar transacciones en Ethereum (Mainnet o testnets como Sepolia) suele requerirse un proveedor/explorer con API (por ejemplo Etherscan y su API key). ([Ethereum (ETH) Blockchain Explorer][5])

---

## 3. Implementación (Docker)

Se utilizó **docker-compose** para la implementación y ejecución de los servicios. Cada servicio cuenta con su Dockerfile y puede ejecutarse de forma independiente.

* Se trabaja inicialmente sobre la rama `master` de los repositorios upstream `blockchain-certificates`, dejando abierta la posibilidad de fijar versiones (tags/commits) en el futuro.
* Se definió un `docker-compose.yml` con 3 servicios:

  * `cert-tools`
  * `cert-issuer`
  * `blockcerts-verifier`
* El `docker-compose.yml` utiliza variables de entorno definidas en un archivo `.env`.
* Se configuró un volumen compartido `shared/` para `cert-tools` y `cert-issuer`:

  * `shared/unsigned_certificates`
  * `shared/signed_certificates`

---

## 4. Descripción del proceso `cert-tools`

Esta etapa corresponde a la **autoría y ensamblado** de credenciales, **sin blockchain**. El resultado son credenciales **“unsigned”** listas para que `cert-issuer` las emita/ancle.

### 4.1. Crear el template del certificado

Comando: `create-certificate-template -c conf.ini`

* Genera un **template JSON** con datos globales del emisor (branding, metadatos, imágenes, etc.).
* Incluye placeholders (merge tags) que se reemplazarán al instanciar el batch.

### 4.2. Instanciar el batch (1 certificado por fila del CSV)

Comando: `instantiate-certificate-batch -c conf.ini`

* Lee el CSV (roster).
* Para cada fila, copia el template y reemplaza placeholders.
* Produce un JSON por receptor en `unsigned_certificates/`.

CSV mínimo requerido: `name`, `pubkey`, `identity`. ([GitHub][4])

---

## 5. Descripción del proceso `cert-issuer`

En Blockcerts, “firmar” involucra **anclar criptográficamente** un conjunto de credenciales en blockchain y agregar a cada una una **prueba verificable** que la vincula con una transacción.

Flujo conceptual:

1. Toma los JSON “unsigned” (sin `proof`).
2. Canonicaliza y calcula hashes determinísticos.
3. Construye un **Merkle tree** con los hashes del batch.
4. Publica una transacción (por batch) anclando el **Merkle root**.
5. Inserta en cada credencial un `proof` que contiene los datos necesarios para reconstruir/verificar la ruta Merkle y el vínculo con la transacción.

La especificación de Merkle Proof 2019 describe que el `proofValue` se reconstruye a partir de una representación comprimida/serializada (por ejemplo, CBOR) y codificada (multibase) durante la verificación. ([w3c-ccg.github.io][6])

---

## 6. Descripción del proceso `blockcerts-verifier`

El verificador ejecuta una verificación por etapas. A alto nivel:

1. **Validación de estructura/formato** del certificado.
2. **Lectura del `proof`** (tipo, cryptosuite, verification method, `proofValue`).
3. **Decodificación de `proofValue`** (representación multibase; el prefijo `z` es típico de base58-btc en specs W3C). ([W3C][7])
4. **Verificación local de integridad**:

   * canonicalización + hash,
   * reconstrucción de Merkle root a partir del Merkle path,
   * comparación con lo esperado.
5. **Consulta on-chain**:

   * recuperación de datos desde un explorer/API (p. ej. Etherscan),
   * extracción de datos de anclaje y comparación.
6. **Resultado**: válido / inválido, y etapa de falla.

En implementaciones reales, la configuración del explorer (y su parsing) se provee al verifier (por ejemplo mediante configuración del explorerAPI/parsing function). ([Blockcerts Forum][8])

---

## 7. Consideraciones y limitaciones detectadas

1. **Soporte limitado de DID (observación práctica)**
   En la versión utilizada, se observó que la verificación **no resuelve completamente** la clave pública desde `did.json` cuando se usa `did:web`, y que el flujo termina dependiendo de información en el *issuer profile* (por ejemplo una propiedad `publicKey`), aun si no forma parte del esquema estándar del profile.


2. **Rol de la clave pública del receptor (pendiente por billetera)**
   Como no se realizaron pruebas con el componente billetera, aún no se confirmó empíricamente el rol de la `pubkey` del receptor en ese tramo del ecosistema. Esto queda planteado como trabajo futuro.

---

## 8. Troubleshooting

### 8.1. `cert-issuer`: incompatibilidades por actualización de `web3.py`

Se detectaron fallas por incompatibilidades entre versiones: en `web3.py` se renombraron múltiples argumentos/atributos de camelCase a snake_case (ej.: `fromBlock` → `from_block`). ([web3py.readthedocs.io][2])
Como workaround, se aplicó un parche local ajustando los llamados para alinearlos con la versión instalada.


### 8.2. `cert-verifier`: configuración de red (Mainnet vs testnet)

Si no se configura explícitamente el explorer/API del entorno, la verificación puede intentar resolver transacciones en una red distinta a la de emisión (por ejemplo Mainnet en vez de Sepolia).
La solución aplicada es usar un HTML/widget de verificación configurado con el explorer correspondiente (p. ej. Etherscan Sepolia) y la API key requerida. ([Blockcerts Forum][8])

---

Acá tenés una versión **más sólida y “defendible”** de tu sección de conclusiones (corrigiendo afirmaciones que pueden ser discutibles y mejorando redacción). Incluyo también notas breves de por qué ajusté ciertas frases.

---

## 9. Conclusiones (versión revisada)

El ecosistema **Blockcerts** continúa siendo una alternativa valiosa para emisión y verificación de credenciales digitales, en particular por su enfoque de verificación independiente (sin servidor central) y por su alineación con el modelo de **W3C Verifiable Credentials** en sus implementaciones modernas. ([GitHub][9])

Si bien el ritmo de desarrollo puede ser irregular según el componente, **no puede considerarse un proyecto “sin actividad”**: existen actualizaciones recientes en repositorios del *org* `blockchain-certificates` y releases recientes del verificador. ([GitHub][10])

En relación a **DID**, el flujo de emisión/verificación permite configurar `did:web` como método de verificación, lo cual **apunta** a una integración más estándar con ecosistemas SSI (Self-Sovereign Identity). Sin embargo, la interoperabilidad práctica **no está garantizada solo por “usar DID + VC”**: depende del soporte real de la cryptosuite y de cómo el verificador resuelve claves y evidencia durante la validación (en nuestras pruebas, el soporte de `did:web` resultó parcial). ([lists.w3.org][11])

Desde el punto de vista de ingeniería, se recomienda:

1. **Anclar la solución a un fork o a versiones fijadas (tags/commits)** para evitar incompatibilidades por cambios en dependencias (por ejemplo `web3.py`) y asegurar reproducibilidad del entorno.
2. **Proponer un merge request upstream** con los parches aplicados (p. ej. ajustes derivados de cambios de `web3.py`), para reducir mantenimiento local y aportar a la comunidad.
3. **Analizar en profundidad el mecanismo de verificación de `blockcerts-verifier`**, y de ser necesario extenderlo para lograr una validación completa basada, al menos, en `did:web` (resolución de `did.json` y verificación consistente con el método declarado), además de mantener la opción de explorers configurables (p. ej. Sepolia vs Mainnet). ([GitHub][12])

Finalmente, como trabajo futuro, se considera prioritario incorporar pruebas con la **billetera (wallet)** para evaluar el rol efectivo de la clave pública del receptor dentro del flujo completo.

---

Referencias:

[1]: https://github.com/blockchain-certificates/cert-issuer "GitHub - blockchain-certificates/cert-issuer: Issues Blockcerts using either the Bitcoin or Ethereum blockchain"
[2]: https://web3py.readthedocs.io/en/stable/migration.html "Migration Guide — web3.py 7.14.0 documentation"
[3]: https://www.blockcerts.org/guide/quick-start.html "Quick Start - Blockcerts : The Open Standard for Blockchain ..."
[4]: https://github.com/blockchain-certificates/cert-tools "blockchain-certificates/cert-tools"
[5]: https://etherscan.io/apis "Etherscan APIs- Ethereum (ETH) API Provider"
[6]: https://w3c-ccg.github.io/lds-merkle-proof-2019 "Merkle Proof Signature Suite 2019"
[7]: https://www.w3.org/TR/vc-di-ecdsa/ "Data Integrity ECDSA Cryptosuites v1.0"
[8]: https://community.blockcerts.org/t/blockcert-verifier-explorerapi/3001 "Blockcert-verifier explorerAPI"
[9]: https://github.com/blockchain-certificates/cert-verifier-js "blockchain-certificates/cert-verifier-js: Javascript library for ..."
[10]: https://github.com/orgs/blockchain-certificates/repositories "blockchain-certificates repositories"
[11]: https://lists.w3.org/Archives/Public/public-credentials/2021Dec/0051.html "Blockcerts v3 release, a Verifiable Credentials ..."
[12]: https://github.com/blockchain-certificates/blockcerts-verifier "blockchain-certificates/blockcerts-verifier"


