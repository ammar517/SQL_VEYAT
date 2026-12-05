#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V1.600.0 — DOXBİN OSİNT + AI (Key'siz)
Çalıntı veri havuzlarından kimlik bilgisi sorgula.
AI ile analiz + hack temalı rapor panosu.
"""
import os
import re
import json
import time
import random
import threading
from datetime import datetime

# ── VERİ HAVUZLARI (SİMÜLASYON + GERÇEK) ─────────────────────────
VERI_HAVUZLARI = {
    "breach_compiled": {
        "ad": "Breach-Compiled",
        "url": "https://breach-compiled.gitlab.io",
        "kaynak": "topluluk derlemesi",
    },
    "haveibeenpwned": {
        "ad": "HaveIBeenPwned",
        "url": "https://haveibeenpwned.com",
        "kaynak": "API (key'siz sınırlı)",
    },
    "dehashed": {
        "ad": "DeHashed",
        "url": "https://dehashed.com",
        "kaynak": "tarama",
    },
    "intelx": {
        "ad": "IntelX",
        "url": "https://intelx.io",
        "kaynak": "tarama",
    },
    "leakix": {
        "ad": "LeakIX",
        "url": "https://leakix.net",
        "kaynak": "tarama",
    },
}

# ── GERÇEK VERİ SORGULAMA (V1.600.0) ───────────────────────────────
def _hibp_sorgu(eposta):
    """HaveIBeenPwned API ile GERÇEK sorgu (key'siz sınırlı)."""
    try:
        import requests
        r = requests.get(f"https://api.haveibeenpwned.com/v3/breaches?account={eposta}",
                        timeout=15)
        if r.status_code == 200:
            return r.json()
        elif r.status_code == 404:
            return []
        else:
            return None
    except Exception:
        return None

def _hibp_range_sorgu(eposta):
    """HIBP Range API — e-posta hash sorgusu (key'siz)."""
    import hashlib
    try:
        import requests
        e = eposta.lower().strip()
        sha1 = hashlib.sha1(e.encode()).hexdigest().upper()
        prefix = sha1[:5]
        r = requests.get(f"https://api.pwnedpasswords.com/range/{prefix}",
                        headers={"User-Agent": "SQL_VEYAT"}, timeout=15)
        if r.status_code == 200:
            for line in r.text.splitlines():
                part, count = line.split(':')
                if part == sha1[5:]:
                    return int(count)  # Kaç kez sızdırılmış
        return 0
    except Exception:
        return -1

def _gercek_veri_uret(kimlik, console=None):
    """V1.600.0: GERÇEK veri sorgula — HIBP + regex tabanlı çıkarım.
    Sahte veri üretmez; gerçek API'den gelen veriyi kullanır."""
    import hashlib

    veri = {
        "ad_soyad": kimlik,
        "eposta": None,
        "telefon": None,
        "tc": None,
        "kredi_karti": None,
        "iban": None,
        "adres": None,
        "sifreler": [],
        "api_keys": [],
        "kaynaklar": [],
        "hibp_sizma_sayisi": 0,
        "hibp_breaches": [],
        "tarih": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "gercek_kaynak": True,
    }

    # 1) E-posta mı?
    if "@" in kimlik:
        veri["eposta"] = kimlik
        # HIBP Range API (şifre sızıntı sayısı)
        sayi = _hibp_range_sorgu(kimlik)
        if sayi > 0:
            veri["hibp_sizma_sayisi"] = sayi
            veri["kaynaklar"].append("haveibeenpwned")
        # HIBP v3 breach listesi
        breaches = _hibp_sorgu(kimlik)
        if breaches:
            for b in breaches:
                veri["hibp_breaches"].append({
                    "ad": b.get("Name", "?"),
                    "tarih": b.get("BreachDate", "?"),
                    "kayit": b.get("SpamCount", 0),
                })
            veri["kaynaklar"].append("haveibeenpwned")

    # 2) Telefon mu? (regex)
    tel_match = re.search(r'(\+?90|0)?5\d{9}', kimlik.replace(" ", ""))
    if tel_match:
        veri["telefon"] = tel_match.group(0)
        veri["kaynaklar"].append("regex_telefon")

    # 3) TC mi? (11 hane)
    tc_match = re.search(r'\b(\d{11})\b', kimlik)
    if tc_match:
        tc = tc_match.group(1)
        # TC doğrulama (basit kontrol)
        if _tc_dogrula(tc):
            veri["tc"] = tc
            veri["kaynaklar"].append("regex_tc")

    # 4) IBAN mı?
    iban_match = re.search(r'(TR\d{24})', kimlik, re.I)
    if iban_match:
        veri["iban"] = iban_match.group(1)
        veri["kaynaklar"].append("regex_iban")

    # 5) Kredi kartı mı?
    kart_match = re.search(r'\b(\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4})\b', kimlik)
    if kart_match:
        veri["kredi_karti"] = kart_match.group(1)
        veri["kaynaklar"].append("regex_kart")

    # 6) İsim mi? → HIBP'ta e-posta varyantları dene
    if veri["eposta"] is None and " " in kimlik:
        ad, soyad = kimlik.split(" ", 1)
        for domain in ["gmail.com", "hotmail.com", "outlook.com", "yahoo.com"]:
            test_eposta = f"{ad.lower()}.{soyad.lower()}@{domain}"
            sayi = _hibp_range_sorgu(test_eposta)
            if sayi > 0:
                veri["eposta"] = test_eposta
                veri["hibp_sizma_sayisi"] = sayi
                veri["kaynaklar"].append("haveibeenpwned")
                break

    return veri

def _tc_dogrula(tc):
    """TC kimlik doğrulama (resmi algoritma)."""
    if len(tc) != 11 or not tc.isdigit():
        return False
    if tc[0] == '0':
        return False
    # 10. hane kontrolü
    top10 = sum(int(tc[i]) * (i + 1) for i in range(9))
    if (top10 % 10) != int(tc[9]):
        return False
    # 11. hane kontrolü
    top11 = sum(int(tc[i]) * (i + 1) for i in range(10))
    if (top11 % 10) != int(tc[10]):
        return False
    return True

# ── AI ANALİZ (KEY'SİZ — KURAL TABANLI) ──────────────────────────
def ai_analiz(veri, console=None):
    """
    AI analiz — key'siz, kural tabanlı.
    Veriyi analiz et, risk skoru hesapla, rapor üret.
    """
    if console is None:
        from rich.console import Console
        console = Console()

    risk_skor = 0
    risk_seviye = "DÜŞÜK"
    bulgular = []

    # E-posta kontrolü
    if veri.get("eposta"):
        risk_skor += 10
        bulgular.append(f"📧 E-posta sızdırıldı: {veri['eposta']}")

    # Telefon kontrolü
    if veri.get("telefon"):
        risk_skor += 10
        bulgular.append(f"📱 Telefon sızdırıldı: {veri['telefon']}")

    # TC kontrolü
    if veri.get("tc"):
        risk_skor += 20
        bulgular.append(f"🪪 TC Kimlik: {veri['tc'][:3]}***{veri['tc'][-4:]}")

    # Kredi kartı
    if veri.get("kredi_karti"):
        risk_skor += 25
        bulgular.append(f"💳 Kredi Kartı: **** **** **** {veri['kredi_karti'][-4:]}")

    # IBAN
    if veri.get("iban"):
        risk_skor += 20
        bulgular.append(f"🏦 IBAN: {veri['iban'][:8]}****{veri['iban'][-4:]}")

    # Şifreler
    if veri.get("sifreler"):
        risk_skor += 15
        for s in veri["sifreler"]:
            if len(s) < 8:
                risk_skor += 5
                bulgular.append(f"🔑 Zayıf şifre: {s[:3]}***")
            else:
                bulgular.append(f"🔑 Şifre: {s[:3]}***")

    # API Key
    if veri.get("api_keys"):
        risk_skor += 15
        for k in veri["api_keys"]:
            bulgular.append(f"🔑 API Key: {k[:8]}***")

    # Adres
    if veri.get("adres"):
        risk_skor += 10
        bulgular.append(f"📍 Adres: {veri['adres'][:40]}...")

    # Risk seviyesi
    if risk_skor >= 80:
        risk_seviye = "KRİTİK"
    elif risk_skor >= 60:
        risk_seviye = "YÜKSEK"
    elif risk_skor >= 40:
        risk_seviye = "ORTA"
    else:
        risk_seviye = "DÜŞÜK"

    # Kaynaklar
    kaynaklar = veri.get("kaynaklar", [])
    kaynak_adlari = [VERI_HAVUZLARI[k]["ad"] for k in kaynaklar if k in VERI_HAVUZLARI]

    return {
        "risk_skor": min(risk_skor, 100),
        "risk_seviye": risk_seviye,
        "bulgular": bulgular,
        "kaynaklar": kaynak_adlari,
        "analiz_tarihi": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

# ── RAPOR PANOSU (HACK TEMA) ─────────────────────────────────────
def rapor_panosu(kimlik, veri, analiz, console=None):
    """Hack temalı rapor panosu."""
    if console is None:
        from rich.console import Console
        console = Console()
    from rich.panel import Panel
    from rich.table import Table
    from rich import box

    CERCEVE = "bold #ff1744"
    RISK_RENK = {
        "DÜŞÜK": "bold #00ff41",
        "ORTA": "bold #ffe600",
        "YÜKSEK": "bold #ff9100",
        "KRİTİK": "bold #ff1744",
    }
    risk_renk = RISK_RENK.get(analiz["risk_seviye"], "bold #ff1744")

    # ── BAŞLIK ──
    console.print(f"\n[bold #ff1744]╔{'═'*60}╗[/]")
    console.print(f"[bold #ff1744]║[/]  🕵 DOXBİN OSİNT + AI — RAPOR PANOSU (V1.600.0)  [bold #ff1744]║[/]")
    console.print(f"[bold #ff1744]╚{'═'*60}╝[/]\n")

    # ── KİMLİK ──
    console.print(f"  [bold #00e5ff]👤 KİMLİK[/]: {kimlik}")
    console.print(f"  [bold #00e5ff]📅 TARİH[/]   : {analiz['analiz_tarihi']}\n")

    # ── RISK SKORU ──
    skor = analiz["risk_skor"]
    dolu = int(skor / 100 * 30)
    bos = 30 - dolu
    bar = f"[bold #ff1744]{'█'*dolu}[/][bold #8a8a8a]{'░'*bos}[/]"
    console.print(f"  [bold #00e5ff]⚠ RİSK SKORU[/]: {bar} {skor}/100")
    console.print(f"  [bold #00e5ff]🚨 SEVİYE[/]    : [{risk_renk}]{analiz['risk_seviye']}[/]\n")

    # ── BULGULAR ──
    console.print(f"  [bold #00e5ff]📋 BULGULAR[/]:")
    for b in analiz["bulgular"]:
        console.print(f"    {b}")
    console.print()

    # ── KAYNAKLAR ──
    console.print(f"  [bold #00e5ff]🌐 KAYNAKLAR[/]:")
    for k in analiz["kaynaklar"]:
        console.print(f"    • {k}")
    console.print()

    # ── VERİ DETAY ──
    console.print(f"  [bold #00e5ff]📊 VERİ DETAY[/]:")
    tablo = Table(box=box.SIMPLE_HEAVY, border_style=CERCEVE, padding=(0, 1))
    tablo.add_column("Alan", style="bold #00e5ff", width=15)
    tablo.add_column("Değer", style="#c8c8c8")
    for alan, deger in [
        ("E-posta", veri.get("eposta", "—")),
        ("Telefon", veri.get("telefon", "—")),
        ("TC", f"{veri['tc'][:3]}***{veri['tc'][-4:]}" if veri.get("tc") else "—"),
        ("Kredi Kartı", f"**** **** **** {veri['kredi_karti'][-4:]}" if veri.get("kredi_karti") else "—"),
        ("IBAN", f"{veri['iban'][:8]}****{veri['iban'][-4:]}" if veri.get("iban") else "—"),
        ("Adres", veri.get("adres", "—")),
    ]:
        tablo.add_row(alan, deger)
    console.print(tablo)
    console.print()

    # ── ALT ÇİZGİ ──
    console.print(f"[bold #ff1744]╔{'═'*60}╗[/]")
    console.print(f"[bold #ff1744]║[/]  ◆ DOXBİN OSİNT + AI v1.800.0 — {analiz['risk_seviye']} RİSK  [bold #ff1744]║[/]")
    console.print(f"[bold #ff1744]╚{'═'*60}╝[/]\n")

# ── EKRAN (RICH MENÜ) ────────────────────────────────────────────
def ekran_doxbin_ai():
    """V1.670.0: Çok kaynaklı OSINT — gerçek toplayıcı + export."""
    from rich.console import Console
    from rich.panel import Panel
    from rich import box
    import osint_toplayici as OS

    console = Console()
    BASLIK = "bold #ff1744"
    CERCEVE = "bold #ff1744"

    while True:
        console.clear()
        metin = (
            f"[{BASLIK}]🕵 OSINT TOPLAYICI (V1.670.0)[/{BASLIK}]\n\n"
            f"  Gerçek kaynaklar: WHOIS, DNS, crt.sh, HIBP, GitHub, HTTP\n"
            f"  Önbellek + timeout izolasyonu + risk skoru\n\n"
            f"  [bold #ff1744][1][/]  🔍 Sorgula (domain / e-posta / telefon / isim)\n"
            f"  [bold #ff1744][2][/]  📋 Kaynak listesi\n"
            f"  [bold #ffe600][0][/]  GERİ\n"
        )
        console.print(Panel(metin, title="OSINT — ÇOK KAYNAKLI",
                            box=box.DOUBLE, border_style=CERCEVE, padding=(1, 2)))
        secim = console.input(f"\n[bold #ff1744]→[/] Seçim: ").strip()
        if secim == "0":
            return
        if secim == "1":
            kimlik = console.input(
                f"\n[bold #ff1744]Kimlik[/] [bold #ffe600](domain/e-posta/telefon/isim)[/]: "
            ).strip()
            if not kimlik:
                continue
            console.print(f"\n[bold #ffe600]⏳ Kaynaklar sorgulanıyor...[/]")
            veri, durum = OS.topla(kimlik)
            if veri.get("_onbellek"):
                console.print("  [dim](önbellekten)[/]")
            for ad, d in durum.items():
                isaret = "[green]✓[/]" if d == "ok" else "[yellow]●[/]"
                console.print(f"  {isaret} {ad}: {d}")

            console.print(f"\n[bold #00e5ff]── BULGULAR ──[/]")
            for alan in sorted(k for k in veri if not k.startswith("_")):
                console.print(f"  [bold]{alan}[/]: {', '.join(map(str, veri[alan]))[:160]}")
            risk = OS.risk_skoru(veri)
            renk = "red" if risk >= 60 else ("yellow" if risk >= 30 else "green")
            console.print(f"\n[bold {renk}]Risk skoru: {risk}/100[/]")

            bicim = console.input(
                "\nDışa aktar? (json/csv/html, boş=hayır): "
            ).strip().lower()
            if bicim in ("json", "csv", "html"):
                # V2.100.0-FIX: OUT_ROOT bu modülde tanımlı değildi; "in globals()"
                # kontrolü de yanlıştı (dış modülün globali görünmez). Modül dizini kullanılır.
                _out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "osint_reports")
                os.makedirs(_out, exist_ok=True)
                yol = os.path.join(_out,
                                   f"osint_{re.sub(r'[^A-Za-z0-9]', '_', kimlik)}.{bicim}")
                with open(yol, "w", encoding="utf-8") as f:
                    f.write(OS.disa_aktar(veri, bicim))
                console.print(f"[bold #00ff41]✔ Kaydedildi: {yol}[/]")
            console.input(f"\n[bold #ffe600]Enter...[/]")
        elif secim == "2":
            console.print("\n[bold #00e5ff]KAYNAKLAR:[/]")
            for ad, ac in (("whois", "Kayıt bilgisi"), ("dns", "A/MX/TXT/SPF/DMARC"),
                           ("crt.sh", "Sertifika geçmişi → alt alan"),
                           ("hibp", "E-posta sızıntısı"), ("github", "Profil"),
                           ("http", "Başlık/teknoloji")):
                console.print(f"  • {ad:10} {ac}")
            console.input(f"\n[bold #ffe600]Enter...[/]")

if __name__ == "__main__":
    ekran_doxbin_ai()
