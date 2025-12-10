# Cert Tools UNQ dockerization

## Requerimientos

### Docker y docker-compose

Instalar docker y docker-compose siguiendo las instrucciones de la documentación oficial.

### Address pública de la cuenta que se usará para emitir los certificados

Obtener la dirección publica de la cuenta que se usará para emitir los certificados.

Por ejemplo `0x8f64f436d9c0806a7662df1541a47e5ff3e36923`

### Clave privada de la cuenta que se usará para emitir los certificados

Crear un archivo con la clave privada de la cuenta que se usará para emitir los certificados.

Por ejemplo `/home/emilio/.certissuer/pk_issuer.txt`

### Clave pública (issuer) JWK

Obtener la clave pública JWK de la cuenta que se usará para emitir los certificados.

Por ejemplo `node tools/publicKeyJwk.js <privateKeyHex>`  o `cat ~/.certissuer/pk_issuer.txt | xargs node publicKeyJwk.js`

### Clave pública (issuer) hex (en caso de no utilizar una clave JWK)

Obtener la clave pública hex de la cuenta que se usará para emitir los certificados.

Por ejemplo `node tools/publicKeyHex.js <privateKeyHex>` o `cat ~/.certissuer/pk_issuer.txt | xargs node publicKeyHex.js` (si queremos leer la clave privada desde un archivo).

### Sepolia infura API key
Registrarse en https://developer.metamask.io/ y obtener una API key para la red Sepolia.

### Etherscan API key
Registrarse en https://etherscan.io/ y obtener una API key.

Una vez obtenidas las API keys y la clave privada, agregarlas al archivo .env por ejemplo:

```bash
SEPOLIA_RPC_URL="https://sepolia.infura.io/v3/69c54f6a69174135bdd2e522d13d3eef"
ETHERSCAN_API_KEY="UIE4KAQURVWRPVH3IP1181W7NN1YBXZ2DI"
PRIVATE_KEY_PATH="/home/emilio/.certissuer/pk_issuer.txt"
```
### Perfil público para el emisor

Necesitamos configurar un perfil público para el emisor y publicarlo en un servidor web para que pueda ser accedido por la aplicación.

Se deberá servir en el raiz del domino.

El perfil público debe tener el siguiente formato:

```json
{
  "@context": [
    "https://w3id.org/openbadges/v2",
    "https://w3id.org/blockcerts/v3"
  ],
  "type": "Profile",
  "id": "https://emiliolalvarez.github.io/issuer-blockcerts.json",
  "name": "Universidad Nacional de Quilmes (pruebas)",
  "url": "https://emiliolalvarez.github.io",
  "email": "emiliolalvarez@gmail.com",
  "publicKey": [
    {
      "id": "ecdsa-koblitz-pubkey:0x8f64f436d9c0806a7662df1541a47e5ff3e36923",
      "created": "2025-11-28T00:00:00Z"
    }
  ]
}
```

Los datos mas relevantes son:

`id`: URL del perfil público.
`url`: URL del emisor.
`publicKey`: El atributo id contendrá la clave pública del emisor, por ej `ecdsa-koblitz-pubkey:0x8f64f436d9c0806a7662df1541a47e5ff3e36923` donde **0x8f64f436d9c0806a7662df1541a47e5ff3e36923** es la dirección publica de la cuenta que se usará para emitir los certificados.

### DID Web document

Este documento contendrá toda la información referente a las claves utlizadas para los mecanismos de 
verificación, autenticación, etc

Se deberá servir en la carpeta `example.com/.well-known/did.json`.

