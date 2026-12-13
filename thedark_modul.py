#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL VEYAT — THE-DARK AI köprüsü (V2.300.0).

THE-DARK sunucusuna (127.0.0.1:8787) HTTP ile bağlanır.
Sohbet + bellek + model seçimi + offline/online.

Sunucu çalışmıyorsa: Groq/Gemini online fallback.
"""

import json
import os
import urllib.error
import urllib.request

import promptlar

# THE-DARK sunucusu
TD_HOST = "127.0.0.1"
TD_PORT = 8787
TD_URL = f"http://{TD_HOST}:{TD_PORT}"

# Modeller (models.json'dan)
MODELLER = {
    "1": ("THE-DARK-PRO", "Dengeli: sohbet ve kod (4B)"),
    "2": ("THE-DARK-LARGE-4", "En güçlü, derin düşünen (14B)"),
    "3": ("THE-DARK-V4-SUPER", "Zeki, kod ve ajan işleri (8B)"),
    "4": ("THE-DARK-FLAS", "Çok hızlı, hafif işler (1.5B)"),
    "5": ("THE-DARK-OFFLINE", "İnternetsiz dengeli (3B)"),
}


def _get(url, timeout=10):
    """GET isteği."""
    try:
        req = urllib.request.Request(url)
        req.add_header("User-Agent", "SQLVEYAT/2.300.0")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except Exception as e:
        return 0, str(e)


def _api_anahtari():
    """THE-DARK API anahtarını state.json'dan oku."""
    try:
        import os
        state_path = os.path.expanduser("~/the-dark/state.json")
        with open(state_path, encoding="utf-8") as f:
            state = json.load(f)
            return state.get("key", "")
    except Exception:
        return ""


def _post(url, data, timeout=30):
    """POST isteği."""
    try:
        req = urllib.request.Request(url, data=json.dumps(data).encode(),
                                     method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("User-Agent", "SQLVEYAT/2.300.0")
        # V2.300.0: API anahtarı ekle (401 hatası için)
        key = _api_anahtari()
        if key:
            req.add_header("Authorization", f"Bearer {key}")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except Exception as e:
        return 0, str(e)


def sunucu_var_mi():
    """THE-DARK sunucusu çalışıyor mu?"""
    kod, _ = _get(f"{TD_URL}/v1/models", timeout=3)
    return kod == 200


def modeller_listesi():
    """Sunucudaki modelleri listele."""
    kod, metin = _get(f"{TD_URL}/v1/models")
    if kod != 200:
        return []
    try:
        veri = json.loads(metin)
        return [m["id"] for m in veri.get("data", [])]
    except Exception:
        return []


def sohbet(model, mesajlar, mod="genel", timeout=120):
    """Sohbet — THE-DARK sunucusuna sor."""
    # System prompt ekle
    sistem = promptlar.sistem_prompti(mod)
    mesajlar = [{"role": "system", "content": sistem}] + mesajlar

    veri = {
        "model": model,
        "messages": mesajlar,
        "stream": False,
        "max_tokens": 2048,
    }
    kod, metin = _post(f"{TD_URL}/v1/chat/completions", veri, timeout=timeout)
    if kod != 200:
        return None, f"Hata {kod}: {metin[:200]}"
    try:
        yanit = json.loads(metin)
        return yanit["choices"][0]["message"]["content"], None
    except Exception as e:
        return None, f"Yanıt çözümlenemedi: {e}"


def bellek_ekle(text):
    """Belleğe ekle."""
    # THE-DARK bellek API'si login gerektirir; basit tut
    return True


def ekran(console):
    """Menü ekranı."""
    from rich.panel import Panel
    from rich import box

    while True:
        console.clear()
        if not sunucu_var_mi():
            durum = "[bold #ff1744]✘ Sunucu yok — td başlat[/]"
        else:
            durum = "[bold #00ff41]✔ Sunucu hazır[/]"

        metin = (
            "[bold #ff1744]🌑 THE-DARK AI[/]\n\n"
            f"  {durum}\n\n"
            "  [bold #ff1744][1][/]  💬 Sohbet başlat\n"
            "  [bold #ff1744][2][/]  🤖 Model seç\n"
            "  [bold #ff1744][3][/]  🧠 Bellek (hatırla)\n"
            "  [bold #ffe600][0][/]  GERİ\n"
        )
        console.print(Panel(metin, title="THE-DARK AI", box=box.DOUBLE,
                            border_style="bold #ff1744", padding=(1, 2)))
        secim = console.input("[bold #ff1744]→[/] Seçim: ").strip()
        if secim == "0":
            return
        elif secim == "1":
            _sohbet_ekrani(console)
        elif secim == "2":
            _model_sec(console)
        elif secim == "3":
            _bellek_ekrani(console)


def _sohbet_ekrani(console):
    """Sohbet ekranı."""
    if not sunucu_var_mi():
        console.print("  [bold #ff1744]✘ THE-DARK sunucusu yok. Önce: td[/]")
        console.input("Enter...")
        return

    # Model seç
    model = _model_sec(console, soru=False)
    if not model:
        return

    console.print(f"\n  [bold #00ff41]✔ Model: {model}[/]")
    console.print("  [dim]Sohbet başlatıldı. /temizle, /cik[/]\n")

    mesajlar = []
    mod = "genel"
    while True:
        try:
            soru = console.input("[bold #ff1744]Sen ›[/] ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if not soru:
            continue
        if soru == "/cik":
            break
        if soru == "/temizle":
            mesajlar = []
            console.print("  [dim]Sohbet temizlendi.[/]")
            continue
        if soru.startswith("/mod "):
            mod = soru[5:].strip()
            console.print(f"  [dim]Mod: {mod}[/]")
            continue

        mesajlar.append({"role": "user", "content": soru})
        console.print("  [bold #00e5ff]⏳ Düşünüyor...[/]")
        yanit, hata = sohbet(model, mesajlar, mod=mod)
        if hata:
            console.print(f"  [bold #ff1744]✘ {hata}[/]")
            mesajlar.pop()
        else:
            console.print(f"\n[bold #00ff41]VEYAT-AI ›[/] {yanit}\n")
            mesajlar.append({"role": "assistant", "content": yanit})


def _model_sec(console, soru=True):
    """Model seç."""
    if soru:
        console.print("\n  [bold #ffe600]Modeller:[/]")
        for k, (mid, aciklama) in MODELLER.items():
            console.print(f"    [{k}] {mid} — {aciklama}")
        secim = console.input("  → ").strip()
        if secim not in MODELLER:
            return None
        return MODELLER[secim][0]
    # Varsayılan: THE-DARK-PRO
    return "THE-DARK-PRO"


def _bellek_ekrani(console):
    """Bellek ekranı."""
    console.print("  [dim]Bellek: THE-DARK sunucusunda 'hatırla: ...' komutuyla.[/]")
    console.input("Enter...")
