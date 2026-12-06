#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL VEYAT — OTP modülü (V2.200.0).

Ücretsiz/ucuz fake numara ile platforma giriş. Kafadan numara üretmez —
sağlayıcıdan GERÇEK numara alır, gelen SMS kodunu okur.

Sağlayıcı zinciri:
  1. 5sim.net  — gerçek numara, 153 ülke, token gerekir (ücretsiz deneme bakiyesi)
  2. receive-smss.com — tamamen ücretsiz public numaralar (token yok)

Platformlar: Telegram, TikTok, WhatsApp, Instagram, X, Discord, Facebook.
"""

import json
import os
import re
import time

import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ULKE_DOSYASI = os.path.join(BASE_DIR, "otp_ulkeler.json")
TOKEN_DOSYASI = os.path.join(os.path.expanduser("~"), ".config", "sql_veyat", "otp_token.txt")
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) SQLVEYAT/2.2"}

# Platform → 5sim ürün adı
PLATFORMLAR = {
    "1": ("Telegram", "telegram"),
    "2": ("TikTok", "tiktok"),
    "3": ("WhatsApp", "whatsapp"),
    "4": ("Instagram", "instagram"),
    "5": ("X (Twitter)", "twitter"),
    "6": ("Discord", "discord"),
    "7": ("Facebook", "facebook"),
}


def _token_oku():
    try:
        with open(TOKEN_DOSYASI, encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


def _token_yaz(t):
    os.makedirs(os.path.dirname(TOKEN_DOSYASI), exist_ok=True)
    with open(TOKEN_DOSYASI, "w", encoding="utf-8") as f:
        f.write(t.strip())


def _ulkeler():
    try:
        with open(ULKE_DOSYASI, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


# ═══════════════════════ 5SİM ═══════════════════════
def _5sim_bakiye(token):
    try:
        r = requests.get("https://5sim.net/v1/user/profile",
                         headers={**UA, "Authorization": f"Bearer {token}"}, timeout=15)
        if r.status_code == 200:
            return r.json().get("balance")
    except Exception:
        pass
    return None


def _5sim_numara(token, ulke_slug, urun):
    """Numara al → (id, telefon) veya (None, hata)."""
    try:
        r = requests.get(
            f"https://5sim.net/v1/user/buy/activation/{ulke_slug}/any/{urun}",
            headers={**UA, "Authorization": f"Bearer {token}"}, timeout=25)
        if r.status_code == 200:
            d = r.json()
            return str(d.get("id")), d.get("phone")
        return None, f"HTTP {r.status_code}: {r.text[:120]}"
    except Exception as e:
        return None, str(e)


def _5sim_kod(token, id_):
    """SMS kodunu bekle (max ~120sn)."""
    for _ in range(40):
        try:
            r = requests.get(f"https://5sim.net/v1/user/check/{id_}",
                             headers={**UA, "Authorization": f"Bearer {token}"}, timeout=15)
            if r.status_code == 200:
                d = r.json()
                sms = d.get("sms") or []
                if sms:
                    return sms[0].get("code") or sms[0].get("text")
                if d.get("status") in ("CANCELED", "TIMEOUT"):
                    return None
        except Exception:
            pass
        time.sleep(3)
    return None


def _5sim_iptal(token, id_):
    try:
        requests.get(f"https://5sim.net/v1/user/cancel/{id_}",
                     headers={**UA, "Authorization": f"Bearer {token}"}, timeout=10)
    except Exception:
        pass


# ═══════════════════════ RECEIVE-SMSS (ücretsiz) ═══════════════════════
def _ucretsiz_numara(console):
    """receive-smss.com'dan public numara listesi çek (token yok)."""
    try:
        r = requests.get("https://receive-smss.com/", headers=UA, timeout=20)
        numaralar = re.findall(r'href="/sms/([^/"]+)/"[^>]*>\s*(\+?\d[\d ]{6,})',
                               r.text)
        return [(n.strip(), t.strip()) for n, t in numaralar][:40]
    except Exception:
        return []


