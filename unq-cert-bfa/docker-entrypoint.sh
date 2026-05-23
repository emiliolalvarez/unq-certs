#!/usr/bin/env bash
set -euo pipefail

PASSWORD="${BFA_SSH_PASSWORD:-bfa123}"

echo "root:${PASSWORD}" | chpasswd

sed -ri 's/^#?PermitRootLogin\s+.*/PermitRootLogin yes/' /etc/ssh/sshd_config
sed -ri 's/^#?PasswordAuthentication\s+.*/PasswordAuthentication yes/' /etc/ssh/sshd_config
sed -ri 's|^#?PermitEmptyPasswords\s+.*|PermitEmptyPasswords no|' /etc/ssh/sshd_config

if [ ! -f /etc/ssh/ssh_host_rsa_key ]; then
  ssh-keygen -A
fi

if [ ! -d /workspace/bfa/.git ]; then
  git clone "https://gitlab.bfa.ar/blockchain/nucleo.git" /workspace/bfa || true
fi

exec /usr/sbin/sshd -D -e
