# UNQ-Cert: Certificados Académicos en Blockchain

Sistema de emisión y verificación de certificados académicos digitales anclados en blockchain (Ethereum), desarrollado por la Universidad Nacional de Quilmes.

Implementación limpia del ecosistema [Blockcerts](https://www.blockcerts.org/) v3, compatible con [W3C Verifiable Credentials v1.1](https://www.w3.org/TR/vc-data-model/).

## Servicios

| Servicio | Puerto | Descripción |
|----------|--------|-------------|
| **unq-cert-microsite** | 8007 (HTTPS) | SPA React: carga de CSV, listado de certificados, explorador de transacciones EVM |
| **unq-cert-auth** | 8010 (HTTP interno) | Autenticación del microsite (login, sesión JWT en cookie, gestión de usuarios) |
| **unq-cert-tools** | 8004 (HTTPS) | Genera certificados unsigned a partir de templates con placeholders |
| **unq-cert-issuer** | 8005 (HTTPS) | Firma certificados y los ancla en Ethereum o BFA |
| **unq-cert-verifier** | 8006 (HTTPS) | Verifica certificados (Ethereum + BFA) con 15 pasos + UI con diploma |
| **unq-did-resolver** | 8003 (HTTPS) | Resuelve identidades DID:web |
| **unq-cert-rabbitmq** | 5672 / 15672 | Cola de mensajes (cert-tools → cert-issuer) |
| **unq-cert-mysql** | 3306 | Persistencia de certificados emitidos y usuarios del microsite/auth |

## Arquitectura

```
Browser
  │
  ▼
┌──────────────────────┐
│  unq-cert-microsite  │ :8007  (nginx + React SPA)
│  /upload  /certs     │
└──────┬───────────────┘
       │  auth_request /internal/auth/me
       │  proxy /v1/auth/*
       │  proxy /v1/templates, /v1/certificates/batch
       │  proxy /v1/microsite/*
       │  proxy /verify/*, /v1/cert/*, /v1/verify*
       │  proxy /static/* (assets del verifier)
       │
       ├───────────────┬──────────────────────────────────┐
       ▼               ▼                                  ▼
┌─────────────────┐  ┌─────────────────┐       ┌─────────────────┐
│  unq-cert-auth  │  │ unq-cert-tools  │       │ unq-cert-issuer │
│     :8010       │  │     :8004       │       │     :8005       │
└─────────────────┘  └────────┬────────┘       └────────┬────────┘
                              │ unsigned certs          │ signed certs + tx hash
                              │ (RabbitMQ)              │
                              ▼                         ▼
                         ┌───────────────────┐    ┌───────────────────┐   ┌──────────────────┐
                         │ unq-cert-rabbitmq │    │ unq-cert-verifier │   │ unq-did-resolver │
                         │       :5672       │    │      :8006        │──►│      :8003       │
                         └───────────────────┘    └───────────────────┘   └──────────────────┘
```

El microsite actúa como proxy inverso: el browser habla con un solo origen (8007) y nunca necesita CORS (Cross-Origin Resource Sharing).

## Autenticación del microsite (`unq-cert-auth`)

`unq-cert-auth` es el servicio de autenticación/autorización del panel del microsite.

- Expone endpoints de auth bajo `/v1/auth/*` (login, logout, usuario actual, listado/alta/baja de usuarios, cambio de contraseña).
- Emite una cookie de sesión JWT (`unq_session`, `HttpOnly`, `Secure`) al hacer login.
- El `nginx` del microsite protege rutas privadas con `auth_request /internal/auth/me` y redirige a `/login` cuando no hay sesión válida.
- La primera cuenta creada se fuerza como admin para bootstrap; luego solo admin puede gestionar usuarios.
- La persistencia de usuarios está en MySQL (tabla `users`), compartiendo la misma base del stack.

## Requisitos

- Docker y Docker Compose
- Go 1.23+ (para compilar y correr el setup wizard localmente)
- Cuenta Ethereum con fondos en la red objetivo (para firmar transacciones)
- Clave privada del emisor (archivo hex, sin `0x`)
- API key del nodo RPC (p. ej. Infura)
- API key del explorador de blockchain (p. ej. Etherscan)

> Si no se tiene Go instalado, se puede compilar el setup wizard con Docker usando `./build-setup.sh --docker`.

## Configuración

Para configurar la aplicación se deben definir:

- Variables de entorno en `.env`.
- Identidad DID en `shared/did/did.json`.
- Perfil del emisor en `shared/did/issuer-profile.json`.

Se puede hacer de forma manual copiando los archivos base, pero se recomienda usar el setup wizard.

### Opción recomendada: setup wizard

```bash
# Opción A: compilar con Go local
./build-setup.sh

# Opción B: compilar con Docker (sin Go local)
./build-setup.sh --docker

# Ejecutar wizard desde la raíz del repo
./setup
```

El wizard genera estos archivos:

- `.env`
- `shared/did/did.json`
- `shared/did/issuer-profile.json`

### Opción manual

```bash
cp .env.sample .env
cp shared/did/did.json.sample shared/did/did.json
cp shared/did/issuer-profile.json.sample shared/did/issuer-profile.json
# Editar los archivos con los valores del entorno
```

Variables requeridas:

| Variable | Descripción |
|----------|-------------|
| `BLOCKCHAIN_RPC_URL` | URL del nodo RPC |
| `CHAIN_ID` | ID numérico de la red (p. ej. `11155111` para Sepolia, `99118822` para BFA testnet) |
| `CHAIN` | Familia de red: `ethereum` (clásico, default) o `bfa` |
| `ISSUER_ID` | DID del emisor (p. ej. `did:web:example.com`) |
| `ISSUING_ADDRESS` | Dirección pública del emisor |
| `VERIFICATION_METHOD` | DID del emisor + key fragment |
| `PRIVATE_KEY_PATH` | Path al archivo con la clave privada hex |
| `BLOCKCHAIN_RPC_HEADERS` | Headers HTTP adicionales para el RPC, como objeto JSON (p. ej. `{"X-Access-Token":"..."}` para BFA) |
| `BLOCKCHAIN_EXPLORER_API_KEY` | API key del explorador (opcional desde que tenemos explorador local) |
| `BLOCKCHAIN_EXPLORER_BASE_URL` | URL base del explorador API (opcional) |
| `VERIFIER_BASE_URL` | URL pública del verificador detrás del microsite (p. ej. `https://microcredenciales.unq.edu.ar/verify`) |
| `REVOCATION_LIST_CAPACITY` | Capacidad de cada lista de estado (`StatusList2021`) para revocación. |
| `REVOCATION_BASE_URL` | URL pública base para publicar listas de revocación (p. ej. `https://localhost:8005/status/revocation`). |
| `REVOCATION_HOST_REMAP` | Reescritura host:puerto para que el verifier consulte la lista desde Docker (formato `host:puerto=contenedor:puerto`). |
| `REVOCATION_TIMEOUT_SECONDS` | Timeout HTTP del verifier al consultar la `statusListCredential`. |
| `DID_WEB_ALLOWED_DOMAINS` | Dominios aceptados por el did-resolver para resolver `did:web`, separados por coma. Si se omite, acepta cualquier dominio. |
| `DID_WEB_HOST_REMAP` | Reescritura de host para fetch interno del resolver (formato: `host:puerto=contenedor:puerto`). Necesario cuando el DID apunta a `localhost` y el resolver corre dentro de Docker. |
| `RABBITMQ_USER` / `RABBITMQ_PASSWORD` | Credenciales de RabbitMQ |
| `MYSQL_ROOT_PASSWORD` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE` | Credenciales de MySQL |
| `PRIVATE_KEY_PATH` | Path absoluto al archivo con la clave privada hex |

## Identidad del emisor (DID:web)

El sistema usa `did:web` como mecanismo de identidad del emisor. Los archivos que materializan esa identidad se sirven directamente desde el microsite (nginx), sin depender de servicios externos.

### Archivos

| Archivo | Ruta en nginx | Descripción |
|---------|---------------|-------------|
| `shared/did/did.json` | `/.well-known/did.json` | Documento DID con clave pública (JWK) |
| `shared/did/issuer-profile.json` | `/issuer-profile.json` | Perfil del emisor (nombre, logo, etc.) |

Estos archivos se montan como volumen en el microsite (`shared/did:/did-files:ro`), por lo que se pueden actualizar sin rebuild.

### Configuración para desarrollo local

Con `did:web:localhost:8007` el resolver busca `https://localhost:8007/.well-known/did.json`. Dentro de Docker, el resolver no puede alcanzar `localhost:8007` (que es el microsite) porque `localhost` dentro de un contenedor es el contenedor mismo. Por eso se usa `DID_WEB_HOST_REMAP`:

```
DID_WEB_ALLOWED_DOMAINS="localhost:8007"
DID_WEB_HOST_REMAP="localhost:8007=unq-cert-microsite:8007"
ISSUER_ID="did:web:localhost:8007"
VERIFICATION_METHOD="did:web:localhost:8007#key-1"
```

### Configuración para producción

Cuando el microsite esté expuesto en un dominio real (p. ej. `microcredenciales.unq.edu.ar`):

1. Actualizar `shared/did/did.json` e `issuer-profile.json` con el dominio real.
2. Actualizar `.env`:
   ```
   DID_WEB_ALLOWED_DOMAINS="microcredenciales.unq.edu.ar"
   ISSUER_ID="did:web:microcredenciales.unq.edu.ar"
   VERIFICATION_METHOD="did:web:microcredenciales.unq.edu.ar#key-1"
   ```
3. Eliminar o dejar vacía la variable `DID_WEB_HOST_REMAP` (no es necesaria con un dominio real).

### Generar la clave publicKeyJwk

El `did.json` requiere la clave pública del emisor en formato JWK (EC K-256 / secp256k1). Se deriva directamente de la clave privada que ya se usa para firmar transacciones (`pk_issuer.txt`).

Usar el script ya incluido en `tools/`:

```bash
cd tools
npm install
node publicKeyJwk.js --pk "$(cat /ruta/a/pk_issuer.txt)"
```

La salida es el objeto JWK público (`kty`, `crv`, `x`, `y`) para copiar en `shared/did/did.json`.

## Soporte multi-blockchain (Ethereum + BFA)

El sistema soporta dos estrategias de blockchain definidas por la variable `CHAIN`:

| Familia | `CHAIN` | Redes | RPC |
|------------|---------|-------|-----|
| Ethereum clásico | `ethereum` | Sepolia (testnet), Ethereum mainnet | JSON-RPC estándar |
| BFA (Blockchain Federal Argentina) | `bfa` | BFA testnet, BFA mainnet | JSON-RPC estándar con headers configurables |

### Cómo se selecciona

Se configura desde `.env`:

```env
CHAIN=bfa                              # ethereum | bfa
CHAIN_ID=99118822                      # 11155111 (Sepolia) | 99118822 (BFA testnet)
BLOCKCHAIN_RPC_URL=http://host:8545    # URL del nodo
BLOCKCHAIN_RPC_HEADERS='{"X-Access-Token":"..."}'
```

- `CHAIN` identifica la familia de red para metadata y validaciones.
- `CHAIN_ID` se valida contra el `chainId` real del nodo al iniciar.
- `BLOCKCHAIN_RPC_URL` define el nodo RPC a usar.
- `BLOCKCHAIN_RPC_HEADERS` permite inyectar headers HTTP sin acoplar el código a una chain específica.

### BFA es POA Chain

BFA es EVM-compatible y usa los mismos mensajes JSON-RPC que Ethereum/Sepolia. La diferencia práctica es el transporte/autenticación (`X-Access-Token`) y que BFA usa **Proof of Authority**.

**Proof of Authority (POA)** es un mecanismo de consenso donde los bloques los producen validadores autorizados previamente, en lugar de mineros que compiten por resolver trabajo computacional. Por eso es común en redes permisionadas o consorciadas: la seguridad depende de la identidad y reputación de esos validadores, no de Proof of Work.

En chains POA, el campo `extraData` de cada bloque puede tener más de 32 bytes (en BFA vimos 97 bytes). `web3.py` valida ese campo con las reglas de Ethereum y, sin adaptación, rechaza esos bloques con `ExtraDataLengthError`.

`ExtraDataToPOAMiddleware` es un middleware provisto por `web3.py`; no es lógica propia del proyecto. Nosotros solo lo activamos en `EthereumConnector`:

```python
self.w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)
```

El middleware **ExtraDataToPOAMiddleware** no cambia los RPC enviados al nodo ni distingue cadenas por configuración (es decir, ethereum o BFA). Intercepta la respuesta de métodos como `eth_getBlockByNumber` / `eth_getBlockByHash`; su efecto queda supeditado al formato/largo del `extraData` recibido y normaliza ese campo antes de que `web3.py` procese el bloque.

Sin este middleware, operaciones como `w3.eth.get_block()` pueden fallar y el explorador local termina sin datos de bloque como `timestamp`.

### Verifier: validación de `anchor_chain_id`

El verifier contrasta el `CHAIN_ID` configurado contra el `chainId` anclado en la transacción on-chain antes de fetch y antes de verificar el anchor. Si no coinciden, el paso falla inmediatamente:

```
Step 06: Fetch transaction → FAIL: anchor chain_id 99118822
         does not match configured chain_id 11155111
```

Esto previene usar una transacción de una red distinta a la configurada (ej: pasar una tx de BFA mainnet como si fuera de testnet).

## Explorador de transacciones local

El sistema incluye un explorador de transacciones EVM local, reemplazando a Etherscan como destino principal para visualizar transacciones.

### Backend

`GET /v1/microsite/transactions/{tx_hash}` devuelve detalle normalizado de la transacción, receipt y bloque:

```json
{
  "hash": "0x7b01f8...",
  "status": "success",
  "block_number": 38621502,
  "confirmations": 529,
  "timestamp": 1780716693,
  "from_address": "0x6CC5...",
  "fee_wei": "23176000000000",
  "chain": "bfa",
  "chain_id": 99118822
}
```

- Acepta `tx_hash` con o sin prefijo `0x`.
- Valores wei/gas viajan como **strings** (no números) para evitar pérdida de precisión al serializar `BigInt` en JavaScript.
- Si el receipt no tiene `effectiveGasPrice` (transacciones legacy), calcula la tarifa con `gasPrice`.

### Frontend

- Ruta pública: `/transactions/:txHash`.
- Vista tipo Etherscan: hash, estado, bloque, confirmaciones, timestamp, origen/destino, valor, gas, tarifa, input data.
- `TxLink` en el listado de certificados apunta a esta ruta local en lugar del explorador externo.
- Funciona para cualquier EVM chain (Ethereum, BFA, etc.) sin cambios.

## Generar certificado TLS (self-signed)

Este certificado self-signed es solo para entorno de desarrollo/local. Generarlo una sola vez:

```bash
mkdir -p shared/certs
openssl req -x509 -newkey rsa:2048 \
  -keyout shared/certs/key.pem \
  -out shared/certs/cert.pem \
  -days 365 -nodes -subj "/CN=localhost"
```

Para producción, usar certificados válidos del dominio público que vayas a exponer (por ejemplo, `microcredenciales.unq.edu.ar`) y montarlos en `shared/certs/`.

## Levantar servicios

```bash
docker compose up -d
```

Verificar que estén corriendo:
```bash
curl -sk https://localhost:8007/          # microsite
curl -sk https://localhost:8004/health    # cert-tools
curl -sk https://localhost:8005/health    # cert-issuer
curl -sk https://localhost:8006/health    # cert-verifier
```

## Crear usuario inicial (admin) del microsite

Crear el primer usuario administrador del panel:

```bash
docker compose run --rm --build unq-cert-auth python -m unq_cert_auth.bootstrap_admin --username admin
```

Opcionalmente, se puede pasar password por argumento:

```bash
docker compose run --rm --build unq-cert-auth python -m unq_cert_auth.bootstrap_admin --username admin --password "tu-password-segura"
```

Notas:
- Si no se pasa `--password`, el script solicita password y confirmación por prompt seguro.
- Si el usuario ya existe, el script no lo sobreescribe y termina sin cambios.

## Ejemplo: flujo completo

> Los ejemplos por `curl` a puertos `8003/8004/8005/8006` se aplican al levantar el stack sin override de puertos de producción. Si se levanta con `-f docker-compose.prod.yml`, esos puertos quedan internos y el entrypoint público es el microsite (`8007` o dominio en `443` vía reverse proxy).

### 1. Cargar destinatarios (UI)

Abrir `https://localhost:8007/upload`, seleccionar un template y cargar un CSV con los destinatarios.

### 2. Generar un certificado unsigned (API)

```bash
curl -sk -X POST https://localhost:8004/v1/certificates/batch \
  -H "Content-Type: application/json" \
  -d '{
    "template": {
      "@context": ["https://www.w3.org/2018/credentials/v1", "https://w3id.org/blockcerts/v3.1"],
      "type": ["VerifiableCredential", "BlockcertsCredential"],
      "issuer": "did:web:example.com",
      "issuanceDate": "*|DATE|*",
      "id": "urn:uuid:*|CERTUID|*",
      "credentialSubject": {
        "id": "ecdsa-koblitz-pubkey:*|PUBKEY|*",
        "name": "*|RECIPIENT_NAME|*"
      }
    },
    "recipients": [{
      "recipient_name": "Juan Pérez",
      "pubkey": "msBCHdwaQ7N2ypBYupkp6uNxtr9Pg76imj",
      "identity": "juan.perez@unq.edu.ar",
      "final_grade": "9.5",
      "alumni_of": "https://www.unq.edu.ar",
      "degree_name": "Licenciado en Informática",
      "display_content": "<div><h1>UNQ</h1><p>Certificado de título</p></div>"
    }]
  }' | python3 -m json.tool
```

### 3. Firmar y anclar en blockchain

El issuer consume automáticamente los certificados de la cola RabbitMQ y los procesa en lotes. También se puede firmar directamente vía API:

```bash
curl -sk -X POST https://localhost:8005/v1/certificates/sign \
  -H "Content-Type: application/json" \
  -d '{
    "certificates": [ <JSON del unsigned cert> ]
  }' | python3 -m json.tool
```

La respuesta incluye:
- `tx_hash`: hash de la transacción en blockchain
- `merkle_root`: raíz del Merkle tree
- `certificates[].certificate`: el certificado firmado con proof

El cert firmado se guarda en `shared/blockchain_certificates/<uuid>.json`.

### 4. Verificar el certificado

**Opción A: Via UI web**

Abrir `https://localhost:8006` y arrastrar el archivo JSON del cert firmado.

El verifier valida automáticamente el `chainId` de la transacción contra el configurado en `.env` (protección contra mezclar redes).

**Opción B: Via QR (generado en el PDF)**

Los PDFs contienen un QR que apunta a:
```
https://<dominio-microsite>/verify?uid=<uuid-del-certificado>
```

El verificador resuelve el UUID a través del microsite y lanza la verificación automáticamente.

**Opción C: Via API**

```bash
curl -sk -X POST https://localhost:8006/v1/verify \
  -H "Content-Type: application/json" \
  -d '{ "certificate": <JSON del signed cert> }' | python3 -m json.tool
```

### 5. Ver certificados emitidos

Abrir `https://localhost:8007/certificates`. Permite paginar, filtrar por nombre/fecha/merkle root, descargar JSON o PDF, y copiar el link de verificación.

## Revocación de certificados (implementación actual)

El sistema usa una implementación estricta basada en `StatusList2021` firmada.

### Relación con Blockcerts

Blockcerts aporta el estándar, el modelo de datos y librerías de verificación, pero no entrega un backend universal de revocación listo para usar en cualquier despliegue.

En la práctica, cada implementación (como este proyecto) debe construir su propio flujo operativo de revocación: persistencia, endpoints, publicación de estado y validación en su verifier.

### Qué queda on-chain y qué off-chain

- **On-chain**: el anclaje del certificado emitido (Merkle root + tx hash).
- **Off-chain**: el estado de revocación, publicado como `StatusList2021Credential` firmada por el issuer.

Importante: la lista de revocación **no** se ancla en blockchain en la implementación actual. La confianza del estado de revocación se apoya en la firma criptográfica de la status list y en la resolución DID del issuer.

### Flujo de revocación

1. Al emitir, el issuer reserva un `statusListIndex` en una lista activa.
2. El certificado firmado incluye `credentialStatus` con:
   - `type: StatusList2021Entry`
   - `statusPurpose: revocation`
   - `statusListIndex`
   - `statusListCredential` (URL de la lista)
3. Al revocar (`POST /v1/certificates/{certificate_id}/revoke`), se marca el índice en DB como revocado.
   - `certificate_id` es el ID numérico interno de `issued_certificates` (no el UUID del VC).
4. `GET /status/revocation/{list_number}` devuelve una `StatusList2021Credential` firmada (no un payload ad-hoc).
5. El verifier (Step 13) descarga esa credential, valida estructura+firma DI y decide revocación leyendo el bit del `statusListIndex`.

### Qué valida criptográficamente el verifier

- Verifica que `proofValue` de la `StatusList2021Credential` corresponde al `verificationMethod` del DID del issuer.
- La firma cubre el contenido firmado de la credential (incluyendo `credentialSubject.encodedList`), por lo que cualquier alteración invalida la verificación.
- Si un certificado está revocado (`bit=1`), se falla temprano el paso de revocación y se evitan verificaciones costosas innecesarias.

En resumen: hoy la revocación es **off-chain firmada** (DID + DI), no **on-chain anclada**.

### Diagrama completo del flujo de revocación

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ 1) Emisión (issuer)                                                          │
│                                                                              │
│  unq-cert-issuer                                                             │
│   ├─ reserva slot en status list (status_lists + certificate_status_entries) │
│   ├─ inserta credentialStatus en el VC unsigned:                             │
│   │    - statusListCredential = https://.../status/revocation/{list}         │
│   │    - statusListIndex = N                                                 │
│   ├─ firma/ancla certificado (merkle root on-chain)                          │
│   └─ guarda cert firmado en DB + storage                                     │
└──────────────────────────────────────────────────────────────────────────────┘

                (click en "Revocar" en microsite)

