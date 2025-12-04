# Implementación de blockcerts para la Universidad Nacional de Quilmes

## Introducción

El proyecto consiste en la implementación de microcertificados utilizando criptografía para la firma y verficación de documentos. 
Nos basaremos en el framework opensource BLOCKCERTS `https://www.blockcerts.org`, utilizando DID (decentralized identifier) en su formato web.
Adicionalmente se utiliza la tecnología blockchain para mantener un registro en la red donde queda asentado un hash merkle root asociado al batch de certificados procesados. Inicialmente utlizaremos la red de Ethereum Sepolia, pudiéndose en un futuro acoplar el pryecto a otra red.
La persistencia de este registro en la red blockchain en teoría podría ser opcional, ya que la verificación es plausible de realizarce totalmente offline utlizando la prueba (proof value) que se encuentra en el certificado firmado. Sin embargo, el framework BLOCKCERTS no permite realizar la verificación de un certificado sin la persistencia de su registro en la red blockchain, ya que requiere la consulta de la transacción que ancla el certificado.

## Estructura del proyecto Cert-Tools-UNQ

Estructuraremos la solución en tres servicios principales basdos en los módulos del framework BLOCKCERTS `https://github.com/blockchain-certificates`.

```
cert-tools-unq/
├── cert-tools
├── cert-issuer
├── blockcerts-verifier

```

### Servicio cert-tools

Será reesponsable de la generación de documentos de certificados que cumplen con la especificación V3 de *W3C Verifiable Credential*.

Tomando como input un archivo csv, un template y una configuración de mapeo (entre los campos del csv y el template), generará un certificado por cada fila del csv. Este batch de certificados generadosno estarán firmados y serán el input del servicio *cert-issuer*.

### Servicio cert-issuer

Será reesponsable de la firma de los certificados generados por el servicio *cert-tools*. 

Esta versión de certificados V3 se basa en la especificación de Credenciales Verificables del W3C, y los documentos se firman con la firma LD de MerkleProof2019. También es posible el uso de DID (Identificadores Descentralizados) para proporcionar una prueba criptográfica más completa de la pertenencia de la dirección emisora.

Cert-issuer procesa un batch de certificados sin firmar, anclando el mismo a la blockchain y agregando a cada certificado una prueba (proof) que lo conecta con la transacción de la blockchain.

### Serivicio blockcerts-verifier
Proporciona una interface web para verificar la validez de un certificado.
Tomará como input un certificado firmado y constatará su validez.
Como parte del proceso de verficación obtendrá el identificador de la transacción (txId) que ancla el certificado y constatará su validez en la blockchain. Para ello se necesitará proveer una API Key que permita realizar consultas sobre la red de Ethereum (Mainnet o Sepolia).



## Implementación

Se utilizará docker-compose para la implementación de los servicios.

Cada servicio tendrá su propio Dockerfile y podrá ser ejecutado de forma independiente.

Por el momento se utilzará la rama master del proyecto original `https://github.com/blockchain-certificates`, pudiendo en un futuro acoplar la solución a una rama específica.

Se creará un archivo docker-compose.yml donde se definirán los tres servicios principales:

- cert-tools
- cert-issuer
- blockcerts-verifier

El archivo docker-compose.yml hara uso de las variables de entorno necesarias, definidas en el archivo .env ubicado en la misma carpeta de su ubicación.

Se configurará una carpeta compartida (`shared`) para los servicios cert-tools y cert-issuer, donde se almacenarán los certificados generados y firmados (`shared/unsigned_certificates` y `shared/signed_certificates`).



## Descripción del proceso cert-tools

Esta es la etapa “autoría + ensamblado” (pero *sin* blockchain). En Blockcerts V3, lo que produce son **credenciales JSON-LD “unsigned”** listas para que `cert-issuer` las ancle/emita en la cadena.

### 1) Crear el **template** (modelo) del certificado

