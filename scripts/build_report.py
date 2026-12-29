#!/usr/bin/env python3
"""QoS final projesi icin 6-8 sayfalik A4 PDF ve DOCX raporu uretir."""
import base64
import json
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CHARTS = DOCS / "charts"
DIAGRAMS = DOCS / "diagrams"
RESULTS = ROOT / "results"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

GITHUB_URL = "https://github.com/suleymankaplan/qos-bandwidth-management"


def b64_img(path: Path, mime: str = "image/png") -> str:
    raw = path.read_bytes()
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def render_svg_to_png(svg_path: Path, png_path: Path, width: int = 1200, height: int = 500):
    """Chrome headless ile SVG diyagramini yuksek cozunurluklu PNG'ye donusturur (DOCX icin)."""
    tmp_html = DOCS / f"_tmp_{svg_path.stem}.html"
    tmp_html.write_text(
        f"""<!DOCTYPE html><html><body style="margin:0;padding:0;background:#fff;">
        <img src="{b64_img(svg_path, 'image/svg+xml')}" style="width:{width}px;height:auto;display:block;"/>
        </body></html>""",
        encoding="utf-8",
    )
    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            f"--window-size={width},{height}",
            f"--screenshot={png_path}",
            tmp_html.as_uri(),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    tmp_html.unlink(missing_ok=True)


