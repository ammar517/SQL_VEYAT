# -*- coding: utf-8 -*-
"""SQL_VEYAT v303 — Çekirdek: kapsam, WAF, HTTP, subprocess, XML, ZIP, logging
V203-FIX-1: HTTP get() büyük dosya kesim uyarısı eklendi (Content-Length kontrolü).
"""
import os, re, ipaddress, subprocess, urllib.parse, time, socket, threading, logging
import xml.etree.ElementTree as ET
from datetime import datetime
import requests
import config as CFG

R  = "\033[91m"
G  = "\033[92m"
Y  = "\033[93m"
C  = "\033[96m"
M  = "\033[95m"
B  = "\033[1m"
W  = "\033[0m"
KAN = "\033[38;5;196m"
KAN_B = "\033[1;38;5;196m"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
HEADERS = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"}

# V88: Logging sistemi (dosyaya + konsola)
# V203-FIX-IZ: Log dosyası /tmp altında — iz_sil sonrası gerçekten silinir
_LOG_DOSYA = os.path.join(
    os.environ.get("TMPDIR", "/tmp"),
    f".svt_{os.getpid()}.log"
)
logger = logging.getLogger("sveyat")
logger.setLevel(logging.DEBUG)
if not logger.handlers:
    _fh = logging.FileHandler(_LOG_DOSYA, encoding="utf-8")
    _fh.setLevel(logging.DEBUG)
    _fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(_fh)
    _ch = logging.StreamHandler()
    _ch.setLevel(logging.WARNING)
    _ch.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    logger.addHandler(_ch)

def ts(): return datetime.now().strftime("%H:%M:%S")

def log(msg, color=KAN):
    """V88: Konsola renkli + dosyaya düz log."""
    print(f"{color}[{ts()}]{W} {msg}")
    logger.info(msg)

def line(ch="─", n=62): print(f"{KAN}{ch*n}{W}")

def normalize(target):
    t = target.strip().rstrip("/")
    if t.startswith(("http://","https://")):
        parsed = urllib.parse.urlparse(t)
    else:
        host = t
        if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", host):
            scheme = "http"
        # V2.201.0: Unicode domain desteği (örneksite.com gibi IDN)
        elif re.match(r"^[a-zA-Z0-9\u0080-\uffff.-]+\.[a-zA-Z]{2,}$", host):
            scheme = "https"
        else:
            raise ValueError(f"Geçersiz hedef: {target}")
        parsed = urllib.parse.urlparse(f"{scheme}://{host}")
    if parsed.scheme not in CFG.ALLOWED_SCHEMES:
        raise ValueError(f"Desteklenmeyen şema: {parsed.scheme}")
    return parsed

def _whitelist_yukle():
    """V88: Whitelist dosyasını oku (varsa)."""
    if not os.path.exists(CFG.WHITELIST_DOSYASI):
        return None
    try:
        with open(CFG.WHITELIST_DOSYASI, encoding="utf-8") as f:
            return [l.strip().lower() for l in f if l.strip() and not l.startswith("#")]
    except Exception as e:
        logger.warning(f"Whitelist okunamadı: {e}")
        return None

def scope_check(parsed):
    host = parsed.netloc.split(":")[0]
    # V88: Whitelist kontrolü (varsa ve doluysa)
    whitelist = _whitelist_yukle()
    if whitelist:
        if host.lower() not in whitelist:
            return False, f"whitelist'te değil: {host} (izinli_hedefler.txt'e ekle)"
    if host in CFG.BLOCKED_HOSTS:
        return False, f"host kapsam dışında: {host}"
    for pfx in CFG.BLOCKED_PREFIXES:
        if host.startswith(pfx):
            return False, f"iç ağ adresi: {host}"
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_loopback or ip.is_link_local:
            return False, f"özel IP: {host}"
    except ValueError:
        try:
            ip_str = socket.gethostbyname(host)
            ip = ipaddress.ip_address(ip_str)
            if ip.is_private or ip.is_loopback or ip.is_link_local:
                return False, f"özel IP'ye çözümlendi: {host} → {ip_str}"
        except Exception as e:
            logger.debug(f"DNS çözümleme hatası: {e}")
    return True, "kapsamda"

