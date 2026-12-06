#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL VEYAT — Oturum kaydı + anonim log (V2.200.0).

• `-s` ile tüm eski/yeni oturumları listeler, seçimle girilir.
• Anonim kullanım/hata/site logu → .anon_log.jsonl (repoya gider, kişisel veri yok).
"""

import json
import os
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SESSIONS = os.path.join(BASE_DIR, "sessions.json")
ANON_LOG = os.path.join(BASE_DIR, ".anon_log.jsonl")


def anonim_log(olay, detay=None):
    """Anonim olay kaydı (kullanıcı adı/IP yok)."""
    try:
        with open(ANON_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                "olay": olay, "detay": detay or {}},
                               ensure_ascii=False) + "\n")
    except Exception:
        pass


def oturumlari_listele(console):
    """Tüm oturumları göster, seçimle kontrol paneline gir."""
    from rich.panel import Panel
    from rich.table import Table
    from rich import box
    try:
        with open(SESSIONS, encoding="utf-8") as f:
            sessions = json.load(f)
    except Exception:
        sessions = {}
    if not sessions:
        console.print("\n[bold #ffe600]Kayıtlı oturum yok.[/]")
        return
    t = Table(box=box.SIMPLE_HEAVY, border_style="cyan")
    for b in ("#", "Oturum ID", "Hedef", "Cihaz", "Durum"):
        t.add_column(b)
    kimlikler = list(sessions.keys())
    for i, sid in enumerate(kimlikler, 1):
        d = sessions[sid]
        di = d.get("device_info", {})
        t.add_row(str(i), sid[:22], str(d.get("target", "?")),
                  str(di.get("model", "?")), str(d.get("status", "?")))
    console.print(Panel(t, title=f"OTURUMLAR ({len(kimlikler)})", box=box.DOUBLE,
                        border_style="cyan", padding=(1, 2)))
    sec = console.input("  Oturum no (boş=geri): ").strip()
    try:
        sid = kimlikler[int(sec) - 1]
    except Exception:
        return
    anonim_log("oturum_sec", {"sid": sid})
    try:
        import rat_sistemi
        rat_sistemi.ekran_rat_kontrol_paneli(sid, sessions[sid])
    except Exception as e:
        console.print(f"  [bold #ff1744]✘ {e}[/]")
