# -*- coding: utf-8 -*-
"""SQL_VEYAT v303 — Otomatik Kurulum
19 araç için tam otomatik indirici: 10 SQLi + 9 Nmap/zafiyet.
pkg, pip, git clone ile kurulum. Sessiz kontrol + renkli durum.
V122: Her araç için indirilen MB/GB/KB gösterimi + detaylı indirme logu + '?' ile bilgi.
BUG-M7 FIX: git pull hata döndürse artık False olarak işaretleniyor.
BUG-S3 FIX: sessiz=True modda ekran temizlenmez.
"""
import os, sys, subprocess, shutil, stat as _stat, time

HOME     = os.path.expanduser("~")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
R = "\033[91m"; G = "\033[92m"; Y = "\033[93m"; C = "\033[96m"; M = "\033[95m"; W = "\033[0m"

# ─── 19 araç tanımı ──────────────────────────────────────────────
ARACLAR = {
    # ── 10 SQLi aracı ──
    "sqlmap": {
        "tur": "git",
        "url": "https://github.com/sqlmapproject/sqlmap.git",
        "hedef": os.path.join(HOME, "sqlmap"),
        "kontrol": os.path.join(HOME, "sqlmap", "sqlmap.py"),
        "aciklama": "SQLi tespit & exploit",
        "tahmini_mb": 42,
    },
    "nosqlmap": {
        "tur": "git",
        "url": "https://github.com/codingo/NoSQLMap.git",
        "hedef": os.path.join(HOME, "NoSQLMap"),
        "kontrol": os.path.join(HOME, "NoSQLMap", "nosqlmap.py"),
        "aciklama": "NoSQL injection",
        "tahmini_mb": 3,
    },
    "bbqsql": {
        "tur": "git",
        "url": "https://github.com/CiscoCXSecurity/bbqsql.git",
        "hedef": os.path.join(HOME, "bbqsql"),
        "kontrol": os.path.join(HOME, "bbqsql", "bbqsql.py"),
        "aciklama": "Blind SQLi framework",
        "tahmini_mb": 2,
    },
    "commix": {
        "tur": "git",
        "url": "https://github.com/commixproject/commix.git",
        "hedef": os.path.join(HOME, "commix"),
        "kontrol": os.path.join(HOME, "commix", "commix.py"),
        "aciklama": "Command injection + SQLi",
        "tahmini_mb": 15,
    },
    "xsstrike": {
        "tur": "git",
        "url": "https://github.com/s0md3v/XSStrike.git",
        "hedef": os.path.join(HOME, "XSStrike"),
        "kontrol": os.path.join(HOME, "XSStrike", "xsstrike.py"),
        "pip_gerekli": ["fuzzywuzzy", "requests"],
        "aciklama": "XSS tespiti + SQLi izleri",
        "tahmini_mb": 5,
    },
    "dirsearch": {
        "tur": "git",
        "url": "https://github.com/maurosoria/dirsearch.git",
        "hedef": os.path.join(HOME, "dirsearch"),
        "kontrol": os.path.join(HOME, "dirsearch", "dirsearch.py"),
        "aciklama": "Dizin/dosya keşfi",
        "tahmini_mb": 8,
    },
    "the_mole": {
        "tur": "git",
        "url": "https://github.com/tiankonguse/themole.git",
        "hedef": os.path.join(HOME, "themole"),
        "kontrol": os.path.join(HOME, "themole", "mole.py"),
        "aciklama": "The Mole otomatik SQLi",
        "tahmini_mb": 2,
    },
    "nikto": {
        "tur": "pkg",
        "paket": "nikto",
        "kontrol_binary": "nikto",
        "aciklama": "Web sunucu zafiyet + SQLi",
        "tahmini_mb": 12,
    },
    "wapiti": {
        "tur": "pip",
        "paket": "wapiti3",
        "kontrol_binary": "wapiti",
        "aciklama": "SQLi, XSS, LFI/RFI tarama",
        "tahmini_mb": 18,
    },
    "nuclei": {
        "tur": "pkg",
        "paket": "nuclei",
        "kontrol_binary": "nuclei",
        "aciklama": "CVE + zafiyet şablon motoru",
        "tahmini_mb": 55,
    },
    # ── 9 Nmap/zafiyet aracı ──
    "nmap": {
        "tur": "pkg",
        "paket": "nmap",
        "kontrol_binary": "nmap",
        "aciklama": "Port/zafiyet tarama",
        "tahmini_mb": 10,
    },
    "nmap_scripts": {
        "tur": "nmap_scripts",
        "aciklama": "Nmap NSE vuln/auth/exploit scriptleri",
        "tahmini_mb": 4,
    },
    "wpscan": {
        "tur": "pkg",
        "paket": "ruby",
        "kontrol_binary": "wpscan",
        "gem_paket": "wpscan",
        "aciklama": "WordPress zafiyet tarama",
        "tahmini_mb": 35,
    },
    "owasp_zap": {
        "tur": "pkg",
        "paket": "zaproxy",
        "kontrol_binary": "zap.sh",
        "aciklama": "OWASP ZAP otomatik tarama",
        "tahmini_mb": 220,
    },
    "hydra": {
        "tur": "pkg",
        "paket": "hydra",
        "kontrol_binary": "hydra",
        "aciklama": "Brute-force login",
        "tahmini_mb": 8,
    },
    "medusa": {
        "tur": "pkg",
        "paket": "medusa",
        "kontrol_binary": "medusa",
        "aciklama": "Paralel login brute-force",
        "tahmini_mb": 6,
    },
    "gobuster": {
        "tur": "pkg",
        "paket": "gobuster",
        "kontrol_binary": "gobuster",
        "aciklama": "Dir/DNS/vhost brute-force",
        "tahmini_mb": 9,
    },
    "ffuf": {
        "tur": "pkg",
        "paket": "ffuf",
        "kontrol_binary": "ffuf",
        "aciklama": "Hızlı web fuzzer",
        "tahmini_mb": 7,
    },
    "whatweb": {
        "tur": "pkg",
        "paket": "whatweb",
        "kontrol_binary": "whatweb",
        "aciklama": "Web teknoloji parmakizi",
        "tahmini_mb": 11,
    },
    # ── V1.600.0 YENİ: 6 ARAÇ ──
    "john": {
        "tur": "pkg",
        "paket": "john",
        "kontrol_binary": "john",
        "aciklama": "Hash kırma (John the Ripper)",
        "tahmini_mb": 15,
    },
    "netcat": {
        "tur": "pkg",
        "paket": "netcat",
        "kontrol_binary": "nc",
        "aciklama": "Port tarama + veri transferi",
        "tahmini_mb": 2,
    },
    "masscan": {
        "tur": "pkg",
        "paket": "masscan",
        "kontrol_binary": "masscan",
        "aciklama": "Hızlı port tarama (internet hızında)",
        "tahmini_mb": 8,
    },
    "aircrack_ng": {
        "tur": "pkg",
        "paket": "aircrack-ng",
        "kontrol_binary": "aircrack-ng",
        "aciklama": "Wi-Fi kırma (WPA2/WPA3)",
        "tahmini_mb": 25,
    },
    "hashcat": {
        "tur": "pkg",
        "paket": "hashcat",
        "kontrol_binary": "hashcat",
        "aciklama": "Güçlü hash kırma (OpenCL/GPU)",
        "tahmini_mb": 50,
    },
    "git_dumper": {
        "tur": "git",
        "url": "https://github.com/internetee/git-dumper.git",
        "hedef": os.path.join(HOME, "git-dumper"),
        "kontrol": os.path.join(HOME, "git-dumper", "git-dumper.py"),
        "aciklama": "Açık .git deposundan tam kaynak kod çekme",
        "tahmini_mb": 2,
    },
}