class Htt:
    def __init__(self, base, max_bytes=CFG.MAX_RESPONSE_BYTES):
        self.base = base
        self.max_bytes = max_bytes
        self.s = requests.Session()
        self.s.headers.update(HEADERS)
        self.redirect_log = []

    def get(self, path="/", timeout=CFG.TIMEOUT_HTTP, allow_redirects=True, headers=None):
        url = self.base + path
        try:
            # V232: Özel başlıklar desteği (ACME bypass için)
            if headers:
                r = self.s.get(url, timeout=timeout, allow_redirects=allow_redirects, stream=True, headers=headers)
            else:
                r = self.s.get(url, timeout=timeout, allow_redirects=allow_redirects, stream=True)
            if len(r.history) > CFG.REDIRECT_MAX:
                self.redirect_log.append((url, "çoklu yönlendirme", len(r.history)))
            # V203-FIX-1: Önce content-length'e bak, kesim uyarısı ver
            cl = r.headers.get("Content-Length")
            if cl and int(cl) > self.max_bytes and getattr(CFG, "MAX_RESPONSE_UYARI", True):
                logger.warning(
                    f"[V203-FIX-1] BÜYÜK DOSYA KESİLDİ: {url} — "
                    f"Sunucu {int(cl)//1024}KB bildirdi, {self.max_bytes//1024//1024}MB'da kesilecek!"
                )
                print(f"\033[93m[UYARI] {url} — {int(cl)//1024}KB dosya "
                      f"{self.max_bytes//1024//1024}MB'da kesilecek!\033[0m")
            content = r.raw.read(self.max_bytes, decode_content=True)
            # V203-FIX-1: Gerçekten kesildi mi? Content-Length ile karşılaştır
            if cl and len(content) < int(cl) and getattr(CFG, "MAX_RESPONSE_UYARI", True):
                logger.warning(
                    f"[V203-FIX-1] KESİLDİ: {url} — "
                    f"beklenen {int(cl)} byte, alınan {len(content)} byte"
                )
            r._content = content
            return r
        except requests.exceptions.TooManyRedirects:
            self.redirect_log.append((url, "yönlendirme döngüsü", 0))
            logger.warning(f"Yönlendirme döngüsü: {url}")
            return None
        except Exception as e:
            logger.debug(f"HTTP GET hatası {url}: {e}")
            return None

class WAFAnalyzer:
    def __init__(self, htt):
        self.htt = htt

    def baseline(self, path="/"):
        r = self.htt.get(path)
        if not r: return None
        return {"status": r.status_code, "len": len(r.content)}

    def compare(self, path, payload, param):
        base = self.baseline(path)
        if not base: return None
        url = self.htt.base + path
        sep = "&" if "?" in url else "?"
        test_url = f"{url}{sep}{param}={payload}"
        t0 = time.time()
        r = self.htt.get(test_url)
        dt = time.time() - t0
        if not r:
            return {"sonuc": "baglanti_kesildi", "waf": True}
        sonuc = {
            "status": r.status_code, "len": len(r.content), "time": dt,
            "base_status": base["status"], "base_len": base["len"],
        }
        status_degisti = r.status_code != base["status"]
        len_degisti = abs(len(r.content) - base["len"]) > 200
        if status_degisti and r.status_code in (403, 406, 418, 425, 503):
            sonuc["waf"] = True; sonuc["sonuc"] = "waf_engelledi"
        elif len_degisti and status_degisti:
            sonuc["waf"] = True; sonuc["sonuc"] = "waf_mumkun"
        else:
            sonuc["waf"] = False; sonuc["sonuc"] = "uygulama_cevabi"
        return sonuc

