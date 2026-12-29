#!/usr/bin/env bash
set -euo pipefail

# QoS politikasi uygulayici (rtr uzerindeki veth-r-wan darboğazi)
# Modlar:
#   baseline   : 20 Mbit/s darboğaz + pfifo (QoS kapali, bufferbloat gozlemi)
#   fq_codel   : 20 Mbit/s darboğaz + tek kuyruk fq_codel
#   htb_qos    : 20 Mbit/s HTB siniflari + VoIP/Video oncelik + kullanici basi limit + DSCP
#   reset      : Tum tc ve mangle kurallarini temizle
#
# Kullanim: sudo bash scripts/apply_qos.sh <baseline|fq_codel|htb_qos|reset> [bottleneck_mbit]

if [[ "${EUID}" -ne 0 ]]; then
  echo "Hata: Bu betik root yetkisiyle calistirilmalidir (sudo)." >&2
  exit 1
fi

MODE="${1:-reset}"
RATE="${2:-20}"
IFACE="veth-r-wan"

clear_rules() {
  ip netns exec rtr tc qdisc del dev "${IFACE}" root 2>/dev/null || true
  ip netns exec rtr tc qdisc del dev "${IFACE}" ingress 2>/dev/null || true
  ip netns exec rtr iptables -t mangle -F POSTROUTING 2>/dev/null || true
  ip netns exec rtr iptables -t mangle -F PREROUTING 2>/dev/null || true
  ip netns exec rtr iptables -t mangle -F FORWARD 2>/dev/null || true
}

apply_baseline() {
  clear_rules
  # 20 Mbit/s darbogaz + buyuk kuyrukta FIFO (pfifo limit 500 -> ~300ms bufferbloat gozlemi)
  ip netns exec rtr tc qdisc add dev "${IFACE}" root handle 1: htb default 10 r2q 10
  ip netns exec rtr tc class add dev "${IFACE}" parent 1: classid 1:10 htb rate "${RATE}mbit" ceil "${RATE}mbit" burst 32k cburst 32k
  ip netns exec rtr tc qdisc add dev "${IFACE}" parent 1:10 handle 100: pfifo limit 500
  # Temel 10ms WAN gecikmesi (gercekci ortam icin) - srv arayuzunde uygulanir
  ip netns exec srv tc qdisc del dev veth-srv root 2>/dev/null || true
  ip netns exec srv tc qdisc add dev veth-srv root netem delay 10ms
  echo "Uygulandi: baseline (${RATE} Mbit/s HTB + pfifo limit 500, 10ms RTT baz)"
}

apply_fq_codel() {
  clear_rules
  ip netns exec rtr tc qdisc add dev "${IFACE}" root handle 1: htb default 10 r2q 10
  ip netns exec rtr tc class add dev "${IFACE}" parent 1: classid 1:10 htb rate "${RATE}mbit" ceil "${RATE}mbit" burst 32k cburst 32k
  ip netns exec rtr tc qdisc add dev "${IFACE}" parent 1:10 handle 100: fq_codel target 5ms interval 100ms quantum 1514 noecn
  ip netns exec srv tc qdisc del dev veth-srv root 2>/dev/null || true
  ip netns exec srv tc qdisc add dev veth-srv root netem delay 10ms
  echo "Uygulandi: fq_codel (${RATE} Mbit/s HTB + tek kuyruk FQ-CoDel)"
}