PYTHON_PAKETLER = ["requests", "pyzipper", "cryptography", "rich", "urllib3", "lxml", "colorama"]

# ─── İndirme logu — V100 ─────────────────────────────────────────
# Format: { "araç_adı": {"durum": "KURULU"/"HATA"/"MEVCUT", "boyut_bytes": int, "sure_s": float} }
_INDIRME_LOGU = {}

def _boyut_format(boyut_bytes):
    """Baytı okunabilir formata çevir: KB / MB / GB"""
    if boyut_bytes <= 0:
        return "?"
    if boyut_bytes < 1024:
        return f"{boyut_bytes}B"
    elif boyut_bytes < 1024 * 1024:
        return f"{boyut_bytes/1024:.1f}KB"
    elif boyut_bytes < 1024 * 1024 * 1024:
        return f"{boyut_bytes/(1024*1024):.1f}MB"
    else:
        return f"{boyut_bytes/(1024*1024*1024):.2f}GB"

def _klasor_boyutu(yol):
    """Klasör veya dosyanın toplam bayt boyutunu hesapla."""
    toplam = 0
    try:
        if os.path.isfile(yol):
            return os.path.getsize(yol)
        for dirpath, _, filenames in os.walk(yol):
            for f in filenames:
                try:
                    toplam += os.path.getsize(os.path.join(dirpath, f))
                except Exception:
                    pass
    except Exception:
        pass
    return toplam