┌──────────────────────────────────────────────────────────────────────────────┐
│ 2) Acción de revocación (UI -> API)                                          │
│                                                                              │
│  Browser (microsite)                                                         │
│   └─ POST /v1/certificates/{certificate_id}/revoke                           │
│        └─ nginx microsite (proxy)                                            │
│             └─ unq-cert-issuer                                               │
│                  ├─ UPDATE certificate_status_entries.status_id = 1          │
│                  ├─ set revoked_at / revoked_reason                          │
│                  └─ incrementa status_lists.version                          │
└──────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────────────┐
│ 3) Publicación de status list (issuer)                                       │
│                                                                              │
│  Verifier pide: GET /status/revocation/{list_number}                         │
│   └─ unq-cert-issuer construye StatusList2021Credential                      │
│       ├─ arma encodedList (bitset comprimido; bit=1 => revocado)             │
│       ├─ incluye credentialSubject + metadata                                │
│       ├─ firma credential (DataIntegrityProof.proofValue)                    │
│       └─ responde JSON firmado                                               │
└──────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────────────┐
│ 4) Verificación (verifier backend)                                           │
│                                                                              │
│  unq-cert-verifier (Step revocation, gate temprano)                          │
│   ├─ resuelve DID del issuer                                                 │
│   ├─ descarga statusListCredential                                           │
│   ├─ valida estructura StatusList2021Credential                              │
│   ├─ valida proofValue contra verificationMethod del DID                     │
│   ├─ decodifica encodedList                                                  │
│   ├─ lee bit en statusListIndex                                              │
│   │    ├─ bit=1 -> FAIL: Certificate is revoked                              │
│   │    └─ bit=0 -> PASS                                                      │
│   └─ si FAIL, el resto de chequeos dependientes se omiten (SKIP)             │
└──────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────────────┐
│ 5) Propiedades de confianza                                                  │
│                                                                              │
│  - Emisión del certificado: evidencia on-chain (anclaje Merkle).             │
│  - Estado de revocación: evidencia off-chain firmada (DID + DI).             │
│  - La status list NO tiene anclaje blockchain en esta versión.               │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Endpoints clave

