#!/usr/bin/env bash
set -euo pipefail

# Bant Genisligi Yonetimi ve QoS Laboratuvari
# Linux network namespaces (ip netns) ile izole topoloji kurulumu
#
# Topoloji:
#   user1 (10.10.1.10/24) ─┐
#                          ├─ br-lan ─ rtr (10.10.1.1 | 10.10.2.1) ─ srv (10.10.2.100/24)
#   user2 (10.10.1.20/24) ─┘
#
# Kullanim: sudo bash scripts/setup_topology.sh

if [[ "${EUID}" -ne 0 ]]; then
  echo "Hata: Bu betik root yetkisiyle calistirilmalidir (sudo)." >&2
  exit 1
fi

for cmd in ip iptables tc iperf3 tcpdump ping; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Hata: '$cmd' kurulu degil." >&2
    exit 1
  fi
done

echo "[1/5] Eski topoloji temizleniyor (varsa)..."
for ns in user1 user2 rtr srv; do
  ip netns del "$ns" 2>/dev/null || true
done

echo "[2/5] Network namespace'ler olusturuluyor..."
ip netns add user1
ip netns add user2
ip netns add rtr
ip netns add srv

for ns in user1 user2 rtr srv; do
  ip netns exec "$ns" ip link set lo up
done

echo "[3/5] Veth baglantilari ve kopru (br-lan) kuruluyor..."
ip link add veth-u1 type veth peer name veth-r-u1
ip link add veth-u2 type veth peer name veth-r-u2
ip link add veth-r-wan type veth peer name veth-srv

ip link set veth-u1 netns user1
ip link set veth-u2 netns user2
ip link set veth-r-u1 netns rtr
ip link set veth-r-u2 netns rtr
ip link set veth-r-wan netns rtr
ip link set veth-srv netns srv

# rtr icinde LAN koprusu
ip netns exec rtr ip link add br-lan type bridge
ip netns exec rtr ip link set veth-r-u1 master br-lan
ip netns exec rtr ip link set veth-r-u2 master br-lan
ip netns exec rtr ip link set veth-r-u1 up
ip netns exec rtr ip link set veth-r-u2 up
ip netns exec rtr ip link set br-lan up

echo "[4/5] IP adresleri ve yonlendirme ayarlaniyor..."
# LAN
ip netns exec user1 ip addr add 10.10.1.10/24 dev veth-u1
ip netns exec user1 ip link set veth-u1 up
ip netns exec user1 ip route add default via 10.10.1.1

ip netns exec user2 ip addr add 10.10.1.20/24 dev veth-u2
ip netns exec user2 ip link set veth-u2 up
ip netns exec user2 ip route add default via 10.10.1.1

# Router
ip netns exec rtr ip addr add 10.10.1.1/24 dev br-lan
ip netns exec rtr ip addr add 10.10.2.1/24 dev veth-r-wan
ip netns exec rtr ip link set veth-r-wan up
ip netns exec rtr sysctl -w net.ipv4.ip_forward=1 >/dev/null
ip netns exec rtr sysctl -w net.ipv4.conf.all.rp_filter=0 >/dev/null
ip netns exec rtr sysctl -w net.ipv4.conf.default.rp_filter=0 >/dev/null

# WAN Sunucu
ip netns exec srv ip addr add 10.10.2.100/24 dev veth-srv
ip netns exec srv ip link set veth-srv up
ip netns exec srv ip route add default via 10.10.2.1

# Sanal NIC offload ozelliklerini kapat (gercekci paket zamanlamasi icin)
if command -v ethtool >/dev/null 2>&1; then
  ip netns exec rtr ethtool -K veth-r-wan tso off gso off gro off 2>/dev/null || true
  ip netns exec srv ethtool -K veth-srv tso off gso off gro off 2>/dev/null || true
fi

# Temel baglanti testi
echo "[5/5] Baglanti dogrulamasi yapiliyor..."
ip netns exec user1 ping -c 2 -W 1 10.10.2.100 >/dev/null
ip netns exec user2 ping -c 2 -W 1 10.10.2.100 >/dev/null

echo "Tamamlandi: user1 (10.10.1.10), user2 (10.10.1.20) -> rtr -> srv (10.10.2.100)"