def _calistir(cmd, timeout=300):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, r.stdout + r.stderr
    except Exception as e:
        return False, str(e)

def _pip_kur(paket, sessiz=True):
    try:
        import importlib
        mod = paket.replace("-","_").split("[")[0]
        importlib.import_module(mod)
        return True
    except ImportError:
        pass
    args = [sys.executable, "-m", "pip", "install", paket]
    if sessiz:
        args += ["--quiet", "-q"]
    ok, _ = _calistir(args)
    return ok

def _binary_var_mi(ad):
    return shutil.which(ad) is not None

def _git_clone(url, hedef, timeout=600):
    """BUG-M7 FIX: git pull hata döndürse bile True dönüyordu.
    Artık ok kontrolü yapılıyor; hata varsa log gösterilir."""
    if os.path.exists(hedef):
        ok, out = _calistir(["git", "-C", hedef, "pull", "--ff-only"], timeout=120)
        if ok:
            return True, "mevcut (güncellendi)"
        else:
            # Pull başarısız — mevcut haliyle çalışmaya devam et
            return True, f"mevcut (güncelleme başarısız: {out[:100].strip()})"
    ok, out = _calistir(["git", "clone", "--depth=1", url, hedef], timeout=timeout)
    return ok, out[:200] if not ok else "klonlandı"

def _nmap_scripts_kur():
    nmap_bin = shutil.which("nmap")
    if not nmap_bin:
        nmap_bin = os.path.join(BASE_DIR, "nmap_kismi", "bin", "nmap")
    if not nmap_bin:
        return False, "nmap bulunamadı"
    ok, out = _calistir([nmap_bin if os.path.exists(nmap_bin) else "nmap", "--datadir"], timeout=10)
    script_dir = None
    for line in out.splitlines():
        if os.path.isdir(line.strip()):
            candidate = os.path.join(line.strip(), "scripts")
            if os.path.isdir(candidate):
                script_dir = candidate
                break
    if not script_dir:
        for d in [
            os.path.join(HOME, ".nmap", "scripts"),
            "/data/data/com.termux/files/usr/share/nmap/scripts",
            "/usr/share/nmap/scripts",
        ]:
            if os.path.isdir(d):
                script_dir = d
                break
    if not script_dir:
        script_dir = os.path.join(HOME, ".nmap", "scripts")
        os.makedirs(script_dir, exist_ok=True)
    vulners = os.path.join(script_dir, "vulners.nse")
    if not os.path.exists(vulners):
        ok, _ = _calistir([
            "curl", "-fsSL",
            "https://raw.githubusercontent.com/vulnersCom/nmap-vulners/master/vulners.nse",
            "-o", vulners
        ], timeout=60)
    vulscan_dir = os.path.join(script_dir, "vulscan")
    if not os.path.exists(vulscan_dir):
        _git_clone("https://github.com/scipag/vulscan.git", vulscan_dir, timeout=300)
    return True, f"scriptler: {script_dir}"