- `POST https://<issuer>/v1/certificates/{certificate_id}/revoke`
- `GET  https://<issuer>/status/revocation/{list_number}`

### Ejemplo de URLs (dev local)

- Lista 1: `https://localhost:8005/status/revocation/1`
- Entrada dentro de la lista: `https://localhost:8005/status/revocation/1#<statusListIndex>`

> Nota: la URL con `#<statusListIndex>` es un identificador de entrada, no un endpoint HTTP separado.

## Migraciones de base de datos (issuer)

El servicio `unq-cert-issuer` usa migraciones SQL versionadas para inicializar/actualizar su esquema MySQL.

### Cómo funcionan

- Las migraciones viven en `unq-cert-issuer/src/unq_cert_issuer/db/migrations.py`.
- Cada migración tiene un `version` (por ejemplo `0001_...`, `0002_...`) y una lista de sentencias SQL.
- Al iniciar `unq-cert-issuer`, se ejecuta `init_db(...)`, que llama a `run_migrations(...)`.
- `run_migrations(...)` crea (si no existe) la tabla `schema_migrations`, aplica solo versiones pendientes y registra cada versión aplicada.

Esto hace el proceso idempotente: reiniciar el servicio no re-aplica migraciones ya registradas.

### Ejecución normal (automática)

