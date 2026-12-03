#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SQL VEYAT — Rapor üretici (V1.800.0)
=====================================
Bulgu → önem → kanıt → öneri yapısında rapor. Metin / JSON / HTML.

Kullanım:
    r = Rapor("hedef.com")
    r.bulgu("Yüksek", "SPF yok", "TXT kaydı boş", "SPF kaydı ekle")
    print(r.metin())
"""

import json
import os
import time
from datetime import datetime

ONEM_SIRA = {"KRİTİK": 0, "YÜKSEK": 1, "ORTA": 2, "DÜŞÜK": 3, "BİLGİ": 4}
ONEM_RENK = {"KRİTİK": "#c62828", "YÜKSEK": "#ef6c00",
             "ORTA": "#f9a825", "DÜŞÜK": "#2e7d32", "BİLGİ": "#1565c0"}


class Rapor:
    def __init__(self, hedef, modul="genel"):
        self.hedef = hedef
        self.modul = modul
        self.baslangic = time.time()
        self.bulgular = []

    def bulgu(self, onem, baslik, kanit="", oneri=""):
        """Bulgu ekle. `onem`: KRİTİK/YÜKSEK/ORTA/DÜŞÜK/BİLGİ."""
        self.bulgular.append({
            "onem": onem.upper(),
            "baslik": baslik,
            "kanit": kanit,
            "oneri": oneri,
        })
        return self

    def sirala(self):
        self.bulgular.sort(key=lambda b: ONEM_SIRA.get(b["onem"], 9))

    def ozet(self):
        sayac = {}
        for b in self.bulgular:
            sayac[b["onem"]] = sayac.get(b["onem"], 0) + 1
        return sayac

    def metin(self):
        self.sirala()
        sure = time.time() - self.baslangic
        satirlar = [
            "═" * 64,
            f"  RAPOR — {self.hedef}",
            f"  Modül: {self.modul}",
            f"  Tarih: {datetime.now():%Y-%m-%d %H:%M:%S}  ({sure:.1f}s)",
            "═" * 64,
            "",
        ]
        ozet = self.ozet()
        satirlar.append("  ÖZET: " + "  ".join(f"{k}={v}" for k, v in ozet.items()))
        satirlar.append("")
        if not self.bulgular:
            satirlar.append("  Bulgu yok.")
        for i, b in enumerate(self.bulgular, 1):
            satirlar.append(f"  [{i}] ({b['onem']}) {b['baslik']}")
            if b["kanit"]:
                satirlar.append(f"      Kanıt  : {b['kanit']}")
            if b["oneri"]:
                satirlar.append(f"      Öneri  : {b['oneri']}")
            satirlar.append("")
        return "\n".join(satirlar)

    def json(self):
        self.sirala()
        return json.dumps({
            "hedef": self.hedef,
            "modul": self.modul,
            "tarih": datetime.now().isoformat(timespec="seconds"),
            "ozet": self.ozet(),
            "bulgular": self.bulgular,
        }, ensure_ascii=False, indent=2)

    def html(self):
        self.sirala()
        satirlar = [
            "<!DOCTYPE html><html><head><meta charset='utf-8'>",
            f"<title>Rapor — {self.hedef}</title>",
            "<style>body{font-family:sans-serif;max-width:900px;margin:2em auto;padding:0 1em}",
            ".b{border-left:5px solid #ccc;padding:.6em 1em;margin:1em 0;background:#fafafa}",
            ".onem{font-weight:700;text-transform:uppercase;font-size:.8em}",
            "h1{font-size:1.4em}</style></head><body>",
            f"<h1>Rapor — {self.hedef}</h1>",
            f"<p>Modül: {self.modul} · {datetime.now():%Y-%m-%d %H:%M}</p>",
            "<p><b>Özet:</b> " + " · ".join(f"{k}={v}" for k, v in self.ozet().items()) + "</p>",
        ]
        for b in self.bulgular:
            renk = ONEM_RENK.get(b["onem"], "#ccc")
            satirlar.append(
                f"<div class='b' style='border-color:{renk}'>"
                f"<div class='onem' style='color:{renk}'>{b['onem']}</div>"
                f"<div><b>{b['baslik']}</b></div>"
                + (f"<div>Kanıt: {b['kanit']}</div>" if b["kanit"] else "")
                + (f"<div>Öneri: {b['oneri']}</div>" if b["oneri"] else "")
                + "</div>"
            )
        satirlar.append("</body></html>")
        return "\n".join(satirlar)

    def kaydet(self, dizin, bicim="txt"):
        os.makedirs(dizin, exist_ok=True)
        guvenli = "".join(c if c.isalnum() else "_" for c in self.hedef)[:60]
        yol = os.path.join(dizin, f"rapor_{guvenli}_{int(time.time())}.{bicim}")
        icerik = {"txt": self.metin, "json": self.json, "html": self.html}[bicim]()
        with open(yol, "w", encoding="utf-8") as f:
            f.write(icerik)
        return yol