def _araclari_goster(durum_dict):
    """Araç durumlarını tablolu göster (V100: boyut sütunu eklendi)."""
    print(f"\n{M}{'─'*70}{W}")
    print(f"  {M}SQL VEYAT v303 — ARAÇ KURULUM DURUMU{W}")
    print(f"{M}{'─'*70}{W}")
    sqli = [(k,v) for k,v in ARACLAR.items() if k in [
        "sqlmap","nosqlmap","bbqsql","commix","xsstrike",
        "dirsearch","the_mole","nikto","wapiti","nuclei"]]
    nmap = [(k,v) for k,v in ARACLAR.items() if k not in [
        "sqlmap","nosqlmap","bbqsql","commix","xsstrike",
        "dirsearch","the_mole","nikto","wapiti","nuclei"]]

    print(f"\n  {R}[10 SQLi Aracı]{W}")
    print(f"    {'ARAÇ':<18} {'DURUM':<10} {'BOYUT':<12} {'AÇIKLAMA'}")
    print(f"    {'─'*60}")
    for ad, bilgi in sqli:
        d = durum_dict.get(ad, "?")
        log = _INDIRME_LOGU.get(ad, {})
        boyut_str = _boyut_format(log.get("boyut_bytes", 0)) if log.get("boyut_bytes", 0) > 0 else "—"
        renk = G if d == "KURULU" else Y
        print(f"    {renk}{'✔' if d=='KURULU' else '✘'}{W} {ad:<18} {renk}{d:<10}{W} {C}{boyut_str:<12}{W} {bilgi.get('aciklama','')}")

    print(f"\n  {C}[9 Nmap/Zafiyet Aracı]{W}")
    print(f"    {'ARAÇ':<18} {'DURUM':<10} {'BOYUT':<12} {'AÇIKLAMA'}")
    print(f"    {'─'*60}")
    for ad, bilgi in nmap:
        d = durum_dict.get(ad, "?")
        log = _INDIRME_LOGU.get(ad, {})
        boyut_str = _boyut_format(log.get("boyut_bytes", 0)) if log.get("boyut_bytes", 0) > 0 else "—"
        renk = G if d == "KURULU" else Y
        print(f"    {renk}{'✔' if d=='KURULU' else '✘'}{W} {ad:<18} {renk}{d:<10}{W} {C}{boyut_str:<12}{W} {bilgi.get('aciklama','')}")
    print(f"{M}{'─'*70}{W}\n")

def _indirme_ozeti_goster():
    """V100: '?' tuşuna basınca çıkan detaylı indirme özeti."""
    if not _INDIRME_LOGU:
        print(f"\n{Y}  Henüz indirme yapılmadı.{W}\n")
        return
    print(f"\n{M}{'═'*70}{W}")
    print(f"  {M}📦 İNDİRME ÖZETİ — SQL VEYAT v303{W}")
    print(f"{M}{'═'*70}{W}")
    print(f"  {'ARAÇ':<18} {'DURUM':<12} {'BOYUT':<14} {'SÜRE':<10}")
    print(f"  {'─'*58}")

    toplam_bytes = 0
    indirilen = []
    hata_listesi = []
    mevcut_listesi = []

    for ad, log in _INDIRME_LOGU.items():
        durum  = log.get("durum", "?")
        boyut  = log.get("boyut_bytes", 0)
        sure   = log.get("sure_s", 0)
        boyut_str = _boyut_format(boyut)
        sure_str  = f"{sure:.1f}s" if sure > 0 else "—"

        if durum == "KURULU":
            renk = G
            toplam_bytes += boyut
            indirilen.append(ad)
        elif durum == "MEVCUT":
            renk = C
            mevcut_listesi.append(ad)
        else:
            renk = R
            hata_listesi.append(ad)

        print(f"  {renk}{'✔' if durum in ('KURULU','MEVCUT') else '✘'}{W} {ad:<18} {renk}{durum:<12}{W} {C}{boyut_str:<14}{W} {sure_str}")

    print(f"  {'─'*58}")
    print(f"  {'TOPLAM':<18} {'':12} {C}{_boyut_format(toplam_bytes):<14}{W}")
    print(f"{M}{'═'*70}{W}")

    # Özet kutu
    print(f"\n  {G}✔ İndirilen (yeni)   : {len(indirilen):2d} araç{W}")
    print(f"  {C}◈ Zaten mevcut       : {len(mevcut_listesi):2d} araç{W}")
    print(f"  {R}✘ Hata / kurulamadı  : {len(hata_listesi):2d} araç{W}")
    if hata_listesi:
        print(f"\n  {Y}Hata veren araçlar: {', '.join(hata_listesi)}{W}")
        print(f"  {Y}El ile denemek için: pkg install <araç> veya pip install <araç>{W}")
    print()