No hay que correr nada manualmente en el flujo estándar. Con levantar/recrear el issuer alcanza:

```bash
docker compose up -d --build unq-cert-issuer
```

### Ejecución manual (si hace falta)

Si necesitás forzar la ejecución de migraciones manualmente (por ejemplo, debugging en entorno dev), podés invocar `init_db` dentro del contenedor del issuer:

```bash
docker compose run --rm unq-cert-issuer python -c "from unq_cert_issuer.config import IssuerSettings; from unq_cert_issuer.db import init_db; s=IssuerSettings(); init_db(host=s.mysql_host, port=s.mysql_port, db=s.mysql_db, user=s.mysql_user, password=s.mysql_password)"
```

### Verificar estado de migraciones

Para inspeccionar versiones aplicadas:

```bash
docker compose exec unq-cert-mysql \
  mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" -D"$MYSQL_DATABASE" \
  -e "SELECT version, applied_at FROM schema_migrations ORDER BY version;"
```

### Notas operativas

- Si una migración falla antes de registrar su versión, quedará pendiente y se reintentará en el próximo arranque.
- Evitar editar una migración ya aplicada en ambientes compartidos; crear una nueva versión (`0004_...`, `0005_...`) para cambios de esquema.

## Templates

Los templates definen la estructura del certificado usando placeholders `*|CAMPO|*`:

