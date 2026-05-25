#!/usr/bin/env bash
set -euo pipefail

# Variables configurables
PASSWORD="${BFA_SSH_PASSWORD:-bfa123}"
BFA_RED="${BFA_RED:-2}"  # 1=mainnet, 2=testnet
BFA_PRUNE_UNUSED_NETWORK="${BFA_PRUNE_UNUSED_NETWORK:-false}"
BFA_BASE_DIR="/home/bfa/bfa"
EFFECTIVE_NETWORK_DIR="${BFA_BASE_DIR}/test2network"
INACTIVE_NETWORK_DIR="${BFA_BASE_DIR}/network"

# Configurar SSH
echo "root:${PASSWORD}" | chpasswd

sed -ri 's/^#?PermitRootLogin\s+.*/PermitRootLogin yes/' /etc/ssh/sshd_config
sed -ri 's/^#?PasswordAuthentication\s+.*/PasswordAuthentication yes/' /etc/ssh/sshd_config
sed -ri 's|^#?PermitEmptyPasswords\s+.*|PermitEmptyPasswords no|' /etc/ssh/sshd_config

if [ ! -f /etc/ssh/ssh_host_rsa_key ]; then
  ssh-keygen -A
fi

# Clonar repo BFA si no existe
if [ ! -d /workspace/bfa/.git ]; then
  git clone "https://gitlab.bfa.ar/blockchain/nucleo.git" /workspace/bfa
fi

# Parchear instalador
sed -i 's/ golang//' /workspace/bfa/bin/installbfa.sh
sed -i 's/{geth,bootnode,abigen,ethkey,puppeth,rlpdump,wnode,swarm,swarm-smoke}/{geth,bootnode,abigen,ethkey,puppeth,rlpdump}/' /workspace/bfa/bin/installbfa.sh
sed -i 's/^cronit$/#cronit/' /workspace/bfa/bin/installbfa.sh

# Forzar recreación del env
rm -f /home/bfa/bfa/bin/env

# Correr instalador solo si geth no está ya instalado
if [ ! -f /home/bfa/bin/geth ]; then
  printf '\n%s\n' "${BFA_RED}" | /workspace/bfa/bin/installbfa.sh
fi

# Seleccionar entorno de red según BFA_RED
case "${BFA_RED}" in
  1)
    echo "[bfa] Network selected: MAINNET (BFA_RED=1)"
    EFFECTIVE_NETWORK_DIR="${BFA_BASE_DIR}/network"
    INACTIVE_NETWORK_DIR="${BFA_BASE_DIR}/test2network"
    if [ -f /home/bfa/bfa/mainnetwork/env ]; then
      cp /home/bfa/bfa/mainnetwork/env /home/bfa/bfa/bin/env
    elif [ -f /home/bfa/bfa/network/env ]; then
      # fallback para variantes antiguas del repo
      cp /home/bfa/bfa/network/env /home/bfa/bfa/bin/env
    else
      echo "[bfa] WARN: mainnet env file not found. Using generated /home/bfa/bfa/bin/env"
    fi
    ;;
  2)
    echo "[bfa] Network selected: TESTNET (BFA_RED=2)"
    EFFECTIVE_NETWORK_DIR="${BFA_BASE_DIR}/test2network"
    INACTIVE_NETWORK_DIR="${BFA_BASE_DIR}/network"
    if [ -f /home/bfa/bfa/test2network/env ]; then
      cp /home/bfa/bfa/test2network/env /home/bfa/bfa/bin/env
    else
      echo "[bfa] WARN: test2network env file not found. Using generated /home/bfa/bfa/bin/env"
    fi
    ;;
  *)
    echo "[bfa] ERROR: invalid BFA_RED='${BFA_RED}'. Expected 1 (mainnet) or 2 (testnet)."
    exit 1
    ;;
esac

echo "[bfa] Active network dir: ${EFFECTIVE_NETWORK_DIR}"
echo "[bfa] Inactive network dir: ${INACTIVE_NETWORK_DIR}"

# Compatibilidad de config para start.sh en contenedor Docker.
# Algunas versiones del repo esperan un archivo sin extension:
#   ${BFANETWORKDIR}/config.localhost+full+archive
# En este entorno tenemos docker-config.toml / config.toml.
if [ -d "${EFFECTIVE_NETWORK_DIR}" ]; then
  if [ ! -f "${EFFECTIVE_NETWORK_DIR}/config.localhost+full+archive" ]; then
    if [ -f "${EFFECTIVE_NETWORK_DIR}/docker-config.toml" ]; then
      ln -sf "${EFFECTIVE_NETWORK_DIR}/docker-config.toml" "${EFFECTIVE_NETWORK_DIR}/config.localhost+full+archive"
    elif [ -f "${EFFECTIVE_NETWORK_DIR}/config.toml" ]; then
      ln -sf "${EFFECTIVE_NETWORK_DIR}/config.toml" "${EFFECTIVE_NETWORK_DIR}/config.localhost+full+archive"
    fi
  fi
fi

# Limpiar procesos residuales y locks antes de arrancar
pkill -u bfa -f geth || true
pkill -u bfa -f monitor || true
pkill -u bfa -f '/bin/bash ./start.sh' || true

for network_dir in "${BFA_BASE_DIR}/network" "${BFA_BASE_DIR}/test2network"; do
  if [ -d "${network_dir}/node" ]; then
    rm -f "${network_dir}/node/geth.pid" \
          "${network_dir}/node/monitor.pid" \
          "${network_dir}/node/start-geth-loop.pid" \
          "${network_dir}/node/start-monitor-loop.pid" \
          "${network_dir}/node/geth.ipc"
  fi
done

# Optional cleanup of inactive network state (for test environments).
if [ "${BFA_PRUNE_UNUSED_NETWORK}" = "true" ]; then
  if [ -d "${INACTIVE_NETWORK_DIR}/node" ] && [ "${INACTIVE_NETWORK_DIR}" != "${EFFECTIVE_NETWORK_DIR}" ]; then
    echo "[bfa] Pruning inactive network state: ${INACTIVE_NETWORK_DIR}/node"
    find "${INACTIVE_NETWORK_DIR}/node" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
  fi
fi

# Levantar el nodo BFA como usuario bfa
if [ -f /home/bfa/bfa/bin/start.sh ]; then
  sudo --preserve-env --shell --set-home --user=bfa bash -c 'cd /home/bfa/bfa/bin && source ./env && ./start.sh < /dev/null > /tmp/bfa-node.log 2>&1' &
fi

exec /usr/sbin/sshd -D -e