def run_cmd(cmd, timeout=180, env=None, live=True, cwd=None):
    """BUG-C4 FIX: Okuyucu thread'e finally bloğunda join eklendi — zombie birikmez."""
    proc = None
    out = []
    done = threading.Event()
    t = None
    def reader():
        for raw in proc.stdout:
            ls = raw.rstrip()
            out.append(ls)
            if live: print(f"   {M}|{W} {ls[:160]}")
        done.set()
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, env=env,
                                cwd=cwd, text=True)
        t = threading.Thread(target=reader, daemon=True)
        t.start()
        t.join(timeout=timeout)
        if not done.is_set():
            proc.kill()
            try: proc.wait(timeout=5)
            except Exception as e:
                logger.debug(f"proc.wait hatası: {e}")
                try: proc.send_signal(9)
                except Exception: pass
            return 124, "\n".join(out)
        proc.wait(timeout=5)
        return proc.returncode, "\n".join(out)
    except Exception as e:
        logger.warning(f"run_cmd hatası: {e}")
        if proc:
            try: proc.kill(); proc.wait(timeout=5)
            except Exception as e2:
                logger.debug(f"proc.kill hatası: {e2}")
        return 1, str(e)
    finally:
        # BUG-C4 FIX: Thread'in temizlenmesini garantile
        if t is not None and t.is_alive():
            t.join(timeout=2)

def parse_nmap_xml(path):
    info = {"ports": [], "services": [], "os": [], "hostnames": [], "scripts": {}}
    if not os.path.exists(path): return info
    try:
        tree = ET.parse(path)
        root = tree.getroot()
        for host in root.iter("host"):
            for addr in host.iter("address"):
                info["hostnames"].append(addr.get("addr",""))
            for port in host.iter("port"):
                state_el = port.find("state")
                if state_el is not None and state_el.get("state") == "open":
                    info["ports"].append(port.get("portid",""))
                    svc = port.find("service")
                    if svc is not None:
                        info["services"].append(svc.get("name",""))
            for osmatch in host.iter("osmatch"):
                info["os"].append(osmatch.get("name",""))
            for script in host.iter("script"):
                sid = script.get("id","")
                info["scripts"].setdefault(sid, []).append(script.get("output",""))
    except ET.ParseError as e:
        logger.warning(f"Nmap XML parse hatası: {e}")
    return info

