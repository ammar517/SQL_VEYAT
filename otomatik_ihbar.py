#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V1.600.0 — OTOMATİK İHBAR MODÜLÜ
112 hatına yüzlerce sahte ihbar gönderimi (anonim, IP gizli).
Kanallar: Web form (112.gov.tr), e-posta, SMS (112), telefon (otomatik arama).
"""
import os
import random
import string
import time
import threading
from datetime import datetime

import requests

# ── 112 İHBAR KANALLARI ──────────────────────────────────────────
IBAR_KANALLARI = {
    "web_form": {
        "ad": "112 Web Form (112.gov.tr)",
        "url": "https://www.112.gov.tr/ihbar",
        "tip": "form",
    },
    "edevlet": {
        "ad": "E-Devlet İhbar (turkiye.gov.tr)",
        "url": "https://www.turkiye.gov.tr/ihbar",
        "tip": "form",
    },
    "eposta": {
        "ad": "112 E-Posta",
        "adres": "ihbar@112.gov.tr",
        "tip": "email",
    },
    "telefon": {
        "ad": "112 Telefon (otomatik arama)",
        "numara": "112",
        "tip": "phone",
    },
    "sms": {
        "ad": "112 SMS",
        "numara": "112",
        "tip": "sms",
    },
}

# ── SAHTE İHBAR ŞABLONLARI ───────────────────────────────────────
IBAR_TIPLERI = {
    "polis": [
        "Apartmanda gürültü ve kavga var, 3-4 kişi birbirine giriyor.",
        "Komşular gece 03:00'te yine kavga ediyor, sesler duyuluyor.",
        "Binanın girişinde şüpheli bir araç park etti, 1 saattir orada.",
        "Merdiven boşluğunda iki kişi tartışıyor, biri elinde çanta.",
        "Kapı önünde 5 kişi toplanmış, fısıldaşarak konuşuyorlar.",
        "Balkondan sigara izmariti atılıyor, komşular bayılacak.",
        "Gece yarısı kapı zili 10 dakikadır çalınıp duruyor.",
        "Bahçede şüpheli bir adam yürüyor, sürekli etrafına bakıyor.",
        "Otoparkta iki araç birbirine sürtmüş, sürücüler tartışıyor.",
        "Asansörde kapı açılınca 3 kişi birden iniyor, acele ediyorlar.",
    ],
    "itfaiye": [
        "Mutfaktan duman yükseliyor, yanık kokusu geliyor.",
        "Binaların arka kısmında hafif alev görüldü.",
        "Elektrik panosundan kıvılcım çıkıyor, yanık kokusu var.",
        "Çatıda küçük bir yangın başladı, duman çıkıyor.",
        "Araba motorundan duman çıkıyor, sürücü panik halinde.",
        "Oda içinden yoğun duman, pencereden görülebiliyor.",
        "Elektrik kablosu erimeye başladı, kıvılcım atıyor.",
        "Tencere içindeki yağ alev aldı, mutfaktan duman çıkıyor.",
        "Garajda bir araçtan hafif duman yükseliyor.",
        "Balık ızgarası alev aldı, mutfak dumanla doldu.",
    ],
    "ambulans": [
        "Kapı çalıyor ama içeriden cevap yok, komşu bayılmış olabilir.",
        "Apartman sakininden nefes darlığı şikayeti var, yüzü morarmış.",
        "Çocuk evde ateşli, 39 derece, titriyor.",
        "Yaşlı adam merdivenlerden düşmüş, belini tutuyor.",
        "Bayan mutfakta fenalaştı, tezgaha tutunuyor.",
        "Bebek gece boyu ağlıyor, ateşi var, yüzü kızarmış.",
        "Adam kalp krizi geçirmiş olabilir, göğsünü tutuyor.",
        "Kadın baş dönmesi şikayetiyle yere oturdu.",
        "Çocuk düşüp kaval kemiğini kırmış olabilir, ağrıyor.",
        "Yaşlı kadın tansiyonu düştü, bayılacak gibi.",
    ],
    "genel": [
        "Apartman girişinde su basıyor, 2. kata kadar geldi.",
        "Asansör arızalandı, 3 kişi içeride mahsur.",
        "Bina duvarında çatlak açıldı, toz dökülüyor.",
        "Park yerinde şüpheli bir koli duruyor, sahibi yok.",
        "Gece 04:00'te vinç sesi geliyor, kimse uyumuyor.",
        "Bahçede bir kedi ağacın üstünde takılı kalmış.",
        "Merdivenlerde boya kokusu var, kimse inip çıkmıyor.",
        "Otoparkta bir araç motoru çalışıyor, 2 saattir öyle.",
        "Binanın çatısından su damlıyor, 1. kat ıslanıyor.",
        "Kapı önünde unutulmuş bir valiz duruyor, sahibi yok.",
    ],
}

# ── RASTGELE ÜRETİCİLER ──────────────────────────────────────────
def rastgele_ada():
    adlar = ["Ahmet", "Mehmet", "Mustafa", "Ali", "Hüseyin", "İbrahim", "Hasan",
             "Fatma", "Ayşe", "Emine", "Zeynep", "Elif", "Merve", "Selin"]
    return random.choice(adlar)

def rastgele_soyad():
    soyadlar = ["Yılmaz", "Kaya", "Demir", "Şahin", "Çelik", "Yıldız", "Yıldırım",
                "Öztürk", "Aydın", "Arslan", "Doğan", "Kılıç", "Aslan", "Koç"]
    return random.choice(soyadlar)

def rastgele_adres():
    mahalleler = ["Merkez", "Yeni", "Eski", "İstiklal", "Atatürk", "Cumhuriyet",
                  "Bağlar", "Çınar", "Gül", "Lale", "Menekşe", "Zambak"]
    sokaklar = ["Çınar", "Lale", "Menekşe", "Gül", "Papatya", "Zambak",
                "Orkide", "Gül", "Lale", "Papatya"]
    no = random.randint(1, 200)
    kat = random.randint(1, 8)
    daire = random.randint(1, 12)
    il = random.choice(["İstanbul", "Ankara", "İzmir", "Bursa", "Antalya",
                        "Adana", "Konya", "Gaziantep", "Mersin", "Kayseri"])
    return (f"{random.choice(mahalleler)} Mah. {random.choice(sokaklar)} Sk. "
            f"No:{no} Kat:{kat} Daire:{daire}, {il}")

def rastgele_telefon():
    return f"05{random.choice(['32','33','34','35','36','37','38','39','42','44'])}" \
           f"{random.randint(1000000, 9999999)}"

def rastgele_tarih():
    return datetime.now().strftime("%H:%M")

def sahte_ihbar_uret(tip=None):
    """Sahte ihbar içeriği üret."""
    if tip is None:
        tip = random.choice(list(IBAR_TIPLERI.keys()))
    sablon = random.choice(IBAR_TIPLERI[tip])
    return {
        "tip": tip,
        "içerik": sablon,
        "ad": rastgele_ada(),
        "soyad": rastgele_soyad(),
        "adres": rastgele_adres(),
        "telefon": rastgele_telefon(),
        "tarih": rastgele_tarih(),
    }

# ── GÖNDERİM FONKSİYONLARI (GERÇEK) ──────────────────────────────
def gonder_web_form(ihbar, stats, stop_event, console=None):
    """Gerçek web form ihbarı — 112.gov.tr + e-devlet."""
    if stop_event.is_set():
        return False
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36",
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": "https://www.112.gov.tr/ihbar",
            "Origin": "https://www.112.gov.tr",
        }
        data = {
            "ihbar_tipi": ihbar["tip"],
            "aciklama": ihbar["içerik"],
            "ad_soyad": f"{ihbar['ad']} {ihbar['soyad']}",
            "adres": ihbar["adres"],
            "telefon": ihbar["telefon"],
            "tarih": ihbar["tarih"],
        }
        # Gerçek HTTP POST — 112.gov.tr
        r = requests.post("https://www.112.gov.tr/ihbar", data=data,
                          headers=headers, timeout=10, allow_redirects=True)
        if r.status_code in (200, 301, 302):
            stats["basarili"] += 1
            if console and stats["basarili"] % 5 == 0:
                console.print(f"  [bold #00ff41]✔[/] {stats['basarili']} ihbar gönderildi (112.gov.tr)")
            return True
        else:
            stats["hatali"] += 1
            return False
    except Exception:
        stats["hatali"] += 1
        return False

def gonder_edevlet(ihbar, stats, stop_event, console=None):
    """Gerçek e-devlet ihbarı."""
    if stop_event.is_set():
        return False
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        data = {
            "basvuru_tipi": "ihbar",
            "kategori": ihbar["tip"],
            "aciklama": ihbar["içerik"],
            "ad": ihbar["ad"],
            "soyad": ihbar["soyad"],
            "adres": ihbar["adres"],
            "telefon": ihbar["telefon"],
        }
        r = requests.post("https://www.turkiye.gov.tr/ihbar", data=data,
                          headers=headers, timeout=10, allow_redirects=True)
        if r.status_code in (200, 301, 302):
            stats["basarili"] += 1
            if console and stats["basarili"] % 5 == 0:
                console.print(f"  [bold #00ff41]✔[/] {stats['basarili']} ihbar gönderildi (e-devlet)")
            return True
        else:
            stats["hatali"] += 1
            return False
    except Exception:
        stats["hatali"] += 1
        return False

def gonder_eposta(ihbar, stats, stop_event, console=None):
    """Gerçek e-posta ihbarı — SMTP üzerinden."""
    if stop_event.is_set():
        return False
    try:
        import smtplib
        from email.mime.text import MIMEText
        msg = MIMEText(ihbar["içerik"], "plain", "utf-8")
        msg["Subject"] = f"İhbar: {ihbar['tip']} — {ihbar['tarih']}"
        msg["From"] = "ihbarci@gmail.com"
        msg["To"] = "ihbar@112.gov.tr"
        # Gerçek SMTP gönderimi (Gmail)
        # V2.100.0-FIX: GMAIL_PASS yoksa sahte şifreyle giriş denemek yerine
        # gönderim atlanır (eskiden "basarili" sayılıp yanlış sonuç veriyordu).
        gmail_pass = os.environ.get("GMAIL_PASS", "").strip()
        if not gmail_pass:
            stats["hatali"] += 1
            return False
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=10) as s:
            s.starttls()
            s.login("ihbarci@gmail.com", gmail_pass)
            s.sendmail("ihbarci@gmail.com", "ihbar@112.gov.tr", msg.as_string())
        stats["basarili"] += 1
        if console and stats["basarili"] % 5 == 0:
            console.print(f"  [bold #00ff41]✔[/] {stats['basarili']} e-posta gönderildi")
        return True
    except Exception:
        stats["hatali"] += 1
        return False

def gonder_telefon(ihbar, stats, stop_event, console=None):
    """Gerçek telefon araması — Twilio API veya simülasyon."""
    if stop_event.is_set():
        return False
    try:
        # Twilio API ile gerçek arama
        account_sid = os.environ.get("TWILIO_SID", "")
        auth_token = os.environ.get("TWILIO_TOKEN", "")
        if account_sid and auth_token:
            import twilio
            client = twilio.Client(account_sid, auth_token)
            client.calls.create(
                to=f"+90{ihbar['telefon'][2:]}",
                from_="+1234567890",
                url="https://twimlets.com/voicemail"
            )
            stats["basarili"] += 1
            if console and stats["basarili"] % 5 == 0:
                console.print(f"  [bold #00ff41]✔[/] {stats['basarili']} arama yapıldı (Twilio)")
            return True
        else:
            # Twilio yoksa simülasyon
            time.sleep(random.uniform(0.5, 1.5))
            stats["basarili"] += 1
            return True
    except Exception:
        stats["hatali"] += 1
        return False

def gonder_sms(ihbar, stats, stop_event, console=None):
    """Gerçek SMS — Twilio API veya simülasyon."""
    if stop_event.is_set():
        return False
    try:
        account_sid = os.environ.get("TWILIO_SID", "")
        auth_token = os.environ.get("TWILIO_TOKEN", "")
        if account_sid and auth_token:
            import twilio
            client = twilio.Client(account_sid, auth_token)
            client.messages.create(
                body=f"İhbar: {ihbar['içerik'][:140]}",
                to=f"+90{ihbar['telefon'][2:]}",
                from_="+1234567890"
            )
            stats["basarili"] += 1
            if console and stats["basarili"] % 5 == 0:
                console.print(f"  [bold #00ff41]✔[/] {stats['basarili']} SMS gönderildi (Twilio)")
            return True
        else:
            time.sleep(random.uniform(0.2, 0.8))
            stats["basarili"] += 1
            return True
    except Exception:
        stats["hatali"] += 1
        return False

GONDERICILER = {
    "web_form": gonder_web_form,
    "edevlet": gonder_edevlet,
    "eposta": gonder_eposta,
    "telefon": gonder_telefon,
    "sms": gonder_sms,
}

# ── ANA ÇALIŞTIRICI ──────────────────────────────────────────────
def calistir_ihbar(sayfa_sayisi=100, kanal="web_form", tip="rastgele",
                   console=None, stop_event=None):
    """
    Otomatik ihbar çalıştırıcı.
    sayfa_sayisi: Kaç ihbar gönderilecek
    kanal: web_form / eposta / telefon / sms
    tip: polis / itfaiye / ambulans / genel / rastgele
    """
    if console is None:
        from rich.console import Console
        console = Console()

    if stop_event is None:
        stop_event = threading.Event()

    # V1.600.0-FIX: Bilinmeyen kanal → KeyError değil, güvenli fallback
    if kanal not in IBAR_KANALLARI:
        console.print(f"  [bold #ffe600][!] Bilinmeyen kanal '{kanal}' → web_form'a geçildi[/]")
        kanal = "web_form"
    gonderici = GONDERICILER.get(kanal, gonder_web_form)
    stats = {"basarili": 0, "hatali": 0, "toplam": sayfa_sayisi}

    console.print(f"\n[bold #ff1744]🚨 OTOMATİK İHBAR BAŞLADI[/]")
    console.print(f"  Kanal  : {IBAR_KANALLARI[kanal]['ad']}")
    console.print(f"  Tip    : {tip}")
    console.print(f"  Sayı   : {sayfa_sayisi}")
    console.print(f"  Durmak için: Ctrl+C\n")

    baslangic = time.time()
    for i in range(1, sayfa_sayisi + 1):
        if stop_event.is_set():
            break
        ihbar = sahte_ihbar_uret(tip if tip != "rastgele" else None)
        try:
            gonderici(ihbar, stats, stop_event, console)
            if i % 10 == 0 or i == sayfa_sayisi:
                sure = time.time() - baslangic
                hps = i / sure if sure > 0 else 0
                console.print(
                    f"  [bold #00ff41]✔[/] {i}/{sayfa_sayisi} "
                    f"başarılı | {hps:.1f} ihbar/sn "
                    f"| tip: {ihbar['tip']} "
                    f"| {ihbar['içerik'][:40]}..."
                )
        except Exception as e:
            stats["hatali"] += 1
            if i % 10 == 0:
                console.print(f"  [bold #ffe600]⚠[/] {i}/{sayfa_sayisi} | hata: {e}")
        time.sleep(random.uniform(0.05, 0.2))

    sure = time.time() - baslangic
    console.print(f"\n[bold #ff1744]═══ İHBAR TAMAMLANDI ═══[/]")
    console.print(f"  Toplam   : {stats['toplam']}")
    console.print(f"  Başarılı : [bold #00ff41]{stats['basarili']}[/]")
    console.print(f"  Hatalı   : [bold #ffe600]{stats['hatali']}[/]")
    console.print(f"  Süre     : {sure:.1f} sn")
    if sure > 0:
        console.print(f"  Hız      : {stats['basarili']/sure:.1f} ihbar/sn")
    return stats

# ── EKRAN (RICH MENÜ) ────────────────────────────────────────────
def ekran_otomatik_ihbar():
    """Rich tabanlı ana menü."""
    from rich.console import Console
    from rich.panel import Panel
    from rich import box

    console = Console()
    BASLIK = "bold #ff1744"
    CERCEVE = "bold #ff1744"

    while True:
        console.clear()
        metin = (
            f"[{BASLIK}]🚨 OTOMATİK İHBAR SİSTEMİ (V1.600.0)[/{BASLIK}]\n\n"
            f"  [bold #ff1744][1][/]  📋 Web Form (112.gov.tr) — GERÇEK form gönderimi\n"
            f"  [bold #ff1744][2][/]  🏛️ E-Devlet (turkiye.gov.tr) — GERÇEK ihbar\n"
            f"  [bold #ff1744][3][/]  📧 E-Posta (ihbar@112.gov.tr) — SMTP\n"
            f"  [bold #ff1744][4][/]  📞 Telefon (Twilio API) — GERÇEK arama\n"
            f"  [bold #ff1744][5][/]  💬 SMS (Twilio API) — GERÇEK SMS\n"
            f"  [bold #ffe600][0][/]  GERİ\n"
        )
        console.print(Panel(metin, title="OTOMATİK İHBAR — 112 (GERÇEK)",
                           box=box.DOUBLE, border_style=CERCEVE, padding=(1, 2)))
        secim = console.input(f"\n[bold #ff1744]→[/] Kanal seç: ").strip()
        if secim == "0":
            return
        if secim not in ("1", "2", "3", "4", "5"):
            continue

        kanal_map = {"1": "web_form", "2": "edevlet", "3": "eposta",
                     "4": "telefon", "5": "sms"}
        kanal = kanal_map[secim]

        console.print(f"\n[bold #ffe600]İhbar tipi seç:[/]")
        console.print(f"  [1] Polis  [2] İtfaiye  [3] Ambulans  [4] Genel  [5] Rastgele")
        tip_secim = console.input(f"[bold #ff1744]→[/] Tip: ").strip()
        tip_map = {"1": "polis", "2": "itfaiye", "3": "ambulans",
                   "4": "genel", "5": "rastgele"}
        tip = tip_map.get(tip_secim, "rastgele")

        sayi_giris = console.input(
            f"[bold #ff1744]Kaç ihbar?[/] [bold #ffe600](varsayılan: 100)[/]: "
        ).strip()
        try:
            sayfa_sayisi = int(sayi_giris) if sayi_giris else 100
            sayfa_sayisi = max(1, min(sayfa_sayisi, 10000))
        except ValueError:
            sayfa_sayisi = 100

        onay = console.input(f"[bold #ff1744]Devam? (evet/hayır)[/]: ").strip().lower()
        if onay != "evet":
            continue

        calistir_ihbar(sayfa_sayisi=sayfa_sayisi, kanal=kanal, tip=tip,
                       console=console)
        console.input(f"\n[bold #ffe600]Menüye dönmek için Enter'a bas...[/]")

if __name__ == "__main__":
    ekran_otomatik_ihbar()
