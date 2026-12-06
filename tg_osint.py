#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL VEYAT — Telegram OSINT yerel veri (V2.200.0).

Telegram_csv.rar (28.45M kayıt) → SQLite indeksi → telefon/ID/isim/kullanıcı
sorgusu. API zinciri kırıktı; artık yerel veri kaynağı kullanılır.

Veri kaynağı sırası:
  1. Yerel RAR/CSV (TG_DOSYA veya otomatik aranan yollar)
  2. GitHub Release'ten indir (yoksa)
  3. Manuel yol iste
"""

import csv
import glob
import os
import sqlite3
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_YOLU = os.path.join(BASE_DIR, "tg_osint.db")
RAR_YOLU = os.path.join(BASE_DIR, "Telegram_csv.rar")
RELEASE_URL = ("https://github.com/ammar517/SQL_VEYAT/releases/latest/download/"
               "Telegram_csv.rar")

# CSV başlığından sütun eşleme (esnek)
KOLON_ESLEME = {
    "phone": ("phone", "telefon", "numara", "tel", "msisdn"),
    "tg_id": ("id", "user_id", "tg_id", "telegram_id"),
    "isim": ("name", "isim", "ad", "full_name", "ad_soyad"),
    "kullanici": ("user", "username", "kullanici", "kullanıcı", "handle"),
}


def _kolon_bul(basliklar):
    """Başlık listesinden alan→sütun indeksi çıkar."""
    harita = {}
    for i, b in enumerate(basliklar):
        bl = (b or "").strip().lower()
        for alan, adaylar in KOLON_ESLEME.items():
            if alan not in harita and bl in adaylar:
                harita[alan] = i
    return harita


def db_var_mi():
    return os.path.exists(DB_YOLU) and os.path.getsize(DB_YOLU) > 1024


def _csv_ara():
    """Yerel CSV/RAR dosyasını bul."""
    adaylar = [RAR_YOLU]
    adaylar += glob.glob(os.path.join(BASE_DIR, "*.csv"))
    adaylar += glob.glob(os.path.expanduser("~/storage/downloads/*elegram*"))
    adaylar += glob.glob(os.path.expanduser("~/storage/shared/*elegram*"))
    for a in adaylar:
        if os.path.exists(a):
            return a
    return None


def _rar_ac(rar):
    """RAR'ı çıkar → CSV yolu."""
    hedef = os.path.join(BASE_DIR, "_tg_cikti")
    os.makedirs(hedef, exist_ok=True)
    for arac, args in (("unrar", ["x", "-o+", rar, hedef + "/"]),
                       ("7z", ["x", "-y", f"-o{hedef}", rar]),
                       ("bsdtar", ["-xf", rar, "-C", hedef])):
        if subprocess.run(["which", arac], capture_output=True).returncode == 0:
            subprocess.run([arac] + args, capture_output=True)
            for c in glob.glob(os.path.join(hedef, "**", "*.csv"), recursive=True):
                return c
    return None


def _indeksle(csv_yolu, console):
    """CSV → SQLite indeksi (telefon/ID/isim/kullanıcı)."""
    console.print("  [bold #ffe600]⏳ İndeksleniyor (büyük dosya, sürebilir)...[/]")
    if os.path.exists(DB_YOLU):
        os.remove(DB_YOLU)
    con = sqlite3.connect(DB_YOLU)
    con.execute("CREATE TABLE tg (phone TEXT, tg_id TEXT, isim TEXT, kullanici TEXT)")
    n = 0
    try:
        with open(csv_yolu, encoding="utf-8", errors="replace") as f:
            ornek = f.readline()
            f.seek(0)
            lehce = csv.Sniffer().sniff(ornek[:2048], delimiters=",;\t|")
            okuyucu = csv.reader(f, lehce)
            basliklar = next(okuyucu)
            h = _kolon_bul(basliklar)
            if not h:
                # Başlık tanınmadı — sıralı varsay: phone,id,name,user
                h = {"phone": 0, "tg_id": 1, "isim": 2, "kullanici": 3}
            yigin = []
            for satir in okuyucu:
                def _al(k):
                    i = h.get(k)
                    return satir[i] if i is not None and i < len(satir) else ""
                yigin.append((_al("phone"), _al("tg_id"), _al("isim"), _al("kullanici")))
                n += 1
                if len(yigin) >= 5000:
                    con.executemany("INSERT INTO tg VALUES (?,?,?,?)", yigin)
                    yigin.clear()
                    if n % 500000 < 5000:
                        console.print(f"    [dim]{n:,} kayıt...[/]")
            if yigin:
                con.executemany("INSERT INTO tg VALUES (?,?,?,?)", yigin)
        con.execute("CREATE INDEX ix_phone ON tg(phone)")
        con.execute("CREATE INDEX ix_id ON tg(tg_id)")
        con.execute("CREATE INDEX ix_user ON tg(kullanici)")
        con.commit()
    finally:
        con.close()
    console.print(f"  [bold #00ff41]✔ {n:,} kayıt indekslendi.[/]")
    return n