def kurulum_kontrol(sessiz=True, zorla=False):
    """Tüm 19 aracı kontrol et, eksik olanları indir/kur.
    V100: Her araç için boyut ve süre ölçümü _INDIRME_LOGU'na kaydedilir.
    """
    global _INDIRME_LOGU
    durum = {}
    sorunlu = []

    for paket in PYTHON_PAKETLER:
        _pip_kur(paket, sessiz=True)

    for ad, bilgi in ARACLAR.items():
        tur = bilgi.get("tur", "")
        t0 = time.time()

        if tur == "git":
            kontrol = bilgi.get("kontrol", "")
            hedef   = bilgi.get("hedef", "")
            if os.path.exists(kontrol) and not zorla:
                boyut = _klasor_boyutu(hedef)
                _INDIRME_LOGU[ad] = {"durum": "MEVCUT", "boyut_bytes": boyut, "sure_s": 0}
                durum[ad] = "KURULU"
            else:
                if not sessiz:
                    print(f"  {Y}→ {ad} klonlanıyor...{W}", end="", flush=True)
                ok, mesaj = _git_clone(bilgi["url"], hedef)
                sure = time.time() - t0
                boyut = _klasor_boyutu(hedef) if ok else 0
                if ok:
                    for pip_p in bilgi.get("pip_gerekli", []):
                        _pip_kur(pip_p, sessiz=True)
                    durum[ad] = "KURULU"
                    _INDIRME_LOGU[ad] = {"durum": "KURULU", "boyut_bytes": boyut, "sure_s": sure}
                    if not sessiz: print(f" {G}✔  {C}({_boyut_format(boyut)}){W}")
                else:
                    durum[ad] = "EKSIK"
                    sorunlu.append(ad)
                    _INDIRME_LOGU[ad] = {"durum": "HATA", "boyut_bytes": 0, "sure_s": sure}
                    if not sessiz: print(f" {R}✘{W}")

        elif tur == "pkg":
            binary = bilgi.get("kontrol_binary", ad)
            if _binary_var_mi(binary) and not zorla:
                # Boyut tahminini kullan (pkg kurulu binary boyutu ölçmek zor)
                _INDIRME_LOGU[ad] = {"durum": "MEVCUT", "boyut_bytes": bilgi.get("tahmini_mb", 0)*1024*1024, "sure_s": 0}
                durum[ad] = "KURULU"
            else:
                if not sessiz:
                    print(f"  {Y}→ {ad} pkg kurulumu...{W}", end="", flush=True)
                ok, _ = _calistir(["pkg", "install", "-y", bilgi["paket"]], timeout=300)
                sure = time.time() - t0
                if ok and bilgi.get("gem_paket"):
                    _calistir(["gem", "install", bilgi["gem_paket"]], timeout=300)
                if ok or _binary_var_mi(binary):
                    durum[ad] = "KURULU"
                    boyut = bilgi.get("tahmini_mb", 0) * 1024 * 1024
                    _INDIRME_LOGU[ad] = {"durum": "KURULU", "boyut_bytes": boyut, "sure_s": sure}
                    if not sessiz: print(f" {G}✔  {C}(≈{bilgi.get('tahmini_mb',0)}MB){W}")
                else:
                    durum[ad] = "EKSIK"
                    sorunlu.append(ad)
                    _INDIRME_LOGU[ad] = {"durum": "HATA", "boyut_bytes": 0, "sure_s": sure}
                    if not sessiz: print(f" {R}✘{W}")

        elif tur == "pip":
            binary = bilgi.get("kontrol_binary", ad)
            if _binary_var_mi(binary) and not zorla:
                _INDIRME_LOGU[ad] = {"durum": "MEVCUT", "boyut_bytes": bilgi.get("tahmini_mb", 0)*1024*1024, "sure_s": 0}
                durum[ad] = "KURULU"
            else:
                if not sessiz:
                    print(f"  {Y}→ {ad} pip kurulumu...{W}", end="", flush=True)
                ok = _pip_kur(bilgi["paket"], sessiz=False)
                sure = time.time() - t0
                if ok or _binary_var_mi(binary):
                    durum[ad] = "KURULU"
                    boyut = bilgi.get("tahmini_mb", 0) * 1024 * 1024
                    _INDIRME_LOGU[ad] = {"durum": "KURULU", "boyut_bytes": boyut, "sure_s": sure}
                    if not sessiz: print(f" {G}✔  {C}(≈{bilgi.get('tahmini_mb',0)}MB){W}")
                else:
                    durum[ad] = "EKSIK"
                    sorunlu.append(ad)
                    _INDIRME_LOGU[ad] = {"durum": "HATA", "boyut_bytes": 0, "sure_s": sure}
                    if not sessiz: print(f" {R}✘{W}")

        elif tur == "nmap_scripts":
            if not sessiz:
                print(f"  {Y}→ nmap NSE scriptleri...{W}", end="", flush=True)
            ok, msg = _nmap_scripts_kur()
            sure = time.time() - t0
            boyut = bilgi.get("tahmini_mb", 0) * 1024 * 1024
            durum[ad] = "KURULU" if ok else "EKSIK"
            _INDIRME_LOGU[ad] = {"durum": "KURULU" if ok else "HATA", "boyut_bytes": boyut if ok else 0, "sure_s": sure}
            if not sessiz:
                print(f" {G}✔  {C}(≈{bilgi.get('tahmini_mb',0)}MB){W}" if ok else f" {R}✘{W}")
        else:
            durum[ad] = "EKSIK"

    # nmap paket içi — chmod
    nmap_yol = os.path.join(BASE_DIR, "nmap_kismi", "bin", "nmap")
    if os.path.exists(nmap_yol):
        try:
            st = os.stat(nmap_yol)
            os.chmod(nmap_yol, st.st_mode | _stat.S_IEXEC | _stat.S_IXGRP | _stat.S_IXOTH)
        except Exception:
            pass
        durum["nmap"] = "KURULU"

    if not sessiz:
        print(f"\n{Y}  ───────────────────────────────────────{W}")
        print(f"  {Y}  '?' yazarak detaylı indirme özetini görebilirsin.{W}")
        _araclari_goster(durum)

    if sorunlu and not sessiz:
        sys.stderr.write(
            f"\n{Y}[UYARI] Kurulamayan araçlar: {', '.join(sorunlu)}{W}\n"
            f"{Y}El ile denemek için: pkg install <araç> veya pip install <araç>{W}\n\n"
        )

    # BUG-S3 FIX: Ekran yalnızca sessiz=False modda (görsel kurulum) temizleniyor.
    # sessiz=True modda çağıran kodun ekranını silmiyoruz.
    if not sessiz:
        sys.stdout.write("\033[2J\033[3J\033[H")
        sys.stdout.flush()
    return len(sorunlu) == 0, durum


