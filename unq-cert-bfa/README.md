# unq-cert-bfa

Servicio legado para levantar un nodo BFA (mainnet o testnet), con SSH habilitado y utilidades Python (`web3.py`) para pruebas de integración UNQ.

## Qué hace el contenedor

- Clona `https://gitlab.bfa.ar/blockchain/nucleo.git` dentro de `/workspace/bfa`.
- Ejecuta el instalador de BFA (si `geth` no está instalado en `/home/bfa/bin/geth`).
- Selecciona red según `BFA_RED`.
- Arranca `start.sh` como usuario `bfa`.
- Deja `sshd` en foreground para acceso remoto por puerto `2222`.

## Variables de entorno

### `BFA_RED`

Indica qué red levantar:

- `1` -> **mainnet** (`/home/bfa/bfa/network`)
- `2` -> **testnet** (`/home/bfa/bfa/test2network`)

Default: `2`.

### `BFA_SSH_PASSWORD`

Password del usuario `root` para SSH al contenedor.

Default: `bfa123`.

### `BFA_PRUNE_UNUSED_NETWORK`

Si está en `true`, borra el estado de la red inactiva al iniciar:

- Si `BFA_RED=2`, limpia `/home/bfa/bfa/network/node/*`
- Si `BFA_RED=1`, limpia `/home/bfa/bfa/test2network/node/*`

Si está en `false`, conserva estado de ambas redes.

Default: `false`.

## Persistencia

El compose define estos volúmenes:

- `bfa_workspace` -> `/workspace`
- `bfa_test2_node` -> `/home/bfa/bfa/test2network/node`
- `bfa_main_node` -> `/home/bfa/bfa/network/node`

Esto preserva sincronización, keystore y estado de nodo entre recreaciones.

## Puertos

- `30303/tcp`: listener P2P de `geth` para conexiones entrantes de peers.
- `30303/udp`: discovery P2P de `geth` para encontrar peers.

Notas:

- Para sincronización estable conviene exponer ambos (`tcp` y `udp`).
- El puerto `22`/`2222` (SSH) no es necesario si operás el contenedor con `docker exec`.

## Build y arranque

### Build

```bash
docker compose build unq-cert-bfa
```

### Arranque por defecto (testnet)

```bash
docker compose up -d --force-recreate unq-cert-bfa
```

### Arranque explícito en testnet

```bash
BFA_RED=2 docker compose up -d --force-recreate unq-cert-bfa
```

### Arranque explícito en mainnet

```bash
BFA_RED=1 docker compose up -d --force-recreate unq-cert-bfa
```

### Arranque con prune de red inactiva

```bash
BFA_RED=2 BFA_PRUNE_UNUSED_NETWORK=true docker compose up -d --force-recreate unq-cert-bfa
```

## Ejemplos de operación

### Ver logs de instalación/sync

```bash
docker compose logs -f unq-cert-bfa
```

### Validar que `web3.py` está disponible

```bash
docker compose exec unq-cert-bfa sh -lc "python3 -c 'import web3, eth_account; print(web3.__version__)'"
```

### Ver IPC activo (red efectivamente levantada)

```bash
docker compose exec unq-cert-bfa sh -lc "find /home/bfa/bfa -name geth.ipc -type s"
```

### Entrar al contenedor y al usuario `bfa`

```bash
docker compose exec -it unq-cert-bfa sh
su - bfa
```

### Revisar entorno de red activo

```bash
cat /home/bfa/bfa/bin/env
```

### Adjuntarse a `geth` por IPC (testnet)

```bash
geth attach ipc:/home/bfa/bfa/test2network/node/geth.ipc
```

### Comandos útiles dentro de `geth attach`

```javascript
net.version
eth.chainId()
eth.blockNumber
eth.syncing
admin.peers.length
```

## Acceso SSH

Desde el host:

```bash
ssh root@localhost -p 2222
```

Usa la contraseña definida en `BFA_SSH_PASSWORD`.

## Troubleshooting rápido

- `datadir already used by another process`:
  - Hay un `geth` corriendo sobre ese `node`.
  - Usar IPC del proceso activo en lugar de arrancar otro `geth --datadir ...`.

- `A geth is already running` o `A monitor is already running`:
  - El entrypoint limpia residuos al iniciar.
  - Si ocurre manualmente, matar procesos `bfa` y limpiar `*.pid` del `node`.

- `insufficient funds for gas * price + value`:
  - La cuenta no tiene saldo visible on-chain en la red activa.
  - Verificar red (`net.version`/`chainId`) y balance desde el mismo nodo.
