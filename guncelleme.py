#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL VEYAT — GitHub güncelleme kontrolü (V2.201.0).

Açılışta repo sürümünü karşılaştırır; yeni sürüm varsa TR+EN "güncelle/kal"
ekranı gösterir. Sadece yeni sürüm varsa sorar.

V2.201.0: requests yoksa urllib yedeği (stdlib-only). Hata logu.
"""

import json
import os
import subprocess
import urllib.error
import urllib.request

try:
    import requests
except ImportError:
    requests = None

REPO = "ammar517/SQL_VEYAT"
API = f"https://api.github.com/repos/{REPO}/contents/version.py"
RAW = f"https://raw.githubusercontent.com/{REPO}/main/version.py"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _get(url, headers, timeout=8):
    """GET — requests varsa onu, yoksa urllib."""
    if requests:
        r = requests.get(url, headers=headers, timeout=timeout)
        return r.status_code, r.text
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


def _uzak_surum():
    """Uzaktaki sürümü oku (API → raw yedek)."""
    for url, tip in ((API, "api"), (RAW, "raw")):
        try:
            h = {"User-Agent": "SQLVEYAT"}
            if tip == "api":
                h["Accept"] = "application/vnd.github.raw"
            kod, metin = _get(url, h)
            if kod != 200:
                continue
            if tip == "api":
                try:
                    import base64
                    metin = base64.b64decode(json.loads(metin)["content"]).decode()
                except Exception:
                    pass
            for satir in metin.splitlines():
                if satir.strip().startswith("VERSION"):
                    return satir.split("=", 1)[1].strip().strip('"\'')
        except Exception:
            continue
    return None


def _surum_tuple(s):
    try:
        return tuple(int(x) for x in s.split("."))
    except Exception:
        return (0,)


def kontrol(mevcut, dil, console):
    """Yeni sürüm varsa sor. Güncellenirse süreci yeniden başlatır."""
    uzak = _uzak_surum()
    if not uzak:
        # V2.201.0: uzak sürüm okunamadı — sessizce geç (ağ yok / rate limit)
        return
    if _surum_tuple(uzak) <= _surum_tuple(mevcut):
        return
    console.clear()
    if dil == "en":
        baslik = "A NEW SQL_VEYAT UPDATE IS AVAILABLE"
        eski, yeni = "Old", "New"
        s1, s2 = "1. Update", "2. Stay on this version"
    else:
        baslik = "SQL_VEYAT İÇİN YENİ BİR GÜNCELLEME VAR"
        eski, yeni = "Eski", "Yeni"
        s1, s2 = "1. GÜNCELLE", "2. BU SÜRÜMDE KAL"
    from rich.panel import Panel
    from rich import box
    console.print(Panel(
        f"[bold #ff1744]{baslik}[/]\n\n"
        f"  {eski}  : v{mevcut}\n"
        f"  {yeni}  : v{uzak}\n\n"
        f"  [bold #ff1744][1][/]  {s1}\n"
        f"  [bold #ffe600][2][/]  {s2}\n",
        title="GÜNCELLEME / UPDATE", box=box.DOUBLE, border_style="bold #ff1744",
        padding=(1, 2)))
    sec = console.input("  → ").strip()
    if sec != "1":
        return
    console.print("  [bold #ffe600]⏳ git pull...[/]")
    try:
        p = subprocess.run(["git", "-C", BASE_DIR, "pull", "--ff-only"],
                           capture_output=True, text=True, timeout=120)
        if p.returncode == 0:
            console.print("  [bold #00ff41]✔ Güncellendi. Yeniden başlatılıyor...[/]")
            subprocess.run(["pip", "install", "-q", "-r",
                            os.path.join(BASE_DIR, "requirements.txt")],
                           capture_output=True, timeout=180)
            os.execv(os.sys.executable, [os.sys.executable] +
                     [os.path.join(BASE_DIR, "SQL_VEYAT.py")] + os.sys.argv[1:])
        else:
            console.print(f"  [bold #ff1744]✘ {p.stderr[:200]}[/]")
    except Exception as e:
        console.print(f"  [bold #ff1744]✘ {e}[/]")
    console.input("  Enter...")
