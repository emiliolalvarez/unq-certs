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

El perfil público debe tener el siguiente formato:

```json
{
  "@context": [
    "https://w3id.org/openbadges/v2",
    "https://w3id.org/blockcerts/v3"
  ],
  "id": "https://raw.githubusercontent.com/MatiasTixeira/cert-tools-unq/issuerTestConfiguration/cert-issuer/issuer.json",
  "type": "Profile",
  "name": "Universidad Nacional de Quilmes",
  "url": "https://www.unq.edu.ar/",
  "description": "Issuer de prueba para Blockcerts v3 en Sepolia usando did:key y dirección 0x8f64f4...",
  "publicKey": [
    {
      "id": "ecdsa-koblitz-pubkey:0x8f64f436d9c0806a7662df1541a47e5ff3e36923",
      "created": "2025-01-01T00:00:00Z"
    }
  ]
}
```

Los datos mas relevantes son:

`id`: URL del perfil público.
`publicKey`: El atributo id contendrá la clave pública del emisor, por ej `ecdsa-koblitz-pubkey:0x8f64f436d9c0806a7662df1541a47e5ff3e36923` donde **0x8f64f436d9c0806a7662df1541a47e5ff3e36923** es la dirección publica de la cuenta que se usará para emitir los certificados.


## Instrucciones

1. Crear un perfil público para el emisor y publicarlo en un servidor web.

2. Crear API keys para Sepolia y Etherscan.

3. Editar el archivo `.env` y agregar las API keys obtenidas. Por ejemplo:

```bash
SEPOLIA_RPC_URL="https://sepolia.infura.io/v3/69c54f6a69174135bdd2e522d13d3eef"
ETHERSCAN_API_KEY="UIE4KAQURVWRPVH3IP1181W7NN1YBXZ2DI"
```

4. Editar en el archivo `cert-tools/conf.ini` el atributo `issuer_id` para que apunte al perfil público del emisor.
    Por ejemplo:
    ```ini
    issuer_id = https://cdn.jsdelivr.net/gh/MatiasTixeira/cert-tools-unq@issuerTestConfiguration/cert-issuer/issuer.json
    ```
5. Editar en el archivo `cert-issuer/conf.ini` los atributos `issuing_address` y `verification_method`.
    Por ejemplo:
    ```ini
    issuing_address = 0x8f64f436d9c0806a7662df1541a47e5ff3e36923 
    verification_method = ecdsa-koblitz-pubkey:0x8f64f436d9c0806a7662df1541a47e5ff3e36923
    ```
    donde `0x8f64f436d9c0806a7662df1541a47e5ff3e36923` es la dirección publica de la cuenta que se usará para emitir los certificados. Está es la misma dirección que se usó en la definición del perfil público.

6.  Correr `docker compose build --no-cache` para construir los contenedores.

7.  Correr `docker compose up -d` para iniciar los contenedores.

8.  Generar el batch de unsigned certificates:
```bash
docker exec cert-tools instantiate-certificate-batch -c conf.ini
```
Los certificados se generarán en el directorio `shared/unsigned_certificates`

9.  Firmar certifiados:

```bash
docker exec cert-issuer ./issue-certificates.sh
```
Los certificados se firmados serán guardados en el directorio `shared/blockchain_certificates`

10. Verificar certificados

Ir a `https://localhost:8002/explorer-api.html` y verificar cualquier certificado firmado (carpeta `shared/blockchain_certificates`)