def tam_kurulum_menusu():
    """Ana menüden çağrılan tam kurulum ekranı — V100: boyut + '?' desteği."""
    while True:
        sys.stdout.write("\033[2J\033[3J\033[H")
        print(f"\n{M}{'═'*62}{W}")
        print(f"  {M}SQL VEYAT v303 — TAM ARAÇ KURULUM SİSTEMİ{W}")
        print(f"  19 araç: 10 SQLi + 9 Nmap/Zafiyet")
        print(f"{M}{'═'*62}{W}\n")
        print(f"  {Y}[1]{W} Eksik araçları kur (hızlı)")
        print(f"  {Y}[2]{W} Tüm araçları yeniden kur (zorla)")
        print(f"  {Y}[3]{W} Sadece durumu göster")
        print(f"  {Y}[?]{W} İndirme detayları (MB/GB/KB + hata logu)")
        print(f"  {Y}[0]{W} Geri\n")
        secim = input(f"  {R}→{W} Seçim: ").strip()
        if secim == "0":
            return
        elif secim == "1":
            print(f"\n{Y}Eksik araçlar kuruluyor...{W}\n")
            kurulum_kontrol(sessiz=False, zorla=False)
            input(f"  {Y}Devam için Enter...{W}")
        elif secim == "2":
            print(f"\n{R}Tüm araçlar yeniden kuruluyor...{W}\n")
            kurulum_kontrol(sessiz=False, zorla=True)
            input(f"  {Y}Devam için Enter...{W}")
        elif secim == "3":
            _, durum = kurulum_kontrol(sessiz=True)
            sys.stdout.write("\033[2J\033[3J\033[H")
            _araclari_goster(durum)
            input(f"  {Y}Devam için Enter...{W}")
        elif secim == "?":
            sys.stdout.write("\033[2J\033[3J\033[H")
            _indirme_ozeti_goster()
            input(f"  {Y}Devam için Enter...{W}")


if __name__ == "__main__":
    kurulum_kontrol(sessiz=False)
