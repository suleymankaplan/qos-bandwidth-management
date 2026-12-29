#!/usr/bin/env python3
"""Gercek QoS deney sonuclarindan yuksek cozunurluklu (300 DPI) rapor grafikleri uretir."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SUMMARY_PATH = ROOT / "results" / "summary.json"
CHART_DIR = ROOT / "docs" / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#cbd5e1",
    "axes.linewidth": 1.0,
    "grid.color": "#e2e8f0",
    "grid.linestyle": "--",
    "grid.linewidth": 0.7,
    "figure.facecolor": "#ffffff",
    "axes.facecolor": "#ffffff",
})

data = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))

# ------------------------------------------------------------------
# Grafik 1: Senaryolara gore Ping RTT (Ortalama & Maksimum)
# ------------------------------------------------------------------
labels = [
    "S1\nBoş Ağ\n(Referans)",
    "S2\nQoS Kapalı\n(FIFO 500)",
    "S3\nYalnızca\nFQ-CoDel",
    "S4\nHTB+FQ-CoDel\n(VoIP+Video)",
    "S5\nKullanıcı Başı\nLimiter",
]
keys = [
    "S1_idle_baseline",
    "S2_loaded_baseline",
    "S3_loaded_fq_codel",
    "S4_htb_qos",
    "S5_per_user_limiter",
]
avgs = [data[k]["ping"]["rtt_avg_ms"] for k in keys]
maxs = [data[k]["ping"]["rtt_max_ms"] for k in keys]

fig, ax = plt.subplots(figsize=(8.6, 4.3), dpi=300)
x = np.arange(len(labels))
w = 0.36
b1 = ax.bar(x - w / 2, avgs, w, label="Ortalama RTT (ms)", color=["#64748b", "#dc2626", "#2563eb", "#059669", "#0d9488"], edgecolor="#1e293b", linewidth=0.6)
b2 = ax.bar(x + w / 2, maxs, w, label="Maksimum RTT (ms)", color=["#cbd5e1", "#fca5a5", "#93c5fd", "#6ee7b7", "#5eead4"], edgecolor="#334155", linewidth=0.6)

ax.set_yscale("log")
ax.set_ylim(5, 1100)
ax.set_ylabel("Gidiş-Dönüş Gecikmesi — RTT (ms, log ölçek)", fontsize=10, fontweight="bold", color="#0f172a")
ax.set_title("Senaryolara Göre ICMP Ping Gecikmesi (Ortalama ve Maksimum RTT)", fontsize=11.5, fontweight="bold", color="#0f172a", pad=12)
ax.set_xticks(x)
ax.set_xticklabels(labels, fontsize=9, color="#1e293b")
ax.grid(axis="y", which="both", alpha=0.7)
ax.set_axisbelow(True)

for bar, val in zip(b1, avgs):
    ax.text(bar.get_x() + bar.get_width() / 2, val * 1.12, f"{val:.1f}", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#0f172a")
for bar, val in zip(b2, maxs):
    ax.text(bar.get_x() + bar.get_width() / 2, val * 1.12, f"{val:.1f}", ha="center", va="bottom", fontsize=8.0, color="#475569")

ax.axhline(10.0, color="#059669", linestyle=":", linewidth=1.2, label="NetEm Baz WAN Gecikmesi (10 ms)")
ax.legend(frameon=True, facecolor="#f8fafc", edgecolor="#cbd5e1", fontsize=8.8, loc="upper right")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
plt.tight_layout()
plt.savefig(CHART_DIR / "chart1_rtt_comparison.png", dpi=300)
plt.close()

# ------------------------------------------------------------------
# Grafik 2: Zaman Ici RTT Egrisi (Bufferbloat vs FQ-CoDel vs HTB QoS)
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8.6, 4.1), dpi=300)
r_s2 = data["S2_loaded_baseline"]["ping"]["rtts"]
r_s3 = data["S3_loaded_fq_codel"]["ping"]["rtts"]
r_s4 = data["S4_htb_qos"]["ping"]["rtts"]

t2 = np.arange(len(r_s2)) * 0.2
t3 = np.arange(len(r_s3)) * 0.2
t4 = np.arange(len(r_s4)) * 0.2

ax.plot(t2, r_s2, color="#dc2626", linewidth=1.7, label=f"S2 · QoS Kapalı FIFO (Ort: {np.mean(r_s2):.1f} ms, Maks: {np.max(r_s2):.1f} ms)")
ax.fill_between(t2, r_s2, 10, color="#fecaca", alpha=0.35)
ax.plot(t3, r_s3, color="#2563eb", linewidth=1.6, label=f"S3 · Yalnızca FQ-CoDel (Ort: {np.mean(r_s3):.2f} ms, Maks: {np.max(r_s3):.2f} ms)")
ax.plot(t4, r_s4, color="#059669", linewidth=1.8, linestyle="-", label=f"S4 · HTB + FQ-CoDel + EF (Ort: {np.mean(r_s4):.2f} ms, Maks: {np.max(r_s4):.2f} ms)")

ax.set_xlabel("Deney Süresi (saniye)", fontsize=10, fontweight="bold", color="#0f172a")
ax.set_ylabel("Anlık Ping RTT (ms)", fontsize=10, fontweight="bold", color="#0f172a")
ax.set_title("Yoğun Yük Altında Zaman İçi Gecikme Davranışı (Bufferbloat vs QoS)", fontsize=11.5, fontweight="bold", color="#0f172a", pad=32)
ax.set_xlim(0, 20)
ax.set_ylim(0, 580)
ax.grid(True, alpha=0.7)
ax.set_axisbelow(True)
ax.legend(frameon=True, facecolor="#f8fafc", edgecolor="#cbd5e1", fontsize=8.3, loc="upper center", bbox_to_anchor=(0.5, 1.13), ncol=2)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
plt.tight_layout()
plt.savefig(CHART_DIR / "chart2_rtt_timeseries.png", dpi=300)
plt.close()

# ------------------------------------------------------------------
# Grafik 3: VoIP Kalitesi (Jitter & Paket Kaybi) - S2 vs S3 vs S4
# ------------------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.6, 3.8), dpi=300)
v_labels = ["S2\nQoS Kapalı\n(FIFO)", "S3\nYalnızca\nFQ-CoDel", "S4\nHTB + FQ-CoDel\n(EF Öncelik)"]
v_keys = ["S2_loaded_baseline", "S3_loaded_fq_codel", "S4_htb_qos"]
jitters = [data[k]["user2_voip"]["jitter_ms"] for k in v_keys]
losses = [data[k]["user2_voip"]["lost_pct"] for k in v_keys]
colors = ["#dc2626", "#2563eb", "#059669"]

bars1 = ax1.bar(v_labels, jitters, width=0.52, color=colors, edgecolor="#1e293b", linewidth=0.7)
ax1.set_title("VoIP (UDP 128 kbit/s) Jitter", fontsize=10.8, fontweight="bold", color="#0f172a", pad=10)
ax1.set_ylabel("Jitter (ms)", fontsize=9.5, fontweight="bold", color="#0f172a")
ax1.set_ylim(0, 1.25)
ax1.grid(axis="y", alpha=0.7)
ax1.set_axisbelow(True)
for bar, val in zip(bars1, jitters):
    ax1.text(bar.get_x() + bar.get_width() / 2, val + 0.03, f"{val:.3f} ms", ha="center", va="bottom", fontsize=9, fontweight="bold", color="#0f172a")
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)

bars2 = ax2.bar(v_labels, losses, width=0.52, color=colors, edgecolor="#1e293b", linewidth=0.7)
ax2.set_title("VoIP Paket Kaybı Oranı (2000 Paket)", fontsize=10.8, fontweight="bold", color="#0f172a", pad=10)
ax2.set_ylabel("Paket Kaybı (%)", fontsize=9.5, fontweight="bold", color="#0f172a")
ax2.set_ylim(0, 1.35)
ax2.grid(axis="y", alpha=0.7)
ax2.set_axisbelow(True)
for bar, val, k in zip(bars2, losses, v_keys):
    lp = data[k]["user2_voip"]["lost_packets"]
    ax2.text(bar.get_x() + bar.get_width() / 2, val + 0.04, f"%{val:.1f} ({lp} pkt)", ha="center", va="bottom", fontsize=9, fontweight="bold", color="#0f172a")
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)

plt.suptitle("Gerçek Zamanlı VoIP Akış Kalitesi Karşılaştırması", fontsize=11.8, fontweight="bold", color="#0f172a", y=0.99)
plt.tight_layout(rect=[0, 0, 1, 0.94])
plt.savefig(CHART_DIR / "chart3_voip_quality.png", dpi=300)
plt.close()

# ------------------------------------------------------------------
# Grafik 4: Senaryolara Gore Bant Genisligi Dagilimi (Yigilmis Cubuk)
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8.6, 4.2), dpi=300)
bw_labels = [
    "S2 · QoS Kapalı\n(user1 Bulk + VoIP)",
    "S3 · FQ-CoDel\n(user1 Bulk + VoIP)",
    "S4 · HTB+FQ-CoDel\n(Bulk+Video+VoIP)",
    "S5 · Kullanıcı Limiti\n(user1 vs user2)",
]
u1_bulk = [
    data["S2_loaded_baseline"]["user1_bulk"]["mbps"],
    data["S3_loaded_fq_codel"]["user1_bulk"]["mbps"],
    data["S4_htb_qos"]["user1_bulk"]["mbps"],
    data["S5_per_user_limiter"]["user1_bulk"]["mbps"],
]
u2_bulk = [0, 0, 0, data["S5_per_user_limiter"]["user2_bulk"]["mbps"]]
u2_video = [0, 0, data["S4_htb_qos"]["user2_video"]["mbps"], 0]
u2_voip = [
    data["S2_loaded_baseline"]["user2_voip"]["mbps"],
    data["S3_loaded_fq_codel"]["user2_voip"]["mbps"],
    data["S4_htb_qos"]["user2_voip"]["mbps"],
    0,
]

x = np.arange(len(bw_labels))
w = 0.50
p1 = ax.bar(x, u1_bulk, w, label="user1 Bulk (TCP 5201 · BE)", color="#475569", edgecolor="#1e293b", linewidth=0.6)
p2 = ax.bar(x, u2_bulk, w, bottom=u1_bulk, label="user2 Bulk (TCP 5204 · AF21)", color="#0d9488", edgecolor="#1e293b", linewidth=0.6)
b_vid = np.array(u1_bulk) + np.array(u2_bulk)
p3 = ax.bar(x, u2_video, w, bottom=b_vid, label="user2 Video (UDP 5202 · AF41)", color="#d97706", edgecolor="#1e293b", linewidth=0.6)
b_voip = b_vid + np.array(u2_video)
p4 = ax.bar(x, u2_voip, w, bottom=b_voip, label="user2 VoIP (UDP 5203 · EF)", color="#dc2626", edgecolor="#1e293b", linewidth=0.6)

ax.axhline(20.0, color="#0f172a", linestyle="--", linewidth=1.2, label="WAN Darboğaz Sınırı (20 Mbit/s)")
ax.axhline(8.0, color="#64748b", linestyle=":", linewidth=1.3, label="user1 Limiter Tavanı (8 Mbit/s)")

for i in range(len(bw_labels)):
    ax.text(x[i], u1_bulk[i] / 2, f"{u1_bulk[i]:.2f}\nMbit/s", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#ffffff")
    if u2_bulk[i] > 0:
        ax.text(x[i], u1_bulk[i] + u2_bulk[i] / 2, f"{u2_bulk[i]:.2f}\nMbit/s", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#ffffff")
    if u2_video[i] > 0:
        ax.text(x[i], b_vid[i] + u2_video[i] / 2, f"{u2_video[i]:.2f}\nMbit/s", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#ffffff")
    tot = u1_bulk[i] + u2_bulk[i] + u2_video[i] + u2_voip[i]
    label_y = tot + 1.25 if abs(tot - 19.0) < 1.2 else tot + 0.5
    ax.text(x[i], label_y, f"Toplam: {tot:.2f} Mbit/s", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color="#0f172a", bbox=dict(boxstyle="round,pad=0.18", facecolor="#ffffff", edgecolor="none", alpha=0.85))

ax.set_ylabel("Ölçülen Aktarım Hızı (Mbit/s)", fontsize=10, fontweight="bold", color="#0f172a")
ax.set_title("Senaryolara Göre Bant Genişliği Paylaşımı ve Kullanıcı Başına Sınırlama", fontsize=11.5, fontweight="bold", color="#0f172a", pad=36)
ax.set_xticks(x)
ax.set_xticklabels(bw_labels, fontsize=8.8, color="#1e293b")
ax.set_ylim(0, 23.2)
ax.grid(axis="y", alpha=0.7)
ax.set_axisbelow(True)
ax.legend(frameon=True, facecolor="#f8fafc", edgecolor="#cbd5e1", fontsize=8.0, loc="upper center", bbox_to_anchor=(0.5, 1.15), ncol=3)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
plt.tight_layout()
plt.savefig(CHART_DIR / "chart4_bandwidth_allocation.png", dpi=300)
plt.close()

print("4 grafik uretildi:", list(CHART_DIR.glob("*.png")))
