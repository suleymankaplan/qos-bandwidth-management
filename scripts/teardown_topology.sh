#!/usr/bin/env bash
set -euo pipefail

# Laboratuvar temizlik betigi
if [[ "${EUID}" -ne 0 ]]; then
  echo "Hata: Bu betik root yetkisiyle calistirilmalidir (sudo)." >&2
  exit 1
fi

pkill -f "iperf3 -s -p 520" 2>/dev/null || true
for ns in user1 user2 rtr srv; do
  ip netns del "$ns" 2>/dev/null || true
done
echo "Topoloji ve gecici surecler temizlendi."