Comando: `create-certificate-template -c conf.ini` 

Qué hace:

* Genera un **JSON template** con los datos *globales* del issuer (branding, título, descripcion, imágenes, etc.).
* **No incluye datos de cada receptor**: en su lugar deja **merge tags**/placeholders que después serán reemplazados en la instanciación. 

Salida típica:

* Un archivo en `certificate_templates/...json` (según tu config).

---

### 2) Instanciar un **batch** (1 certificado por fila del CSV)

Comando: `instantiate-certificate-batch -c conf.ini`

Qué hace:

* Lee el **CSV (roster)** y, para cada fila, **copia el template** y reemplaza los merge tags por valores del receptor.
* Te genera **un JSON por receptor** en un directorio de salida (típicamente `unsigned_certificates/`).

Requisitos del CSV:

* Debe contener siempre: `name`, `pubkey`, `identity`.

Opciones relevantes (en config/flags):

* `--hash_emails`: si querés hashear emails (privacidad) al construir identidad.
* `--additional_global_fields` y `--additional_per_recipient_fields`: para agregar campos extra globales o por receptor.

---

## ¿Qué “se aplica” a los documentos creados por cert-tools?

* Se les aplica **parametrización + materialización**:

  * primero se define el **molde** (template),
  * luego se “materializa” con datos por fila del CSV.
* El resultado son **credenciales “unsigned”** (aún sin `proof` de emisión/anclaje).

Y recién después: esos unsigned se copian/proveen a `cert-issuer` para emitirlos en blockchain.


## Descripción del proceso cert-issuer

En Blockcerts, **“firmar”** no es (solamente) poner una firma criptográfica clásica dentro del JSON, sino **anclar criptográficamente** el batch en la blockchain y agregarle a cada certificado una **prueba (proof/receipt)** que lo conecta con esa transacción.

### Qué hace cert-issuer, paso a paso (a grandes rasgos)

1. **Toma los JSON “unsigned” que generó cert-tools**
   Esos JSON todavía **no** tienen el nodo `proof` (o se considera el documento *sin* `proof` como “lo que el issuer creó”). 

2. **Calcula el hash determinístico de cada certificado**
   Como JSON puede variar en orden/espacios, primero **canonicaliza** el documento (sin `proof`) usando JSON-LD para obtener una representación determinística, y recién ahí lo hashea para comparar/usar en pruebas.

3. **Arma un Merkle tree con los hashes del batch**

   * Cada certificado aporta una “hoja” (leaf hash).
   * Se construye el árbol y se obtiene el **Merkle root** del batch. 
4. **Crea 1 transacción en blockchain por batch, anclando el Merkle root**

   * En **Bitcoin**, cert-issuer registra el Merkle root en el **OP_RETURN** de la transacción. 
   * Esa transacción está **firmada por la clave privada de la address emisora** (como toda transacción), y eso es clave para “autenticidad del issuer”.

5. **Inserta en cada certificado una prueba MerkleProof (el “receipt”)**
   Para cada certificado `i`, el JSON final entregado al receptor incluye una prueba en formato **MerkleProof2019** (en v3), que contiene, entre otras cosas: 

   * el **txid** de la transacción,
   * el **Merkle root** esperado,
   * el **hash (target hash)** del certificado,
   * y el **Merkle path** (la ruta de hashes) desde ese certificado hasta el root.

### Relación exacta entre “documento”, “proof” y “transacción”

* La **transacción** guarda *solo* el **anclaje del batch** (Merkle root, o hash del root) — no guarda el JSON completo.
* El **documento** (JSON) lleva dentro el `proof` que permite demostrar:

  1. “Este certificado está en ese batch” (Merkle path)
  2. “Ese batch está anclado en tal tx en blockchain” (txid + root)
  3. “El issuer es auténtico” porque el verificador revisa que **la transacción fue firmada por la address/key que el issuer declara** (issuer profile / DID verification method) y que era válida al momento de emisión.

