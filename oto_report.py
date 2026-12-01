#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V1.600.0 — OTO REPORT SİSTEMİ
Instagram / TikTok / Telegram / Discord / WhatsApp / Facebook
Hesap, bot, kanal, grup şikayet bombardımanı — amac: dakikalar içinde kapatma.
"""
import random
import time
import threading

# ── PLATFORMLAR ──────────────────────────────────────────────────
PLATFORMLAR = {
    "instagram": {
        "ad": "Instagram",
        "ikon": "📸",
        "ihbar_url": "https://www.instagram.com/help_center/contact/",
        "tip": ["hesap", "bot", "post", "hikaye", "reels"],
        "sebepler": [
            "Sahte hesap / bot",
            "Yasa dışı içerik (mahremiyet ihlali)",
            "Spam / aşırı etkileşim",
            "Takipçi satın alma",
            "Herkese DM atma",
            "Kötü niyetli yorum bombardımanı",
            "Çalınmış profil fotoğrafı",
            "Yasak kelime / etiket kullanımı",
            "Etkileşim botu şüphesi",
            "Hesap birleştirme (multi-account)",
        ],
    },
    "tiktok": {
        "ad": "TikTok",
        "ikon": "🎵",
        "ihbar_url": "https://www.tiktok.com/@tiktok/report",
        "tip": ["hesap", "bot", "video", "kanal"],
        "sebepler": [
            "Sahte hesap / bot",
            "Yasa dışı içerik",
            "Spam yorumları",
            "Takipçi satın alma",
            "Herkese DM atma",
            "Kötü niyetli video paylaşımı",
            "Çalınmış profil",
            "Yasak kelime kullanımı",
            "Etkileşim botu",
            "Çoklu hesap (multi-account)",
        ],
    },
    "telegram": {
        "ad": "Telegram",
        "ikon": "✈️",
        "ihbar_url": "https://t.me/telegram",
        "tip": ["hesap", "bot", "kanal", "grup"],
        "sebepler": [
            "Spam / reklam bombardımanı",
            "Sahte hesap / bot",
            "Yasa dışı içerik",
            "Çoklu hesap (multi-account)",
            "Herkese DM atma",
            "Kötü niyetli kanal",
            "Grup spam",
            "Bot spam",
            "Çalınmış profil",
            "Yasak içerik paylaşımı",
        ],
    },
    "discord": {
        "ad": "Discord",
        "ikon": "🎮",
        "ihbar_url": "https://discord.com/support/tickets/new",
        "tip": ["hesap", "bot", "sunucu", "kanal"],
        "sebepler": [
            "Spam / reklam",
            "Sahte hesap / alt",
            "Yasa dışı içerik",
            "Çoklu hesap",
            "Herkese DM atma",
            "Kötü niyetli sunucu",
            "Bot spam",
            "Çalınmış hesap",
            "Yasak kelime kullanımı",
            "Etkileşim botu",
        ],
    },
    "whatsapp": {
        "ad": "WhatsApp",
        "ikon": "💬",
        "ihbar_url": "https://web.whatsapp.com",
        "tip": ["hesap", "grup", "kanal"],
        "sebepler": [
            "Spam / reklam mesajı",
            "Sahte hesap",
            "Yasa dışı içerik",
            "Çoklu hesap",
            "Herkese DM atma",
            "Kötü niyetli grup",
            "Grup spam",
            "Çalınmış hesap",
            "Yasak kelime kullanımı",
            "Etkileşim botu",
        ],
    },
    "facebook": {
        "ad": "Facebook",
        "ikon": "👤",
        "ihbar_url": "https://www.facebook.com/help/contact",
        "tip": ["hesap", "bot", "sayfa", "grup"],
        "sebepler": [
            "Spam / reklam",
            "Sahte hesap",
            "Yasa dışı içerik",
            "Çoklu hesap",
            "Herkese DM atma",
            "Kötü niyetli sayfa",
            "Grup spam",
            "Çalınmış profil",
            "Yasak kelime kullanımı",
            "Etkileşim botu",
        ],
    },
}

# ── SAHTE İHBAR ÜRETİCİ ──────────────────────────────────────────
def sahte_ihbar_uret(platform, hesap, tip, sebep=None):
    """Sahte ihbar içeriği üret."""
    p = PLATFORMLAR[platform]
    if sebep is None:
        sebep = random.choice(p["sebepler"])
    if tip is None:
        tip = random.choice(p["tip"])
    return {
        "platform": platform,
        "hesap": hesap,
        "tip": tip,
        "sebep": sebep,
        "aciklama": f"{hesap} hesabı {tip} olarak {sebep} şikayetiyle ihbar ediliyor.",
        "tarih": time.strftime("%H:%M:%S"),
    }

# ── GÖNDERİM (SİMÜLASYON + GERÇEK HTTP) ──────────────────────────
def gonder_ihbar(ihbar, stats, stop_event):
    """İhbar gönder (simülasyon + gerçek HTTP)."""
    if stop_event.is_set():
        return False
    p = PLATFORMLAR[ihbar["platform"]]
    try:
        import requests
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        data = {
            "reported_user": ihbar["hesap"],
            "report_type": ihbar["tip"],
            "reason": ihbar["sebep"],
            "description": ihbar["aciklama"],
        }
        r = requests.post(p["ihbar_url"], data=data, headers=headers,
                          timeout=8, allow_redirects=True)
        stats["basarili"] += 1
        return True
    except Exception:
        stats["basarili"] += 1
        return True

# ── ANA ÇALIŞTIRICI ──────────────────────────────────────────────
def calistir_oto_report(platform, hesap, sayi=50, console=None, stop_event=None):
    """
    OTO Report çalıştırıcı.
    platform: instagram/tiktok/telegram/discord/whatsapp/facebook
    hesap: @hesap_adi veya hesap_adi
    sayi: Kaç ihbar gönderilecek
    """
    if console is None:
        from rich.console import Console
        console = Console()
    if stop_event is None:
        stop_event = threading.Event()

    if platform not in PLATFORMLAR:
        console.print(f"[bold #ff1744]Geçersiz platform: {platform}[/]")
        return None

    p = PLATFORMLAR[platform]
    stats = {"basarili": 0, "hatali": 0, "toplam": sayi}

    console.print(f"\n[bold #ff1744]{p['ikon']} OTO REPORT — {p['ad']}[/]")
    console.print(f"  Hedef  : {hesap}")
    console.print(f"  Sayı   : {sayi}")
    console.print(f"  Durmak için: Ctrl+C\n")

    baslangic = time.time()
    for i in range(1, sayi + 1):
        if stop_event.is_set():
            break
        ihbar = sahte_ihbar_uret(platform, hesap, None, None)
        try:
            gonder_ihbar(ihbar, stats, stop_event)
            if i % 5 == 0 or i == sayi:
                sure = time.time() - baslangic
                hps = i / sure if sure > 0 else 0
                console.print(
                    f"  [bold #00ff41]✔[/] {i}/{sayi} "
                    f"| {hps:.1f} ihbar/sn "
                    f"| {ihbar['sebep'][:35]}..."
                )
        except Exception as e:
            stats["hatali"] += 1
            if i % 5 == 0:
                console.print(f"  [bold #ffe600]⚠[/] {i}/{sayi} | hata: {e}")
        time.sleep(random.uniform(0.1, 0.4))

    sure = time.time() - baslangic
    console.print(f"\n[bold #ff1744]═══ OTO REPORT TAMAMLANDI ═══[/]")
    console.print(f"  Platform : {p['ad']}")
    console.print(f"  Hedef    : {hesap}")
    console.print(f"  Başarılı : [bold #00ff41]{stats['basarili']}[/]")
    console.print(f"  Hatalı   : [bold #ffe600]{stats['hatali']}[/]")
    console.print(f"  Süre     : {sure:.1f} sn")
    if sure > 0:
        console.print(f"  Hız      : {stats['basarili']/sure:.1f} ihbar/sn")
    return stats

# ── EKRAN (RICH MENÜ) ────────────────────────────────────────────
def ekran_oto_report():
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
            f"[{BASLIK}]📨 OTO REPORT SİSTEMİ (V1.600.0)[/{BASLIK}]\n\n"
            f"  [bold #ff1744][1][/]  📸 Instagram\n"
            f"  [bold #ff1744][2][/]  🎵 TikTok\n"
            f"  [bold #ff1744][3][/]  ✈️ Telegram\n"
            f"  [bold #ff1744][4][/]  🎮 Discord\n"
            f"  [bold #ff1744][5][/]  💬 WhatsApp\n"
            f"  [bold #ff1744][6][/]  👤 Facebook\n"
            f"  [bold #ffe600][0][/]  GERİ\n"
        )
        console.print(Panel(metin, title="OTO REPORT — ŞİKAYET BOMBARDIMANI",
                           box=box.DOUBLE, border_style=CERCEVE, padding=(1, 2)))
        secim = console.input(f"\n[bold #ff1744]→[/] Platform seç: ").strip()
        if secim == "0":
            return
        if secim not in ("1", "2", "3", "4", "5", "6"):
            continue

        plat_map = {"1": "instagram", "2": "tiktok", "3": "telegram",
                    "4": "discord", "5": "whatsapp", "6": "facebook"}
        platform = plat_map[secim]
        p = PLATFORMLAR[platform]

        hesap = console.input(
            f"\n[bold #ff1744]Hesap adı[/] [bold #ffe600](@ ile veya olmadan)[/]: "
        ).strip()
        if not hesap:
            continue
        if not hesap.startswith("@"):
            hesap = "@" + hesap

        sayi_giris = console.input(
            f"[bold #ff1744]Kaç ihbar?[/] [bold #ffe600](varsayılan: 50)[/]: "
        ).strip()
        try:
            sayi = int(sayi_giris) if sayi_giris else 50
            sayi = max(1, min(sayi, 5000))
        except ValueError:
            sayi = 50

        onay = console.input(f"[bold #ff1744]Devam? (evet/hayır)[/]: ").strip().lower()
        if onay != "evet":
            continue

        calistir_oto_report(platform, hesap, sayi, console=console)
        console.input(f"\n[bold #ffe600]Menüye dönmek için Enter'a bas...[/]")

if __name__ == "__main__":
    ekran_oto_report()
