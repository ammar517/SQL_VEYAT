# -*- coding: utf-8 -*-
"""SQL_VEYAT v303 — Profesyonel Rapor Merkezi
TXT + JSON + HTML + PDF (opsiyonel) çıktısı.
"""
import os
import time
import json

# ══════════════════════════════════════════════════════════════════
# Renk sabitleri (terminal)
# ══════════════════════════════════════════════════════════════════
R  = "\033[91m"; G = "\033[92m"; Y = "\033[93m"
C  = "\033[96m"; W = "\033[0m"; B = "\033[1m"

RISK_RENK = {
    "KRİTİK": "#e74c3c",
    "YÜKSEK": "#e67e22",
    "ORTA":   "#f1c40f",
    "DÜŞÜK":  "#2ecc71",
    "BİLGİ":  "#3498db",
}


# ══════════════════════════════════════════════════════════════════
# TXT Rapor
# ══════════════════════════════════════════════════════════════════

def txt_rapor_olustur(ozet: dict, bulgular: list, koreler: list,
                      degisim: dict, host: str, out_dir: str) -> str:
    fp = os.path.join(out_dir, "SQL_VEYAT_v303_RAPOR.txt")
    with open(fp, "w", encoding="utf-8") as f:
        f.write("=" * 70 + "\n")
        f.write("  SQL_VEYAT v303 — PENTest & RED TEAM RAPORU\n")
        f.write(f"  Hedef : {host}\n")
        f.write(f"  Tarih : {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 70 + "\n\n")

        f.write("── ÖZET ──────────────────────────────────────────────────────\n")
        f.write(f"  Toplam Bulgu   : {ozet['toplam']}\n")
        f.write(f"  KRİTİK         : {ozet['kritik']}\n")
        f.write(f"  YÜKSEK         : {ozet['yuksek']}\n")
        f.write(f"  ORTA           : {ozet['orta']}\n")
        f.write(f"  DÜŞÜK/BİLGİ   : {ozet['dusuk']}\n")
        f.write(f"  En Yüksek CVSS : {ozet['max_cvss']}\n\n")

        if degisim.get("durum") == "karsilastirma":
            f.write("── DEĞİŞİM TESPİTİ ───────────────────────────────────────────\n")
            f.write(f"  {degisim['ozet']}\n")
            for y in degisim.get("yeni", []):
                f.write(f"  + YENİ : {y}\n")
            for y in degisim.get("kaybolan", []):
                f.write(f"  - GİTTİ: {y}\n")
            for y in degisim.get("degisen", []):
                f.write(f"  ~ DEĞİŞTİ: {y}\n")
            f.write("\n")

        if koreler:
            f.write("── RİSK KORELASYONU ──────────────────────────────────────────\n")
            for k in koreler:
                f.write(f"  [{k['risk']}] {k['kombo']} (CVSS {k['cvss']})\n")
                f.write(f"    → {k['aciklama']}\n")
            f.write("\n")

        f.write("── BULGULAR ──────────────────────────────────────────────────\n")
        for b in sorted(bulgular, key=lambda x: x.get("cvss_skor", 0), reverse=True):
            f.write(f"\n  [{b.get('cvss_risk','?')}] {b['yol']}\n")
            f.write(f"    Format  : {b.get('format','?')}\n")
            f.write(f"    Boyut   : {b.get('boyut',0)} B\n")
            f.write(f"    CVSS    : {b.get('cvss_skor', 0)} — {b.get('cvss_risk','?')}\n")
            f.write(f"    SHA-256 : {b.get('sha256','')[:16]}...\n")
            if b.get("onizleme"):
                f.write(f"    Önizleme: {b['onizleme'][:80]}...\n")

        f.write("\n" + "=" * 70 + "\n")
        f.write("  SQL_VEYAT v303 — @BY_SADRAZAM\n")
        f.write("=" * 70 + "\n")
    return fp


# ══════════════════════════════════════════════════════════════════
# JSON Rapor
# ══════════════════════════════════════════════════════════════════

def json_rapor_olustur(ozet: dict, bulgular: list, koreler: list,
                       degisim: dict, host: str, out_dir: str) -> str:
    fp = os.path.join(out_dir, "SQL_VEYAT_v303_RAPOR.json")
    veri = {
        "meta": {
            "arac":    "SQL_VEYAT v303",
            "host":    host,
            "zaman":   time.strftime("%Y-%m-%d %H:%M:%S"),
            "yazar":   "@BY_SADRAZAM",
        },
        "ozet":        ozet,
        "koreler":     koreler,
        "degisim":     degisim,
        "bulgular":    bulgular,
    }
    with open(fp, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)
    return fp


# ══════════════════════════════════════════════════════════════════
# HTML Rapor
# ══════════════════════════════════════════════════════════════════

def html_rapor_olustur(ozet: dict, bulgular: list, koreler: list,
                       degisim: dict, host: str, out_dir: str) -> str:
    fp = os.path.join(out_dir, "SQL_VEYAT_v303_RAPOR.html")

    # Bulgular tablosu satırları
    satirlar = ""
    for b in sorted(bulgular, key=lambda x: x.get("cvss_skor", 0), reverse=True):
        risk = b.get("cvss_risk", "BİLGİ")
        renk = RISK_RENK.get(risk, "#888")
        satirlar += f"""
        <tr>
          <td><span class="badge" style="background:{renk}">{risk}</span></td>
          <td><code>{b['yol']}</code></td>
          <td>{b.get('format','?')}</td>
          <td>{b.get('cvss_skor',0)}</td>
          <td>{b.get('boyut',0):,} B</td>
          <td><small>{b.get('sha256','')[:12]}…</small></td>
        </tr>"""

    # Korelasyon satırları
    korel_satirlar = ""
    for k in koreler:
        renk = RISK_RENK.get(k["risk"], "#888")
        korel_satirlar += f"""
        <tr>
          <td><span class="badge" style="background:{renk}">{k['risk']}</span></td>
          <td>{k['kombo']}</td>
          <td>{k['cvss']}</td>
          <td>{k['aciklama']}</td>
        </tr>"""

    # Değişim tablosu
    degisim_html = ""
    if degisim.get("durum") == "karsilastirma":
        degisim_html = f"<p class='change-summary'>{degisim['ozet']}</p>"
        for y in degisim.get("yeni", []):
            degisim_html += f"<div class='new'>+ YENİ: <code>{y}</code></div>"
        for y in degisim.get("kaybolan", []):
            degisim_html += f"<div class='gone'>− GİTTİ: <code>{y}</code></div>"
        for y in degisim.get("degisen", []):
            degisim_html += f"<div class='changed'>~ DEĞİŞTİ: <code>{y}</code></div>"

    html = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SQL_VEYAT v303 — {host}</title>
<style>
:root {{
  --bg: #0d1117; --card: #161b22; --border: #30363d;
  --text: #c9d1d9; --accent: #58a6ff;
  --kritik: #e74c3c; --yuksek: #e67e22; --orta: #f1c40f;
  --dusuk: #2ecc71; --bilgi: #3498db;
}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--bg);color:var(--text);font-family:'Segoe UI',sans-serif;padding:20px}}
h1{{color:var(--accent);font-size:1.6rem;margin-bottom:4px}}
h2{{color:var(--accent);font-size:1.1rem;margin:24px 0 10px;border-bottom:1px solid var(--border);padding-bottom:6px}}
.meta{{color:#8b949e;font-size:.85rem;margin-bottom:24px}}
.cards{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:24px}}
.card{{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:16px 20px;min-width:120px;text-align:center}}
.card .num{{font-size:2rem;font-weight:700}}
.card .lbl{{font-size:.75rem;color:#8b949e;text-transform:uppercase;margin-top:4px}}
.card.kritik .num{{color:var(--kritik)}}
.card.yuksek .num{{color:var(--yuksek)}}
.card.orta   .num{{color:var(--orta)}}
.card.dusuk  .num{{color:var(--dusuk)}}
.card.cvss   .num{{color:var(--accent)}}
table{{width:100%;border-collapse:collapse;font-size:.87rem}}
th,td{{padding:8px 10px;text-align:left;border-bottom:1px solid var(--border)}}
th{{color:#8b949e;font-weight:600;background:var(--card)}}
tr:hover{{background:#1c2128}}
.badge{{padding:2px 8px;border-radius:4px;color:#fff;font-size:.78rem;font-weight:600}}
code{{background:#1c2128;padding:1px 5px;border-radius:3px;font-size:.83rem}}
.new{{color:#2ecc71;padding:3px 0}}.gone{{color:#e74c3c;padding:3px 0}}
.changed{{color:#f1c40f;padding:3px 0}}.change-summary{{margin-bottom:8px;color:#8b949e}}
footer{{margin-top:40px;text-align:center;color:#8b949e;font-size:.8rem}}
</style>
</head>
<body>
<h1>🛡 SQL_VEYAT v303 — PenTest Raporu</h1>
<div class="meta">Hedef: <strong>{host}</strong> &nbsp;|&nbsp; Tarih: {time.strftime('%Y-%m-%d %H:%M:%S')} &nbsp;|&nbsp; @BY_SADRAZAM</div>

<div class="cards">
  <div class="card"><div class="num">{ozet['toplam']}</div><div class="lbl">Toplam Bulgu</div></div>
  <div class="card kritik"><div class="num">{ozet['kritik']}</div><div class="lbl">Kritik</div></div>
  <div class="card yuksek"><div class="num">{ozet['yuksek']}</div><div class="lbl">Yüksek</div></div>
  <div class="card orta"><div class="num">{ozet['orta']}</div><div class="lbl">Orta</div></div>
  <div class="card dusuk"><div class="num">{ozet['dusuk']}</div><div class="lbl">Düşük/Bilgi</div></div>
  <div class="card cvss"><div class="num">{ozet['max_cvss']}</div><div class="lbl">Max CVSS</div></div>
</div>

{('<h2>🔗 Risk Korelasyonu</h2><table><thead><tr><th>Risk</th><th>Kombo</th><th>CVSS</th><th>Açıklama</th></tr></thead><tbody>' + korel_satirlar + '</tbody></table>') if koreler else ''}

{('<h2>🔄 Değişim Tespiti</h2>' + degisim_html) if degisim_html else ''}

<h2>📋 Bulgular</h2>
<table>
  <thead>
    <tr><th>Risk</th><th>Yol</th><th>Format</th><th>CVSS</th><th>Boyut</th><th>SHA-256</th></tr>
  </thead>
  <tbody>{satirlar}</tbody>
</table>

<footer>SQL_VEYAT v303 &mdash; @BY_SADRAZAM &mdash; Bu rapor yalnızca yasal ve yetkili test için kullanılabilir.</footer>
</body>
</html>"""

    with open(fp, "w", encoding="utf-8") as f:
        f.write(html)
    return fp


# ══════════════════════════════════════════════════════════════════
# PDF Rapor (opsiyonel — weasyprint varsa)
# ══════════════════════════════════════════════════════════════════

def pdf_rapor_olustur(html_fp: str, out_dir: str) -> str | None:
    """HTML → PDF. weasyprint veya pdfkit kuruluysa çalışır."""
    pdf_fp = html_fp.replace(".html", ".pdf")
    try:
        import weasyprint
        weasyprint.HTML(filename=html_fp).write_pdf(pdf_fp)
        return pdf_fp
    except ImportError:
        pass
    try:
        import pdfkit
        pdfkit.from_file(html_fp, pdf_fp)
        return pdf_fp
    except ImportError:
        pass
    return None  # PDF oluşturulamadı — normal, HTML yeterli


# ══════════════════════════════════════════════════════════════════
# Birleşik rapor oluşturucu
# ══════════════════════════════════════════════════════════════════

def tum_raporlari_olustur(evidence_collector, degisim: dict,
                           host: str, out_dir: str) -> dict:
    """Evidence Collector'dan tüm rapor formatlarını oluştur."""
    ozet    = evidence_collector.ozet()
    bulgular = evidence_collector.bulgular
    koreler  = evidence_collector.risk_korelasyon()

    txt_fp  = txt_rapor_olustur(ozet, bulgular, koreler, degisim, host, out_dir)
    json_fp = json_rapor_olustur(ozet, bulgular, koreler, degisim, host, out_dir)
    html_fp = html_rapor_olustur(ozet, bulgular, koreler, degisim, host, out_dir)
    pdf_fp  = pdf_rapor_olustur(html_fp, out_dir)

    return {
        "txt":  txt_fp,
        "json": json_fp,
        "html": html_fp,
        "pdf":  pdf_fp,
    }