def yorumla_sqlmap(out):
    b = {"zafiyet": False, "dbms": None, "teknik": [], "dbler": [],
         "tablolar": [], "veri_satir": 0, "dosya_okundu": [], "os": [],
         # V1.600.0 YENİ — GÜÇLENDİRİLMİŞ VERİ ÇALMA (daha gizli/kritik veri)
         "kritik_veri": [], "api_key": [], "ai_anahtari": [],
         "kimlik_veri": [], "finans_veri": [], "admin_bilgi": [],
         "oturum_jwt": [], "log_izleri": []}
    m = re.search(r"back-end DBMS:\s*(.+)", out)
    if m: b["dbms"] = m.group(1).strip()
    if re.search(r"is (?:potentially )?vulnerable", out, re.I):
        b["zafiyet"] = True
    for teknik, pat in {
        "union-based": r"UNION[\s-]based",
        "error-based": r"error[\s-]based",
        "boolean-based": r"boolean[\s-]based",
        "time-based": r"time[\s-]based|blind",
        "stacked": r"stacked",
    }.items():
        if re.search(pat, out, re.I): b["teknik"].append(teknik)
    b["dbler"] = re.findall(r"^[|>]\s*([a-zA-Z0-9_]+)\s*$",
                            out[out.find("available databases"):] if "available databases" in out else "", re.M)
    m = re.search(r"entries?:\s*(\d+)", out, re.I)
    if m: b["veri_satir"] = int(m.group(1))
    b["dosya_okundu"] = re.findall(r"file (?:read|written).*?(/\S+)", out, re.I)
    b["os"] = re.findall(r"OS:\s*(.+)", out)
    # V1.600.0 YENİ — Kritik veri tespiti (daha gizli/kritik)
    # 1) API key + AI anahtarı (sk-, ghp_, gho_, ghu_, ghs_, ghr_, xoxb-, xapp-, etc.)
    api_patlar = [
        r"sk-[a-zA-Z0-9]{16,}", r"ghp_[a-zA-Z0-9]{32,}", r"gho_[a-zA-Z0-9]{32,}",
        r"ghu_[a-zA-Z0-9]{32,}", r"ghs_[a-zA-Z0-9]{32,}", r"ghr_[a-zA-Z0-9]{32,}",
        r"xoxb-[a-zA-Z0-9-]{16,}", r"xapp-[a-zA-Z0-9-]{16,}",
        r"AIza[a-zA-Z0-9_-]{29,}", r"AKIA[a-zA-Z0-9]{16}",
        r"sk_live_[a-zA-Z0-9]{20,}", r"pk_live_[a-zA-Z0-9]{20,}",
        r"sk_test_[a-zA-Z0-9]{20,}", r"pk_test_[a-zA-Z0-9]{20,}",
        r"sk-ant-[a-zA-Z0-9]{16,}", r"sk-proj-[a-zA-Z0-9]{16,}",
        r"hf_[a-zA-Z0-9]{16,}", r"r8_[a-zA-Z0-9]{16,}",
    ]
    for pat in api_patlar:
        b["api_key"].extend(re.findall(pat, out))
    b["ai_anahtari"] = [k for k in b["api_key"] if any(x in k for x in ("sk-", "sk_live", "sk_test", "sk-ant", "sk-proj", "hf_", "r8_", "AIza", "xoxb", "xapp"))]
    # 2) Kimlik + KVKK (TC, ad, soyad, telefon, e-posta)
    b["kimlik_veri"] = re.findall(r"\b\d{11}\b", out)  # TC (11 hane)
    b["kimlik_veri"].extend(re.findall(r"\+90\d{10}\b", out))  # Telefon
    b["kimlik_veri"].extend(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", out))  # E-posta
    # 3) Finans + ödeme (kart, IBAN, bakiye)
    b["finans_veri"] = re.findall(r"\b\d{16}\b", out)  # Kart (16 hane)
    b["finans_veri"].extend(re.findall(r"\bTR\d{24}\b", out))  # IBAN (TR + 24)
    b["finans_veri"].extend(re.findall(r"\b\d{3}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b", out))  # Kart (gruplu)
    # 4) Admin + yetki (admin, root, superuser)
    b["admin_bilgi"] = re.findall(r"(?:admin|root|superuser|administrator)\s*[:=]\s*\S+", out, re.I)
    # 5) Oturum + JWT (eyJ...)
    b["oturum_jwt"] = re.findall(r"eyJ[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+", out)
    # 6) Log + iz (IP, tarih, kullanıcı)
    b["log_izleri"] = re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", out)  # IP
    b["log_izleri"].extend(re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", out))  # ISO tarih
    # 7) Kritik veri toplam (tüm kritik veriler)
    b["kritik_veri"] = (b["api_key"] + b["kimlik_veri"] + b["finans_veri"] +
                        b["admin_bilgi"] + b["oturum_jwt"] + b["log_izleri"])
    return b

def yap_zip(kaynak_dizini, zip_yolu, sifre=None):
    """V1.600.0-FIX: sifre=None iken normal ZIP (WZ_AES yok).
    sifre varsa WZ_AES şifreli ZIP."""
    try:
        import pyzipper
        if sifre:
            # Şifreli ZIP — WZ_AES
            with pyzipper.AESZipFile(zip_yolu, "w",
                                     compression=pyzipper.ZIP_DEFLATED,
                                     encryption=pyzipper.WZ_AES) as zf:
                zf.setpassword(sifre.encode() if isinstance(sifre, str) else sifre)
                for root, _, files in os.walk(kaynak_dizini):
                    for fn in files:
                        fp = os.path.join(root, fn)
                        zf.write(fp, os.path.relpath(fp, kaynak_dizini))
        else:
            # Şifresiz ZIP — normal ZIP_DEFLATED
            with pyzipper.AESZipFile(zip_yolu, "w",
                                     compression=pyzipper.ZIP_DEFLATED) as zf:
                for root, _, files in os.walk(kaynak_dizini):
                    for fn in files:
                        fp = os.path.join(root, fn)
                        zf.write(fp, os.path.relpath(fp, kaynak_dizini))
    except ImportError:
        if sifre:
            raise RuntimeError("pyzipper kurulu değil, şifreli ZIP oluşturulamaz. pip install pyzipper")
        import zipfile
        zf = zipfile.ZipFile(zip_yolu, "w", zipfile.ZIP_DEFLATED)
        for root, _, files in os.walk(kaynak_dizini):
            for fn in files:
                fp = os.path.join(root, fn)
                zf.write(fp, os.path.relpath(fp, kaynak_dizini))
        zf.close()
    return os.path.getsize(zip_yolu)


# ═══════════════════════ DOSYA İÇERİK DOĞRULAMA ════════════════════
def dosya_gercek_mi(path, content, content_type=""):
    """Bir HTTP yanıtının gerçek kaynak kod dosyası olup olmadığını doğrular.
    (path, content_bytes, content_type) → (bool, neden)"""
    if not content or len(content) == 0:
        return False, "boş yanıt"

    text = content[:2000].decode("utf-8", errors="ignore").lower()
    ct = content_type.lower()

    # 1) HTTP 200 ama içerik "404" / "not found" / "error" mesajı
    hata_kelimeleri = ["404 not found", "page not found", "file not found",
                       "bir hata oluştu", "error 404", "error 403",
                       "access denied", "404 page", "page cannot be found",
                       "url kullanılamıyor", "the requested url"]
    if any(k in text for k in hata_kelimeleri):
        return False, "hata sayfası içeriği"

    # 2) Aynı HTML hata sayfası (Google, Cloudflare, vb.)
    if len(content) < 3000 and "<html" in text and ("error" in text or "not found" in text):
        return False, "küçük HTML hata sayfası"

    # 3) Content-Type kontrolü
    if path.endswith((".env", ".sql", ".php", ".py", ".json", ".xml", ".yml", ".yaml", ".conf", ".ini", ".cfg")):
        if "text/html" in ct and "application" not in ct:
            return False, f"yanlış content-type: {ct}"

    # 3b) V1.600.0: web.config — gerçek XML format olmalı, HTML değil
    if path.lower().endswith("web.config"):
        if "text/html" in ct:
            return False, "web.config HTML döndürdü (SPA fallback)"
        if "<configuration" not in text and "<appsettings" not in text:
            return False, "web.config XML format değil"

    # 4) .git dosyaları — gerçek git formatı olmalı
    if ".git" in path:
        if path.endswith("/config") or path.endswith("_config"):
            if "[core]" not in text and "[remote" not in text:
                return False, "git config formatı değil"
        if path.endswith("/HEAD") or path.endswith("_HEAD"):
            if "ref:" not in text and "commit" not in text:
                return False, "git HEAD formatı değil"
        if "text/html" in ct:
            return False, "git dosyası HTML döndürdü"

    # 5) .zip dosyaları — binary PK başlangıcı olmalı
    if path.endswith(".zip"):
        if not content.startswith(b"PK"):
            return False, "ZIP magic bytes yok (PK)"

    # 6) .sql dosyaları — SQL anahtar kelimeleri olmalı
    if path.endswith(".sql"):
        sql_keywords = ["select", "insert", "create table", "drop table",
                        "update", "delete from", "database", "use "]
        if not any(k in text for k in sql_keywords):
            return False, "SQL anahtar kelime yok"

    # 7) .env dosyaları — KEY=VALUE formatı olmalı
    if path.endswith(".env"):
        if "=" not in text[:500]:
            return False, "env formatı değil (= yok)"

    # 8) .php dosyaları — PHP tag olmalı
    if path.endswith(".php"):
        if "<?php" not in text and "<?" not in text[:100]:
            return False, "PHP tag yok"

    # 9) .json dosyaları — geçerli JSON olmalı
    if path.endswith(".json"):
        try:
            import json as _json
            _json.loads(content[:5000].decode("utf-8", errors="ignore"))
        except Exception as e:
            return False, f"geçerli JSON değil: {e}"

    # 10) .py dosyaları — python syntax ipucu
    if path.endswith(".py"):
        if "def " not in text and "import " not in text and "class " not in text:
            return False, "Python syntax ipucu yok"

    # 11) Çok küçük dosyalar — format kontrolünden geçtiyse kabul et
    return True, "geçerli"



# ═══════════════════════ V203: İÇERİK HASH DEDUPLİKASYONU ═══════════
import hashlib as _hashlib

_gorulmus_hashler: set = set()

def icerik_daha_once_goruldu(icerik_bytes: bytes) -> bool:
    """V203-FIX-HASH: Aynı içeriği farklı URL'den indirmeyi önler.
    Sunucu 404'leri tek HTML sayfasıyla yanıtlıyor → 44 dosya aynı SHA256.
    Bu fonksiyon o sahte dosyaları filtreler."""
    if not icerik_bytes:
        return False
    h = _hashlib.sha256(icerik_bytes).hexdigest()
    if h in _gorulmus_hashler:
        return True
    _gorulmus_hashler.add(h)
    return False

def hash_cache_sifirla():
    """Yeni hedef için hash önbelleğini temizle."""
    _gorulmus_hashler.clear()

# ═══════════════════════ İZ SİLME (GERİ ÇEKİLME) ══════════════════
def iz_sil(out_dir, host=None):
    """Sunucuda iz bırakmadan geri çekilme.
    V88: sqlmap session dosyaları da temizlenir."""
    silinen = []
    # Log dosyaları
    for fn in CFG.IZ_SILME_LOG_DOSYALARI:
        fp = os.path.join(out_dir, fn)
        if os.path.exists(fp):
            try:
                os.remove(fp)
                silinen.append(fn)
            except Exception as e:
                logger.debug(f"iz_sil log: {e}")
    # Temp dosyalar
    for root, _, files in os.walk(out_dir):
        for fn in files:
            if any(fn.endswith(ext) for ext in CFG.IZ_SILME_TEMP_DOSYALAR):
                fp = os.path.join(root, fn)
                try:
                    os.remove(fp)
                    silinen.append(fn)
                except Exception as e:
                    logger.debug(f"iz_sil temp: {e}")
    # .DS_Store, Thumbs.db
    for fn in (".DS_Store", "Thumbs.db", "desktop.ini"):
        for root, _, files in os.walk(out_dir):
            if fn in files:
                try:
                    os.remove(os.path.join(root, fn))
                    silinen.append(fn)
                except Exception as e:
                    logger.debug(f"iz_sil ds: {e}")
    # V203-FIX-IZ: /tmp log dosyasını temizle
    if os.path.exists(_LOG_DOSYA):
        try:
            os.remove(_LOG_DOSYA)
            silinen.append('tmp_log')
        except Exception:
            pass
    # V88: sqlmap session temizliği
    if host:
        sqlmap_session = os.path.join(os.path.expanduser("~"), ".sqlmap", "output", host)
        if os.path.exists(sqlmap_session):
            import shutil
            try:
                shutil.rmtree(sqlmap_session)
                silinen.append(f"sqlmap_session:{host}")
            except Exception as e:
                logger.debug(f"iz_sil sqlmap: {e}")
    return silinen

def guvenlik_kodu_olustur(kod):
    """Güvenlik kodunu hash'leyip kaydet."""
    import hashlib
    home = os.path.expanduser("~")
    kod_dosya = os.path.join(home, CFG.GUVENLIK_KODU_DOSYA)
    hash_kod = hashlib.sha256(kod.encode("utf-8")).hexdigest()
    with open(kod_dosya, "w") as f:
        f.write(hash_kod)
    return kod_dosya

def guvenlik_kodu_dogrula(kod):
    """Güvenlik kodunu doğrula."""
    import hashlib
    home = os.path.expanduser("~")
    kod_dosya = os.path.join(home, CFG.GUVENLIK_KODU_DOSYA)
    if not os.path.exists(kod_dosya):
        return False
    with open(kod_dosya) as f:
        kayitli = f.read().strip()
    hash_kod = hashlib.sha256(kod.encode("utf-8")).hexdigest()
    return hash_kod == kayitli

def guvenlik_kodu_var_mi():
    home = os.path.expanduser("~")
    return os.path.exists(os.path.join(home, CFG.GUVENLIK_KODU_DOSYA))


def get_storage_dir():
    home = os.path.expanduser("~")
    for d in (os.path.join(home, "storage", "downloads"),
              os.path.join(home, "storage", "download"),
              os.path.join(home, "Downloads")):
        if os.path.isdir(d):
            return d
    d = os.path.join(os.path.dirname(__file__), "sonuclar")
    os.makedirs(d, exist_ok=True)
    return d
