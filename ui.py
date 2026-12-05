#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL VEYAT görüntü katmanı — genişlik, kırpma, terminal boyutu, imleç.

Terminal genişliğinden bağımsız sabit kolon değerleri (120/112/27/25) yerine
runtime hesap. Emoji ve Doğu Asya geniş karakterleri 2 hücre sayılır; `len()`
bunları 1 saydığı için kutu kenarları kayıyordu.
"""

import os
import re
import shutil
import sys
import unicodedata

# ANSI kaçış dizileri (renk, imleç) — genişlik hesabında sayılmaz
_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]|\x1b\][^\x07]*\x07")

MIN_COLS = 40
MIN_ROWS = 12


def strip_ansi(s):
    """ANSI kaçış dizilerini temizle."""
    return _ANSI_RE.sub("", s)


def _emoji_mi(ch):
    """Emoji sunum aralıkları — bunlar genişlik olarak 2 hücre kaplar."""
    k = ord(ch)
    return (
        0x1F300 <= k <= 0x1FAFF      # çeşitli emoji/piktogram
        or 0x1F000 <= k <= 0x1F2FF   # mahjong, iskambil, kapalı emoji
        or 0x2600 <= k <= 0x27BF     # semboller, dingbat
        or 0x2B00 <= k <= 0x2BFF     # oklar/yıldızlar
        or k in (0x203C, 0x2049, 0x2122, 0x2139, 0x3030, 0x303D, 0x3297, 0x3299)
    )


def display_width(s):
    """Metnin terminalde kapladığı hücre sayısı.

    Geniş (W) ve tam genişlikli (F) karakterler ile emoji aralıkları 2 hücre;
    birleştirici karakterler (Mn/Me/Cf) 0 hücre sayılır.
    """
    if not s:
        return 0
    total = 0
    for ch in strip_ansi(s):
        if unicodedata.combining(ch):
            continue
        if unicodedata.east_asian_width(ch) in ("W", "F") or _emoji_mi(ch):
            total += 2
        elif unicodedata.category(ch) == "Cf":
            continue
        else:
            total += 1
    return total


def truncate(s, limit, suffix="…"):
    """Metni `limit` hücreye sığdır, taşarsa `suffix` ekle (genişlik farkındalıklı)."""
    if limit <= 0:
        return ""
    if display_width(s) <= limit:
        return s
    sw = display_width(suffix)
    if sw >= limit:
        return suffix[:limit]
    hedef = limit - sw
    out = []
    gen = 0
    for ch in s:
        w = display_width(ch)
        if gen + w > hedef:
            break
        out.append(ch)
        gen += w
    return "".join(out) + suffix


def pad(s, width, align="<"):
    """`s` metnini `width` hücreye hizala (genişlik farkındalıklı)."""
    w = display_width(s)
    if w >= width:
        return truncate(s, width)
    bosluk = width - w
    if align == ">":
        return " " * bosluk + s
    if align == "^":
        sol = bosluk // 2
        return " " * sol + s + " " * (bosluk - sol)
    return s + " " * bosluk


def term_size():
    """(kolon, satır) — minimum eşikle sınırlanmış."""
    try:
        boyut = shutil.get_terminal_size(fallback=(80, 24))
        return max(boyut.columns, MIN_COLS), max(boyut.lines, MIN_ROWS)
    except Exception:
        return 80, 24


def raw_term_size():
    """Sınırlanmamış gerçek (kolon, satır) — eşik kontrolü için."""
    try:
        boyut = shutil.get_terminal_size(fallback=(80, 24))
        return boyut.columns, boyut.lines
    except Exception:
        return 80, 24


def too_small():
    """Terminal minimum eşiğin altında mı?"""
    kolon, satir = raw_term_size()
    return kolon < MIN_COLS or satir < MIN_ROWS


def goto(row, col=1):
    """İmleci (satır, kolon) konumuna taşı — 1 tabanlı."""
    return f"\x1b[{row};{col}H"


def clear_line():
    """İmlecin bulunduğu satırı temizle."""
    return "\x1b[2K"


MIN_HUCRE = 30   # okunabilir minimum hücre genişliği (büyük yazı)


def layout_plan(adet, kolon=None):
    """Menü için (kolon_sayısı, hücre_genişliği) hesapla.

    Hücre MIN_HUCRE'nin altına inmez; sığmayan menü çağıran tarafından
    kaydırılır (sayfalanır).
    """
    if kolon is None:
        kolon, _ = term_size()
    # Kenar: sol 2 boşluk + kutu kenarı 1 + sağ kutu kenarı 1 = 4
    # Hücre içi: her hücrede baş boşluk 1 → k hücre için k
    kullanilabilir = max(MIN_HUCRE, kolon - 4 - 1)
    k = kullanilabilir // MIN_HUCRE
    k = max(1, min(k, 4, adet or 1))
    hucre = max(MIN_HUCRE, (kolon - 4 - k) // k)
    return k, hucre


def gorunur_satir_sayisi(satir_sayisi, sabit_satir, min_satir=2):
    """Menü için ekranda kalan satır sayısı (2'şerli gruplar → çift sayı)."""
    kalan = satir_sayisi - sabit_satir
    kalan = max(min_satir, kalan)
    return kalan - (kalan % 2)


def clear_screen():
    """Ekranı ve kaydırma geçmişini temizle, imleci başa al.

    V2.100.0: Windows'ta eski konsol ANSI'yi desteklemez; os.system("cls")
    kullanılır. Unix/Termux'ta ANSI dizisi (kaydırma geçmişi de silinir).
    """
    if os.name == "nt":
        os.system("cls")
        return
    sys.stdout.write("\x1b[2J\x1b[3J\x1b[H")
    sys.stdout.flush()


def platform_adi():
    """Kısa platform etiketi — bilgi panelinde gösterilir."""
    if os.name == "nt":
        return "Windows"
    if "android" in sys.platform or os.environ.get("PREFIX", "").endswith("com.termux/files/usr"):
        return "Android"
    return sys.platform