```json
{
  "@context": ["https://www.w3.org/2018/credentials/v1", "..."],
  "type": ["VerifiableCredential", "BlockcertsCredential"],
  "issuer": "did:web:example.com",
  "issuanceDate": "*|DATE|*",
  "id": "urn:uuid:*|CERTUID|*",
  "credentialSubject": {
    "id": "ecdsa-koblitz-pubkey:*|PUBKEY|*",
    "name": "*|RECIPIENT_NAME|*"
  }
}
```

`*|DATE|*`, `*|CERTUID|*` e `*|ISSUER_ID|*` se generan automáticamente (el último desde la variable de entorno `ISSUER_ID`). Los demás se toman del CSV o del payload JSON.

Ver `unq-cert-tools/templates/academic-degree.json` como ejemplo.

## Pipeline de verificación (15 pasos)

| # | Paso | Grupo |
|---|------|-------|
| 1 | Parse certificate + assert proof purpose | Proof |
| 2 | Decode proofValue (base58btc + CBOR) | Proof |
| 3 | Compute local hash (URDNA2015 + SHA-256) | Proof |
| 4 | Compare hashes | Proof |
| 5 | Verify Merkle proof | Proof |
| 6 | Fetch transaction (RPC con headers BFA + explorer fallback) | Proof |
| 7 | Verify on-chain anchor | Proof |
| 8 | Resolve DID + fetch issuer profile | Identity |
| 9 | Extract public key (JWK o koblitz) | Identity |
| 10 | Derive Ethereum address | Identity |
| 11 | Compare issuer address | Identity |
| 12 | Ensure verification method validity | Identity |
| 13 | Check revocation | Status |
| 14 | Verify validity start date | Status |
| 15 | Check expiration | Status |