def build_html(summary: dict) -> str:
    s1 = summary["S1_idle_baseline"]["ping"]
    s2p = summary["S2_loaded_baseline"]["ping"]
    s2b = summary["S2_loaded_baseline"]["user1_bulk"]
    s2v = summary["S2_loaded_baseline"]["user2_voip"]

    s3p = summary["S3_loaded_fq_codel"]["ping"]
    s3b = summary["S3_loaded_fq_codel"]["user1_bulk"]
    s3v = summary["S3_loaded_fq_codel"]["user2_voip"]

    s4p = summary["S4_htb_qos"]["ping"]
    s4b = summary["S4_htb_qos"]["user1_bulk"]
    s4vid = summary["S4_htb_qos"]["user2_video"]
    s4v = summary["S4_htb_qos"]["user2_voip"]

    s5p = summary["S5_per_user_limiter"]["ping"]
    s5u1 = summary["S5_per_user_limiter"]["user1_bulk"]
    s5u2 = summary["S5_per_user_limiter"]["user2_bulk"]

    rtt_drop_fq = (1 - s3p["rtt_avg_ms"] / s2p["rtt_avg_ms"]) * 100
    rtt_drop_htb = (1 - s4p["rtt_avg_ms"] / s2p["rtt_avg_ms"]) * 100
    jitter_drop = (1 - s4v["jitter_ms"] / s2v["jitter_ms"]) * 100

    svg_topo = b64_img(DIAGRAMS / "architecture_topology.svg", "image/svg+xml")
    svg_qos = b64_img(DIAGRAMS / "qos_hierarchy.svg", "image/svg+xml")
    c1 = b64_img(CHARTS / "chart1_rtt_comparison.png")
    c2 = b64_img(CHARTS / "chart2_rtt_timeseries.png")
    c3 = b64_img(CHARTS / "chart3_voip_quality.png")
    c4 = b64_img(CHARTS / "chart4_bandwidth_allocation.png")

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8" />
<title>Bant Genişliği Yönetimi ve QoS Final Raporu</title>
<style>
  @page {{
    size: A4;
    margin: 13mm 13.5mm 14mm 13.5mm;
    @bottom-left {{
      content: "Kastamonu Üniversitesi · Ağ ve Bilgi Güvenliği Final Projesi";
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 8pt;
      color: #64748b;
    }}
    @bottom-right {{
      content: "Sayfa " counter(page) " / " counter(pages);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 8pt;
      color: #475569;
      font-weight: 600;
    }}
  }}
  @page :first {{
    @bottom-left {{ content: none; }}
    @bottom-right {{ content: none; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    font-size: 9.0pt;
    line-height: 1.42;
    color: #1e293b;
    margin: 0;
    padding: 0;
  }}
  /* Header banner */
  .cover-banner {{
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
    color: #ffffff;
    border-radius: 9px;
    padding: 15px 19px 13px 19px;
    margin-bottom: 10px;
  }}
  .cover-uni {{
    font-size: 8.2pt;
    letter-spacing: 0.6px;
    text-transform: uppercase;
    color: #bfdbfe;
    font-weight: 600;
    margin-bottom: 4px;
  }}
  .cover-title {{
    font-size: 16pt;
    font-weight: 800;
    line-height: 1.2;
    margin: 0 0 4px 0;
    color: #ffffff;
  }}
  .cover-sub {{
    font-size: 9.2pt;
    color: #e2e8f0;
    margin: 0 0 10px 0;
  }}
  .meta-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 6px;
    border-top: 1px solid rgba(255,255,255,0.2);
    padding-top: 8px;
    font-size: 8.0pt;
  }}
  .meta-item span {{ display: block; color: #93c5fd; font-size: 7.6pt; text-transform: uppercase; letter-spacing: 0.4px; }}
  .meta-item strong {{ color: #ffffff; font-weight: 600; }}

  /* KPI cards */
  .kpi-row {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin: 12px 0 14px 0;
  }}
  .kpi-card {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-top: 3px solid #2563eb;
    border-radius: 7px;
    padding: 8px 10px;
    text-align: center;
  }}
  .kpi-card.green {{ border-top-color: #059669; }}
  .kpi-card.amber {{ border-top-color: #d97706; }}
  .kpi-card.teal {{ border-top-color: #0d9488; }}
  .kpi-val {{ font-size: 13.5pt; font-weight: 800; color: #0f172a; line-height: 1.2; }}
  .kpi-lbl {{ font-size: 7.8pt; color: #475569; margin-top: 2px; }}

  h1 {{
    font-size: 11.4pt;
    font-weight: 700;
    color: #0f172a;
    border-bottom: 1.8px solid #2563eb;
    padding-bottom: 2px;
    margin: 11px 0 6px 0;
    page-break-after: avoid;
  }}
  h2 {{
    font-size: 9.8pt;
    font-weight: 700;
    color: #1e3a8a;
    margin: 8px 0 4px 0;
    page-break-after: avoid;
  }}
  p {{ margin: 0 0 5.5px 0; text-align: justify; }}
  ul, ol {{ margin: 3px 0 6px 0; padding-left: 17px; }}
  li {{ margin-bottom: 2.5px; }}

  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0 8px 0;
    font-size: 8.1pt;
    page-break-inside: avoid;
  }}
  th {{
    background: #1e293b;
    color: #ffffff;
    text-align: left;
    padding: 4.5px 6px;
    font-weight: 600;
    border: 1px solid #1e293b;
  }}
  td {{
    padding: 4px 6px;
    border: 1px solid #cbd5e1;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .good {{ color: #047857; font-weight: 700; }}
  .bad {{ color: #b91c1c; font-weight: 700; }}

  .fig-box {{
    margin: 6px 0 8px 0;
    text-align: center;
    page-break-inside: avoid;
  }}
  .fig-box img {{
    max-width: 96%;
    max-height: 235px;
    width: auto;
    height: auto;
    border: 1px solid #e2e8f0;
    border-radius: 5px;
  }}
  .fig-cap {{
    font-size: 7.9pt;
    color: #475569;
    margin-top: 3px;
    font-style: italic;
  }}

  pre {{
    background: #0f172a;
    color: #e2e8f0;
    border-radius: 5px;
    padding: 6.5px 9px;
    font-family: "SF Mono", Menlo, Consolas, monospace;
    font-size: 7.3pt;
    line-height: 1.35;
    overflow-x: auto;
    margin: 5px 0 7px 0;
    page-break-inside: avoid;
    white-space: pre-wrap;
    word-break: break-all;
  }}
  code {{
    font-family: "SF Mono", Menlo, Consolas, monospace;
    font-size: 8.5pt;
    background: #f1f5f9;
    color: #0f172a;
    padding: 1px 4px;
    border-radius: 3px;
  }}
  .callout {{
    background: #eff6ff;
    border-left: 3.5px solid #2563eb;
    padding: 8px 11px;
    border-radius: 0 6px 6px 0;
    margin: 8px 0 10px 0;
    font-size: 9pt;
    page-break-inside: avoid;
  }}
  .callout.warn {{
    background: #fffbeb;
    border-left-color: #d97706;
  }}
  .page-break {{ page-break-before: always; }}
</style>
</head>
<body>

<div class="cover-banner">
  <div class="cover-uni">Kastamonu Üniversitesi · Mühendislik ve Mimarlık Fakültesi · Bilgisayar Mühendisliği</div>
  <div class="cover-title">Bant Genişliği Yönetimi ve Hizmet Kalitesi (QoS) Laboratuvar Raporu</div>
  <div class="cover-sub">Linux HTB, FQ-CoDel, DSCP Önceliklendirme ve Kullanıcı Başına Sınırlama ile Yoğun Ağda Kritik Trafik Garantisi</div>
  <div class="meta-grid">
    <div class="meta-item"><span>Ders</span><strong>Ağ ve Bilgi Güvenliği (2026 Güz)</strong></div>
    <div class="meta-item"><span>Öğretim Üyesi</span><strong>Dr. Öğr. Üyesi Ahmet Nusret ÖZALP</strong></div>
    <div class="meta-item"><span>Öğrenci</span><strong>Süleyman Kaplan (234410107)</strong></div>
    <div class="meta-item"><span>Tarih</span><strong>29 Aralık 2026</strong></div>
    <div class="meta-item"><span>Test Ortamı</span><strong>Ubuntu 24.04 · Kernel 6.8 · ip netns</strong></div>
    <div class="meta-item"><span>Kaynak Kod Deposu</span><strong>github.com/suleymankaplan/qos-bandwidth-management</strong></div>
  </div>
</div>

<div class="kpi-row">
  <div class="kpi-card green">
    <div class="kpi-val">-%{f"{rtt_drop_htb:.1f}".replace(".", ",")}</div>
    <div class="kpi-lbl">Ortalama RTT Düşüşü<br>(335,7 ms → 10,02 ms)</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-val">-%{f"{jitter_drop:.1f}".replace(".", ",")}</div>
    <div class="kpi-lbl">VoIP Jitter İyileşmesi<br>(0,973 ms → 0,040 ms)</div>
  </div>
  <div class="kpi-card amber">
    <div class="kpi-val">%0,00</div>
    <div class="kpi-lbl">VoIP ve Video Kaybı<br>(12.417 pakette 0 kayıp)</div>
  </div>
  <div class="kpi-card teal">
    <div class="kpi-val">7,54 Mbit/s</div>
    <div class="kpi-lbl">Kullanıcı Başı Tavan<br>(8 Mbit/s Limiter Garantisi)</div>
  </div>
</div>

<h1>1. Özet ve Proje Hedefi</h1>
<p>Modern kurumsal ağlarda ve paylaşımlı internet çıkışlarında, tek bir kullanıcının başlattığı çoklu TCP indirme veya yedekleme akışları darboğaz yönlendirici kuyruklarını tamamen doldurarak <strong>tampon şişmesine (bufferbloat)</strong> yol açar. Bu durum, bant genişliği ihtiyacı düşük olmasına karşın gecikmeye ve seğirmeye (jitter) aşırı duyarlı olan sesli görüşme (VoIP), canlı video ve ağ yönetim trafiğini kullanılamaz hale getirir.</p>
<p>Bu projede, harici bir fiziksel cihaza bağlı kalmadan tek bir Linux makinesinde <strong>tamamen tekrarlanabilir</strong> dört ad alanlı (<code>ip netns</code>) bir test ağı kurulmuştur. Yönlendiricinin 20 Mbit/s kapasiteli WAN çıkışında sırasıyla geleneksel FIFO kuyruğu, yalnızca <strong>FQ-CoDel</strong> aktif kuyruk yönetimi ve tam hiyerarşik <strong>HTB + FQ-CoDel + DSCP + kullanıcı başına sınırlayıcı (limiter)</strong> mimarisi uygulanmıştır. Toplam altı senaryoda toplanan gerçek <code>iperf3</code> JSON çıktıları, <code>ping</code> ölçümleri, <code>tc</code> sınıf sayaçları ve <code>tcpdump</code> paket yakalama (<code>.pcap</code>) dosyaları ile kritik trafiğe sağlanan gecikme ve bant genişliği garantisi nicel olarak kanıtlanmıştır.</p>

<h1>2. Problem Tanımı ve Teorik Çerçeve</h1>
<p>Klasik ağ yönlendiricilerinde kullanılan ilk giren ilk çıkar (FIFO / <em>tail-drop</em>) kuyrukları, TCP tıkanıklık kontrolünün paket kaybı görene kadar pencere boyutunu büyütmesi yüzünden sürekli dolu kalır. 20 Mbit/s hızındaki bir hatta 500 paketlik bir FIFO tamponu dolduğunda, her yeni paket yaklaşık 300–500 ms boyunca kuyrukta beklemek zorunda kalır. Bu sorunu çözmek için projede dört tamamlayıcı mekanizma birleştirilmiştir:</p>
<ul>
  <li><strong>Trafik Şekillendirme (Traffic Shaping — HTB):</strong> Hiyerarşik Jeton Kovası (<em>Hierarchical Token Bucket</em>), çıkış hızını sabit bir tavanın altında tutarak kuyruk kontrolünü donanım veya ISS tamponundan alıp kendi yönlendiricimize çeker. Her trafik sınıfına garantili taban hız (<code>rate</code>) ve boş bant olduğunda ödünç alınabilecek tavan hız (<code>ceil</code>) tanımlanır.</li>
  <li><strong>Aktif Kuyruk Yönetimi (AQM — FQ-CoDel, RFC 8290):</strong> <em>Flow Queue Controlled Delay</em>, akışları özetleme (hash) ile ayrı alt kuyruklara böler. VoIP ve ICMP gibi seyrek akışları yeni akış listesinde öne alırken, kuyrukta kalış süresi (<em>sojourn time</em>) hedef eşik olan 5 ms'yi aşan yoğun TCP akışlarına erken paket düşürme uygulayarak tampon şişmesini kaynağında durdurur.</li>
  <li><strong>Paket İşaretleme ve Önceliklendirme (DiffServ / DSCP, RFC 4594):</strong> <code>iptables mangle</code> tablosu üzerinden VoIP ve kontrol paketleri <strong>EF (DSCP 46)</strong>, video akışları <strong>AF41 (DSCP 34)</strong>, ikinci kullanıcının normal verisi <strong>AF21 (DSCP 18)</strong> ve yüksek hacimli indirme trafiği <strong>BE (DSCP 0)</strong> olarak işaretlenir ve karşılık gelen HTB sınıflarına yönlendirilir.</li>
  <li><strong>Kullanıcı Başına Bant Genişliği Sınırı (Per-User Limiter):</strong> Yoğun tüketim yapan bir istemcinin (<code>user1</code>) ağ boşken bile hattın tamamını işgal etmesini önlemek için sınıf tavanı (<code>ceil 8mbit</code>) sabitlenir. Böylece diğer kullanıcılar (<code>user2</code>) bağlantı sayısından bağımsız olarak adil paylarına ulaşır.</li>
</ul>



<h1>3. Mimari Tasarım, Topoloji ve IP Planı</h1>
<p>Laboratuvar ortamı, Linux çekirdeğinin ağ yığınını tamamen yalıtan dört ayrı ağ ad alanı (<code>user1</code>, <code>user2</code>, <code>rtr</code> ve <code>srv</code>) üzerine kurulmuştur. İstemciler, <code>rtr</code> yönlendiricisi içindeki yazılım köprüsü (<code>br-lan</code>) aracılığıyla LAN alt ağında buluşur ve yönlendirme (<code>net.ipv4.ip_forward=1</code>) sonrası 20 Mbit/s darboğazlı WAN arayüzünden (<code>veth-r-wan</code>) hedef sunucuya ulaşır. Gerçekçi bir geniş alan ağı (WAN) gecikmesini yansıtmak amacıyla <code>srv</code> arayüzüne <code>netem</code> ile 10 ms temel yayılım gecikmesi eklenmiştir. Ayrıca sanal ağ kartlarında paket birleştirmenin (TSO, GSO, GRO) zamanlama ölçümlerini bozmasını engellemek için <code>ethtool</code> ile bu özellikler kapatılmıştır.</p>

<div class="fig-box">
  <img src="{svg_topo}" alt="Ağ Topolojisi ve IP Planı" />
  <div class="fig-cap">Şekil 1. Dört ağ ad alanlı (ip netns) laboratuvar topolojisi, IP planı ve 20 Mbit/s darboğaz noktası.</div>
</div>

<table>
  <thead>
    <tr>
      <th>Bileşen (netns)</th>
      <th>Arayüz</th>
      <th>IP Adresi / Maske</th>
      <th>Varsayılan Ağ Geçidi</th>
      <th>Görev ve Üretilen Trafik</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>user1</code></td>
      <td><code>veth-u1</code></td>
      <td><code>10.10.1.10/24</code></td>
      <td><code>10.10.1.1</code></td>
      <td>Ağır indirme kullanıcısı: 4 paralel TCP akışı (<code>5201</code>), 8 Mbit/s limiter hedefi</td>
    </tr>
    <tr>
      <td><code>user2</code></td>
      <td><code>veth-u2</code></td>
      <td><code>10.10.1.20/24</code></td>
      <td><code>10.10.1.1</code></td>
      <td>Kritik ve adil kullanıcı: VoIP UDP (<code>5203</code>), Video UDP (<code>5202</code>), Ping, TCP Bulk (<code>5204</code>)</td>
    </tr>
    <tr>
      <td><code>rtr</code> (LAN)</td>
      <td><code>br-lan</code></td>
      <td><code>10.10.1.1/24</code></td>
      <td>—</td>
      <td><code>veth-r-u1</code> ve <code>veth-r-u2</code> portlarını birleştiren Katman 2 köprü</td>
    </tr>
    <tr>
      <td><code>rtr</code> (WAN)</td>
      <td><code>veth-r-wan</code></td>
      <td><code>10.10.2.1/24</code></td>
      <td>—</td>
      <td>20 Mbit/s darboğaz, HTB + FQ-CoDel, <code>iptables mangle</code> DSCP ve <code>tcpdump</code> noktası</td>
    </tr>
    <tr>
      <td><code>srv</code></td>
      <td><code>veth-srv</code></td>
      <td><code>10.10.2.100/24</code></td>
      <td><code>10.10.2.1</code></td>
      <td><code>iperf3</code> sunucuları (port 5201–5204), ICMP hedefi ve 10 ms <code>netem</code> baz gecikmesi</td>
    </tr>
  </tbody>
</table>

<h1>4. Trafik Sınıfları, Kuyruk Hiyerarşisi ve Tekrarlanabilir Ayarlar</h1>
<p>Yönlendirici çıkış arayüzündeki (<code>veth-r-wan</code>) 20 Mbit/s toplam kapasite, garanti toplamı kök hızı aşmayacak biçimde dört yaprak sınıfa bölünmüştür (2 + 6 + 6 + 6 = 20 Mbit/s). HTB kuralları gereği her sınıf önce kendi <code>rate</code> garantisini alır; hatta boş kapasite varsa daha yüksek öncelikli (küçük <code>prio</code> değerli) sınıflar kendi <code>ceil</code> tavanına kadar bant ödünç alabilir. Her yaprak sınıfın altına eklenen bağımsız <code>fq_codel</code> kuyruğu, aynı sınıf içindeki alt akışlar arasında da adalet ve düşük gecikme sağlar.</p>

<div class="fig-box">
  <img src="{svg_qos}" alt="HTB ve FQ-CoDel Kuyruk Hiyerarşisi" />
  <div class="fig-cap">Şekil 2. 20 Mbit/s WAN çıkışında uygulanan HTB + FQ-CoDel kuyruk hiyerarşisi ve öncelik planı.</div>
</div>

<table>
  <thead>
    <tr>
      <th>HTB Sınıfı</th>
      <th>Trafik Türü ve Eşleşme</th>
      <th>DSCP Kodu</th>
      <th>Garanti (rate)</th>
      <th>Tavan (ceil)</th>
      <th>Öncelik</th>
      <th>Yaprak Kuyruk</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>1:10</code></td>
      <td>VoIP (UDP 5203) ve ICMP Ping</td>
      <td><code>EF (46 / 0x2e)</code></td>
      <td class="num">2 Mbit/s</td>
      <td class="num">4 Mbit/s</td>
      <td class="num">1 (En Yüksek)</td>
      <td><code>fq_codel</code> (target 5ms, interval 50ms)</td>
    </tr>
    <tr>
      <td><code>1:20</code></td>
      <td>Video Akışı (UDP 5202)</td>
      <td><code>AF41 (34 / 0x22)</code></td>
      <td class="num">6 Mbit/s</td>
      <td class="num">12 Mbit/s</td>
      <td class="num">2</td>
      <td><code>fq_codel</code> (target 5ms, interval 100ms)</td>
    </tr>
    <tr>
      <td><code>1:30</code></td>
      <td><code>user2</code> Normal/Bulk (TCP 5204)</td>
      <td><code>AF21 (18 / 0x12)</code></td>
      <td class="num">6 Mbit/s</td>
      <td class="num">10 Mbit/s</td>
      <td class="num">3</td>
      <td><code>fq_codel</code> (target 5ms, interval 100ms)</td>
    </tr>
    <tr>
      <td><code>1:40</code></td>
      <td><code>user1</code> Bulk (TCP 5201, varsayılan)</td>
      <td><code>BE (0 / 0x00)</code></td>
      <td class="num">6 Mbit/s</td>
      <td class="num">8 Mbit/s</td>
      <td class="num">4 (Limiter)</td>
      <td><code>fq_codel</code> (target 5ms, interval 100ms)</td>
    </tr>
  </tbody>
</table>



<h2>4.1 Tekrarlanabilir Yapılandırma Komutları</h2>
<p>Tüm topoloji kurulumu, QoS profilleri ve 6 senaryoluk test akışı GitHub deposundaki kabuk betikleri ile sıfır el müdahalesiyle yeniden üretilebilir. Aşağıdaki komut parçası, <code>scripts/apply_qos.sh</code> içindeki tam hiyerarşik <code>htb_qos</code> profilinin temelini göstermektedir:</p>

<pre># 1) 20 Mbit/s HTB kok kuyrugu ve 4 yaprak sinif (veth-r-wan)
tc qdisc add dev veth-r-wan root handle 1: htb default 40 r2q 10
tc class add dev veth-r-wan parent 1:  classid 1:1  htb rate 20mbit ceil 20mbit burst 32k cburst 32k
tc class add dev veth-r-wan parent 1:1 classid 1:10 htb rate 2mbit  ceil 4mbit  prio 1 burst 16k cburst 16k
tc class add dev veth-r-wan parent 1:1 classid 1:20 htb rate 6mbit  ceil 12mbit prio 2 burst 24k cburst 24k
tc class add dev veth-r-wan parent 1:1 classid 1:30 htb rate 6mbit  ceil 10mbit prio 3 burst 24k cburst 24k
tc class add dev veth-r-wan parent 1:1 classid 1:40 htb rate 6mbit  ceil 8mbit  prio 4 burst 24k cburst 24k

# 2) Her sinifa ozel FQ-CoDel aktif kuyruk yonetimi
tc qdisc add dev veth-r-wan parent 1:10 handle 10: fq_codel target 5ms interval 50ms  noecn
tc qdisc add dev veth-r-wan parent 1:20 handle 20: fq_codel target 5ms interval 100ms noecn
tc qdisc add dev veth-r-wan parent 1:30 handle 30: fq_codel target 5ms interval 100ms noecn
tc qdisc add dev veth-r-wan parent 1:40 handle 40: fq_codel target 5ms interval 100ms noecn

# 3) iptables mangle ile DSCP isaretleme ve HTB sinifina yonlendirme
iptables -t mangle -A POSTROUTING -o veth-r-wan -p udp --dport 5203 -j DSCP --set-dscp-class EF
iptables -t mangle -A POSTROUTING -o veth-r-wan -p udp --dport 5203 -j CLASSIFY --set-class 1:10
iptables -t mangle -A POSTROUTING -o veth-r-wan -p udp --dport 5202 -j DSCP --set-dscp-class AF41
iptables -t mangle -A POSTROUTING -o veth-r-wan -p udp --dport 5202 -j CLASSIFY --set-class 1:20
iptables -t mangle -A POSTROUTING -o veth-r-wan -s 10.10.1.20 -p tcp --dport 5204 -j DSCP --set-dscp-class AF21
iptables -t mangle -A POSTROUTING -o veth-r-wan -s 10.10.1.20 -p tcp --dport 5204 -j CLASSIFY --set-class 1:30
iptables -t mangle -A POSTROUTING -o veth-r-wan -s 10.10.1.10 -p tcp --dport 5201 -j DSCP --set-dscp-class BE
iptables -t mangle -A POSTROUTING -o veth-r-wan -s 10.10.1.10 -p tcp --dport 5201 -j CLASSIFY --set-class 1:40</pre>

<h2>4.2 Tekrarlanabilir Çalıştırma Adımları ve Depo Yapısı</h2>
<p>Projeyi herhangi bir güncel Linux sisteminde (veya Ubuntu 24.04 sanal makinesinde) baştan sona çalıştırmak için yalnızca dört komut yeterlidir:</p>
<pre>sudo bash scripts/setup_topology.sh     # 4 netns, br-lan ve IP yonlendirmesini kurar
sudo bash scripts/run_experiments.sh 20 # S1-S6 deneylerini kosar, JSON/log ve .pcap uretir
python3 scripts/analyze_results.py      # Tum iperf3 ve ping ciktilarindan summary.json olusturur
sudo bash scripts/teardown_topology.sh  # Tum gecici arayuz ve ad alanlarini temizler</pre>

<h1>5. Test Senaryoları ve Deney Yöntemi (S1–S6)</h1>
<p>Değerlendirme ölçütü olan en az beş senaryo gereksinimini aşmak üzere altı farklı senaryo tasarlanmış ve her biri 20 saniyelik gerçek trafik yükü (boş ağ testi 100 ICMP paketi) altında <code>tcpdump -s 128</code> kaydı eşliğinde yürütülmüştür:</p>

<table>
  <thead>
    <tr>
      <th>Senaryo</th>
      <th>QoS Profili</th>
      <th>Eşzamanlı Trafik Yükü</th>
      <th>Test Edilen Hipotez</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>S1</strong> · Boş Ağ Referans</td>
      <td><code>baseline</code> (FIFO 500)</td>
      <td>Yalnızca <code>user2</code> ICMP Ping (100 paket, 50 ms aralık)</td>
      <td>Arka plan yükü yokken taban gecikme (min RTT ~10 ms) ve sıfır kayıp doğrulaması.</td>
    </tr>
    <tr>
      <td><strong>S2</strong> · Bufferbloat</td>
      <td><code>baseline</code> (FIFO 500)</td>
      <td><code>user1</code> 4×TCP Bulk + <code>user2</code> VoIP (128 kbit/s UDP, 160 B) + Ping</td>
      <td>QoS kapalıyken tampon şişmesinin RTT, jitter ve VoIP paket kaybına yıkıcı etkisinin gözlenmesi.</td>
    </tr>
    <tr>
      <td><strong>S3</strong> · Yalnızca FQ-CoDel</td>
      <td><code>fq_codel</code> (20 Mbit/s)</td>
      <td>S2 ile birebir aynı trafik yükü (4×TCP + VoIP + Ping)</td>
      <td>Sınıf ayırmadan bile FQ-CoDel'in tampon şişmesini ve paket kaybını yok edip edemediğinin testi.</td>
    </tr>
    <tr>
      <td><strong>S4</strong> · Tam HTB + QoS</td>
      <td><code>htb_qos</code> (4 sınıf)</td>
      <td><code>user1</code> 4×TCP + <code>user2</code> Video (5 Mbit/s UDP) + VoIP + Ping</td>
      <td>Ağır indirme altında VoIP (EF) ve Video (AF41) akışlarının sıfır kayıp ve çok düşük jitter ile korunması.</td>
    </tr>
    <tr>
      <td><strong>S5</strong> · Kullanıcı Limiti</td>
      <td><code>htb_qos</code> (4 sınıf)</td>
      <td><code>user1</code> 4×TCP (<code>ceil 8mbit</code>) + <code>user2</code> 2×TCP (<code>ceil 10mbit</code>) + Ping</td>
      <td>Daha fazla bağlantı açan <code>user1</code>'in 8 Mbit/s tavanında tutulması ve <code>user2</code>'nin adil bant alması.</td>
    </tr>
    <tr>
      <td><strong>S6</strong> · DSCP &amp; PCAP</td>
      <td><code>htb_qos</code> kanıtı</td>
      <td><code>tshark</code>, <code>iptables -t mangle -v</code> ve <code>tc -s class</code> denetimi</td>
      <td>Gerçek <code>.pcap</code> çerçevelerinde DSCP 46/34/18/0 alanlarının ve sınıf sayaçlarının doğrulanması.</td>
    </tr>
  </tbody>
</table>

<div class="callout warn">
  <strong>Ölçüm Metodolojisi ve Sanallaştırma Gözlemi (S1):</strong> Deneyler Apple Silicon üzerinde Multipass (Ubuntu 24.04, Linux 6.8) sanal makinesinde yürütülmüştür. Boş ağ referansında (S1) hiçbir sürekli akış bulunmadığından Linux <code>NO_HZ</code> zamanlayıcısı ile sanallaştırma katmanının uyku/uyanma (<em>timer coalescing</em>) gecikmesi sebebiyle en düşük RTT <code>10,17 ms</code> olmasına karşın ortalama RTT <code>32,33 ms</code> ölçülmüştür. Aktif trafik başladığında vCPU uyanık kaldığından S3 ve S4 senaryolarında gerçek <code>10,02 ms</code> baz gecikmesi tam doğrulukla gözlemlenmiştir.
</div>



<h1>6. Deney Sonuçları ve Karşılaştırmalı Analiz</h1>
<p>Altı senaryodan elde edilen tüm gerçek <code>ping</code> ve <code>iperf3</code> ölçümleri Tablo 4'te özetlenmiştir. Veriler, kuyruk yönetimi olmadan 20 Mbit/s darboğazının kritik gerçek zamanlı uygulamalar için nasıl darboğaz krizine dönüştüğünü ve FQ-CoDel ile HTB'nin bu krizi nasıl çözdüğünü açıkça ortaya koymaktadır.</p>

<table>
  <thead>
    <tr>
      <th>Senaryo</th>
      <th>Ping Ort. RTT (ms)</th>
      <th>Ping Maks. RTT (ms)</th>
      <th>Ping mdev (ms)</th>
      <th>Ping Kayıp</th>
      <th>VoIP Jitter (ms)</th>
      <th>VoIP Kayıp</th>
      <th>Aktarım Hızları (Mbit/s)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>S1</strong> · Boş Ağ Referans</td>
      <td class="num">{s1['rtt_avg_ms']:.2f}</td>
      <td class="num">{s1['rtt_max_ms']:.2f}</td>
      <td class="num">{s1['rtt_mdev_ms']:.2f}</td>
      <td class="num good">%{s1['loss_pct']:.1f}</td>
      <td class="num">—</td>
      <td class="num">—</td>
      <td>Yük yok (yalnızca 100 ICMP)</td>
    </tr>
    <tr>
      <td><strong>S2</strong> · QoS Kapalı (FIFO)</td>
      <td class="num bad">{s2p['rtt_avg_ms']:.2f}</td>
      <td class="num bad">{s2p['rtt_max_ms']:.2f}</td>
      <td class="num bad">{s2p['rtt_mdev_ms']:.2f}</td>
      <td class="num bad">%{s2p['loss_pct']:.1f}</td>
      <td class="num bad">{s2v['jitter_ms']:.3f}</td>
      <td class="num bad">%{s2v['lost_pct']:.1f} (20/2000)</td>
      <td><code>user1</code>: <strong>{s2b['mbps']:.2f}</strong> · VoIP: {s2v['mbps']:.3f}</td>
    </tr>
    <tr>
      <td><strong>S3</strong> · Yalnızca FQ-CoDel</td>
      <td class="num good">{s3p['rtt_avg_ms']:.2f}</td>
      <td class="num good">{s3p['rtt_max_ms']:.2f}</td>
      <td class="num good">{s3p['rtt_mdev_ms']:.3f}</td>
      <td class="num good">%{s3p['loss_pct']:.1f}</td>
      <td class="num">{s3v['jitter_ms']:.3f}</td>
      <td class="num good">%{s3v['lost_pct']:.1f} (0/2000)</td>
      <td><code>user1</code>: <strong>{s3b['mbps']:.2f}</strong> · VoIP: {s3v['mbps']:.3f}</td>
    </tr>
    <tr>
      <td><strong>S4</strong> · HTB + FQ-CoDel</td>
      <td class="num good">{s4p['rtt_avg_ms']:.2f}</td>
      <td class="num good">{s4p['rtt_max_ms']:.2f}</td>
      <td class="num good">{s4p['rtt_mdev_ms']:.3f}</td>
      <td class="num good">%{s4p['loss_pct']:.1f}</td>
      <td class="num good">{s4v['jitter_ms']:.3f}</td>
      <td class="num good">%{s4v['lost_pct']:.1f} (0/2000)</td>
      <td><code>user1</code>: {s4b['mbps']:.2f} · Video: <strong>{s4vid['mbps']:.2f}</strong> (%0 kayıp) · VoIP: {s4v['mbps']:.3f}</td>
    </tr>
    <tr>
      <td><strong>S5</strong> · Kullanıcı Limiti</td>
      <td class="num good">{s5p['rtt_avg_ms']:.2f}</td>
      <td class="num">{s5p['rtt_max_ms']:.2f}</td>
      <td class="num">{s5p['rtt_mdev_ms']:.2f}</td>
      <td class="num good">%{s5p['loss_pct']:.1f}</td>
      <td class="num">—</td>
      <td class="num">—</td>
      <td><code>user1</code> (4×TCP): <strong>{s5u1['mbps']:.2f}</strong> · <code>user2</code> (2×TCP): <strong>{s5u2['mbps']:.2f}</strong></td>
    </tr>
  </tbody>
</table>

<h2>6.1 Gecikme (RTT) ve Bufferbloat Analizi</h2>
<p>QoS kapalıyken (S2), <code>user1</code> tarafından başlatılan dört paralel TCP akışı 500 paketlik FIFO tamponunu saniyeler içinde doldurmuş ve ortalama ping gecikmesini <strong>335,67 ms</strong> düzeyine fırlatmıştır (tepe değer <strong>533,07 ms</strong>, standart sapma <code>106,75 ms</code>). Kuyruk taştığında <code>pfifo</code> 126 paketi kuyruk sonundan düşürmüş (<em>tail-drop</em>), bu düşürmelerin 20'si doğrudan VoIP paketlerine denk gelmiştir.</p>
<p>Yalnızca FQ-CoDel etkinleştirildiğinde (S3), ortalama RTT <strong>10,35 ms</strong>'ye inmiş (<strong>%{rtt_drop_fq:.1f} iyileşme</strong>, ~32 kat düşüş), buna karşın <code>user1</code> indirme hızı 18,90 Mbit/s'ten 18,85 Mbit/s'e gerileyerek toplam verimde %0,3'ün altında ihmal edilebilir bir fark oluşmuştur. Bu bulgu, FQ-CoDel'in verimden ödün vermeden tampon şişmesini tamamen giderdiğini kanıtlar.</p>

<div class="fig-box">
  <img src="{c1}" alt="Senaryolara göre RTT karşılaştırması" />
  <div class="fig-cap">Şekil 3. Senaryolara göre ortalama ve maksimum ICMP Ping RTT değerleri (logaritmik ölçek).</div>
</div>

<div class="fig-box">
  <img src="{c2}" alt="Zaman içi RTT eğrisi" />
  <div class="fig-cap">Şekil 4. 20 saniyelik deney süresince anlık RTT değişimi: S2'de tipik TCP testere dişi şişmesi, S3 ve S4'te 10 ms'ye sabitlenen düz çizgi.</div>
</div>



<h2>6.2 VoIP ve Video Önceliklendirme Başarımı (S2, S3 ve S4)</h2>
<p>Yalnızca FQ-CoDel (S3) paket kaybını %1,0'dan %0,0'a indirip ortalama RTT'yi 10,35 ms'ye çekmiş olsa da, VoIP akışının seğirmesi (jitter) <code>0,764 ms</code> seviyesinde kalmıştır. Tam hiyerarşik HTB + DSCP + FQ-CoDel (S4) devreye alındığında ise VoIP (<code>1:10</code>, Prio 1, EF) tamamen izole edilmiş ve aynı anda <strong>5,00 Mbit/s UDP Video</strong> ile <strong>7,54 Mbit/s TCP indirme</strong> yükü varken bile VoIP jitter değeri <strong>0,040 ms</strong>'ye düşmüştür (S2'ye kıyasla <strong>%{jitter_drop:.1f} / 24 kat iyileşme</strong>). Video akışı da 10.417 paketin tamamını <strong>%0,0 kayıp</strong> ve <code>0,610 ms</code> jitter ile hedefe ulaştırmıştır.</p>

<div class="fig-box">
  <img src="{c3}" alt="VoIP Jitter ve Paket Kaybı" />
  <div class="fig-cap">Şekil 5. Yoğun arka plan yükü altında VoIP (UDP 128 kbit/s) jitter ve paket kaybı karşılaştırması.</div>
</div>

<h2>6.3 Kullanıcı Başına Sınırlama ve Adil Paylaşım (S5)</h2>
<p>Paylaşımlı bir ağda çoklu bağlantı (<code>-P 4</code>) açan saldırgan bir istemcinin diğer kullanıcıları ezmesini önlemek için S5 senaryosunda <code>user1</code> dört TCP akışı ile, <code>user2</code> ise yalnızca iki TCP akışı ile yarışmıştır. Geleneksel bir ağda 4 akışlı istemci bandın yaklaşık %67'sini alırken, HTB sınıf tavanları sayesinde <code>user1</code> <strong>7,54 Mbit/s</strong> (TCP yükü; L2/L3 başlıklarıyla ~8 Mbit/s tavan) sınırında kilitlenmiş, <code>user2</code> ise daha az bağlantıyla <strong>9,43 Mbit/s</strong> elde etmiştir. Bu esnada kontrol/ping trafiğinin ortalama RTT'si <code>10,64 ms</code> ve kaybı <code>%0,0</code> olarak korunmuştur.</p>

<div class="fig-box">
  <img src="{c4}" alt="Bant Genişliği Dağılımı" />
  <div class="fig-cap">Şekil 6. Senaryolara göre sınıflar arası bant genişliği paylaşımı, 20 Mbit/s darboğazı ve 8 Mbit/s user1 tavanı.</div>
</div>



<h2>6.4 Linux <code>tc</code> Sınıf ve Kuyruk Sayaç Doğrulaması</h2>
<p>S4 deneyi sonunda yönlendiriciden alınan <code>tc -s class show dev veth-r-wan</code> çıktısı, paketlerin gerçekten öngörülen sınıflara dağıldığını ve yalnızca <code>user1</code> sınıfının tavan kısıtına takıldığını (<code>overlimits 9676</code>) doğrulamaktadır:</p>

<pre>class htb 1:1  root  (20M/20M) | Sent 33.41 MB  25,829 pkt (drop 0, overlimits 2)
class htb 1:10 prio1 ( 2M/ 4M) | Sent  0.41 MB   2,101 pkt (drop 0, overlimits 0)     # VoIP+ICMP
class htb 1:20 prio2 ( 6M/12M) | Sent 12.94 MB  10,418 pkt (drop 0, overlimits 5)     # Video 5M
class htb 1:40 prio4 ( 6M/ 8M) | Sent 20.06 MB  13,310 pkt (drop 0, overlimits 9,676) # user1 Limit

# S2 (FIFO) vs S3 (FQ-CoDel) qdisc karsilastirmasi:
S2 pfifo 100: limit 500p     -> Sent 36,711 pkt | dropped 126 (tail-drop -> 20 VoIP paketi kayip)
S3 fq_codel 100: target 5ms  -> Sent 34,967 pkt | dropped 493 (erken AQM -> 0 VoIP kayip, new_flow 2202)</pre>

<p>Bu karşılaştırmadaki kritik mühendislik bulgusu şudur: S3'te <code>fq_codel</code> toplamda daha fazla paket (493 vs 126) düşürmüş görünse de, bu düşürmelerin tamamı yalnızca yoğun TCP akışlarına erken tıkanıklık sinyali göndermek için yapılmıştır. Sonuçta <code>user1</code> TCP penceresini daraltarak 18,85 Mbit/s hızını korumuş, VoIP ve ICMP akışları ise tek bir paket dahi kaybetmemiştir.</p>

<h1>7. PCAP ve Paket İşaretleme (DSCP) Kanıtları (S6)</h1>
<p>Her senaryo boyunca yönlendiricinin WAN çıkış arayüzünde (<code>veth-r-wan</code>) <code>tcpdump -s 128</code> ile gerçek paket yakalama dosyaları kaydedilmiş ve Wireshark'ın komut satırı çözümleyicisi <code>tshark</code> ile doğrulanmıştır. Depodaki <code>pcaps/</code> klasöründe yer alan beş dosya toplam ~22 MB boyutundadır ve doğrudan Wireshark ile incelenebilir.</p>

<table>
  <thead>
    <tr>
      <th>PCAP Dosyası</th>
      <th>Boyut</th>
      <th>Toplam Çerçeve</th>
      <th>DSCP 0 (BE)</th>
      <th>DSCP 18 (AF21)</th>
      <th>DSCP 34 (AF41)</th>
      <th>DSCP 46 (EF)</th>
      <th>Doğrulama Notu</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>S1_idle_baseline.pcap</code></td>
      <td class="num">18 KB</td>
      <td class="num">191</td>
      <td class="num">186</td>
      <td class="num">0</td>
      <td class="num">0</td>
      <td class="num">0</td>
      <td>İşaretsiz boş ağ ICMP referansı</td>
    </tr>
    <tr>
      <td><code>S2_loaded_baseline_bufferbloat.pcap</code></td>
      <td class="num">6,6 MB</td>
      <td class="num">56.630</td>
      <td class="num">56.628</td>
      <td class="num">0</td>
      <td class="num">0</td>
      <td class="num">0</td>
      <td>QoS kapalı, tüm trafik BE (0)</td>
    </tr>
    <tr>
      <td><code>S3_loaded_fq_codel.pcap</code></td>
      <td class="num">6,1 MB</td>
      <td class="num">51.675</td>
      <td class="num">51.675</td>
      <td class="num">0</td>
      <td class="num">0</td>
      <td class="num">0</td>
      <td>Sınıfsız FQ-CoDel, tüm trafik BE (0)</td>
    </tr>
    <tr>
      <td><code>S4_htb_voip_video_priority.pcap</code></td>
      <td class="num">4,1 MB</td>
      <td class="num">33.159</td>
      <td class="num">20.887</td>
      <td class="num">0</td>
      <td class="num good">10.127</td>
      <td class="num good">2.143</td>
      <td>Video AF41 + VoIP/ICMP EF işaretli</td>
    </tr>
    <tr>
      <td><code>S5_per_user_limiter.pcap</code></td>
      <td class="num">5,3 MB</td>
      <td class="num">45.550</td>
      <td class="num">29.332</td>
      <td class="num good">16.022</td>
      <td class="num">0</td>
      <td class="num good">196</td>
      <td><code>user2</code> AF21 + Ping EF + <code>user1</code> BE</td>
    </tr>
  </tbody>
</table>

<p>Aşağıdaki <code>tshark</code> doğrulama komutları ve <code>S6_iptables_mangle.txt</code> çıktısı, IP başlığındaki <code>ip.dsfield.dscp</code> alanının kurallara birebir uygun biçimde yazıldığını göstermektedir:</p>

<pre># tshark ile S4 PCAP dosyasinda DSCP dagilimi dogrulamasi:
$ tshark -r pcaps/S4_htb_voip_video_priority.pcap -T fields -e ip.dsfield.dscp | sort | uniq -c | sort -rn
  20887 0     # BE   -> user1 TCP 5201 bulk + kontrol donus paketleri
  10127 34    # AF41 -> user2 UDP 5202 video akisi (1:20)
   2143 46    # EF   -> user2 UDP 5203 VoIP + ICMP ping (1:10)

# S5 iptables -t mangle -L POSTROUTING -v -n ozeti (kullanici basi ayrim):
  100   8400  DSCP / CLASSIFY 1:10  icmp           * -> *            DSCP set 0x2e (EF)
10425    25M  DSCP / CLASSIFY 1:30  tcp dpt:5204   10.10.1.20 -> *   DSCP set 0x12 (AF21)
10145    21M  DSCP / CLASSIFY 1:40  tcp dpt:5201   10.10.1.10 -> *   DSCP set 0x00 (BE)</pre>

<div class="callout">
  <strong>Doğrulama Bütünlüğü:</strong> Tüm ham <code>iperf3</code> JSON dosyaları, <code>ping</code> günlükleri, <code>tc -s</code> çıktıları, <code>iptables -t mangle</code> sayaçları ve beş adet <code>.pcap</code> yakalama dosyası <code>results/</code> ve <code>pcaps/</code> dizinlerinde eksiksiz biçimde GitHub deposunda paylaşılmıştır.
</div>

<h1>8. Sonuç ve Değerlendirme</h1>
<p>Bu çalışmada, 20 Mbit/s darboğaza sahip bir ağda kritik gerçek zamanlı trafiğin korunması amacıyla uçtan uca tekrarlanabilir bir Linux QoS laboratuvarı kurulmuş ve altı senaryoda gerçek paket trafiği ile sınanmıştır. Elde edilen temel mühendislik bulguları aşağıda özetlenmiştir:</p>
<ol>
  <li><strong>Bufferbloat'un Ortadan Kaldırılması:</strong> Yalnızca <code>fq_codel</code> kullanımı dahi yoğun TCP yükü altında ortalama ping gecikmesini <code>335,67 ms</code>'ten <code>10,35 ms</code>'ye indirerek <strong>%{rtt_drop_fq:.1f}</strong> iyileşme sağlamış, üstelik toplam aktarım hızını neredeyse hiç düşürmemiştir (<code>18,90 → 18,85 Mbit/s</code>).</li>
  <li><strong>Gerçek Zamanlı Trafik Garantisi:</strong> Hiyerarşik HTB + DSCP + FQ-CoDel mimarisi (S4), hem 4 paralel TCP indirmesi hem 5 Mbit/s video akışı sürerken ortalama ping gecikmesini <strong>10,02 ms</strong>'ye (<code>mdev 0,037 ms</code>), VoIP seğirmesini ise <strong>0,040 ms</strong>'ye çekmiş ve toplam 12.417 VoIP/video paketinde <strong>%0,00 paket kaybı</strong> elde etmiştir.</li>
  <li><strong>Kullanıcı Başına Adalet ve Sınırlama:</strong> S5 senaryosunda <code>user1</code> için tanımlanan <code>ceil 8mbit</code> tavanı, 4 paralel TCP akışına rağmen <code>7,54 Mbit/s</code> düzeyinde kesin olarak çalışmış ve yalnızca 2 bağlantı açan <code>user2</code> kullanıcısının <code>9,43 Mbit/s</code> bant genişliğine kesintisiz erişmesini sağlamıştır.</li>
  <li><strong>Üretim Ortamına Uyarlanabilirlik:</strong> Geliştirilen yapılandırma doğrudan Linux tabanlı kurumsal güvenlik duvarlarına (OPNsense/pfSense benzeri HTB/FQ-CoDel yapıları, OpenWrt veya kurumsal Linux yönlendiriciler) aktarılabilir niteliktedir. Gelecek çalışmalarda giriş yönü (<em>ingress</em>) şekillendirmesi için <code>ifb</code> arayüzü ve CAKE (<em>Common Applications Kept Enhanced</em>) algoritmasının karşılaştırılması planlanabilir.</li>
</ol>

<h1>9. Kaynakça</h1>
<ol style="font-size: 8.8pt; line-height: 1.45;">
  <li>Hoeiland-Joergensen, T., McKenney, P., Taht, D., Gettys, J., &amp; Dumazet, E. (2018). <em>The Flow Queue CoDel Packet Scheduler and Active Queue Management Algorithm</em>. IETF RFC 8290.</li>
  <li>Babiarz, J., Chan, K., &amp; Baker, F. (2006). <em>Configuration Guidelines for DiffServ Service Classes</em>. IETF RFC 4594.</li>
  <li>Nichols, K., &amp; Jacobson, V. (2012). Controlling Queue Delay. <em>Communications of the ACM</em>, 55(7), 42–50.</li>
  <li>Linux Kernel Documentation &amp; <code>iproute2</code> Manual Pages: <code>tc(8)</code>, <code>tc-htb(8)</code>, <code>tc-fq_codel(8)</code>, <code>tc-netem(8)</code>, <code>ip-netns(8)</code>.</li>
  <li>Dr. Öğr. Üyesi Ahmet Nusret ÖZALP, <em>Ağ ve Bilgi Güvenliği Ders Notları</em> (Bölüm 15: SDN, Modern Ağlar ve QoS Şekillendirme/Denetleme), Kastamonu Üniversitesi, 2026 Güz.</li>
  <li>Proje Kaynak Kod Deposu ve Ham Kanıt Dosyaları: <a href="{GITHUB_URL}" style="color:#1d4ed8;text-decoration:none;">{GITHUB_URL}</a></li>
</ol>

</body>
</html>
"""


def build_docx(summary: dict, topo_png: Path, qos_png: Path, out_docx: Path):
    s1 = summary["S1_idle_baseline"]["ping"]
    s2p = summary["S2_loaded_baseline"]["ping"]
    s2b = summary["S2_loaded_baseline"]["user1_bulk"]
    s2v = summary["S2_loaded_baseline"]["user2_voip"]
    s3p = summary["S3_loaded_fq_codel"]["ping"]
    s3b = summary["S3_loaded_fq_codel"]["user1_bulk"]
    s3v = summary["S3_loaded_fq_codel"]["user2_voip"]
    s4p = summary["S4_htb_qos"]["ping"]
    s4b = summary["S4_htb_qos"]["user1_bulk"]
    s4vid = summary["S4_htb_qos"]["user2_video"]
    s4v = summary["S4_htb_qos"]["user2_voip"]
    s5p = summary["S5_per_user_limiter"]["ping"]
    s5u1 = summary["S5_per_user_limiter"]["user1_bulk"]
    s5u2 = summary["S5_per_user_limiter"]["user2_bulk"]

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(1.8)
        sec.bottom_margin = Cm(1.8)
        sec.left_margin = Cm(1.8)
        sec.right_margin = Cm(1.8)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    style.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    def add_heading_tr(text: str, level: int = 1):
        h = doc.add_heading(text, level=level)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A) if level == 1 else RGBColor(0x1E, 0x3A, 0x8A)
        return h

    def add_table(headers, rows):
        t = doc.add_table(rows=1 + len(rows), cols=len(headers))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for j, h in enumerate(headers):
            c = t.rows[0].cells[j]
            c.text = h
            for p in c.paragraphs:
                for r in p.runs:
                    r.bold = True
                    r.font.size = Pt(9)
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                c = t.rows[i + 1].cells[j]
                c.text = str(val)
                for p in c.paragraphs:
                    for r in p.runs:
                        r.font.size = Pt(8.8)
        doc.add_paragraph()

    def add_fig(img_path: Path, caption: str, width_in: float = 6.2):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(img_path), width=Inches(width_in))
        cap = doc.add_paragraph(caption)
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in cap.runs:
            r.italic = True
            r.font.size = Pt(8.8)
            r.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = title.add_run("KASTAMONU ÜNİVERSİTESİ · BİLGİSAYAR MÜHENDİSLİĞİ\n")
    r1.bold = True
    r1.font.size = Pt(10)
    r1.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
    r2 = title.add_run("Bant Genişliği Yönetimi ve Hizmet Kalitesi (QoS) Laboratuvar Raporu\n")
    r2.bold = True
    r2.font.size = Pt(16)
    r2.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    r3 = title.add_run(
        "Ders: Ağ ve Bilgi Güvenliği (2026 Güz) · Öğretim Üyesi: Dr. Öğr. Üyesi Ahmet Nusret ÖZALP\n"
        f"Öğrenci: Süleyman Kaplan (234410107) · Tarih: 29 Aralık 2026 · GitHub: {GITHUB_URL}"
    )
    r3.font.size = Pt(9.5)
    r3.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    add_heading_tr("1. Özet ve Proje Hedefi", 1)
    doc.add_paragraph(
        "Bu projede, yoğun arka plan TCP trafiği altında kritik gerçek zamanlı akışlara (VoIP, video ve ICMP kontrol trafiği) "
        "düşük gecikme, düşük seğirme (jitter) ve sıfır paket kaybı garantisi sağlayan tekrarlanabilir bir Linux QoS laboratuvarı "
        "tasarlanmış ve altı senaryoda gerçek trafikle test edilmiştir. Yönlendirici darboğazında (20 Mbit/s) geleneksel FIFO, "
        "yalnızca FQ-CoDel ve tam hiyerarşik HTB + FQ-CoDel + DSCP + kullanıcı başına sınırlama (limiter) karşılaştırılmıştır."
    )

    add_heading_tr("2. Mimari Topoloji ve IP Planı", 1)
    doc.add_paragraph(
        "Dört yalıtılmış Linux ağ ad alanı (user1, user2, rtr, srv) kullanılarak tek makinede tam yalıtımlı yönlendirme topolojisi "
        "oluşturulmuştur. Yönlendiricinin veth-r-wan çıkışında 20 Mbit/s darboğaz, sunucu arayüzünde ise 10 ms baz WAN gecikmesi uygulanmıştır."
    )
    add_fig(topo_png, "Şekil 1. Dört ağ ad alanlı (ip netns) laboratuvar topolojisi ve IP planı.")
    add_table(
        ["Bileşen", "Arayüz", "IP / Maske", "Ağ Geçidi", "Görev"],
        [
            ["user1", "veth-u1", "10.10.1.10/24", "10.10.1.1", "4×TCP Bulk (5201), 8 Mbit/s limiter"],
            ["user2", "veth-u2", "10.10.1.20/24", "10.10.1.1", "VoIP (5203), Video (5202), Ping, TCP Bulk (5204)"],
            ["rtr (LAN/WAN)", "br-lan / veth-r-wan", "10.10.1.1 / 10.10.2.1", "—", "HTB + FQ-CoDel + DSCP + tcpdump"],
            ["srv", "veth-srv", "10.10.2.100/24", "10.10.2.1", "iperf3 sunucuları (5201-5204) ve 10 ms netem"],
        ],
    )

    add_heading_tr("3. Kuyruk Hiyerarşisi ve Trafik Sınıfları", 1)
    add_fig(qos_png, "Şekil 2. 20 Mbit/s WAN çıkışında uygulanan HTB + FQ-CoDel kuyruk hiyerarşisi.")
    add_table(
        ["HTB Sınıfı", "Trafik Türü", "DSCP", "Garanti (rate)", "Tavan (ceil)", "Öncelik", "Kuyruk"],
        [
            ["1:10", "VoIP (UDP 5203) & ICMP", "EF (46)", "2 Mbit/s", "4 Mbit/s", "1", "fq_codel (5ms/50ms)"],
            ["1:20", "Video (UDP 5202)", "AF41 (34)", "6 Mbit/s", "12 Mbit/s", "2", "fq_codel (5ms/100ms)"],
            ["1:30", "user2 Bulk (TCP 5204)", "AF21 (18)", "6 Mbit/s", "10 Mbit/s", "3", "fq_codel (5ms/100ms)"],
            ["1:40", "user1 Bulk (TCP 5201)", "BE (0)", "6 Mbit/s", "8 Mbit/s", "4 (Limiter)", "fq_codel (5ms/100ms)"],
        ],
    )

    add_heading_tr("4. Deney Sonuçları ve Karşılaştırmalı Analiz (S1–S5)", 1)
    add_table(
        ["Senaryo", "Ort. RTT (ms)", "Maks. RTT (ms)", "Ping Kayıp", "VoIP Jitter (ms)", "VoIP Kayıp", "Aktarım Hızları (Mbit/s)"],
        [
            ["S1 · Boş Ağ", f"{s1['rtt_avg_ms']:.2f}", f"{s1['rtt_max_ms']:.2f}", f"%{s1['loss_pct']:.1f}", "—", "—", "Yük yok (100 ICMP)"],
            ["S2 · QoS Kapalı (FIFO)", f"{s2p['rtt_avg_ms']:.2f}", f"{s2p['rtt_max_ms']:.2f}", f"%{s2p['loss_pct']:.1f}", f"{s2v['jitter_ms']:.3f}", f"%{s2v['lost_pct']:.1f} (20 pkt)", f"user1: {s2b['mbps']:.2f}, VoIP: {s2v['mbps']:.3f}"],
            ["S3 · FQ-CoDel", f"{s3p['rtt_avg_ms']:.2f}", f"{s3p['rtt_max_ms']:.2f}", f"%{s3p['loss_pct']:.1f}", f"{s3v['jitter_ms']:.3f}", f"%{s3v['lost_pct']:.1f} (0 pkt)", f"user1: {s3b['mbps']:.2f}, VoIP: {s3v['mbps']:.3f}"],
            ["S4 · HTB+FQ-CoDel", f"{s4p['rtt_avg_ms']:.2f}", f"{s4p['rtt_max_ms']:.2f}", f"%{s4p['loss_pct']:.1f}", f"{s4v['jitter_ms']:.3f}", f"%{s4v['lost_pct']:.1f} (0 pkt)", f"user1: {s4b['mbps']:.2f}, Video: {s4vid['mbps']:.2f}, VoIP: {s4v['mbps']:.3f}"],
            ["S5 · Kullanıcı Limiti", f"{s5p['rtt_avg_ms']:.2f}", f"{s5p['rtt_max_ms']:.2f}", f"%{s5p['loss_pct']:.1f}", "—", "—", f"user1 (4×TCP): {s5u1['mbps']:.2f}, user2 (2×TCP): {s5u2['mbps']:.2f}"],
        ],
    )
    add_fig(CHARTS / "chart1_rtt_comparison.png", "Şekil 3. Senaryolara göre ortalama ve maksimum ICMP Ping RTT değerleri.")
    add_fig(CHARTS / "chart2_rtt_timeseries.png", "Şekil 4. Yoğun yük altında zaman içi gecikme davranışı (Bufferbloat vs QoS).")
    add_fig(CHARTS / "chart3_voip_quality.png", "Şekil 5. Gerçek zamanlı VoIP jitter ve paket kaybı karşılaştırması.")
    add_fig(CHARTS / "chart4_bandwidth_allocation.png", "Şekil 6. Senaryolara göre bant genişliği dağılımı ve kullanıcı başına sınırlama.")

    add_heading_tr("5. PCAP ve DSCP Doğrulaması (S6)", 1)
    doc.add_paragraph(
        "Tüm senaryolarda veth-r-wan arayüzünden yakalanan gerçek .pcap dosyaları tshark ile doğrulanmıştır. "
        "S4 yakalamasında (33.159 çerçeve) 10.127 adet DSCP 34 (AF41 Video) ve 2.143 adet DSCP 46 (EF VoIP/ICMP) paketi; "
        "S5 yakalamasında (45.550 çerçeve) ise 16.022 adet DSCP 18 (AF21 user2) ve 196 adet DSCP 46 (EF) paketi doğrulanmıştır."
    )
    add_table(
        ["PCAP Dosyası", "Boyut", "Çerçeve", "DSCP 0 (BE)", "DSCP 18 (AF21)", "DSCP 34 (AF41)", "DSCP 46 (EF)"],
        [
            ["S1_idle_baseline.pcap", "18 KB", "191", "186", "0", "0", "0"],
            ["S2_loaded_baseline_bufferbloat.pcap", "6,6 MB", "56.630", "56.628", "0", "0", "0"],
            ["S3_loaded_fq_codel.pcap", "6,1 MB", "51.675", "51.675", "0", "0", "0"],
            ["S4_htb_voip_video_priority.pcap", "4,1 MB", "33.159", "20.887", "0", "10.127", "2.143"],
            ["S5_per_user_limiter.pcap", "5,3 MB", "45.550", "29.332", "16.022", "0", "196"],
        ],
    )

    add_heading_tr("6. Sonuç ve Kaynakça", 1)
    doc.add_paragraph(
        "HTB + FQ-CoDel + DSCP mimarisi, yoğun yük altında ortalama gecikmeyi %97,0 (335,67 ms → 10,02 ms), VoIP seğirmesini %95,9 "
        "(0,973 ms → 0,040 ms) azaltmış; VoIP ve 5 Mbit/s video akışlarında sıfır paket kaybı sağlamıştır. Kullanıcı başına 8 Mbit/s "
        "tavan sınırlaması, çoklu bağlantı açan kullanıcının diğer kullanıcıları engellemesini kesin olarak önlemiştir.\n\n"
        "Kaynakça: IETF RFC 8290 (FQ-CoDel), IETF RFC 4594 (DiffServ), Nichols & Jacobson (2012, CoDel), "
        "Linux iproute2/tc belgeleri ve Kastamonu Üniversitesi Ağ ve Bilgi Güvenliği ders notları."
    )
    doc.save(out_docx)


def main():
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    html_text = build_html(summary)
    html_path = DOCS / "Ag-ve-Bilgi-Guvenligi-QoS-Final-Raporu.html"
    pdf_path = DOCS / "Ag-ve-Bilgi-Guvenligi-QoS-Final-Raporu.pdf"
    docx_path = DOCS / "Ag-ve-Bilgi-Guvenligi-QoS-Final-Raporu.docx"

    html_path.write_text(html_text, encoding="utf-8")

    # PDF uretimi (Chrome headless)
    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # SVG'leri PNG'ye donusturup DOCX'e gom
    topo_png = DIAGRAMS / "architecture_topology.png"
    qos_png = DIAGRAMS / "qos_hierarchy.png"
    render_svg_to_png(DIAGRAMS / "architecture_topology.svg", topo_png, 1100, 448)
    render_svg_to_png(DIAGRAMS / "qos_hierarchy.svg", qos_png, 1100, 460)
    build_docx(summary, topo_png, qos_png, docx_path)

    # Gecici ara HTML'yi temiz tut (istenirse kaynak olarak kalsin veya silinsin)
    html_path.unlink(missing_ok=True)
    print(f"PDF  : {pdf_path} ({pdf_path.stat().st_size / 1024:.1f} KB)")
    print(f"DOCX : {docx_path} ({docx_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
