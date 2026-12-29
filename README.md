# Bant Genişliği Yönetimi ve Hizmet Kalitesi (QoS) Laboratuvarı

**Ders:** Ağ ve Bilgi Güvenliği (2026 Güz · Final Projesi)  
**Öğretim Üyesi:** Dr. Öğr. Üyesi Ahmet Nusret ÖZALP  
**Öğrenci:** Süleyman Kaplan (`234410107`)  
**Kurum:** Kastamonu Üniversitesi · Bilgisayar Mühendisliği  

Bu depo; yoğun arka plan TCP yükü altında kritik gerçek zamanlı trafiğe (VoIP, video ve ICMP kontrol trafiği) düşük gecikme, düşük seğirme (jitter) ve sıfır paket kaybı garantisi sağlayan **tamamen tekrarlanabilir** Linux `ip netns` + `tc` (HTB, FQ-CoDel, NetEm) + `iptables mangle` (DSCP) QoS laboratuvarını, gerçek deney kanıtlarını (`.pcap`, `iperf3` JSON, `ping`, `tc -s`) ve 7 sayfalık final raporunu içerir.

## Final Raporu
- **PDF (7 sayfa, A4):** [docs/Ag-ve-Bilgi-Guvenligi-QoS-Final-Raporu.pdf](docs/Ag-ve-Bilgi-Guvenligi-QoS-Final-Raporu.pdf)
- **Word (DOCX):** [docs/Ag-ve-Bilgi-Guvenligi-QoS-Final-Raporu.docx](docs/Ag-ve-Bilgi-Guvenligi-QoS-Final-Raporu.docx)

## Öne Çıkan Gerçek Deney Sonuçları (Ubuntu 24.04 · Kernel 6.8)

| Senaryo | Ort. Ping RTT | Maks. Ping RTT | Ping Kayıp | VoIP Jitter | VoIP Kayıp | Aktarım Hızları |
|---|---:|---:|---:|---:|---:|---|
| **S1** · Boş Ağ Referans | `32,33 ms` *(min 10,17)* | `48,88 ms` | `%0,0` | — | — | Yük yok (100 ICMP) |
| **S2** · QoS Kapalı (FIFO 500) | **`335,67 ms`** | **`533,07 ms`** | **`%1,0`** | **`0,973 ms`** | **`%1,0` (20/2000)** | `user1`: `18,90 Mbit/s` · VoIP: `0,123 Mbit/s` |
| **S3** · Yalnızca FQ-CoDel | **`10,35 ms`** | `11,29 ms` | `%0,0` | `0,764 ms` | `%0,0` (0/2000) | `user1`: `18,85 Mbit/s` · VoIP: `0,128 Mbit/s` |
| **S4** · HTB + FQ-CoDel + DSCP | **`10,02 ms`** | **`10,29 ms`** | `%0,0` | **`0,040 ms`** | `%0,0` (0/2000) | `user1`: `7,54` · **Video: `5,00 Mbit/s` (%0 kayıp)** · VoIP: `0,128` |
| **S5** · Kullanıcı Başı Limiter | `10,64 ms` | `36,18 ms` | `%0,0` | — | — | `user1` (4×TCP): **`7,54 Mbit/s`** · `user2` (2×TCP): **`9,43 Mbit/s`** |

- **-%97,0 ortalama RTT düşüşü:** `335,67 ms → 10,02 ms` (`mdev: 0,037 ms`)
- **-%95,9 (24×) VoIP jitter iyileşmesi:** `0,973 ms → 0,040 ms`
- **%0,00 paket kaybı:** 2.000 VoIP + 10.417 Video paketinde sıfır kayıp
- **Kullanıcı başına tavan garantisi:** 4 paralel TCP bağlantısı açan `user1` `8 Mbit/s` tavanında (`7,54 Mbit/s` payload) tutuldu, 2 bağlantılı `user2` `9,43 Mbit/s` aldı

## Topoloji ve Kuyruk Hiyerarşisi

![Ağ Topolojisi ve IP Planı](docs/diagrams/architecture_topology.svg)

![HTB + FQ-CoDel Kuyruk Hiyerarşisi](docs/diagrams/qos_hierarchy.svg)

## Grafikler

![Zaman İçi RTT Davranışı](docs/charts/chart2_rtt_timeseries.png)

![VoIP Kalitesi](docs/charts/chart3_voip_quality.png)

![Bant Genişliği Dağılımı](docs/charts/chart4_bandwidth_allocation.png)

## PCAP ve DSCP Kanıtları (`pcaps/` ve `results/`)

| PCAP Dosyası | Çerçeve | DSCP 0 (BE) | DSCP 18 (AF21) | DSCP 34 (AF41) | DSCP 46 (EF) |
|---|---:|---:|---:|---:|---:|
| `pcaps/S1_idle_baseline.pcap` | 191 | 186 | 0 | 0 | 0 |
| `pcaps/S2_loaded_baseline_bufferbloat.pcap` | 56.630 | 56.628 | 0 | 0 | 0 |
| `pcaps/S3_loaded_fq_codel.pcap` | 51.675 | 51.675 | 0 | 0 | 0 |
| `pcaps/S4_htb_voip_video_priority.pcap` | 33.159 | 20.887 | 0 | **10.127** | **2.143** |
| `pcaps/S5_per_user_limiter.pcap` | 45.550 | 29.332 | **16.022** | 0 | **196** |

## Tekrarlanabilir Çalıştırma (Linux)

```bash
# Gereksinimler: iproute2, iptables, iperf3, tcpdump, ethtool, python3
sudo bash scripts/setup_topology.sh
sudo bash scripts/run_experiments.sh 20
python3 scripts/analyze_results.py
python3 scripts/verify_submission.py
sudo bash scripts/teardown_topology.sh
```