apply_htb_qos() {
  clear_rules
  # Toplam 20 Mbit/s icin garantiler ve tavanlar:
  #   1:10 VoIP (EF, DSCP 46)       : rate 2mbit  ceil 4mbit   prio 1 + fq_codel
  #   1:20 Video (AF41, DSCP 34)    : rate 6mbit  ceil 12mbit  prio 2 + fq_codel
  #   1:30 user2 bulk (AF21, 18)    : rate 6mbit  ceil 10mbit  prio 3 + fq_codel
  #   1:40 user1 bulk (BE, 0)       : rate 6mbit  ceil 8mbit   prio 4 + fq_codel (limiter!)

  ip netns exec rtr tc qdisc add dev "${IFACE}" root handle 1: htb default 40 r2q 10
  ip netns exec rtr tc class add dev "${IFACE}" parent 1: classid 1:1 htb rate "${RATE}mbit" ceil "${RATE}mbit" burst 32k cburst 32k

  ip netns exec rtr tc class add dev "${IFACE}" parent 1:1 classid 1:10 htb rate 2mbit ceil 4mbit prio 1 burst 16k cburst 16k
  ip netns exec rtr tc class add dev "${IFACE}" parent 1:1 classid 1:20 htb rate 6mbit ceil 12mbit prio 2 burst 24k cburst 24k
  ip netns exec rtr tc class add dev "${IFACE}" parent 1:1 classid 1:30 htb rate 6mbit ceil 10mbit prio 3 burst 24k cburst 24k
  ip netns exec rtr tc class add dev "${IFACE}" parent 1:1 classid 1:40 htb rate 6mbit ceil 8mbit prio 4 burst 24k cburst 24k

  ip netns exec rtr tc qdisc add dev "${IFACE}" parent 1:10 handle 10: fq_codel target 5ms interval 50ms noecn
  ip netns exec rtr tc qdisc add dev "${IFACE}" parent 1:20 handle 20: fq_codel target 5ms interval 100ms noecn
  ip netns exec rtr tc qdisc add dev "${IFACE}" parent 1:30 handle 30: fq_codel target 5ms interval 100ms noecn
  ip netns exec rtr tc qdisc add dev "${IFACE}" parent 1:40 handle 40: fq_codel target 5ms interval 100ms noecn

  # DSCP isaretleme + siniflandirma (iptables mangle)
  # 1) VoIP / kontrol trafigi (UDP 5203 veya ICMP) -> EF (46) -> 1:10
  ip netns exec rtr iptables -t mangle -A POSTROUTING -o "${IFACE}" -p udp --dport 5203 -j DSCP --set-dscp-class EF
  ip netns exec rtr iptables -t mangle -A POSTROUTING -o "${IFACE}" -p udp --dport 5203 -j CLASSIFY --set-class 1:10
  ip netns exec rtr iptables -t mangle -A POSTROUTING -o "${IFACE}" -p icmp -j DSCP --set-dscp-class EF
  ip netns exec rtr iptables -t mangle -A POSTROUTING -o "${IFACE}" -p icmp -j CLASSIFY --set-class 1:10

  # 2) Video akisi (UDP 5202) -> AF41 (34) -> 1:20
  ip netns exec rtr iptables -t mangle -A POSTROUTING -o "${IFACE}" -p udp --dport 5202 -j DSCP --set-dscp-class AF41
  ip netns exec rtr iptables -t mangle -A POSTROUTING -o "${IFACE}" -p udp --dport 5202 -j CLASSIFY --set-class 1:20

  # 3) Kullanici 2 normal/bulk trafigi (10.10.1.20) -> AF21 (18) -> 1:30
  ip netns exec rtr iptables -t mangle -A POSTROUTING -o "${IFACE}" -s 10.10.1.20 -p tcp --dport 5204 -j DSCP --set-dscp-class AF21
  ip netns exec rtr iptables -t mangle -A POSTROUTING -o "${IFACE}" -s 10.10.1.20 -p tcp --dport 5204 -j CLASSIFY --set-class 1:30

  # 4) Kullanici 1 bulk trafigi (10.10.1.10) -> BE (0) -> 1:40 (max 8 Mbit/s limiter)
  ip netns exec rtr iptables -t mangle -A POSTROUTING -o "${IFACE}" -s 10.10.1.10 -p tcp --dport 5201 -j DSCP --set-dscp-class BE
  ip netns exec rtr iptables -t mangle -A POSTROUTING -o "${IFACE}" -s 10.10.1.10 -p tcp --dport 5201 -j CLASSIFY --set-class 1:40

  ip netns exec srv tc qdisc del dev veth-srv root 2>/dev/null || true
  ip netns exec srv tc qdisc add dev veth-srv root netem delay 10ms
  echo "Uygulandi: htb_qos (20 Mbit/s hiyerarsik HTB + FQ-CoDel + DSCP + kullanici basi limit)"
}

case "${MODE}" in
  baseline) apply_baseline ;;
  fq_codel) apply_fq_codel ;;
  htb_qos)  apply_htb_qos ;;
  reset)
    clear_rules
    ip netns exec srv tc qdisc del dev veth-srv root 2>/dev/null || true
    echo "Temizlendi: tc ve mangle kurallari kaldirildi."
    ;;
  *)
    echo "Kullanim: $0 <baseline|fq_codel|htb_qos|reset> [mbit]" >&2
    exit 1
    ;;
esac