## Tests

Los servicios requieren Python 3.11. Si el entorno local tiene una versión anterior, correr los tests con un contenedor temporal:

```bash
# unq-cert-tools (36 tests)
docker run --rm -v "$PWD/unq-cert-tools:/app" -w /app python:3.11-slim \
  bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"

# unq-cert-issuer (79 tests)
docker run --rm -v "$PWD/unq-cert-issuer:/app" -w /app python:3.11-slim \
  bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"

# unq-cert-verifier (49 tests)
docker run --rm -v "$PWD/unq-cert-verifier:/app" -w /app python:3.11-slim \
  bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

> El test `test_health_connected` del issuer requiere MySQL corriendo y falla en entornos aislados — es esperado.

## Dependencias congeladas

Cada servicio tiene un `requirements.lock` con versiones exactas para builds reproducibles.

Para actualizar:
```bash
cd <servicio>
pip install -e ".[dev]"
pip freeze > requirements.lock
```

Hacer esto solo cuando cambian dependencias del servicio (altas, bajas o upgrades en `pyproject.toml`) y se quiere dejar reproducible la versión exacta que se va a buildar en Docker/CI.

## Stack tecnológico

- **Python 3.11** + FastAPI + uvicorn
- **Pydantic** para modelos y configuración
- **pyld** para canonicalización JSON-LD (URDNA2015)
- **web3.py** para interacción con Ethereum (solo en issuer)
- **httpx** para HTTP async (verifier)
- **cbor2 + base58** para encoding/decoding de proofs
- **eth-keys** para derivación de direcciones Ethereum
- **React + TypeScript + Vite** para el frontend del microsite
- **nginx** como reverse proxy en el microsite
- **RabbitMQ** para la cola cert-tools → cert-issuer
- **MySQL 8** para persistencia de certificados emitidos
- **Docker** multi-stage builds con python:3.11-slim-bookworm
