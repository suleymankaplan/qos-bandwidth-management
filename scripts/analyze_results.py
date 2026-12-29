#!/usr/bin/env python3
"""QoS deney ciktilarini (iperf3 JSON, ping txt) okuyup ozet tablo ve grafik uretir."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
OUT_SUMMARY = RESULTS / "summary.json"


def parse_ping(path: Path) -> dict:
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8", errors="ignore")
    loss_m = re.search(r"(\d+(?:\.\d+)?)%\s+packet loss", text)
    rtt_m = re.search(r"=\s*([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)\s*ms", text)
    rtts = [float(x) for x in re.findall(r"time=([\d.]+)\s*ms", text)]
    return {
        "loss_pct": float(loss_m.group(1)) if loss_m else None,
        "rtt_min_ms": float(rtt_m.group(1)) if rtt_m else None,
        "rtt_avg_ms": float(rtt_m.group(2)) if rtt_m else None,
        "rtt_max_ms": float(rtt_m.group(3)) if rtt_m else None,
        "rtt_mdev_ms": float(rtt_m.group(4)) if rtt_m else None,
        "samples": len(rtts),
        "rtts": rtts,
    }


def parse_iperf(path: Path) -> dict:
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    proto = data.get("start", {}).get("test_start", {}).get("protocol", "").upper()
    end = data.get("end", {})
    if proto == "UDP":
        s = end.get("sum_received") or end.get("sum") or {}
        return {
            "mbps": round(s.get("bits_per_second", 0) / 1e6, 3),
            "jitter_ms": round(s.get("jitter_ms", 0), 3),
            "lost_pct": round(s.get("lost_percent", 0), 3),
            "packets": s.get("packets"),
            "lost_packets": s.get("lost_packets"),
            "seconds": round(s.get("seconds", 0), 3),
            "type": "udp",
        }
    if "sum_received" in end:
        s = end["sum_received"]
        return {
            "mbps": round(s.get("bits_per_second", 0) / 1e6, 3),
            "retransmits": end.get("sum_sent", {}).get("retransmits"),
            "seconds": round(s.get("seconds", 0), 3),
            "type": "tcp",
        }
    return {}


def main():
    summary = {
        "S1_idle_baseline": {"ping": parse_ping(RESULTS / "S1_ping.txt")},
        "S2_loaded_baseline": {
            "ping": parse_ping(RESULTS / "S2_ping.txt"),
            "user1_bulk": parse_iperf(RESULTS / "S2_user1_bulk.json"),
            "user2_voip": parse_iperf(RESULTS / "S2_user2_voip.json"),
        },
        "S3_loaded_fq_codel": {
            "ping": parse_ping(RESULTS / "S3_ping.txt"),
            "user1_bulk": parse_iperf(RESULTS / "S3_user1_bulk.json"),
            "user2_voip": parse_iperf(RESULTS / "S3_user2_voip.json"),
        },
        "S4_htb_qos": {
            "ping": parse_ping(RESULTS / "S4_ping.txt"),
            "user1_bulk": parse_iperf(RESULTS / "S4_user1_bulk.json"),
            "user2_video": parse_iperf(RESULTS / "S4_user2_video.json"),
            "user2_voip": parse_iperf(RESULTS / "S4_user2_voip.json"),
        },
        "S5_per_user_limiter": {
            "ping": parse_ping(RESULTS / "S5_ping.txt"),
            "user1_bulk": parse_iperf(RESULTS / "S5_user1_bulk.json"),
            "user2_bulk": parse_iperf(RESULTS / "S5_user2_bulk.json"),
        },
    }

    OUT_SUMMARY.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Ozet yazildi: {OUT_SUMMARY}")
    for k, v in summary.items():
        p = v.get("ping", {})
        print(
            f"  {k}: RTT avg={p.get('rtt_avg_ms')} ms, max={p.get('rtt_max_ms')} ms, loss={p.get('loss_pct')}%"
        )


if __name__ == "__main__":
    main()
