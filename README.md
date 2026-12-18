# UNQ-Cert

Trabajo desarrollado por Emilio Luciano Álvarez, en el marco de la Tesina (Seminario Final) de la Licenciatura en Informática de la Universidad Nacional de Quilmes.

[![Stack](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://python.org)
[![Stack](https://img.shields.io/badge/Node-18-339933?logo=nodedotjs&logoColor=white)](https://nodejs.org)
[![Stack](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/License-UNQ-blue)]()

---

## Índice

- [Introducción](#introducción)
- [Requerimientos](#requerimientos)
- [Arquitectura](#arquitectura)
  - [Gráfico de conexiones](#gráfico-de-conexiones)
  - [Tabla de servicios](#tabla-de-servicios)
  - [unq-cert-microsite](#unq-cert-microsite)
  - [unq-cert-auth](#unq-cert-auth)
  - [unq-cert-tools](#unq-cert-tools)
  - [unq-cert-email](#unq-cert-email)
  - [unq-cert-issuer](#unq-cert-issuer)
  - [unq-cert-rabbitmq](#unq-cert-rabbitmq)
  - [unq-cert-verifier](#unq-cert-verifier)
  - [unq-did-resolver](#unq-did-resolver)
- [Instalación](#instalación)
  - [Requisitos](#requisitos)
  - [Configuración](#configuración)
    - [Herramientas útiles](#herramientas-previas)
    - [.env (secrets y variables de entorno)](#env-secrets-y-variables-de-entorno)
    - [config.yml (configuración estructural)](#configyml-configuración-estructural)
    - [Configuración para Ethereum Sepolia](#configuración-para-ethereum-sepolia)
    - [Configuración DID](#configuración-did)
    - [Certificados TLS](#certificados-tls)
  - [Wizard setup](#wizard-setup)
  - [Levantar los servicios](#levantar-los-servicios)
  - [Proxy HTTP inverso (producción)](#proxy-http-inverso-producción)
  - [Creación del usuario admin inicial](#creación-del-usuario-admin-inicial)
- [Migraciones](#migraciones)
  - [Base de datos (issuer)](#base-de-datos-issuer)
  - [Base de datos (auth)](#base-de-datos-auth)
  - [Configuración (env → YAML)](#configuración-env--yaml)
  - [Container naming](#container-naming)
  - [Legacy env fallbacks](#legacy-env-fallbacks)
  - [Formato de proof](#formato-de-proof)
  - [Blockcerts @context (v3 → v3.1)](#blockcerts-context-v3--v31)
- [API Definition](#api-definition)
  - [unq-did-resolver (8003)](#unq-did-resolver-8003)
  - [unq-cert-tools (8004)](#unq-cert-tools-8004)
  - [unq-cert-email (8011)](#unq-cert-email-8011)
  - [unq-cert-issuer (8005)](#unq-cert-issuer-8005)
  - [unq-cert-verifier (8006)](#unq-cert-verifier-8006)
  - [unq-cert-auth (8010)](#unq-cert-auth-8010)
  - [unq-cert-microsite (8007)](#unq-cert-microsite-8007)
- [Diagramas de flujo de ejecución](#diagramas-de-flujo-de-ejecución)
  - [Unsigned Certificate](#unsigned-certificate)
  - [Issuer](#issuer)
  - [Revocation](#revocation)
  - [Verification](#verification)
- [Testing](#testing)
- [Stack tecnológico](#stack-tecnológico)
  - [Dependency freeze](#dependency-freeze)

---

## Introducción

**UNQ-Cert** es un sistema de emisión, verificación, gestión y **envío por email** de **credenciales académicas en blockchain** (Blockcerts v3) desarrollado por la Universidad Nacional de Quilmes. Permite generar certificados digitales firmados criptográficamente, anclarlos en redes Ethereum/BFA, revocarlos de ser necesario, y enviarlos por correo electrónico.

El stack corre 100% en Docker Compose y expone un microsite como punto de entrada HTTPS.

---

## Requerimientos

El sistema cubre el ciclo de vida completo de una credencial Blockcerts v3:

| Requerimiento | Descripción                                                              |
|---|--------------------------------------------------------------------------|
| **Emisión** | Generar certificados unsigned basados en templates + placeholders        |
| **Firma blockchain** | Firmar, anclar en blockchain (Ethereum / BFA), generar pruebas Merkle    |
| **Verificación** | Validar firma, cadena de anclaje, DID, estado de revocación, fechas      |
| **Revocación** | Marcar certificados como revocados mediante StatusList2021¹              |
| **Microsite** | Portal web SPA con panel de administración y explorador de transacciones |
| **DID:web** | Resolución de identidad descentralizada mediante did:web                 |
| **Autenticación** | Login JWT, roles admin/usuario, authentication request |
| **Envío de emails** | Cuentas SMTP múltiples, Fernet-encrypted, envío async por RabbitMQ |

> ¹ Declarar `credentialStatus` impone requisitos sobre la plantilla del certificado, el issuer profile y nginx, sin los cuales las herramientas Blockcerts rechazan el certificado — y uno de ellos deja el vínculo con la lista sin protección criptográfica. Ver [Requisitos de interoperabilidad](docs/status-list-2021.md#requisitos-de-interoperabilidad).

---

## Arquitectura

### Gráfico de conexiones

```
  Browser
     │
     ▼ (HTTPS :8007)
  ┌─────────────────────────────────────────────────────────┐
  │                    unq-cert-microsite                   │
  │  nginx:alpine (runtime) + React SPA (build stage)       │
  │                                                         │
  │  ┌─────────────────────────────────────┐                │
  │  │  auth_request /internal/auth/me     │──→ unq-cert-auth:8010 (HTTP)
  │  └─────────────────────────────────────┘    Valida cookie JWT
  │                                                         │
  │  ┌─────────────────────────────────────┐                │
  │  │  /v1/auth/*                         │──→ unq-cert-auth:8010
  │  ├─────────────────────────────────────┤                │
  │  │  /v1/email/*                        │──→ unq-cert-email:8011 (HTTP)
  │  ├─────────────────────────────────────┤                │
  │  │  /v1/templates                      │──→ unq-cert-tools:8004 (HTTPS)
  │  │  /v1/certificates/batch             │                │
  │  ├─────────────────────────────────────┤                │
  │  │  /v1/certificates/{id}/revoke       │──→ unq-cert-issuer:8005 (HTTPS)
  │  │  /v1/certificates/issued/*          │                │
  │  │  /v1/transactions/*                 │                │
  │  ├─────────────────────────────────────┤                │
  │  │  /v1/verify, /v1/verify-encoded     │──→ unq-cert-verifier:8006 (HTTPS)
  │  │  /v1/cert/{uid}                     │                │
  │  │  /static/*                          │                │
  │  ├─────────────────────────────────────┤                │
  │  │  /.well-known/did.json              │  Archivos locales (shared/did/)
  │  │  /issuer-profile.json               │                │
  │  └─────────────────────────────────────┘                │
  └─────────────────────────────────────────────────────────┘
           │                                        │
           ▼                                        ▼
  ┌─────────────────────────────────┐       ┌───────────────────┐
   │  RabbitMQ                       │       │  MySQL :3306      │
   │  :5672                          │       │  ┌────────────┐   │
   │                                 │       │  │ users      │   │
   │  unsigned_certificates          │       │  │ issued_    │   │
   │  unsigned_certificates_failed   │       │  │ certs      │   │
   │  email_send                     │       │  │ status_    │   │
   │  email_send_failed              │       │  │ lists      │   │
   │                                 │       │  │ email_     │   │
   │                                 │   ┌───│  │ sending_   │   │
   │                                 │   │   │  │ accounts   │   │
   └──────┬──────────────────────────┘   │   └───────────────────┘
          │             │                │
          │             ▼                ▼
          │   ┌──────────────────────────────────┐
          │   │        unq-cert-email            │
          │   │  CRUD cuentas SMTP               │
          │   │  Consumer async para envío       │
          │   └────────────────┬─────────────────┘
          │                    │
          ▼                    ▼
   ┌──────────────────────────────────────────┐
   │           unq-cert-issuer                │
  │  Pipeline: Canonicalize → Hash → Merkle  │
  │  → EnsureBalance → CreateTx → SignTx     │
  │  → Broadcast → WaitConfirm → Proofs      │
  │  → Attach → Save → PDF                   │
  └────────────────┬─────────────────────────┘
                   │
                   ▼
          Blockchain RPC (Ethereum / BFA)

  unq-cert-verifier ──→ unq-did-resolver:8080 (resolución DID)
                   ──→ blockchain RPC (fetch transaction)
                   ──→ unq-cert-issuer (status list)
```

### Tabla de servicios

| Servicio | Imagen/Puerto | Lenguaje | TLS | Descripción |
|---|---|---|---|---|
| `unq-cert-microsite` | build `:8007` | nginx + React SPA | ✅ Sí | Portal web, proxy inverso, auth_request |
| `unq-cert-auth` | build `:8010` (int) | Python FastAPI | ❌ No | Autenticación JWT, CRUD usuarios |
| `unq-cert-tools` | build `:8004` | Python FastAPI | ✅ Sí | Generación de certificados unsigned |
| `unq-cert-email` | build `:8011` | Python FastAPI | ❌ No | Gestión de cuentas SMTP, envío de emails async |
| `unq-cert-issuer` | build `:8005` | Python FastAPI | ✅ Sí | Firma blockchain, pipeline emisión |
| `unq-cert-verifier` | build `:8006` | Python FastAPI | ✅ Sí | Verificación en 15 pasos |
| `unq-did-resolver` | build `:8003` | Node Express | ✅ Sí | Resolución did:web |
| `unq-cert-mysql` | `mysql:8.0.36` `:3306` | — | ❌ No | Base de datos |
| `unq-cert-rabbitmq` | `rabbitmq:3-mgmt` `:5672`/`:15672` | — | ❌ No | Cola de mensajes |

> **Nota**: `unq-cert-auth` corre en HTTP plano intencionalmente. nginx termina TLS y se comunica con auth por la red interna de Docker.

### unq-cert-microsite

**Rol**: Punto de entrada HTTPS del sistema. Sirve el frontend React SPA y enruta requests a los servicios backend.

**Puerto**: 8007 (HTTPS)

**Arquitectura**:
- Build stage: `node:20-alpine` compila el SPA React
- Runtime: `nginx:alpine` con configuración de proxy inverso
- Terminación TLS con certificado propio en `shared/certs/`
- `auth_request` protege rutas administrativas contra `unq-cert-auth`

**Volúmenes**:
- `shared/certs:ro` — TLS certs
- `shared/did:/did-files:ro` — did.json + issuer-profile.json

**Autorización**: Las rutas privadas requieren cookie `unq_session` válida. Las rutas públicas (`/verify`, `/.well-known/*`, `/login`, `/v1/cert/*`) son accesibles sin autenticación.

### unq-cert-auth

**Rol**: Autenticación y autorización. Login JWT, sesión en cookie httponly, CRUD de usuarios.

**Puerto**: 8010 (HTTP — solo red interna, no expuesto)

**Arquitectura**:
- JWT HS256, 12h TTL, cookie `unq_session` (httponly, secure, samesite=lax)
- Payload: `sub` (user id), `username`, `is_admin`
- Primer usuario registrado es admin automático (si no hay usuarios en DB)
- Admin bootstrap CLI: `python -m unq_cert_auth.bootstrap_admin`

**Dependencias**: MySQL (`users` table auto-creada), config.yml

**Endpoints**: 8 rutas REST (`/health`, `/v1/auth/*`)

### unq-cert-tools

**Rol**: Generación de certificados unsigned. Carga templates del disco, reemplaza placeholders, valida contra schema Blockcerts v3.

**Puerto**: 8004 (HTTPS)

**Arquitectura**:
- Templates con placeholders `*|PLACEHOLDER|*` (formato cert-tools original)
- Deep copy + reemplazo recursivo
- Validación contra schema JSON Blockcerts v3
- Sincrónico: respuesta directa con certificado generado
- Asincrónico: genera y publica a RabbitMQ

**Dependencias**: RabbitMQ, templates/ (filesystem), schemas/ (filesystem)

> ⚠️ Antes de modificar la plantilla del certificado, la canonicalización o la identidad del emisor, ver [Qué cambios invalidan certificados ya emitidos](docs/cambios-y-certificados-emitidos.md): el hash queda anclado de forma inmutable y algunos cambios rompen lo ya emitido de forma retroactiva.

> 📖 Para entender la estructura completa de un certificado Blockcerts v3 — incluyendo versiones, `@context`, `proof`, `credentialStatus`, JSON Schema de validación, y el formato de `proofValue` — ver [`docs/blockcerts-document-structure.md`](docs/blockcerts-document-structure.md).

### unq-cert-email

**Rol**: Gestión de cuentas SMTP y envío de emails. CRUD de cuentas de envío con passwords Fernet-encrypted, consumidor async que envía emails via RabbitMQ.

**Puerto**: 8011 (HTTP — solo red interna, no expuesto)

**Arquitectura**:
- CRUD completo de cuentas SMTP (`email_sending_accounts` table): crear, listar, obtener, actualizar, eliminar, establecer por defecto
- Passwords encriptados con Fernet (derived key from `UNQ_AUTH_SECRET`)
- Fallback a primera cuenta cuando se elimina la default
- `POST /v1/email/send` publica a RabbitMQ (cola `email_send`) y retorna 202
- Consumer async con hasta 3 reintentos, fallo terminal si la cuenta referenciada se eliminó
- Sin defaults SMTP en config — toda la configuración vive en las cuentas de la DB
- No requiere `requirements.lock` (dependencias resueltas frescas)

**Dependencias**: MySQL (`email_sending_accounts` table), RabbitMQ (cola `email_send`)

**Endpoints**: 8 rutas REST (`/health`, `/v1/email/sending-accounts/*`, `/v1/email/send`)

### unq-cert-issuer

**Rol**: Pipeline de emisión blockchain. Toma certificados unsigned, los firma, ancla en blockchain, genera pruebas Merkle, persiste resultados, y gestiona revocación mediante StatusList2021.

**Puerto**: 8005 (HTTPS)

**Arquitectura**:
- Pipeline de **acciones secuenciales** con `PipelineContext` compartido
- Consumer async de RabbitMQ (procesa batches de 10 mensajes / 30s timeout)
- Inline MerkleTree (~100 LOC, SHA-256, basado en Tierion/pymerkletools)
- Proofs en formato CBOR + base58btc multibase

**Pipeline**:
```
Canonicalize (URDNA2015)
  → Hash (SHA-256)
    → BuildMerkleTree
      → EnsureBalance
        → CreateTx (self-send 0 ETH + merkle root)
          → SignTx
            → Broadcast
              → WaitConfirm
                → GenerateProofs
                  → AttachProofs
                    → PersistToDb
                      → SaveCertificates
                        → GeneratePdf (QR + diploma)
```

**Dependencias**: RabbitMQ, MySQL, blockchain RPC, wkhtmltopdf (PDF), shared/blockchain_certificates/

### unq-cert-rabbitmq

**Rol**: Cola de mensajes para comunicación asíncrona entre tools e issuer.

**Puerto**: 5672 (AMQP), 15672 (management UI)

**Arquitectura**:
- Cola `unsigned_certificates` para mensajes de entrada sin firmar
- Cola `unsigned_certificates_failed` para mensajes fallidos durante el procesamiento por parte de **unq-cert-issuer**

### unq-cert-verifier

**Rol**: Verificación de certificados Blockcerts v3 mediante la implementacion de un pipeline de pasos secuenciales.

**Puerto**: 8006 (HTTPS)

**Arquitectura**:
- Motor de verificación con **dependencias entre pasos**
- **NO short-circuit**: pasos con dependencias cumplidas corren incluso si pasos anteriores fallaron
- Pasos dependientes de un paso fallido se marcan `SKIP` (no `FAIL`)
- `SKIP` tiene dos orígenes y solo uno bloquea: si **un paso lo devuelve** (no aplica a este certificado) satisface a sus dependientes; si lo **genera el runner** por dependencias incumplidas, el paso no corrió y sigue bloqueando
- El veredicto es inválido únicamente ante un `FAIL`: un paso no aplicable no invalida el certificado
- UI HTML con Jinja2 (drag-and-drop + visualización paso a paso)
- No usa `web3.py` — usa `httpx` para JSON-RPC directo
- Soporta `publicKeyJwk` y `ecdsa-koblitz-pubkey` como formatos de clave

**15 pasos**:

| Paso | Depende de | Descripción |
|---|---|---|
| s01 Parse | — | Parsear certificado, validar proofPurpose |
| s02 Decode proof | s01 | Decodificar proofValue (CBOR + base58btc) |
| s03 Compute local hash | s01 | URDNA2015 + SHA-256 del documento sin proof |
| s04 Compare hashes | s02, s03 | Comparar hash local vs. decoded targetHash |
| s05 Verify Merkle proof | s02, s04 | Verificar Merkle Root con proof path |
| s06 Fetch transaction | s02 | Obtener transacción desde blockchain RPC |
| s07 Verify on-chain anchor | s05, s06 | Verificar que merkleRoot está en la tx |
| s08 Resolve DID | s01 | Resolver did:web via DID resolver |
| s09 Extract public key | s08 | Extraer publicKeyJwk del DID document |
| s10 Derive ETH address | s09 | Derivar dirección Ethereum desde public key |
| s11 Compare issuer address | s07, s10 | Comparar issuer address vs. tx from |
| s12 Check revocation | s08 | Si no hay `credentialStatus`, reporta `SKIP` (credencial no revocable). Si lo hay: descargar StatusList2021, validar firma, leer bit |
| s13 Check expiration | s01 | Validar expirationDate |
| s14 Verify validity start | s01 | Validar issuanceDate no es futura |
| s15 Verify VM validity | s08, s09 | Validar verificationMethod activo |

**Dependencias**: DID resolver, microsite (fetch certs), blockchain RPC

### unq-did-resolver

**Rol**: Resolución de identificadores descentralizados `did:web`. Convierte un DID en un documento DID JSON-LD.

**Puerto**: 8003 (HTTPS)

**Arquitectura**:
- Node.js Express, formato Universal Resolver API (`/1.0/identifiers/:did`)
- Lee config.yml (sección `did_resolver`) — YAML-first, sin fallbacks a env
- Validación de dominios permitidos via `allowed_domains`
- Remapeo de hosts via `host_remap` (útil para desarrollo con localhost)

**Dependencias**: config.yml, shared/certs/

---

## Instalación

### Requisitos

- **Docker** 24+ con Docker Compose v2
- **Git** (para clonar el repo)
- **Go** 1.23+ (solo para compilar el setup wizard desde fuente)
- **Clave privada Ethereum** para firmar transacciones
- **Conexión RPC** a red Ethereum/BFA (puede ser local, testnet o mainnet)
- **OpenSSL** (para generar certificados TLS self-signed si no existen)

### Configuración

#### Herramientas útiles

Antes de configurar el sistema, puede ser útil contar con estas herramientas Node.js en `tools/`:

```bash
cd tools
npm install
```

**publicKeyJwk.js** — Deriva el objeto JWK público desde una private key hex:

```bash
node publicKeyJwk.js --pk "$(cat ../shared/private/pk_issuer.txt)"
# Salida: { "kty": "EC", "crv": "K-256", "x": "…", "y": "…" }
```

**decodeProofValue.js** — Decodifica el proofValue de un certificado firmado (útil para debugging):

```bash
node decodeProofValue.js certificado.json
# Salida: CBOR decodificado con merkleRoot, targetHash, anchors, path
```

#### .env (secrets y variables de entorno)

El archivo `.env` contiene exclusivamente **valores secretos o de entorno local**. Se genera automáticamente con el wizard setup o puede crearse manualmente siguiendo `.env.sample`:

| Variable | Propósito | Ejemplo |
|---|---|---|
| `BLOCKCHAIN_RPC_ACCESS_TOKEN` | Token de acceso RPC (BFA) | `bfa_testnet_token_abc123` |
| `PRIVATE_KEY_HOST_PATH` | Path local al archivo de clave privada | `./shared/private/pk_issuer.txt` |
| `RABBITMQ_USER` | Usuario RabbitMQ | `unq` |
| `RABBITMQ_PASSWORD` | Password RabbitMQ | `unq_password` |
| `UNQ_AUTH_SECRET` | Secreto HMAC para JWT (min 32 caracteres) | `c4a1f2b3e5d67890...` |
| `MYSQL_ROOT_PASSWORD` | Password root MySQL | `root_password` |
| `MYSQL_DATABASE` | Nombre de base de datos | `unq_certificates` |
| `MYSQL_USER` | Usuario MySQL no-root | `unq` |
| `MYSQL_PASSWORD` | Password MySQL no-root | `unq_password` |
| `UNQ_EMAIL_RABBITMQ_USER` | Usuario RabbitMQ para email service (con rabbitmq.host en YAML) | `unq` |
| `UNQ_EMAIL_RABBITMQ_PASSWORD` | Password RabbitMQ para email service | `unq_password` |
| `UNQ_EMAIL_MYSQL_PASSWORD` | Password MySQL para email service | `unq_password` |

> **Solo valores secretos** van en `.env`. Configuración estructural (puertos, hosts, cadenas) va en `config.yml`.

#### config.yml (configuración estructural)

El archivo `config.yml` contiene configuración **no secreta** del sistema. Se monta como volumen read-only en todos los servicios. Se genera automáticamente con el wizard.

Secciones:

| Sección | Claves principales | Propósito |
|---|---|---|
| `blockchain` | `rpc_url`, `chain`, `chain_id`, `issuing_address`, `verification_method`, `rpc_headers[]` | Configuración de red blockchain |
| `tools` | `issuer_id` | DID del issuer usado en generación |
| `issuer` | `verifier_base_url`, `revocation_list_capacity`, `revocation_base_url` | Parámetros de emisión |
| `verifier` | `did_resolver_url`, `microsite_base_url`, `revocation_timeout_seconds`, `revocation_host_remap` | Parámetros de verificación |
| `did_resolver` | `port`, `cert_path`, `key_path`, `allowed_domains[]`, `host_remap[]`, `fetch_tls_reject_unauthorized` | Configuración del DID resolver |
| `auth` | `host`, `port` | Configuración del servicio de autenticación |
| `rabbitmq` | `queue` | Nombre de la cola de certificados |
| `mysql` | `host`, `port`, `db`, `user` | Configuración de MySQL (password por env) |

Los valores secretos dentro de `rpc_headers` usan `env:` en lugar de `value:` y se resuelven desde variables de entorno en tiempo de ejecución.

Ejemplo de `rpc_headers`:

```yaml
blockchain:
  rpc_headers:
    - name: X-Access-Token
      env: BLOCKCHAIN_RPC_ACCESS_TOKEN
```

> `rpc_headers` existe porque los nodos de **BFA** exigen un header de acceso. Para anclar en **Ethereum Sepolia** no es necesario: los proveedores públicos de RPC (Infura, Alchemy, PublicNode, etc.) no lo requieren, así que `rpc_headers` puede dejarse vacío.

#### Configuración para Ethereum Sepolia

Para probar el sistema anclando en Sepolia en lugar de BFA, la sección `blockchain` de `config.yml` queda así:

```yaml
blockchain:
  rpc_url: "https://sepolia.infura.io/v3/<project-id>"   # o Alchemy, PublicNode, etc.
  chain: "ethereum"              # solo descriptivo, no afecta la lógica
  chain_id: 11155111             # chain id de Sepolia
  issuing_address: "0x..."       # dirección asociada a la clave privada del issuer
  verification_method: "did:web:localhost:8007#key-1"   # debe coincidir con el dominio usado en el DID (ver más abajo)
  rpc_headers: []                # vacío: los proveedores públicos de Sepolia no piden header de acceso
```

El wizard (ver [Wizard setup](#wizard-setup)) ya propone estos mismos valores por defecto (`chain_id` sugerido `11155111`, placeholder de `rpc_url` con un ejemplo de Infura).

Se necesita además:
- Una **clave privada Ethereum** con fondos en Sepolia. Puede generarse con cualquier wallet (por ejemplo, `eth_account` de Python, MetaMask, o `openssl rand -hex 32` como clave cruda) y fondearse con un faucet público de Sepolia (por ejemplo, el de [Google Cloud](https://cloud.google.com/application/web3/faucet/ethereum/sepolia) o [Alchemy](https://www.alchemy.com/faucets/ethereum-sepolia)). El archivo que lee el issuer (`PRIVATE_KEY_HOST_PATH` en `.env`, por defecto `shared/private/pk_issuer.txt`) **tampoco se versiona ni lo genera el wizard**; se crea a mano con la clave en hexadecimal (con o sin prefijo `0x`), por ejemplo:

  ```bash
  mkdir -p shared/private
  echo "<clave-privada-en-hex>" > shared/private/pk_issuer.txt
  ```
- Una cuenta en un proveedor de RPC (Infura, Alchemy o similar) para obtener la URL de `rpc_url`. Los endpoints públicos sin cuenta (por ejemplo, los de PublicNode) también funcionan, con límites de uso más bajos.

#### Configuración DID

La identidad descentralizada del emisor se configura mediante dos archivos en `shared/did/` ([ver documento dedicado](docs/did-document-and-profile.md)):

**did.json** — Documento DID `did:web`. Define la clave pública del emisor y el endpoint del issuer profile. Se sirve en `https://<domain>/.well-known/did.json`:

```json
{
  "@context": [
    "https://www.w3.org/ns/did/v1",
    "https://w3id.org/security/suites/jws-2020/v1"
  ],
  "id": "did:web:localhost:8007",
  "verificationMethod": [{
    "id": "did:web:localhost:8007#key-1",
    "type": "JsonWebKey2020",
    "controller": "did:web:localhost:8007",
    "publicKeyJwk": {
      "kty": "EC",
      "crv": "K-256",
      "x": "…",
      "y": "…"
    }
  }],
  "authentication": ["did:web:localhost:8007#key-1"],
  "assertionMethod": ["did:web:localhost:8007#key-1"],
  "service": [
    {
      "id": "#issuer-profile",
      "type": "IssuerProfile",
      "serviceEndpoint": "https://localhost:8007/issuer-profile.json"
    }
  ]
}
```

**issuer-profile.json** — Perfil del emisor en formato OpenBadges/Blockcerts. Se sirve en `https://<domain>/issuer-profile.json`:

```json
{
  "@context": [
    "https://w3id.org/openbadges/v2",
    "https://w3id.org/blockcerts/v3"
  ],
  "type": "Profile",
  "id": "https://localhost:8007/issuer-profile.json",
  "name": "Universidad Nacional de Quilmes",
  "url": "https://localhost:8007",
  "email": "certs@unq.edu.ar",
  "image": "data:image/png;base64,…"
}
```

**Funcionamiento**:
1. El DID document se sirve en una URL controlada por el emisor (`did:web:localhost:8007` → `https://localhost:8007/.well-known/did.json`)
2. El verifier resuelve el DID via `unq-did-resolver`, obtiene el DID document
3. Del DID document extrae `verificationMethod` → `publicKeyJwk`
4. Deriva la dirección Ethereum desde esa clave
5. Compara contra el `from` de la transacción blockchain
6. El issuer profile se referencia desde el DID document y provee metadatos de la institución

Las templates (`did.json.template`, `issuer-profile.json.template`) usan placeholders `{{DID_DOMAIN}}`, `{{PUBLIC_KEY_X}}`, `{{PUBLIC_KEY_Y}}`, `{{ISSUER_NAME}}`, etc. El wizard setup los reemplaza automáticamente.

#### Certificados TLS

Los servicios montan `shared/certs/cert.pem` y `shared/certs/key.pem` como volumen de solo lectura (`./shared/certs:/certs:ro`). Estos archivos **no se versionan** y **el wizard no los genera**: hay que crearlos a mano antes de levantar los servicios por primera vez.

Para desarrollo o pruebas, un certificado self-signed alcanza:

```bash
mkdir -p shared/certs
openssl req -x509 -nodes -newkey rsa:2048 \
  -keyout shared/certs/key.pem \
  -out shared/certs/cert.pem \
  -days 365 \
  -subj "/CN=localhost"
```

Reemplazar `localhost` por el dominio público real (`PUBLIC_DOMAIN`) si se va a acceder desde otra máquina. Al ser self-signed, el navegador y las herramientas de línea de comandos (`curl`) van a advertir sobre el certificado no confiable; los ejemplos de este README usan `curl -k` para omitir esa verificación.

### Wizard setup

El proyecto incluye un asistente de configuración interactivo (TUI) compilado en Go con Bubble Tea:

```bash
# Compilar (requiere Go 1.23+)
./build-setup.sh

# Ejecutar
./setup
```

**Menú principal**:
1. **Full setup** (recomendado) — Configura todo el sistema paso a paso
2. Configurar identidad DID
3. Configurar red Ethereum/BFA
4. Configurar auth
5. Configurar MySQL
6. Configurar RabbitMQ
7. Configurar revocación
8. Salir

El wizard genera automáticamente:
- `config.yml` — desde `config.yml.template` con valores ingresados
- `.env` — desde `.env.template` con valores ingresados
- `shared/did/did.json` — desde `did.json.template`
- `shared/did/issuer-profile.json` — desde `issuer-profile.json.template`

**Validaciones incluidas**:
- Dirección ETH: formato `0x` + 40 caracteres hex
- Auth secret: mínimo 32 caracteres
- RPC headers YAML: verifica que su sintaxis sea válida antes de persistir la configuración

Para build multi-arquitectura (Docker):

```bash
./build-setup.sh --docker
```

### Levantar los servicios

Con `.env`, `config.yml`, los archivos DID (`shared/did/`), la clave privada (`shared/private/pk_issuer.txt`) y los certificados TLS (`shared/certs/`) ya en su lugar, se construyen y levantan todos los servicios con:

```bash
docker compose build
docker compose up -d
```

Verificar que los contenedores estén corriendo:

```bash
docker compose ps
```

Y que el issuer esté conectado a la red configurada (Sepolia o BFA):

```bash
curl -k https://localhost:8005/health
# → {"status": "ok", "chain_connected": true, "chain_id": 11155111}
```

Si `chain_connected` es `false`, revisar `rpc_url` en `config.yml` (ver [Configuración para Ethereum Sepolia](#configuración-para-ethereum-sepolia)).

A partir de acá, seguir con [Creación del usuario admin inicial](#creación-del-usuario-admin-inicial) para poder acceder al panel.

### Proxy HTTP inverso (producción)

Por defecto, el microsite expone HTTPS en el puerto `8007`. Esto significa que las URLs públicas del sistema (links de verificación, QR en PDFs, URLs de revocación, DIDs) incluyen el puerto en la URL, por ejemplo `https://dominio.com:8007/verify/...`.

Para tener URLs **sin puerto** (ej: `https://dominio.com/verify/...`), es necesario un proxy inverso externo que escuche en el puerto HTTPS estándar (443) y redirija el tráfico al microsite (8007).

La configuración del proxy depende del servidor web que uses. Debajo hay ejemplos funcionales para Apache y nginx.

#### Apache (mod_ssl + mod_proxy)

```apache
<VirtualHost *:80>
    ServerName microcredenciales.unq.edu.ar
    Redirect permanent / https://microcredenciales.unq.edu.ar/
</VirtualHost>

<VirtualHost *:443>
    ServerName microcredenciales.unq.edu.ar

    SSLEngine on
    SSLCertificateFile      /etc/ssl/certs/cert.pem
    SSLCertificateKeyFile   /etc/ssl/private/key.pem

    SSLProxyEngine on
    SSLProxyVerify none
    SSLProxyCheckPeerName off
    SSLProxyCheckPeerCN off
    SSLProxyCheckPeerExpire off

    ProxyPreserveHost On
    RequestHeader set X-Forwarded-Proto "https"
    RequestHeader set X-Forwarded-Port "443"

    ProxyPass        / https://127.0.0.1:8007/
    ProxyPassReverse / https://127.0.0.1:8007/
</VirtualHost>
```

> ⚠️ Apache requiere los módulos `mod_ssl`, `mod_proxy`, `mod_proxy_http`, y `mod_headers` habilitados. Activarlos con `a2enmod ssl proxy proxy_http headers` y reiniciar Apache.

#### nginx

```nginx
server {
    listen 443 ssl;
    server_name microcredenciales.unq.edu.ar;

    ssl_certificate     /etc/ssl/certs/cert.pem;
    ssl_certificate_key /etc/ssl/private/key.pem;

    location / {
        proxy_pass         https://127.0.0.1:8007;
        proxy_ssl_verify   off;
        proxy_set_header   Host $host;
        proxy_set_header   X-Forwarded-Proto https;
        proxy_set_header   X-Forwarded-Port 443;
    }
}

server {
    listen 80;
    server_name microcredenciales.unq.edu.ar;
    return 301 https://$host$request_uri;
}
```

#### Efecto en la configuración del sistema

Con el proxy funcionando, todas las URLs públicas pueden especificarse sin puerto en `config.yml`:

```yaml
issuer:
  verifier_base_url: "https://microcredenciales.unq.edu.ar/verify"
  revocation_base_url: "https://microcredenciales.unq.edu.ar/status/revocation"

did_resolver:
  allowed_domains:
    - "microcredenciales.unq.edu.ar"
```

Y los archivos DID deben usar `did:web` sin puerto:

```json
{
  "id": "did:web:microcredenciales.unq.edu.ar",
  "verificationMethod": [{
    "id": "did:web:microcredenciales.unq.edu.ar#key-1"
  }],
  "service": [{
    "id": "#issuer-profile",
    "type": "IssuerProfile",
    "serviceEndpoint": "https://microcredenciales.unq.edu.ar/issuer-profile.json"
  }]
}
```

#### Sin proxy inverso

Si no se configura un proxy externo, todas las URLs deben incluir el puerto `8007` explícitamente:

```yaml
issuer:
  verifier_base_url: "https://microcredenciales.unq.edu.ar:8007/verify"
```

```json
{
  "id": "did:web:microcredenciales.unq.edu.ar:8007"
}
```

El sistema funciona de ambas formas. La elección depende de si se dispone o no de un proxy inverso en el puerto 443.

### Creación del usuario admin inicial

El sistema de autenticación necesita al menos un usuario administrador para acceder al panel del microsite. Hay dos formas de crearlo:

#### Opción 1: Bootstrap CLI (recomendada)

El servicio `unq-cert-auth` incluye un script CLI que crea el admin inicial solicitando la contraseña de forma segura:

```bash
# Desde el host, con docker compose:
docker compose run --rm --build unq-cert-auth \
  python -m unq_cert_auth.bootstrap_admin --username admin
```

El script pedirá la contraseña de forma interactiva (oculta) y pedirá confirmación. También puede pasarse con `--password`:

```bash
docker compose run --rm --build unq-cert-auth \
  python -m unq_cert_auth.bootstrap_admin --username admin --password "MiPassSegura"
```

**Validaciones del script**:
- Username no vacío
- Password mínimo 8 caracteres
- Si el usuario ya existe, informa el rol actual y no hace cambios

#### Opción 2: Primer registro por API (sin auth)

Si no hay ningún usuario en la base de datos, el primer `POST /v1/auth/users` se crea automáticamente como administrador **sin requerir autenticación**:

```bash
curl -k -X POST https://localhost:8007/v1/auth/users \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "MiPassSegura"}'
```

> ⚠️ Esta opción solo funciona cuando la tabla `users` está vacía. Una vez creado el primer usuario, todos los siguientes requieren cookie de admin.

**Verificar que el admin funciona**:

```bash
# Login
curl -k -X POST https://localhost:8007/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "MiPassSegura"}' \
  -c cookies.txt

# Verificar que es admin
curl -k https://localhost:8007/v1/auth/me -b cookies.txt
# → {"id": 1, "username": "admin", "is_admin": true}
```

---

## Migraciones

El proyecto maneja migraciones en varios planos: esquema de base de datos, estructura de configuración, y estándares Blockcerts.

### Base de datos (issuer)

El issuer (`unq-cert-issuer`) usa un **sistema de migraciones progresivas** con tracking en tabla `schema_migrations`:

```sql
CREATE TABLE IF NOT EXISTS schema_migrations (
    version     VARCHAR(128) PRIMARY KEY,
    applied_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

Las migraciones se definen en `db/migrations.py` y se ejecutan en orden al iniciar el servicio. Cada migración tiene un nombre tipo `0001_issued_certificates` y solo se aplica si no existe en `schema_migrations`.

| Migración | Descripción |
|---|---|
| `0001_issued_certificates` | Crea tabla `issued_certificates` con columnas: id, body (JSON), merkle_root, tx_hash, chain_type, filename, created_at |
| `0002_revocation_status` | Crea tablas de revocación: `credential_status_catalog`, `status_lists`, `certificate_status_entries` con claves foráneas |
| `0003_revocation_certificate_id_nullable` | Hace `certificate_id` nullable en `certificate_status_entries` |

```python
# Extracto simplificado de db/migrations.py
def run_migrations(conn_factory):
    with conn_factory() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version FROM schema_migrations")
            applied = {row["version"] for row in cur.fetchall()}

            for version, statements in MIGRATIONS:
                if version in applied:
                    continue                # ya aplicada, skip
                for statement in statements:
                    cur.execute(statement)   # ejecuta DDL/DML
                cur.execute(
                    "INSERT INTO schema_migrations (version) VALUES (%s)",
                    (version,)
                )
        conn.commit()
```

> **Importante**: Las migraciones son acumulativas e inmutables. No se eliminan ni modifican migraciones ya aplicadas. Para cambios futuros se agrega una nueva entry en `MIGRATIONS`.

---

## API Definition

### unq-did-resolver (8003)

Resolución de identificadores descentralizados `did:web`.

| Método | Ruta | Acceso | Descripción |
|---|---|---|---|
| `GET` | `/` | 🔓 Público | Healthcheck: `"DID Web Resolver OK (HTTPS)"` |
| `GET` | `/1.0/identifiers/:did` | 🔓 Público | Resuelve `did:web` a DID document (formato Universal Resolver) |

### unq-cert-tools (8004)

Generación de certificados unsigned.

| Método | Ruta | Acceso | Descripción |
|---|---|---|---|
| `GET` | `/health` | 🔓 Público | Healthcheck |
| `GET` | `/v1/templates` | 🔒 Interno | Listar templates disponibles |
| `GET` | `/v1/templates/{name}` | 🔒 Interno | Obtener template por nombre |
| `POST` | `/v1/certificates/unsigned` | 🔒 Interno | Generar certificado unsigned (sync, respuesta directa) |
| `POST` | `/v1/certificates/batch` | 🔒 Interno | Generar + encolar a RabbitMQ (async) |

### unq-cert-email (8011)

Gestión de cuentas SMTP y envío de emails.

| Método | Ruta | Acceso | Descripción |
|--------|------|--------|-------------|
| `GET` | `/health` | 🔓 Público | Healthcheck |
| `GET` | `/v1/email/sending-accounts` | 🔒 Admin | Listar cuentas de envío |
| `POST` | `/v1/email/sending-accounts` | 🔒 Admin | Crear cuenta de envío |
| `GET` | `/v1/email/sending-accounts/{id}` | 🔒 Admin | Obtener cuenta por ID |
| `PUT` | `/v1/email/sending-accounts/{id}` | 🔒 Admin | Actualizar cuenta |
| `DELETE` | `/v1/email/sending-accounts/{id}` | 🔒 Admin | Eliminar cuenta |
| `POST` | `/v1/email/sending-accounts/{id}/default` | 🔒 Admin | Establecer como default |
| `POST` | `/v1/email/send` | 🔒 Admin | Encolar email para envío async |

### unq-cert-issuer (8005)

Firma blockchain y gestión de certificados emitidos.

| Método | Ruta | Acceso | Descripción |
|---|---|---|---|
| `GET` | `/health` | 🔓 Público | Healthcheck (incluye `chain_connected`, `chain_id`) |
| `POST` | `/v1/certificates/sign` | 🔒 Interno | Firmar y anclar certificados en blockchain |
| `POST` | `/v1/certificates/{certificate_id}/revoke` | 🔒 Interno | Revocar certificado emitido |
| `GET` | `/status/revocation/{list_number}` | 🔓 Público | Obtener StatusList2021Credential firmada |
| `GET` | `/v1/certificates/issued` | 🔒 Admin | Listar certificados emitidos (paginado, filtros) |
| `GET` | `/v1/transactions/{tx_hash}` | 🔓 Público | Detalle de transacción |
| `GET` | `/v1/certificates/issued/by-uid/{uid}` | 🔓 Público | Obtener certificado JSON por UUID |
| `GET` | `/v1/certificates/issued/{cert_id}/json` | 🔒 Admin | Descargar JSON del certificado |
| `GET` | `/v1/certificates/issued/{cert_id}/pdf` | 🔒 Admin | Descargar PDF del certificado |
| `GET` | `/v1/certificates/issued/{cert_id}/verify-url` | 🔒 Admin | Obtener URL de verificación |
| `POST` | `/v1/certificates/issued/{cert_id}/send-email` | 🔒 Admin | Enviar certificado por email |

### unq-cert-verifier (8006)

Verificación de certificados Blockcerts v3.

| Método | Ruta | Acceso | Descripción |
|---|---|---|---|
| `GET` | `/health` | 🔓 Público | Healthcheck |
| `GET` | `/` | 🔓 Público | UI principal (Jinja2 HTML, drag-and-drop) |
| `POST` | `/v1/verify` | 🔓 Público | Verificar certificado (JSON en body) |
| `POST` | `/v1/verify-encoded` | 🔓 Público | Verificar desde base64url+zlib comprimido |
| `GET` | `/v1/cert/{uid}` | 🔓 Público | Fetch de certificado por UUID (proxy al microsite) |

### unq-cert-auth (8010)

Autenticación y gestión de usuarios.

| Método | Ruta | Acceso | Descripción |
|---|---|---|---|
| `GET` | `/health` | 🔓 Público | Healthcheck |
| `POST` | `/v1/auth/login` | 🔓 Público | Login: username/password → setea cookie `unq_session` |
| `POST` | `/v1/auth/logout` | 🔓 Público | Logout: elimina cookie |
| `GET` | `/v1/auth/me` | 🔓 Público | Usuario actual (usado por nginx auth_request) |
| `GET` | `/v1/auth/users` | 🔒 Admin | Lista de usuarios |
| `POST` | `/v1/auth/users` | 🔒 Admin¹ | Crear usuario |
| `DELETE` | `/v1/auth/users/{user_id}` | 🔒 Admin | Eliminar usuario |
| `PATCH` | `/v1/auth/users/{user_id}/password` | 🔒 Self/Admin | Actualizar password |

> ¹ El primer usuario registrado (cuando no hay usuarios en DB) no requiere auth y se crea como admin automáticamente.

### unq-cert-microsite (8007)

El microsite NO expone endpoints propios. nginx actúa como proxy inverso y gateway de autenticación. Los accesos listados abajo son desde la perspectiva del Browser:

| Ruta | Proxy a | Auth |
|---|---|---|
| `/.well-known/did.json` | Archivo local (`/did-files/did.json`) | ❌ No |
| `/issuer-profile.json` | Archivo local (`/did-files/issuer-profile.json`) | ❌ No |
| `/v1/auth/*` | `unq-cert-auth:8010` | ❌ No |
| `/v1/email/*` | `unq-cert-email:8011` | ✅ Sí |
| `/v1/templates` | `unq-cert-tools:8004` | ✅ Sí |
| `/v1/certificates/batch` | `unq-cert-tools:8004` | ✅ Sí |
| `/v1/certificates/{id}/revoke` | `unq-cert-issuer:8005` | ✅ Sí |
| `/v1/certificates/issued` | `unq-cert-issuer:8005` | ✅ Sí |
| `/v1/certificates/issued/by-uid/{uid}` | `unq-cert-issuer:8005` | ❌ No |
| `/v1/transactions/{hash}` | `unq-cert-issuer:8005` | ❌ No |
| `/verify` | `unq-cert-verifier:8006` | ❌ No |
| `/v1/verify` | `unq-cert-verifier:8006` | ❌ No |
| `/v1/verify-encoded` | `unq-cert-verifier:8006` | ❌ No |
| `/v1/cert/{uid}` | `unq-cert-verifier:8006` | ❌ No |
| `/static/*` | `unq-cert-verifier:8006` | ❌ No |
| `/login` | SPA (`index.html`) | ❌ No |
| `/transactions/{hash}` | SPA (`index.html`) | ❌ No |
| `/` (SPA fallback) | `index.html` | ✅ Sí |

> **Leyenda**: 🔓 Público = accesible sin autenticación. 🔒 Interno = accesible solo desde la red interna de Docker. 🔒 Admin = requiere rol admin. 🔒 Self/Admin = admin o propio usuario.

Swagger de cada servicio Python disponible en `http://<service>:<port>/docs` (acceso interno).

---

## Diagramas de flujo de ejecución

### Unsigned Certificate

```
Browser / API Client
       │
       ▼
  POST /v1/certificates/unsigned  o  POST /v1/certificates/batch
       │
       ▼
  ┌─────────────────────────────────────────────────────────┐
  │                   unq-cert-tools                        │
  │                                                         │
  │  1. Recibe template_name + recipients (CSV o JSON)      │
  │  2. Carga template desde filesystem                     │
  │  3. Por cada recipient:                                 │
  │     a. Deep copy del template                           │
  │     b. Reemplazo recursivo de *|PLACEHOLDER|*           │
  │     c. Asigna id único (UUID)                           │
  │     d. Asigna issuer.id                                 │
  │     e. asigna issuanceDate                              │
  │  4. Valida cada certificado contra schema Blockcerts v3 │
  │                                                         │
  │  ┌─ Sync ─────────────────────┐  ┌─ Async ───────────┐ │
  │  │  Retorna array de certs    │  │  Publica cada cert │ │
  │  │  en response body          │  │  a RabbitMQ        │ │
  │  └────────────────────────────┘  │  Retorna {id,      │ │
  │                                  │  queued: true}     │ │
  │                                  └────────────────────┘ │
  └─────────────────────────────────────────────────────────┘
```

**Output**: Certificado Blockcerts v3 sin proof, listo para firmar.

### Issuer

```
  RabbitMQ (cola: unsigned_certificates)
       │
       ▼
  ┌──────────────────────────────────────────────────────────┐
  │  unq-cert-issuer (consumer async, batch 10 / 30s)        │
  │                                                          │
  │  Pipeline por certificado:                               │
  │                                                          │
  │  1. Canonicalize: URDNA2015 del documento sin proof      │
  │  2. Hash: SHA-256 del N-Quads canonicalizado             │
  │  3. BuildMerkleTree: SHA-256 del batch completo          │
  │  4. EnsureBalance: saldo suficiente en issuing address   │
  │  5. CreateTx: transacción self-send 0 ETH + merkle root  │
  │  6. SignTx: firma con private key del issuer             │
  │  7. Broadcast: envía tx a blockchain RPC                 │
  │  8. WaitConfirm: espera confirmación (polling)           │
  │  9. GenerateProofs: CBOR con integer keys → base58btc    │
  │     {0: merkleRoot, 1: targetHash, 2: anchors, 3: path} │
  │  10. AttachProofs: inserta proof en cada certificado     │
  │  11. PersistToDb: INSERT en issued_certificates          │
  │  12. SaveCertificates: JSON a shared/blockchain_certs/   │
  │  13. GeneratePdf: QR + diploma visual                    │
  │                                                          │
  │  Si falla → publica a cola _failed, ack original         │
  └──────────────────────────────────────────────────────────┘
       │
       ▼
  Blockchain (tx on-chain) + shared/blockchain_certificates/ + MySQL
```

**Output**: Certificado firmado con `proof.proofValue`, `credentialStatus` (StatusList2021Entry), y PDF.

### Revocation

```
  Admin → POST /v1/certificates/{cert_id}/revoke
       │
       ▼
  ┌─────────────────────────────────────────────────────────┐
  │               unq-cert-issuer                           │
  │                                                         │
  │  1. Busca certificado por id en MySQL                   │
  │  2. Obtiene statusListIndex del certificado             │
  │  3. Marca bit en MySQL (UPDATE status_lists SET ...)    │
  │     Usa SELECT FOR UPDATE para concurrencia             │
  │  4. Retorna 204 No Content                              │
  │                                                         │
  │  La StatusList2021Credential se regenera bajo demanda:  │
  │                                                         │
  │  GET /status/revocation/{list_number}                   │
  │    → Lee bitset desde MySQL                             │
  │    → Construye StatusList2021Credential                 │
  │    → Firma con DataIntegrityProof (DID + DI)            │
  │    → Retorna credential firmada                         │
  └─────────────────────────────────────────────────────────┘
       │
       ▼
  MySQL (status_lists actualizada) + StatusList2021Credential firmada

  Verifier (s12):
    → Descarga status list desde URL en credentialStatus
    → Valida firma DI de la status list
    → Decodifica bitset (base64url)
    → Lee bit en statusListIndex
    → Si bit=1 → REVOKED

> 📖 Para entender el estándar StatusList2021, el formato del bitmap, la firma ECDSA con `ethereum-personal-sign-2023`, y el flujo completo de revocación, ver [`docs/status-list-2021.md`](docs/status-list-2021.md).
```

### Verification

```
  Browser → upload cert JSON (drag-and-drop) o uid parameter
       │
       ▼
  ┌─────────────────────────────────────────────────────────────┐
  │                 unq-cert-verifier                           │
  │                                                             │
  │  VerificationRunner con 15 pasos y dependencias:            │
  │                                                             │
  │  ┌───────┐                                                  │
  │  │ s01   │ ← Parse certificate                              │
  │  │ PARSE │    (proofPurpose, @context, format check)        │
  │  └───┬───┘                                                  │
  │      │                                                      │
  │      ├──────────────────┬──────────────────────┐            │
  │      ▼                  ▼                      ▼            │
  │  ┌───────┐         ┌───────┐             ┌───────┐         │
  │  │ s02   │         │ s08   │             │ s13   │         │
  │  │DECODE │         │RESOLVE│             │EXPIR. │         │
  │  │ proof │         │ DID   │             │CHECK  │         │
  │  └───┬───┘         └───┬───┘             └───────┘         │
  │      │                 │                                     │
  │      ▼                 ├──────────┐      ┌───────┐          │
  │  ┌───────┐             ▼          ▼      │ s14   │          │
  │  │ s03   │         ┌───────┐ ┌───────┐   │VALID. │          │
  │  │COMPUTE│         │ s09   │ │ s12   │   │START  │          │
  │  │HASH   │         │EXTRACT│ │REVOC. │   └───────┘          │
  │  └───┬───┘         │PUBKEY │ └───────┘                      │
  │      │             └───┬───┘                                 │
  │      ▼                 ▼                                     │
  │  ┌───────┐         ┌───────┐                                │
  │  │ s04   │         │ s10   │                                │
  │  │COMPARE│         │DERIVE │                                │
  │  │HASHES │         │ADDRESS│                                │
  │  └───┬───┘         └───┬───┘                                │
  │      │                 │                                     │
  │      ▼                 │                                     │
  │  ┌───────┐             │                                     │
  │  │ s05   │             │                                     │
  │  │MERKLE │             │                                     │
  │  │PROOF  │             │                                     │
  │  └───┬───┘             │                                     │
  │      │                 │                                     │
  │      ▼                 │                                     │
  │  ┌───────┐             │                                     │
  │  │ s06   │             │                                     │
  │  │FETCH  │             │                                     │
  │  │TX     │             │                                     │
  │  └───┬───┘             │                                     │
  │      │                 │                                     │
  │      ▼                 ▼                                     │
  │  ┌───────┐         ┌───────┐                                │
  │  │ s07   │         │ s11   │                                │
  │  │ON-    │         │COMPARE│                                │
  │  │CHAIN  │         │ADDRESS│                                │
  │  └───────┘         └───┬───┘                                │
  │                        │                                     │
  │                        ▼                                     │
  │                    ┌───────┐                                 │
  │                    │ s15   │                                 │
  │                    │VM     │                                 │
  │                    │VALID. │                                 │
  │                    └───────┘                                 │
  │                                                              │
  │  Resultado: Dict[step_id, StepResult]                        │
  │  - StepStatus: PASS / FAIL / SKIP                            │
  │  - SKIP solo si dependencia FAIL                             │
  │  - Todos los pasos posibles corren (no short-circuit)        │
  └──────────────────────────────────────────────────────────────┘
       │
       ▼
  UI HTML con 15 steps visualizados (verde/rojo/gris) + diploma view
```

---

## Testing

| Servicio | Tests | Comando |
|---|---|---|
| `unq-cert-tools` | 36 tests (4 archivos) | `docker run --rm -v "$PWD/unq-cert-tools:/app" -w /app python:3.11-slim bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"` |
| `unq-cert-email` | 22 tests (6 archivos) | `docker run --rm -v "$PWD/unq-cert-email:/app" -w /app python:3.11-slim bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"` |
| `unq-cert-issuer` | 79 tests (19 archivos) | `docker run --rm -v "$PWD/unq-cert-issuer:/app" -w /app python:3.11-slim bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"` |
| `unq-cert-verifier` | 49 tests (4 archivos) | `docker run --rm -v "$PWD/unq-cert-verifier:/app" -w /app python:3.11-slim bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"` |
| `unq-cert-auth` | 35 tests (2 archivos) | `docker run --rm -v "$PWD/unq-cert-auth:/app" -w /app python:3.11-slim bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"` |
| `unq-did-resolver` | Sin tests formales | `node --check src/index.js` |
| `scripts/setup` | Tests Go | `go test ./scripts/setup/...` |

Detalle por servicio:

**unq-cert-auth** — Mock DB con `FakeCursor`/`FakeConn`, no necesita MySQL:
- Config (YAML + env): 4 tests
- JWT (issue, decode, expired, malformed): 5 tests
- Guards (`require_auth`, `require_admin`): 3 tests
- Login/Logout: 4 tests
- `/v1/auth/me`: 3 tests
- User CRUD: 16 tests

**unq-cert-email** — Mock DB con make_mock_conn, mock publisher y smtplib mockeado (no necesita MySQL ni SMTP real):
- Config (env, YAML): 1 test
- Crypto (encrypt/decrypt, different-key): 2 tests
- DB (CRUD, default fallback, delete sin replacement): 5 tests
- Mailer (plain text, attachment): 2 tests
- Routes (cuentas CRUD, send con/without ID, 503 sin cuentas): 9 tests
- Consumer (envío con cuenta seleccionada, default fallback, cuenta eliminada → failed): 3 tests

**unq-cert-tools**:
- Test API (routes, validación, batch)
- Test builder (deep copy, placeholder replacement)
- Test template engine (carga, parseo)
- Test validator (schema Blockcerts v3)

**unq-cert-issuer**:
- Test pipeline completo
- Test acciones individuales
- Test consumer RabbitMQ
- Test MerkleTree
- Test revocation status list
- Test config

**unq-cert-verifier**:
- Test 15 pasos individuales
- Test proof decoder
- Test config
- Test verifier runner (dependencias, skip)

---

## Stack tecnológico

### Python (servicios principales)

| Componente | Tecnología | Versión |
|---|---|---|
| Lenguaje | Python | 3.11+ |
| Framework web | FastAPI | 0.115+ |
| ASGI Server | uvicorn | — |
| Validation | Pydantic v2 | 2.x |
| Config | pydantic-settings + PyYAML | — |
| DB (issuer, auth) | pymysql | — |
| Blockchain | web3.py (issuer) / httpx (verifier) | 7.x |
| Async messaging | aio-pika (RabbitMQ) | — |
| Serde | cbor2, base58 | — |
| RDF canonicalization | pyld (URDNA2015) | — |
| Hashing | eth-hash[pycryptodome], cryptography | — |
| Auth | PyJWT, passlib[bcrypt], bcrypt | — |
| PDF | wkhtmltopdf (sistema) + qrcode[pil] | — |
| Testing | pytest, pytest-asyncio, httpx | — |

### Node.js

| Componente | Tecnología | Versión |
|---|---|---|
| DID resolver | Express | 4.19+ |
| Config | js-yaml | 4.1+ |
| Tools | Node.js | 18 |
| Tools deps | elliptic, bs58, cbor, yargs | — |

### Infraestructura

| Componente | Tecnología |
|---|---|
| Contenedores | Docker + Docker Compose v2 |
| Base image Python | `python:3.11-slim-bookworm` |
| Base image Node | `node:18-alpine` |
| Base image nginx | `nginx:alpine` |
| Base image Go (setup) | `golang:1.23-alpine` |
| Message broker | RabbitMQ 3 (management) |
| Database | MySQL 8.0.36 |
| Frontend | React SPA (build-time Node 20) |
| TLS | Self-signed certs en `shared/certs/` |
| TUI Setup | Bubble Tea (Go) |

### Dependency freeze

Los servicios Python declaran dependencias en `pyproject.toml` y congelan en `requirements.lock` (issuer, tools, verifier) o resuelven frescas (auth).

Para generar/actualizar un lock:

```bash
cd <service>
pip-compile pyproject.toml -o requirements.lock
```

Para instalar desde lock (producción):

```bash
pip install -r requirements.lock
```

Para desarrollo:

```bash
pip install -e '.[dev]'
```
