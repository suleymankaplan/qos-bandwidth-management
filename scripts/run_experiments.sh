#!/usr/bin/env bash
set -euo pipefail

# 6 senaryoluk otomatik QoS test ve kanit (iperf3 JSON + ping + pcap) toplama betigi
# Kullanim: sudo bash scripts/run_experiments.sh [duration_sec]

if [[ "${EUID}" -ne 0 ]]; then
  echo "Hata: Bu betik root yetkisiyle calistirilmalidir (sudo)." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
OUT_DIR="${ROOT_DIR}/results"
PCAP_DIR="${ROOT_DIR}/pcaps"
DUR="${1:-20}"

mkdir -p "${OUT_DIR}" "${PCAP_DIR}"
rm -f "${OUT_DIR}"/*.json "${OUT_DIR}"/*.txt "${PCAP_DIR}"/*.pcap

cleanup() {
  for p in "${SRV_PIDS[@]:-}"; do kill "$p" 2>/dev/null || true; done
}
trap cleanup EXIT

# iperf3 sunucularini srv icinde baslat
echo "[Hazirlik] iperf3 sunuculari baslatiliyor (5201-5204)..."
SRV_PIDS=()
for port in 5201 5202 5203 5204; do
  ip netns exec srv iperf3 -s -p "${port}" -D --logfile "${OUT_DIR}/iperf_srv_${port}.log"
done
sleep 1

capture_start() {
  local name="$1"
  ip netns exec rtr tcpdump -i veth-r-wan -s 128 -w "${PCAP_DIR}/${name}.pcap" >/dev/null 2>&1 &
  TCPDUMP_PID=$!
  sleep 0.5
}

capture_stop() {
  if [[ -n "${TCPDUMP_PID:-}" ]]; then
    kill -INT "${TCPDUMP_PID}" 2>/dev/null || true
    wait "${TCPDUMP_PID}" 2>/dev/null || true
    unset TCPDUMP_PID
  fi
}

run_ping() {
  local ns="$1"
  local out="$2"
  local count=$(( DUR * 5 ))
  ip netns exec "${ns}" ping -i 0.2 -c "${count}" 10.10.2.100 > "${out}" 2>&1 &
  PING_PID=$!
}

# ------------------------------------------------------------------
# S1: Bos ag referans olcumu (baseline, yuk yok)
# ------------------------------------------------------------------
echo "[S1/6] Bos ag referans olcumu..."
bash "${SCRIPT_DIR}/apply_qos.sh" baseline 20
capture_start "S1_idle_baseline"
ip netns exec user2 ping -i 0.05 -c 100 10.10.2.100 > "${OUT_DIR}/S1_ping.txt" 2>&1
capture_stop

# ------------------------------------------------------------------
# S2: Yogun arka plan yuku, QoS kapali (bufferbloat)
# ------------------------------------------------------------------
echo "[S2/6] Yogun yuk + QoS kapali (bufferbloat)..."
bash "${SCRIPT_DIR}/apply_qos.sh" baseline 20
capture_start "S2_loaded_baseline_bufferbloat"
run_ping user2 "${OUT_DIR}/S2_ping.txt"
ip netns exec user1 iperf3 -c 10.10.2.100 -p 5201 -P 4 -t "${DUR}" -J > "${OUT_DIR}/S2_user1_bulk.json" &
P1=$!
ip netns exec user2 iperf3 -c 10.10.2.100 -p 5203 -u -b 128k -l 160 -t "${DUR}" -J > "${OUT_DIR}/S2_user2_voip.json" &
P2=$!
wait "${P1}" "${P2}" "${PING_PID}"
capture_stop
ip netns exec rtr tc -s qdisc show dev veth-r-wan > "${OUT_DIR}/S2_tc_qdisc.txt"

# ------------------------------------------------------------------
# S3: Ayni yuk, yalnizca FQ-CoDel acik
# ------------------------------------------------------------------
echo "[S3/6] Yogun yuk + yalnizca FQ-CoDel..."
bash "${SCRIPT_DIR}/apply_qos.sh" fq_codel 20
capture_start "S3_loaded_fq_codel"
run_ping user2 "${OUT_DIR}/S3_ping.txt"
ip netns exec user1 iperf3 -c 10.10.2.100 -p 5201 -P 4 -t "${DUR}" -J > "${OUT_DIR}/S3_user1_bulk.json" &
P1=$!
ip netns exec user2 iperf3 -c 10.10.2.100 -p 5203 -u -b 128k -l 160 -t "${DUR}" -J > "${OUT_DIR}/S3_user2_voip.json" &
P2=$!
wait "${P1}" "${P2}" "${PING_PID}"
capture_stop
ip netns exec rtr tc -s qdisc show dev veth-r-wan > "${OUT_DIR}/S3_tc_qdisc.txt"

# ------------------------------------------------------------------
# S4: Tam hiyerarsik HTB + FQ-CoDel + VoIP + Video onceliklendirme
# ------------------------------------------------------------------
echo "[S4/6] HTB + FQ-CoDel + VoIP/Video onceliklendirme..."
bash "${SCRIPT_DIR}/apply_qos.sh" htb_qos 20
capture_start "S4_htb_voip_video_priority"
run_ping user2 "${OUT_DIR}/S4_ping.txt"
ip netns exec user1 iperf3 -c 10.10.2.100 -p 5201 -P 4 -t "${DUR}" -J > "${OUT_DIR}/S4_user1_bulk.json" &
P1=$!
ip netns exec user2 iperf3 -c 10.10.2.100 -p 5202 -u -b 5M -l 1200 -t "${DUR}" -J > "${OUT_DIR}/S4_user2_video.json" &
P2=$!
ip netns exec user2 iperf3 -c 10.10.2.100 -p 5203 -u -b 128k -l 160 -t "${DUR}" -J > "${OUT_DIR}/S4_user2_voip.json" &
P3=$!
wait "${P1}" "${P2}" "${P3}" "${PING_PID}"
capture_stop
ip netns exec rtr tc -s class show dev veth-r-wan > "${OUT_DIR}/S4_tc_class.txt"
ip netns exec rtr tc -s qdisc show dev veth-r-wan > "${OUT_DIR}/S4_tc_qdisc.txt"
ip netns exec rtr iptables -t mangle -L POSTROUTING -v -n > "${OUT_DIR}/S4_iptables_mangle.txt"

# ------------------------------------------------------------------
# S5: Kullanici basina limit (user1 max 8 Mbit/s, user2 adil erisim)
# ------------------------------------------------------------------
echo "[S5/6] Kullanici basina limit ve adil paylasim..."
bash "${SCRIPT_DIR}/apply_qos.sh" htb_qos 20
capture_start "S5_per_user_limiter"
run_ping user2 "${OUT_DIR}/S5_ping.txt"
ip netns exec user1 iperf3 -c 10.10.2.100 -p 5201 -P 4 -t "${DUR}" -J > "${OUT_DIR}/S5_user1_bulk.json" &
P1=$!
ip netns exec user2 iperf3 -c 10.10.2.100 -p 5204 -P 2 -t "${DUR}" -J > "${OUT_DIR}/S5_user2_bulk.json" &
P2=$!
wait "${P1}" "${P2}" "${PING_PID}"
capture_stop
ip netns exec rtr tc -s class show dev veth-r-wan > "${OUT_DIR}/S5_tc_class.txt"

# ------------------------------------------------------------------
# S6: DSCP paket isaretleme dogrulama (iptables + tc + pcap ozeti)
# ------------------------------------------------------------------
echo "[S6/6] DSCP ve sinif istatistikleri kaydediliyor..."
ip netns exec rtr iptables -t mangle -L POSTROUTING -v -n > "${OUT_DIR}/S6_iptables_mangle.txt"
ip netns exec rtr tc -s class show dev veth-r-wan > "${OUT_DIR}/S6_tc_class.txt"

# iperf3 sunucularini kapat
pkill -f "iperf3 -s -p 520" 2>/dev/null || true

echo "Tum deneyler tamamlandi!"
echo "  JSON/Log ciktilari : ${OUT_DIR}"
echo "  PCAP dosyalari     : ${PCAP_DIR}"
