#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL VEYAT — Bağla (APK ↔ terminal, yerel eşleşme) — V2.200.0.

Terminal 6 haneli kod üretir; APK'daki "Bağla" ekranına girilir. Eşleşince
oturum açılır ve terminal kapanana kadar açık kalır. İnternet gerekmez.

Kod dosyası: ~/.config/sql_veyat/bagla_kodu.txt (APK Termux üzerinden okur).
"""

import os
import random
import time

KOD_DOSYASI = os.path.join(os.path.expanduser("~"), ".config", "sql_veyat", "bagla_kodu.txt")


def _yaz(kod):
    os.makedirs(os.path.dirname(KOD_DOSYASI), exist_ok=True)
    with open(KOD_DOSYASI, "w", encoding="utf-8") as f:
        f.write(kod)


def _oku():
    try:
        with open(KOD_DOSYASI, encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


def ekran(console):
    from rich.panel import Panel
    from rich import box
    kod = f"{random.randint(0, 999999):06d}"
    _yaz(kod)
    console.clear()
    metin = (
        "[bold #ff1744]🔗 BAĞLA — APK ↔ TERMİNAL[/]\n\n"
        "  APK'daki [bold]Bağla[/] ekranına bu kodu gir:\n\n"
        f"        [bold #00ff41]{kod[:3]} {kod[3:]}[/]\n\n"
        "  [dim]Kod ~/.config/sql_veyat/bagla_kodu.txt dosyasında.[/]\n"
        "  [dim]Eşleşme olunca oturum açılır; terminal kapanınca kapanır.[/]\n"
    )
    console.print(Panel(metin, title="BAĞLA", box=box.DOUBLE,
                        border_style="bold #ff1744", padding=(1, 2)))
    console.print("  [bold #ffe600]APK'dan girilen kodu yaz (boş=iptal):[/]")
    try:
        girilen = console.input("  → ").strip()
    except KeyboardInterrupt:
        return
    if not girilen:
        return
    if girilen == kod:
        console.print("\n  [bold #00ff41]✔ EŞLEŞTİ — oturum açık.[/]")
        console.print("  [dim]Terminal kapanana kadar APK bağlı kalır. Ctrl+C ile bitir.[/]")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            console.print("\n  [bold #ffe600]⏹ Bağlantı kapatıldı.[/]")
    else:
        console.print(f"\n  [bold #ff1744]✘ Kod yanlış. Beklenen: {kod}[/]")
        console.input("  Enter...")
