#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V1.600.0 — CODEX AI MODÜLÜ
Kod yazan yapay zeka — DeepSeek prompt dosyaları ile çalışır.
"""
import os
import json
import time
import threading

# ── PROMPT DOSYALARI ─────────────────────────────────────────────
PROMPT_DOSYALAR = {
    "deepseek-new": {
        "ad": "DeepSeek (Yeni)",
        "dosya": "deepseek-new.txt",
        "boyut": "54.47KB",
        "md5": "eb42818448bf1ee83738aa13ef57e846",
    },
    "deepseek-dotbhai": {
        "ad": "DeepSeek (by dotbhai)",
        "dosya": "DeepSeek-by-dotbhai.txt",
        "boyut": "1.22KB",
        "md5": "876b40ba645e3bef5fb5ebdc0d35e413",
    },
}

# ── PROMPT DOSYASI YÜKLEME ───────────────────────────────────────
def _prompt_yukle(adi):
    """Prompt dosyasını oku."""
    if adi not in PROMPT_DOSYALAR:
        return None
    p = PROMPT_DOSYALAR[adi]
    yol = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompts", p["dosya"])
    if os.path.exists(yol):
        with open(yol, "r", encoding="utf-8") as f:
            return f.read()
    return None

# ── CODEX AI (DEEPSEEK API) ──────────────────────────────────────
def codex_sor(soru, prompt_adi="deepseek-new", api_key=None, console=None):
    """
    CODEX AI — DeepSeek API ile kod yazma.
    soru: Kullanıcının sorusu
    prompt_adi: deepseek-new / deepseek-dotbhai
    api_key: DeepSeek API anahtarı (boşsa ortam değişkeninden)
    """
    if console is None:
        from rich.console import Console
        console = Console()
    BASLIK = "bold #ff1744"
    CERCEVE = "bold #ff1744"

    # API key
    if not api_key:
        api_key = os.environ.get("DEEPSEEK_API_KEY", "")
    if not api_key:
        console.print(f"\n[bold #ffe600]⚠ DeepSeek API Key bulunamadı.[/]")
        console.print(f"  Ortam değişkeni: DEEPSEEK_API_KEY")
        console.print(f"  Veya menüden gir.")
        return None

    # Prompt yükle
    prompt = _prompt_yukle(prompt_adi)
    if not prompt:
        console.print(f"  [bold #ffe600]⚠ Prompt dosyası bulunamadı: {prompt_adi}[/]")
        return None

    console.print(f"\n[bold #ff1744]🤖 CODEX AI — DeepSeek[/]")
    console.print(f"  Prompt : {PROMPT_DOSYALAR[prompt_adi]['ad']}")
    console.print(f"  Soru   : {soru[:80]}...")
    console.print(f"  [bold #ffe600]⏳ Yanıt alınıyor...[/]\n")

    try:
        import requests
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        data = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": soru},
            ],
            "temperature": 0.7,
            "max_tokens": 4096,
        }
        r = requests.post("https://api.deepseek.com/v1/chat/completions",
                          json=data, headers=headers, timeout=60)
        if r.status_code == 200:
            sonuc = r.json()
            yanit = sonuc["choices"][0]["message"]["content"]
            console.print(f"[bold #00ff41]✔ Yanıt:[/]")
            console.print(f"\n{yanit}\n")
            return yanit
        else:
            console.print(f"  [bold #ff1744]✘ API Hata: {r.status_code} {r.text[:200]}[/]")
            return None
    except Exception as e:
        console.print(f"  [bold #ff1744]✘ Hata: {e}[/]")
        return None

# ── EKRAN (RICH MENÜ) ────────────────────────────────────────────
def ekran_codex_ai():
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
            f"[{BASLIK}]🤖 CODEX AI (V1.600.0)[/{BASLIK}]\n\n"
            f"  Kod yazan yapay zeka — DeepSeek API\n\n"
            f"  [bold #ff1744][1][/]  📝 Kod Yaz (DeepSeek Yeni)\n"
            f"  [bold #ff1744][2][/]  📝 Kod Yaz (DeepSeek by dotbhai)\n"
            f"  [bold #ff1744][3][/]  🔑 API Key Gir\n"
            f"  [bold #ffe600][0][/]  GERİ\n"
        )
        console.print(Panel(metin, title="CODEX AI — KOD YAZAN YZ",
                           box=box.DOUBLE, border_style=CERCEVE, padding=(1, 2)))
        secim = console.input(f"\n[bold #ff1744]→[/] Seçim: ").strip()
        if secim == "0":
            return
        if secim == "1":
            soru = console.input(f"[bold #ff1744]Soru/Kod isteği:[/] ").strip()
            if soru:
                codex_sor(soru, "deepseek-new", console=console)
            console.input(f"\n[bold #ffe600]Menüye dönmek için Enter'a bas...[/]")
        elif secim == "2":
            soru = console.input(f"[bold #ff1744]Soru/Kod isteği:[/] ").strip()
            if soru:
                codex_sor(soru, "deepseek-dotbhai", console=console)
            console.input(f"\n[bold #ffe600]Menüye dönmek için Enter'a bas...[/]")
        elif secim == "3":
            api_key = console.input(
                f"[bold #ff1744]DeepSeek API Key[/] [bold #ffe600](sk-...)[/]: "
            ).strip()
            if api_key:
                os.environ["DEEPSEEK_API_KEY"] = api_key
                # Kalıcı olarak yaz
                try:
                    with open(os.path.expanduser("~/.deepseek_key"), "w") as f:
                        f.write(api_key)
                    console.print(f"  [bold #00ff41]✔ API Key kaydedildi.[/]")
                except Exception:
                    console.print(f"  [bold #ffe600]⚠ API Key oturum boyunca geçerli.[/]")
            console.input(f"\n[bold #ffe600]Menüye dönmek için Enter'a bas...[/]")
        else:
            continue

if __name__ == "__main__":
    ekran_codex_ai()