def _indir(console):
    import requests
    console.print(f"  [bold #ffe600]⏳ Release'ten indiriliyor (500MB)...[/]")
    try:
        with requests.get(RELEASE_URL, stream=True, timeout=60) as r:
            r.raise_for_status()
            toplam = int(r.headers.get("Content-Length", 0))
            alinan = 0
            with open(RAR_YOLU, "wb") as f:
                for parca in r.iter_content(1024 * 256):
                    f.write(parca)
                    alinan += len(parca)
                    if toplam and alinan % (1024 * 1024 * 20) < 1024 * 256:
                        console.print(f"    [dim]{alinan*100//toplam}%[/]")
        console.print("  [bold #00ff41]✔ İndirildi.[/]")
        return True
    except Exception as e:
        console.print(f"  [bold #ff1744]✘ İndirme hatası: {e}[/]")
        return False


def hazirla(console):
    """DB hazır değilse veri kaynağını bul/indir ve indeksle. True/False."""
    if db_var_mi():
        return True
    kaynak = _csv_ara()
    if kaynak and kaynak.endswith(".rar"):
        console.print(f"  [bold #00e5ff]📦 RAR bulundu: {kaynak}[/]")
        csv_yolu = _rar_ac(kaynak)
        if csv_yolu:
            _indeksle(csv_yolu, console)
            return True
    elif kaynak:
        _indeksle(kaynak, console)
        return True

    console.print("  [bold #ffe600]Veri dosyası yok.[/]")
    console.print("  [1] Release'ten indir   [2] Yol gir")
    s = console.input("  → ").strip()
    if s == "1":
        if _indir(console):
            csv_yolu = _rar_ac(RAR_YOLU)
            if csv_yolu:
                _indeksle(csv_yolu, console)
                return True
    elif s == "2":
        yol = console.input("  CSV/RAR yolu: ").strip()
        if yol.endswith(".rar"):
            yol = _rar_ac(yol)
        if yol and os.path.exists(yol):
            _indeksle(yol, console)
            return True
    return False


def sorgu(deger, console):
    """Telefon/ID/isim/kullanıcı ile ara, düzenli tablo bas."""
    from rich.table import Table
    from rich import box
    con = sqlite3.connect(DB_YOLU)
    try:
        q = deger.strip().lstrip("@")
        rakam = "".join(ch for ch in q if ch.isdigit())
        kosul = "kullanici LIKE ? OR isim LIKE ?"
        par = [f"%{q}%", f"%{q}%"]
        if rakam:
            kosul += " OR phone LIKE ? OR tg_id LIKE ?"
            par += [f"%{rakam}%", f"%{rakam}%"]
        satirlar = con.execute(
            f"SELECT phone, tg_id, isim, kullanici FROM tg WHERE {kosul} LIMIT 50",
            par).fetchall()
    finally:
        con.close()
    if not satirlar:
        console.print("  [bold #ff1744]✘ Kayıt bulunamadı.[/]")
        return
    t = Table(box=box.SIMPLE_HEAVY, border_style="cyan")
    for b in ("Telefon", "ID", "İsim", "Kullanıcı"):
        t.add_column(b)
    for s in satirlar:
        t.add_row(*[str(x or "—") for x in s])
    console.print(t)
    console.print(f"  [dim]{len(satirlar)} sonuç (max 50)[/]")
