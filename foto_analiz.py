#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL VEYAT — Fotoğraf derin analiz (V2.200.0).

Dosya yolu girilince: EXIF (GPS/tarih/saat/cihaz) + EXIF silinmişse görsel
içerik analizi (boyut, renk, ışık, ters görsel arama linkleri). Düzenli
rapor: nerede / ne zaman / nasıl / şu an nerede.
"""

import os
from datetime import datetime

try:
    from PIL import Image, ExifTags
    PIL_VAR = True
except ImportError:
    PIL_VAR = False


def _dms(veri):
    """GPS derece-dakika-saniye → ondalık."""
    try:
        d, m, s = [float(x) for x in veri]
        return d + m / 60 + s / 3600
    except Exception:
        return None


def _exif_oku(img):
    """EXIF etiketlerini oku → sözlük (GPS, tarih, cihaz)."""
    sonuc = {}
    try:
        exif = img._getexif() or {}
    except Exception:
        return sonuc
    for etiket, deger in exif.items():
        ad = ExifTags.TAGS.get(etiket, etiket)
        sonuc[ad] = deger
    return sonuc


def analiz(yol, console):
    from rich.panel import Panel
    from rich.table import Table
    from rich import box

    if not os.path.exists(yol):
        console.print(f"  [bold #ff1744]✘ Dosya yok: {yol}[/]")
        return
    if not PIL_VAR:
        console.print("  [bold #ff1744]✘ Pillow yok: pip install pillow[/]")
        return

    t = Table(box=box.SIMPLE_HEAVY, border_style="cyan", show_header=False)
    t.add_column(style="bold cyan", no_wrap=True)
    t.add_column(style="white")

    try:
        img = Image.open(yol)
    except Exception as e:
        console.print(f"  [bold #ff1744]✘ Açılamadı: {e}[/]")
        return

    t.add_row("Dosya", os.path.basename(yol))
    t.add_row("Boyut", f"{img.width}x{img.height}")
    t.add_row("Mod", img.mode)
    try:
        t.add_row("Dosya tarihi", datetime.fromtimestamp(
            os.path.getmtime(yol)).strftime("%Y-%m-%d %H:%M:%S"))
    except Exception:
        pass

    exif = _exif_oku(img)
    # ── NE ZAMAN ──
    zaman = exif.get("DateTimeOriginal") or exif.get("DateTime") or exif.get("DateTimeDigitized")
    t.add_row("📅 Çekim zamanı", str(zaman) if zaman else "EXIF yok")

    # ── NASIL (cihaz) ──
    cihaz = " ".join(str(exif.get(k, "")) for k in ("Make", "Model")).strip()
    t.add_row("📷 Cihaz", cihaz or "EXIF yok")
    if exif.get("Software"):
        t.add_row("Yazılım", str(exif["Software"]))
    if exif.get("LensModel"):
        t.add_row("Lens", str(exif["LensModel"]))

    # ── NEREDE (GPS) ──
    gps = exif.get("GPSInfo") or {}
    konum = None
    if gps:
        try:
            lat = _dms(gps.get(2))
            lon = _dms(gps.get(4))
            if lat is not None and lon is not None:
                if gps.get(1) in ("S", "s"):
                    lat = -lat
                if gps.get(3) in ("W", "w"):
                    lon = -lon
                konum = (lat, lon)
        except Exception:
            pass
    if konum:
        lat, lon = konum
        t.add_row("📍 GPS", f"{lat:.6f}, {lon:.6f}")
        t.add_row("Harita", f"https://www.google.com/maps?q={lat},{lon}")
    else:
        t.add_row("📍 GPS", "EXIF'te yok")

    console.print(Panel(t, title="📸 FOTOĞRAF ANALİZİ", box=box.DOUBLE,
                        border_style="cyan", padding=(1, 2)))

    # ── EXIF yoksa içerik analizi ──
    if not exif:
        console.print("  [bold #ffe600]⚠ EXIF silinmiş — içerik analizi:[/]")
        try:
            kucuk = img.convert("RGB").resize((1, 1))
            r, g, b = kucuk.getpixel((0, 0))
            parlak = (r + g + b) // 3
            tona = "karanlık (gece/iç mekan?)" if parlak < 70 else (
                "aydınlık (gündüz/dış mekan?)" if parlak > 180 else "orta ışık")
            console.print(f"    • Ortalama renk: #{r:02x}{g:02x}{b:02x} — {tona}")
        except Exception:
            pass
        console.print("    • Ters görsel arama (yer tespiti için):")
        console.print("      [dim]https://lens.google.com/upload[/]")
        console.print("      [dim]https://yandex.com/images/[/]")
        console.print("      [dim]https://tineye.com/[/]")

    # ── ŞU AN NEREDE (tahmin) ──
    if konum:
        console.print("  [bold #00ff41]✔ Konum EXIF'ten alındı — haritada doğrula.[/]")
    else:
        console.print("  [dim]Konum yok: ters görsel arama + EXIF'siz cihaz modeli ile tahmin et.[/]")
