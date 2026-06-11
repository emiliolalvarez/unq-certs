# DID Document e Issuer Profile

> Relación entre el documento DID (`did.json`), el perfil del emisor (`issuer-profile.json`), cómo se sirven, cómo se resuelven, y cómo los consume el verifier.

---

## Índice

- [¿Qué es un DID Document?](#qué-es-un-did-document)
- [¿Qué es un Issuer Profile?](#qué-es-un-issuer-profile)
- [Relación entre ambos archivos](#relación-entre-ambos-archivos)
- [Cómo se sirven](#cómo-se-sirven)
- [Cómo se resuelven (flujo completo)](#cómo-se-resuelven-flujo-completo)
  - [1. Parse del certificado (s01)](#1-parse-del-certificado-s01)
  - [2. Resolución del DID (s08)](#2-resolución-del-did-s08)
  - [3. Extracción de la clave pública (s09)](#3-extracción-de-la-clave-pública-s09)
  - [4. Validación del verificationMethod (s15)](#4-validación-del-verificationmethod-s15)
- [Estructura del DID Document](#estructura-del-did-document)
  - [Campos principales](#campos-principales)
  - [Public Key JWK](#public-key-jwk)
- [Estructura del Issuer Profile](#estructura-del-issuer-profile)
- [Templates del wizard](#templates-del-wizard)
- [Ejemplo end-to-end](#ejemplo-end-to-end)
- [Host remap en Docker](#host-remap-en-docker)
- [Domain allowlist](#domain-allowlist)

---

## ¿Qué es un DID Document?

Un **DID Document** es un documento JSON-LD que describe un Identificador Descentralizado (DID). Define **quién controla la identidad**, **qué claves públicas están asociadas**, y **cómo se puede verificar una firma** emitida por ese DID.

Es el pilar de la verificación en Blockcerts: cuando un certificado dice "lo emitió `did:web:localhost:8007`", el DID document es la prueba de que esa identidad existe y tiene la clave pública con la que se puede verificar la firma.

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
  "service": [{
    "id": "#issuer-profile",
    "type": "IssuerProfile",
    "serviceEndpoint": "https://localhost:8007/issuer-profile.json"
  }]
}
```

## ¿Qué es un Issuer Profile?

Un **Issuer Profile** es un documento JSON-LD en formato OpenBadges/Blockcerts que describe a la **institución emisora**: su nombre, sitio web, contacto y logo. No interviene en la validación criptográfica, pero es esencial para la **visualización y la experiencia de usuario** — el verifier lo muestra al lado del resultado de verificación para que el usuario vea quién emitió el certificado.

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

## Relación entre ambos archivos

La relación es de **referencia jerárquica**: el DID document es el punto de entrada y contiene un `service` que apunta al issuer profile.

```
DID Document (did:web:localhost:8007)
│
├─ verificationMethod → [clave pública EC K-256]
│    Usado para verificar la firma on-chain (s09, s10, s11)
│
├─ assertionMethod → [referencia a verificationMethod]
│    Confirma que esta clave está autorizada para firmar (s15)
│
└─ service → IssuerProfile
     │
     └─ issuer-profile.json
          Información de la institución (solo display, no criptográfico)
```

| Aspecto | DID Document | Issuer Profile |
|---|---|---|
| **Propósito** | Identidad descentralizada + clave pública | Datos de la institución |
| **Uso en verificación** | Crítico (s08, s09, s10, s11, s15) | Decorativo / display |
| **Formato** | W3C DID Core | OpenBadges 2.0 + Blockcerts v3 |
| **Firmado** | No (se sirve estático) | No |
| **Inmutable** | Sí (cambiar la clave invalida certificados anteriores) | No (solo metadatos) |
| **Endpoint** | `/.well-known/did.json` | `/issuer-profile.json` |

> ⚠️ El DID document **sí importa para la seguridad**: cambiar la clave pública en `verificationMethod` haría que certificados emitidos con la clave anterior no se puedan verificar. El issuer profile, al ser solo metadatos visuales, puede cambiarse libremente.

## Cómo se sirven

Ambos archivos se almacenan en `shared/did/` y se montan como volumen read-only en `unq-cert-microsite`:

```yaml
# docker-compose.yml
volumes:
  - ./shared/did:/did-files:ro
```

El microsite (nginx) los sirve en rutas fijas:

| Archivo | Ruta servida | Propósito |
|---|---|---|
| `shared/did/did.json` | `https://<domain>/.well-known/did.json` | Resolución DID:web |
| `shared/did/issuer-profile.json` | `https://<domain>/issuer-profile.json` | Perfil del emisor |

La ruta `/.well-known/did.json` es **obligatoria según el estándar DID:web**. El verifier y el DID resolver construyen esta URL automáticamente a partir del DID.

## Cómo se resuelven (flujo completo)

### 1. Parse del certificado (s01)

El verifier extrae `proof.verificationMethod` del certificado:

```json
"verificationMethod": "did:web:localhost:8007#key-1"
```

De aquí se obtiene:
- **DID**: `did:web:localhost:8007` (parte anterior al `#`)
- **Key fragment**: `key-1` (parte posterior al `#`)

### 2. Resolución del DID (s08)

El paso `s08_resolve_did.py` ejecuta:

```
did:web:localhost:8007#key-1
    │
    ▼ (extraer DID)
did:web:localhost:8007
    │
    ▼ (via unq-did-resolver)
GET /1.0/identifiers/did:web:localhost%3A8007
    │
    ▼
DID Document (JSON)
```

El **DID resolver** (`unq-did-resolver`) convierte el DID a URL según el método `did:web`:

```
did:web:localhost:8007
    ↓ (regla did:web)
https://localhost:8007/.well-known/did.json
```

Hace un fetch HTTPS a esa URL, obtiene el DID document, y lo retorna en formato Universal Resolver:

```json
{
  "@context": "https://w3id.org/did-resolution/v1",
  "didResolutionMetadata": {
    "contentType": "application/did+ld+json"
  },
  "didDocument": { ... },
  "didDocumentMetadata": {}
}
```

**Además**, el paso s08 busca el `service` de tipo `IssuerProfile` en el DID document y, si existe, hace un fetch adicional al `serviceEndpoint` para obtener el issuer profile:

```python
for svc in doc.get("service", []):
    if svc.get("type") == "IssuerProfile":
        profile_url = svc.get("serviceEndpoint")
        resp = await ctx.http_client.get(profile_url)
        ctx.issuer_profile = resp.json()
```

Si el issuer profile no está disponible, el paso **no falla** — es solo para display.

### 3. Extracción de la clave pública (s09)

El paso `s09_extract_public_key.py` busca en `didDocument.verificationMethod[]` la entrada cuyo `id` coincida con `proof.verificationMethod`:

```
proof.verificationMethod = "did:web:localhost:8007#key-1"

didDocument.verificationMethod[]:
  [{ id: "did:web:localhost:8007#key-1", publicKeyJwk: {...} }]
    │
    ▼ (match por id completo o fragmento)
publicKeyJwk → ctx.public_key_jwk
```

Si el verification method tiene `publicKeyJwk`, se guarda para el paso s10 (derivar dirección Ethereum). Si tiene formato `ecdsa-koblitz-pubkey`, también se soporta.

### 4. Validación del verificationMethod (s15)

El paso `s15_ensure_vm_validity.py` verifica que el verification method esté en la lista `assertionMethod` del DID document:

```
didDocument.assertionMethod = ["did:web:localhost:8007#key-1"]

proof.verificationMethod = "did:web:localhost:8007#key-1"

¿Está en assertionMethod? → Sí → PASS
```

Esto garantiza que el issuer **autorizó explícitamente** esa clave para firmar credentials. Si una clave está en `verificationMethod[]` pero no en `assertionMethod[]`, no puede usarse para emitir certificados.

## Estructura del DID Document

### Campos principales

| Campo | Descripción | Requerido |
|---|---|---|
| `@context` | Contextos JSON-LD (`did/v1`, `jws-2020/v1`) | ✅ |
| `id` | El DID (ej: `did:web:localhost:8007`) | ✅ |
| `verificationMethod[]` | Lista de claves públicas asociadas al DID | ✅ |
| `authentication[]` | Claves autorizadas para autenticación | Recomendado |
| `assertionMethod[]` | Claves autorizadas para firmar credentials | ✅ (para Blockcerts) |
| `service[]` | Servicios asociados (ej: issuer profile) | Opcional |

### Public Key JWK

Cada `verificationMethod` contiene la clave pública en formato JWK (JSON Web Key):

```json
{
  "id": "did:web:localhost:8007#key-1",
  "type": "JsonWebKey2020",
  "controller": "did:web:localhost:8007",
  "publicKeyJwk": {
    "kty": "EC",          // Algorithm: Elliptic Curve
    "crv": "K-256",       // Curve: secp256k1 (K-256 es el nombre en JWK)
    "x": "qJYQiJCKZa5f...",  // Coordenada X (base64url)
    "y": "x_m50dybtkub..."    // Coordenada Y (base64url)
  }
}
```

> **Nota sobre la curva**: `K-256` es el nombre JWK para `secp256k1`, la misma curva de Ethereum. En otros contextos puede aparecer como `secp256k1`, `P-256K`, o `K256`. El verifier las maneja a todas.

Para generar el JWK desde una private key hex, se usa la herramienta en `tools/publicKeyJwk.js`:

```bash
node tools/publicKeyJwk.js --pk "$(cat shared/private/pk_issuer.txt)"
```

## Estructura del Issuer Profile

| Campo | Descripción | Requerido |
|---|---|---|
| `@context` | Contextos JSON-LD (`openbadges/v2`, `blockcerts/v3`) | ✅ |
| `type` | `Profile` | ✅ |
| `id` | URL del issuer profile (ej: `https://localhost:8007/issuer-profile.json`) | ✅ |
| `name` | Nombre de la institución | ✅ |
| `url` | Sitio web | Recomendado |
| `email` | Contacto | Recomendado |
| `image` | Logo en base64 (data URI) | Recomendado |

El campo `image` usa una imagen codificada en base64 como data URI:

```json
"image": "data:image/png;base64,iVBORw0KGgoAAA..."
```

Esto evita dependencias de archivos externos y garantiza que el logo se muestre incluso si el servidor no tiene acceso a internet.

## Templates del wizard

El setup wizard genera ambos archivos desde templates con placeholders `{{...}}`:

**`did.json.template`** → `shared/did/did.json`:

| Placeholder | Significado |
|---|---|
| `{{DID_DOMAIN}}` | Dominio del DID:web (ej: `localhost:8007`) |
| `{{PUBLIC_KEY_X}}` | Coordenada X de la clave pública (base64url) |
| `{{PUBLIC_KEY_Y}}` | Coordenada Y de la clave pública (base64url) |

**`issuer-profile.json.template`** → `shared/did/issuer-profile.json`:

| Placeholder | Significado |
|---|---|
| `{{DID_DOMAIN}}` | Dominio (para construir la URL del profile) |
| `{{ISSUER_NAME}}` | Nombre de la institución |
| `{{ISSUER_EMAIL}}` | Email de contacto |
| `{{ISSUER_IMAGE}}` | Logo en base64 (data URI) |

La herramienta `tools/publicKeyJwk.js` genera las coordenadas `x` e `y` desde la private key. El wizard las solicita durante el "Full setup" o "Configurar identidad DID".

## Ejemplo end-to-end

```
Certificado Blockcerts v3
├─ issuer: "did:web:localhost:8007"
├─ proof.verificationMethod: "did:web:localhost:8007#key-1"
│
▼ (s08) Resolver DID
GET https://localhost:8007/.well-known/did.json
│
▼ DID Document
{
  verificationMethod: [{ id: "#key-1", publicKeyJwk: { kty: "EC", crv: "K-256", x: "...", y: "..." } }],
  assertionMethod: ["#key-1"],
  service: [{ type: "IssuerProfile", serviceEndpoint: "https://localhost:8007/issuer-profile.json" }]
}
│
├─ ▼ (s09) Extract public key → publicKeyJwk
│  ▼ (s10) Derive ETH address → 0xAbc...
│  ▼ (s11) Compare with tx.from → match?
│
├─ ▼ (s15) Verify verification method in assertionMethod → PASS
│
└─ ▼ (s08, non-critical) Fetch Issuer Profile
   GET https://localhost:8007/issuer-profile.json
   {
     name: "Universidad Nacional de Quilmes",
     url: "https://localhost:8007",
     email: "certs@unq.edu.ar",
     image: "data:image/png;base64,..."
   }
   → Muestra en la UI del verifier
```

## Host remap en Docker

Cuando el verifier corre dentro de Docker, `localhost:8007` se refiere al contenedor del verifier, NO al microsite. Para resolver esto, `unq-did-resolver` aplica **host remap**: reescribe el host antes de hacer el fetch.

En `config.yml`:

```yaml
did_resolver:
  host_remap:
    - from: "localhost:8007"
      to: "unq-cert-microsite:8007"
```

Cuando el resolver recibe `did:web:localhost:8007`:
1. Traduce a URL: `https://localhost:8007/.well-known/did.json`
2. Detecta `localhost:8007` en `host_remap`
3. Reemplaza por `unq-cert-microsite:8007`
4. Fetch a `https://unq-cert-microsite:8007/.well-known/did.json`

El verifier también aplica su propio `revocation_host_remap` en `config.yml` para las URLs de status list. Ambos remaps son independientes y se configuran por separado.

## Domain allowlist

`unq-did-resolver` puede limitar qué DIDs resuelve mediante `allowed_domains`:

```yaml
did_resolver:
  allowed_domains:
    - "microcredenciales.unq.edu.ar"
    - "localhost:8007"
```

Si la lista está vacía, el resolver acepta cualquier DID (open resolver). En producción se recomienda restringir al dominio institucional.