```json
{
  "@context": [
    "https://www.w3.org/ns/did/v1",
    "https://w3id.org/security/suites/jws-2020/v1"
  ],
  "id": "did:web:emiliolalvarez.github.io",
  "verificationMethod": [
    {
      "id": "did:web:emiliolalvarez.github.io#key-1",
      "type": "JsonWebKey2020",
      "controller": "did:web:emiliolalvarez.github.io",
      "publicKeyJwk": {
        "kty": "EC",
        "crv": "K-256",
        "x": "Aw9s7HjIUOALhDDwf26ySCeZoJFFu2K3ZDnzqAHvt9k",
        "y": "f5w8pYvE5hC0kZRDMoeKEvTQFXRn-18cQjCO2NARB2g"
      }
    }
  ],
  "authentication": ["did:web:emiliolalvarez.github.io#key-1"],
  "assertionMethod": ["did:web:emiliolalvarez.github.io#key-1"],
  "service": [
    {
      "id": "#issuer-profile",
      "type": "IssuerProfile",
      "serviceEndpoint": "https://emiliolalvarez.github.io/issuer-blockcerts.json"
    }
  ]
}

Nota: en vez de una clave de tipo JWK se puede usar una publicKeyHex
"publicKeyHex": "02030f6cec78c850e00b8430f07f6eb2482799a09145bb62b76439f3a801efb7d9",
      
```

## Instrucciones

1. Configuración de did:web document & issuer profile
  1.1. Crear el archivo `did.json` en la carpeta `example.com/.well-known/did.json`.
  1.2. Crear el archivo `issuer-blockcerts.json` en la carpeta `exmpale.com/issuer-blockcerts.json`.

2. Crear API keys para Sepolia y Etherscan.

3. Editar el archivo `.env` y agregar las API keys obtenidas. Por ejemplo:

```bash
SEPOLIA_RPC_URL="https://sepolia.infura.io/v3/69c54f6a69174135bdd2e522d13d3eef"
ETHERSCAN_API_KEY="UIE4KAQURVWRPVH3IP1181W7NN1YBXZ2DI"
```
4. Configurar cert-tools
  4.1. Editar en el archivo `cert-tools/conf.ini` el atributo `issuer_id` para que apunte al perfil
      público del emisor.
      Por ejemplo:
      ```ini
      issuer_id = did:web:emiliolalvarez.github.io
      ```
  4.2. Editar el archivo `cert-tools/template/test.json` para que apunte al perfil público del emisor.
      Por ejemplo:
      ```ini
      issuer = did:web:emiliolalvarez.github.io
      ```
5. Editar en el archivo `cert-issuer/conf.ini` los atributos `issuing_address` y `verification_method`.
    Por ejemplo:
    ```ini
    issuing_address = 0x8f64f436d9c0806a7662df1541a47e5ff3e36923 
    verification_method = did:web:emiliolalvarez.github.io#key-1
    ```
    donde `0x8f64f436d9c0806a7662df1541a47e5ff3e36923` es la dirección publica de la cuenta que se usará para emitir los certificados. Está es la misma dirección que se usó en la definición del perfil público.
6. Editar el archivo `blockcerts-verifier/demo/explorer-api-overwrite-default.html` para que utilice etherscan como API con nuestra API key.
    Por ejemplo:
    ```html
    const explorerAPI = {
      serviceName: 'etherscan',
      key: 'UIE4KAQURVWRPVH3IP1181W7NN1YBXZ2DI',
      keyPropertyName: 'apikey'
    };
    ```
7.  Correr `docker compose build --no-cache` para construir los contenedores.

8.  Correr `docker compose up -d` para iniciar los contenedores.

9.  Generar el batch de unsigned certificates:

Si no existe el template o queremos regenerarlo, ejecutar primero:
```bash
docker exec cert-tools create-certificate-template -c conf.ini
```
Luego generar el batch de unsigned certificates:
```bash
docker exec cert-tools instantiate-certificate-batch -c conf.ini
```
Los certificados se generarán en el directorio `shared/unsigned_certificates`

10.  Firmar certifiados:

```bash
docker exec cert-issuer ./issue-certificates.sh
```
Los certificados se firmados serán guardados en el directorio `shared/blockchain_certificates`

11. Verificar certificados

Ir a `https://localhost:8002/explorer-api-overwrite-default.html` y verificar cualquier certificado firmado (carpeta `shared/blockchain_certificates`)