## Descripción del proceso blockcerts-verifier

En **blockcerts-verifier** la verificación “real” la hace la librería **`@blockcerts/cert-verifier-js`** (el verifier es básicamente UI/servicio encima de esa lib).

A muy alto nivel, cuando se carga un certificado firmado (tu JSON con `proof: { type: "DataIntegrityProof", cryptosuite: "merkle-proof-2019", ... }`), el flujo típico es:

1. **Validación de formato (parse + checks básicos)**
    Chequea que el JSON sea un VC/Blockcerts válido a nivel estructura (campos requeridos, coherencia mínima, etc.).

2. **Extraer y entender la “prueba” (`proof`)**

* En v3/vc-data-integrity, el objeto `proof` describe: *qué suite se usa* (`merkle-proof-2019`), *para qué propósito* (`assertionMethod`), *qué método de verificación* (`verificationMethod: did:web:...#key-1`), y el *valor de la prueba* (`proofValue`).

3. **Decodificar `proofValue`**

* `proofValue` viene como **Multibase base58-btc** (por el prefijo `z` que ves), y se decodifica a bytes. Esto es parte de cómo se expresan Data Integrity Proofs/cryptosuites. ([W3C][4])
* En `merkle-proof-2019`, esos bytes típicamente contienen (serializados, a menudo en CBOR) la “receipt” del Merkle proof: el **hash/leaf**, los **hashes hermanos** (camino), y datos de **anclaje** (qué chain/tx mirar).

4. **Verificación criptográfica local (integridad del documento)**
   Aquí el verifier se asegura de que *este JSON no fue modificado* desde que se emitió:

* Canonicaliza el documento (JSON-LD/RDF dataset canonicalization), hashea con SHA-256, y calcula el **leaf hash** esperado.
* Con el camino Merkle (los hashes que vienen en la receipt), **reconstruye la Merkle root**.
* Compara resultados: leaf ↔ receipt, y root reconstruida ↔ root “anclada”.
  Esto es exactamente el tipo de suite que describe el spec de **Merkle Proof Signature Suite 2019** (canonicalización + SHA-256 + ECDSA secp256k1).

5. **Buscar la transacción en blockchain (anclaje)**

* Con los datos de anclaje (p.ej. chainId/testnet + txid), consulta un **explorer API** para traer los datos de la transacción y extraer:

  * el **remoteHash** (la Merkle root anclada),
  * la **issuingAddress** (cuenta que publicó la tx),
  * el **time** (timestamp),
  * y potencialmente `revokedAddresses`.
    

6. **Comparar “lo que dice la blockchain” vs “lo que dice el certificado”**

* La Merkle root calculada en (4) debe coincidir con la que se obtiene de la transacción (5). Si no coincide ⇒ el certificado fue alterado, o no corresponde a esa tx.

7. **Autenticidad del emisor (¿quién tuvo autoridad para emitir?)**

* El campo `verificationMethod` (ej. `did:web:...#key-1`) sirve para resolver una clave pública/controlador de identidad del emisor.
* Luego se verifica que la **dirección/clave que firmó/ancló en la blockchain** corresponda con lo que el emisor publica como método de verificación (en v3 se “amarra” emisor↔clave con `verificationMethod`).
> Nota: actualmente blockerts-verifier no obtiene la clave pública del emisor a partir del documento did.json en caso de haber configurado un verificationMethod vía did:web. Lo que hace es obtener la clave pública del emisor del documento profile.json leyendo la propiedad `publicKey`. Esta property no es standard del schema de documento de profiles, pero necesaria para que blockers verifier obtenga la clave pública del emisor.

8. **Resultado final**

* Si pasan formato + integridad + anclaje + autenticidad del emisor + revocación (y potencialmente expiración, según el caso), el verifier devuelve **válido**; si un paso falla, reporta el sub-step con error (la API `verify(stepCallback)` expone códigos/labels/status). 