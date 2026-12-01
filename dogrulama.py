# -*- coding: utf-8 -*-
"""SQL_VEYAT v303 — Veri Doğrulama
Çalınan verinin gerçekten hedef siteye ait olup olmadığını kontrol eder.
V88: Ağırlıklar config.py'den gelir (test edilebilir)."""
import re, ipaddress
import config as CFG

# V88: Ağırlıklar config'ten
_AGIRLIK = CFG.DOGRULAMA_AGIRLIKLAR

def site_aidiyet_dogrula(hedef_domain, dosya_adi, icerik):
    """Çalınan dosyanın hedef siteye ait olup olmadığını doğrular.
    (hedef_domain, dosya_adi, icerik_bytes) → (oran_0_1, kanitlar_listesi)"""
    if not icerik or len(icerik) == 0:
        return 0.0, ["boş içerik"]

    text = icerik[:10000].decode("utf-8", errors="ignore")
    text_lower = text.lower()
    domain_lower = hedef_domain.lower()
    kanitlar = []
    puan = 0.0

    # 1) Domain doğrudan içerikte geçiyor mu? (EN GÜÇLÜ KANIT)
    if domain_lower in text_lower:
        puan += _AGIRLIK["domain"]
        kanitlar.append(f"domain '{hedef_domain}' içerikte bulundu")

    # 2) E-posta adreslerinde domain var mı?
    emails = re.findall(r'[\w.+-]+@([\w-]+\.[\w.-]+)', text)
    for e in emails:
        if domain_lower in e.lower():
            puan += _AGIRLIK["email"]
            kanitlar.append(f"e-posta domain eşleşmesi: @{e}")
            break

    # 3) URL'lerde domain var mı?
    urls = re.findall(r'https?://([\w-]+(?:\.[\w-]+)+)', text)
    for u in urls:
        if domain_lower in u.lower():
            puan += _AGIRLIK["url"]
            kanitlar.append(f"URL domain eşleşmesi: {u}")
            break

    # 4) Dosya yolu / config referansları
    if dosya_adi.endswith((".php", ".py", ".env", ".sql", ".json", ".yml", ".yaml", ".conf", ".ini")):
        config_kelimeleri = ["db_host", "db_user", "db_pass", "database",
                             "server", "host", "port", "app_key", "secret",
                             "api_key", "token", "session", "cookie"]
        bulunan_cfg = [k for k in config_kelimeleri if k in text_lower]
        if bulunan_cfg:
            puan += _AGIRLIK["config"]
            kanitlar.append(f"config değerleri: {bulunan_cfg[:5]}")

    # 5) .git dosyaları — repository URL'de domain var mı?
    if ".git" in dosya_adi:
        git_urls = re.findall(r'url\s*=\s*(\S+)', text, re.I)
        for gu in git_urls:
            if domain_lower in gu.lower():
                puan += _AGIRLIK["git"]
                kanitlar.append(f"git repo URL domain eşleşmesi: {gu}")
                break
        if "[core]" in text or "ref:" in text:
            puan += 0.1
            kanitlar.append("geçerli git formatı")

    # 6) Framework imzası (WordPress, Laravel, vb.)
    frameworkler = {
        "wordpress": ["wp-content", "wp-includes", "wp-config", "wordpress"],
        "laravel": ["laravel", "artisan", "storage/framework"],
        "django": ["django", "manage.py", "settings.py"],
        "node": ["node_modules", "package.json", "require("],
    }
    for fw, imzalar in frameworkler.items():
        if any(i in text_lower for i in imzalar):
            puan += _AGIRLIK["framework"]
            kanitlar.append(f"framework imzası: {fw} (zayıf kanıt)")
            break

    # 7) IP adresleri — sunucu IP'si içerikte var mı?
    ips = re.findall(r'\b(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\b', text)
    for ip in ips:
        try:
            ipaddress.ip_address(ip)
            if ip not in ("127.0.0.1", "0.0.0.0", "255.255.255.255"):
                puan += _AGIRLIK["ip"]
                kanitlar.append(f"IP adresi bulundu: {ip}")
                break
        except ValueError:
            pass

    # 8) Tarih/zaman damgası — dosya sitenin aktif döneminde mi?
    taryar = re.findall(r'(?:\d{4}[-/]\d{2}[-/]\d{2})', text)
    if taryar:
        kanitlar.append(f"tarih damgası: {taryar[0]} (bilgi)")

    # Skor sınırla
    puan = min(1.0, puan)

    # Eşik kontrolü
    if puan < CFG.DOGRULAMA_ESIGI:
        return puan, kanitlar + ["⚠ EŞİK ALTINDA — sahte olabilir"]

    return puan, kanitlar

def toplu_dogrula(hedef_domain, dosyalar):
    """Birden fazla dosyayı toplu doğrula.
    dosyalar: {dosya_adi: icerik_bytes}
    → {dosya_adi: (oran, kanitlar)}"""
    sonuclar = {}
    for ad, icerik in dosyalar.items():
        oran, kanitlar = site_aidiyet_dogrula(hedef_domain, ad, icerik)
        sonuclar[ad] = (oran, kanitlar)
    return sonuclar
