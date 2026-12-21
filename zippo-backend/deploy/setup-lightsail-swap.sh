#!/usr/bin/env bash
set -Eeuo pipefail

# Provision a 2 GB swapfile on a $7/month AWS Lightsail VM (1 GB RAM, 40 GB SSD)
# so PostgreSQL, Core API, Mobility API, Worker, and Caddy have safe headroom.

SWAPFILE="${SWAPFILE:-/swapfile}"
SWAP_SIZE="${SWAP_SIZE:-2G}"

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run this script with sudo: sudo $0" >&2
  exit 1
fi

if swapon --show | grep -q "^${SWAPFILE}[[:space:]]"; then
  echo "Swapfile already active at ${SWAPFILE}."
  free -h
  exit 0
fi

if [[ ! -f "${SWAPFILE}" ]]; then
  fallocate -l "${SWAP_SIZE}" "${SWAPFILE}" || dd if=/dev/zero of="${SWAPFILE}" bs=1M count=2048
fi

chmod 600 "${SWAPFILE}"
mkswap "${SWAPFILE}"
swapon "${SWAPFILE}"

if ! grep -q "^${SWAPFILE}[[:space:]]" /etc/fstab; then
  echo "${SWAPFILE} none swap sw 0 0" >> /etc/fstab
fi

sysctl -w vm.swappiness=20
if grep -q '^vm\.swappiness=' /etc/sysctl.conf; then
  sed -i 's/^vm\.swappiness=.*/vm.swappiness=20/' /etc/sysctl.conf
else
  echo 'vm.swappiness=20' >> /etc/sysctl.conf
fi

echo "Swap configured successfully:"
free -h
