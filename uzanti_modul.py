#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL VEYAT — Uzantı modülü (V2.201.0).

50 popüler uzantı JSON'dan, geri kalanı regex ile yakalanır.
Ülke/kategori bilgisi, arama, menü entegrasyonu.
"""

import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_YOLU = os.path.join(BASE_DIR, "uzantilar.json")

# Regex: tüm geçerli uzantıları yakala (ccTLD, gTLD, yeni nesil)
UZANTI_RE = re.compile(r"\.([a-z]{2,63}(?:\.[a-z]{2})?)$", re.I)


def _yukle():
    """JSON'u yükle."""
    try:
        with open(JSON_YOLU, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def bilgi_bul(uzanti):
    """Uzantı bilgisi döndür (ülke/kategori)."""
    veri = _yukle()
    uzanti = uzanti.lower().lstrip(".")
    for kategori in veri.values():
        if uzanti in kategori:
            return kategori[uzanti]
    # Regex ile yakala (JSON'da yoksa)
    if UZANTI_RE.match("." + uzanti):
        return "Bilinmeyen uzantı"
    return None


def ulke_bul(uzanti):
    """Ülke bilgisi döndür (sadece ccTLD)."""
    veri = _yukle()
    uzanti = uzanti.lower().lstrip(".")
    return veri.get("ccTLD", {}).get(uzanti)


def kategoriler():
    """Tüm kategorileri döndür."""
    return _yukle()


def arama(sorgu):
    """Uzantı ara (ad veya ülke)."""
    sorgu = sorgu.lower()
    sonuclar = []
    for kategori, uzantilar in _yukle().items():
        for uzanti, bilgi in uzantilar.items():
            if sorgu in uzanti.lower() or sorgu in bilgi.lower():
                sonuclar.append((uzanti, bilgi, kategori))
    return sonuclar


def ekran(console):
    """Menü ekranı."""
    from rich.panel import Panel
    from rich.table import Table
    from rich import box

    while True:
        console.clear()
        metin = (
            "[bold #ff1744]🌐 UZANTI MODÜLÜ[/]\n\n"
            "  [bold #ff1744][1][/]  Ülke kodlu uzantılar (ccTLD)\n"
            "  [bold #ff1744][2][/]  Genel uzantılar (gTLD)\n"
            "  [bold #ff1744][3][/]  Özel/Dark Web (.onion/.i2p)\n"
            "  [bold #ff1744][4][/]  Yeni nesil uzantılar\n"
            "  [bold #ff1744][5][/]  Uzantı ara\n"
            "  [bold #ffe600][0][/]  GERİ\n"
        )
        console.print(Panel(metin, title="UZANTILAR", box=box.DOUBLE,
                            border_style="bold #ff1744", padding=(1, 2)))
        secim = console.input("[bold #ff1744]→[/] Seçim: ").strip()
        if secim == "0":
            return
        elif secim in ("1", "2", "3", "4"):
            kategori = {"1": "ccTLD", "2": "gTLD", "3": "ozel", "4": "yeni_nesil"}[secim]
            veri = _yukle().get(kategori, {})
            t = Table(box=box.SIMPLE_HEAVY, border_style="cyan")
            t.add_column("Uzantı")
            t.add_column("Bilgi")
            for uzanti, bilgi in sorted(veri.items()):
                t.add_row(f".{uzanti}", bilgi)
            console.print(Panel(t, title=f"UZANTILAR ({kategori})", box=box.DOUBLE,
                                border_style="cyan", padding=(1, 2)))
            console.input("Enter...")
        elif secim == "5":
            sorgu = console.input("Ara (ad/ülke): ").strip()
            if sorgu:
                sonuclar = arama(sorgu)
                if sonuclar:
                    t = Table(box=box.SIMPLE_HEAVY, border_style="cyan")
                    t.add_column("Uzantı")
                    t.add_column("Bilgi")
                    t.add_column("Kategori")
                    for uzanti, bilgi, kat in sonuclar[:30]:
                        t.add_row(f".{uzanti}", bilgi, kat)
                    console.print(Panel(t, title=f"ARAMA: {sorgu}", box=box.DOUBLE,
                                        border_style="cyan", padding=(1, 2)))
                else:
                    console.print("  [bold #ff1744]✘ Bulunamadı.[/]")
                console.input("Enter...")
