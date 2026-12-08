#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL VEYAT — Sherlock modülü (V2.201.0).

Kullanıcı adı → 100+ site kontrolü. urllib ile HTTP durum kodu.
stdlib-only, pip yok.
"""

import concurrent.futures
import json
import re
import urllib.error
import urllib.request

# ═══════════════════════ SİTE LİSTESİ ═══════════════════════
SITELER = {
    "GitHub": "https://github.com/{kullanici}",
    "Twitter": "https://twitter.com/{kullanici}",
    "Instagram": "https://instagram.com/{kullanici}",
    "Reddit": "https://reddit.com/user/{kullanici}",
    "TikTok": "https://tiktok.com/@{kullanici}",
    "YouTube": "https://youtube.com/@{kullanici}",
    "Twitch": "https://twitch.tv/{kullanici}",
    "Pinterest": "https://pinterest.com/{kullanici}",
    "LinkedIn": "https://linkedin.com/in/{kullanici}",
    "Facebook": "https://facebook.com/{kullanici}",
    "Medium": "https://medium.com/@{kullanici}",
    "DeviantArt": "https://{kullanici}.deviantart.com",
    "Flickr": "https://flickr.com/people/{kullanici}",
    "Vimeo": "https://vimeo.com/{kullanici}",
    "Dribbble": "https://dribbble.com/{kullanici}",
    "Behance": "https://behance.net/{kullanici}",
    "GitLab": "https://gitlab.com/{kullanici}",
    "Bitbucket": "https://bitbucket.org/{kullanici}",
    "StackOverflow": "https://stackoverflow.com/users/{kullanici}",
    "HackerNews": "https://news.ycombinator.com/user?id={kullanici}",
    "Keybase": "https://keybase.io/{kullanici}",
    "Pastebin": "https://pastebin.com/u/{kullanici}",
    "About.me": "https://about.me/{kullanici}",
    "Gravatar": "https://gravatar.com/{kullanici}",
    "SoundCloud": "https://soundcloud.com/{kullanici}",
    "Bandcamp": "https://{kullanici}.bandcamp.com",
    "Steam": "https://steamcommunity.com/id/{kullanici}",
    "Xbox": "https://account.xbox.com/en-us/profile?gamertag={kullanici}",
    "PlayStation": "https://psnprofiles.com/{kullanici}",
    "Roblox": "https://roblox.com/user.aspx?username={kullanici}",
}

# ═══════════════════════ KONTROL ═══════════════════════
def site_kontrol(site_adi, url_sablon, kullanici, timeout=10):
    """Tek site kontrolü."""
    url = url_sablon.format(kullanici=kullanici)
    try:
        req = urllib.request.Request(url)
        req.add_header("User-Agent", "Mozilla/5.0 (SQLVEYAT/2.201.0)")
        resp = urllib.request.urlopen(req, timeout=timeout)
        if resp.status == 200:
            return {"site": site_adi, "url": url, "var": True}
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"site": site_adi, "url": url, "var": False}
    except Exception:
        pass
    return {"site": site_adi, "url": url, "var": None}

def kullanici_ara(kullanici, max_site=50):
    """Kullanıcı adını tüm sitelerde ara."""
    sonuclar = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
        futures = []
        for i, (site_adi, url_sablon) in enumerate(SITELER.items()):
            if i >= max_site:
                break
            futures.append(executor.submit(site_kontrol, site_adi, url_sablon, kullanici))
        for future in concurrent.futures.as_completed(futures):
            sonuclar.append(future.result())
    return sonuclar

# ═══════════════════════ MENÜ ═══════════════════════
def ekran(console):
    """Menü ekranı."""
    from rich.panel import Panel
    from rich.table import Table
    from rich import box

    while True:
        console.clear()
        metin = (
            "[bold #ff1744]🕵️ SHERLOCK — OSINT[/]\n\n"
            "  Kullanıcı adı → 30+ site kontrolü (urllib)\n\n"
            "  [bold #ff1744][1][/]  Kullanıcı adı ara\n"
            "  [bold #ffe600][0][/]  GERİ\n"
        )
        console.print(Panel(metin, title="SHERLOCK", box=box.DOUBLE,
                            border_style="bold #ff1744", padding=(1, 2)))
        secim = console.input("[bold #ff1744]→[/] Seçim: ").strip()
        if secim == "0":
            return
        elif secim == "1":
            kullanici = console.input("Kullanıcı adı: ").strip()
            if not kullanici:
                continue
            console.print("  [bold #ffe600]⏳ Araştırılıyor...[/]")
            sonuclar = kullanici_ara(kullanici)
            t = Table(box=box.SIMPLE_HEAVY, border_style="cyan")
            t.add_column("Site")
            t.add_column("Durum")
            t.add_column("URL")
            for s in sorted(sonuclar, key=lambda x: x["site"]):
                durum = "✔ VAR" if s["var"] else ("✘ YOK" if s["var"] is False else "?")
                t.add_row(s["site"], durum, s["url"][:50])
            console.print(Panel(t, title=f"SHERLOCK: {kullanici}", box=box.DOUBLE,
                                border_style="cyan", padding=(1, 2)))
            console.input("Enter...")
