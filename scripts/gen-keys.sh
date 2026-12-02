#!/usr/bin/env bash
set -euo pipefail

mkdir -p secrets

if [ -f secrets/hq-private.key ] && [ -f secrets/branch-private.key ]; then
  echo "WireGuard keys already exist in secrets/. Remove them to regenerate."
  exit 0
fi

docker run --rm netsec-node:latest wg genkey > secrets/hq-private.key
docker run --rm -i netsec-node:latest wg pubkey < secrets/hq-private.key > secrets/hq-public.key

docker run --rm netsec-node:latest wg genkey > secrets/branch-private.key
docker run --rm -i netsec-node:latest wg pubkey < secrets/branch-private.key > secrets/branch-public.key

chmod 600 secrets/*-private.key
echo "Generated WireGuard keypairs in secrets/"