# ═══════════════════════ EKRAN ═══════════════════════
def ekran(console):
    from rich.panel import Panel
    from rich import box
    while True:
        console.clear()
        token = _token_oku()
        durum = "[bold #00ff41]token kayıtlı[/]" if token else "[bold #ffe600]token yok (ücretsiz mod)[/]"
        metin = (
            "[bold #ff1744]📲 OTP — FAKE NUMARA İLE GİRİŞ[/]\n\n"
            "  Gerçek numara alır, gelen kodu okur. Kafadan üretmez.\n"
            f"  Sağlayıcı: 5sim — {durum}\n\n"
            "  [bold #ff1744][1][/]  🔑 5sim token gir (gerçek numara, 153 ülke)\n"
            "  [bold #ff1744][2][/]  🌍 Ülke seç + numara al + kod oku\n"
            "  [bold #ff1744][3][/]  🆓 Ücretsiz public numaralar (token yok)\n"
            "  [bold #ffe600][0][/]  GERİ\n"
        )
        console.print(Panel(metin, title="OTP", box=box.DOUBLE,
                            border_style="bold #ff1744", padding=(1, 2)))
        secim = console.input("[bold #ff1744]→[/] Seçim: ").strip()
        if secim == "0":
            return
        if secim == "1":
            t = console.input("  5sim API token: ").strip()
            if t:
                _token_yaz(t)
                b = _5sim_bakiye(t)
                if b is not None:
                    console.print(f"  [bold #00ff41]✔ Token kayıtlı. Bakiye: {b}[/]")
                else:
                    console.print("  [bold #ffe600]⚠ Token kaydedildi ama doğrulanamadı.[/]")
            console.input("Enter...")
        elif secim == "2":
            if not _token_oku():
                console.print("  [bold #ff1744]✘ Önce token gir (1).[/]")
                console.input("Enter...")
                continue
            _numara_akisi(console)
        elif secim == "3":
            _ucretsiz_akisi(console)


def _ulke_sec(console):
    ulkeler = _ulkeler()
    if not ulkeler:
        console.print("  [bold #ff1744]✘ Ülke listesi yok (otp_ulkeler.json).[/]")
        return None
    q = console.input("  Ülke ara (ad/kod, boş=tümü): ").strip().lower()
    liste = [u for u in ulkeler if q in u["ad"].lower() or q in u["kod"]] if q else ulkeler
    if not liste:
        console.print("  [bold #ff1744]✘ Eşleşme yok.[/]")
        return None
    for i, u in enumerate(liste[:30], 1):
        console.print(f"    [{i}] {u['ad']} ({u['kod']})")
    try:
        s = int(console.input("  Ülke no: ").strip())
        return liste[s - 1]
    except Exception:
        return None


def _numara_akisi(console):
    token = _token_oku()
    console.print("\n  [bold #ffe600]Platform:[/]")
    for k, (ad, _) in PLATFORMLAR.items():
        console.print(f"    [{k}] {ad}")
    ps = console.input("  → ").strip()
    if ps not in PLATFORMLAR:
        return
    ad, urun = PLATFORMLAR[ps]
    ulke = _ulke_sec(console)
    if not ulke:
        return
    console.print(f"\n  [bold #ffe600]⏳ {ulke['ad']} — {ad} numarası alınıyor...[/]")
    id_, tel = _5sim_numara(token, ulke["slug"], urun)
    if not id_:
        console.print(f"  [bold #ff1744]✘ Numara alınamadı: {tel}[/]")
        console.input("Enter...")
        return
    console.print(f"\n  [bold #00ff41]📞 NUMARA:[/] [bold]{tel}[/]")
    console.print(f"  [dim]{ad}'e bu numarayla giriş yap. Kod bekleniyor...[/]")
    kod = _5sim_kod(token, id_)
    if kod:
        console.print(f"\n  [bold #00ff41]✔ SMS KODU: {kod}[/]")
        console.print("  [dim]Kodu gir, girişi tamamla. (Numara 20dk açık kalır)[/]")
    else:
        console.print("\n  [bold #ffe600]⚠ Kod gelmedi (zaman aşımı).[/]")
        _5sim_iptal(token, id_)
    console.input("Enter...")


def _ucretsiz_akisi(console):
    console.print("\n  [bold #ffe600]⏳ Public numaralar çekiliyor...[/]")
    numaralar = _ucretsiz_numara(console)
    if not numaralar:
        console.print("  [bold #ff1744]✘ Liste alınamadı (site değişmiş olabilir).[/]")
        console.input("Enter...")
        return
    for i, (slug, tel) in enumerate(numaralar, 1):
        console.print(f"    [{i}] {tel}")
    try:
        s = int(console.input("  Numara no: ").strip())
        slug, tel = numaralar[s - 1]
    except Exception:
        return
    console.print(f"\n  [bold #00ff41]📞 {tel}[/] — SMS sayfası: https://receive-smss.com/sms/{slug}/")
    console.input("  Kodu tarayıcıdan oku. Enter...")
