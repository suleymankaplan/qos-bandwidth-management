#!/usr/bin/env python3
"""Ag ve Bilgi Guvenligi QoS final projesi uc-tan-uca dogrulama testi."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
PCAPS = ROOT / "pcaps"
DOCS = ROOT / "docs"
SCRIPTS = ROOT / "scripts"

TSHARK = shutil.which("tshark") or "/Applications/Wireshark.app/Contents/MacOS/tshark"
passed = 0
failed = 0


def check(name: str, condition: bool, detail: str = ""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  [PASS] {name}" + (f" ({detail})" if detail else ""))
    else:
        failed += 1
        print(f"  [FAIL] {name}" + (f" ({detail})" if detail else ""))


def main():
    print("== 1. Betik Sozdizimi ve Izin Kontrolleri ==")
    for sh in sorted(SCRIPTS.glob("*.sh")):
        r = subprocess.run(["bash", "-n", str(sh)], capture_output=True, text=True)
        check(f"bash -n {sh.name}", r.returncode == 0, r.stderr.strip())
        check(f"executable {sh.name}", os.access(sh, os.X_OK))
    for py in sorted(SCRIPTS.glob("*.py")):
        r = subprocess.run([sys.executable, "-m", "py_compile", str(py)], capture_output=True, text=True)
        check(f"py_compile {py.name}", r.returncode == 0, r.stderr.strip())

    print("\n== 2. Ham Deney Dosyalari ve JSON Butunlugu ==")
    expected_results = [
        "S1_ping.txt", "S2_ping.txt", "S2_tc_qdisc.txt", "S2_user1_bulk.json", "S2_user2_voip.json",
        "S3_ping.txt", "S3_tc_qdisc.txt", "S3_user1_bulk.json", "S3_user2_voip.json",
        "S4_ping.txt", "S4_tc_class.txt", "S4_tc_qdisc.txt", "S4_user1_bulk.json", "S4_user2_video.json", "S4_user2_voip.json",
        "S5_ping.txt", "S5_tc_class.txt", "S5_user1_bulk.json", "S5_user2_bulk.json",
        "S6_iptables_mangle.txt", "S6_tc_class.txt", "S6_pcap_dscp_summary.txt", "summary.json",
    ]
    missing = [f for f in expected_results if not (RESULTS / f).exists()]
    check("Tum sonuc/log dosyalari mevcut", len(missing) == 0, f"{len(expected_results)}/{len(expected_results)}")

    # analyze_results.py yeniden calistirip dogrula
    r = subprocess.run([sys.executable, str(SCRIPTS / "analyze_results.py")], capture_output=True, text=True)
    check("analyze_results.py hatasiz calisti", r.returncode == 0)

    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))

    print("\n== 3. QoS Performans ve Kabul Kriterleri ==")
    s2 = summary["S2_loaded_baseline"]
    s3 = summary["S3_loaded_fq_codel"]
    s4 = summary["S4_htb_qos"]
    s5 = summary["S5_per_user_limiter"]

    check("S2 bufferbloat olustu (avg RTT > 200 ms)", s2["ping"]["rtt_avg_ms"] > 200, f"{s2['ping']['rtt_avg_ms']} ms")
    check("S2 QoS kapaliyken VoIP kaybi gozlendi", s2["user2_voip"]["lost_packets"] > 0, f"{s2['user2_voip']['lost_packets']} pkt")
    rtt_drop_s3 = (1 - s3["ping"]["rtt_avg_ms"] / s2["ping"]["rtt_avg_ms"]) * 100
    check("S3 FQ-CoDel RTT dususu > %95", rtt_drop_s3 > 95, f"-{rtt_drop_s3:.1f}% ({s3['ping']['rtt_avg_ms']} ms)")
    check("S3 FQ-CoDel VoIP sifir kayip", s3["user2_voip"]["lost_packets"] == 0, "0/2000")
    check("S3 FQ-CoDel TCP verimi korundu (>18 Mbit/s)", s3["user1_bulk"]["mbps"] > 18.0, f"{s3['user1_bulk']['mbps']} Mbit/s")
    check("S4 HTB+FQ-CoDel RTT < 12 ms", s4["ping"]["rtt_avg_ms"] < 12.0, f"{s4['ping']['rtt_avg_ms']} ms")
    check("S4 VoIP jitter < 0.1 ms", s4["user2_voip"]["jitter_ms"] < 0.1, f"{s4['user2_voip']['jitter_ms']} ms")
    check("S4 VoIP sifir kayip", s4["user2_voip"]["lost_packets"] == 0, "0/2000")
    check("S4 Video >= 4.9 Mbit/s ve sifir kayip", s4["user2_video"]["mbps"] >= 4.9 and s4["user2_video"]["lost_packets"] == 0, f"{s4['user2_video']['mbps']} Mbit/s, 0/10417")
    check("S4 user1 limiter <= 8.2 Mbit/s", s4["user1_bulk"]["mbps"] <= 8.2, f"{s4['user1_bulk']['mbps']} Mbit/s")
    check("S5 user1 limiter <= 8.2 Mbit/s", s5["user1_bulk"]["mbps"] <= 8.2, f"{s5['user1_bulk']['mbps']} Mbit/s")
    check("S5 user2 adil bant > user1", s5["user2_bulk"]["mbps"] > s5["user1_bulk"]["mbps"], f"user2={s5['user2_bulk']['mbps']} > user1={s5['user1_bulk']['mbps']} Mbit/s")
    check("S5 ping sifir kayip", s5["ping"]["loss_pct"] == 0.0, "0.0%")

    print("\n== 4. PCAP ve DSCP Kanit Dogrulamasi (tshark) ==")
    pcap_files = [
        "S1_idle_baseline.pcap",
        "S2_loaded_baseline_bufferbloat.pcap",
        "S3_loaded_fq_codel.pcap",
        "S4_htb_voip_video_priority.pcap",
        "S5_per_user_limiter.pcap",
    ]
    for pf in pcap_files:
        p = PCAPS / pf
        check(f"PCAP mevcut: {pf}", p.exists() and p.stat().st_size > 1000, f"{p.stat().st_size / 1024:.1f} KB" if p.exists() else "missing")

    if Path(TSHARK).exists():
        def dscp_counts(pcap_name: str) -> dict:
            out = subprocess.check_output(
                [TSHARK, "-r", str(PCAPS / pcap_name), "-T", "fields", "-e", "ip.dsfield.dscp"],
                stderr=subprocess.DEVNULL,
                text=True,
            )
            counts = {}
            for line in out.splitlines():
                line = line.strip()
                if line:
                    counts[line] = counts.get(line, 0) + 1
            return counts

        s4_dscp = dscp_counts("S4_htb_voip_video_priority.pcap")
        check("S4 PCAP DSCP 46 (EF VoIP/ICMP) > 2000", s4_dscp.get("46", 0) > 2000, f"{s4_dscp.get('46', 0)} pkt")
        check("S4 PCAP DSCP 34 (AF41 Video) > 10000", s4_dscp.get("34", 0) > 10000, f"{s4_dscp.get('34', 0)} pkt")
        s5_dscp = dscp_counts("S5_per_user_limiter.pcap")
        check("S5 PCAP DSCP 18 (AF21 user2) > 15000", s5_dscp.get("18", 0) > 15000, f"{s5_dscp.get('18', 0)} pkt")
        check("S5 PCAP DSCP 46 (EF Ping) > 150", s5_dscp.get("46", 0) > 150, f"{s5_dscp.get('46', 0)} pkt")
    else:
        print("  [SKIP] tshark bulunamadi")

    print("\n== 5. Rapor (PDF/DOCX) ve Gorsel Dogrulama ==")
    pdf_path = DOCS / "Ag-ve-Bilgi-Guvenligi-QoS-Final-Raporu.pdf"
    docx_path = DOCS / "Ag-ve-Bilgi-Guvenligi-QoS-Final-Raporu.docx"
    check("PDF mevcut", pdf_path.exists() and pdf_path.stat().st_size > 100_000, f"{pdf_path.stat().st_size / 1024:.1f} KB")
    check("DOCX mevcut", docx_path.exists() and docx_path.stat().st_size > 100_000, f"{docx_path.stat().st_size / 1024:.1f} KB")

    try:
        import logging
        import pdfplumber
        logging.getLogger("pdfminer").setLevel(logging.ERROR)
        with pdfplumber.open(pdf_path) as pdf:
            n_pages = len(pdf.pages)
            full_text = "\n".join(p.extract_text() or "" for p in pdf.pages)
        check("PDF sayfa sayisi 6-8 araliginda", 6 <= n_pages <= 8, f"{n_pages} sayfa")
        for kw in ["234410107", "Ahmet Nusret", "FQ-CoDel", "HTB", "DSCP", "335,67", "10,02", "0,040", "qos-bandwidth-management"]:
            check(f"PDF iceriginde '{kw}' var", kw in full_text)
    except ImportError:
        print("  [SKIP] pdfplumber yok")

    for img in [
        DOCS / "diagrams" / "architecture_topology.svg",
        DOCS / "diagrams" / "qos_hierarchy.svg",
        DOCS / "charts" / "chart1_rtt_comparison.png",
        DOCS / "charts" / "chart2_rtt_timeseries.png",
        DOCS / "charts" / "chart3_voip_quality.png",
        DOCS / "charts" / "chart4_bandwidth_allocation.png",
    ]:
        check(f"Gorsel mevcut: {img.name}", img.exists() and img.stat().st_size > 2000)

    print(f"\nSONUC: {passed} PASS, {failed} FAIL")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
