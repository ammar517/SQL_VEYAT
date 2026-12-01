# -*- coding: utf-8 -*-
"""SQL_VEYAT v303 — Smart File Validator
7 aşamalı doğrulama: HTTP kodu → Content-Type → Gerçek format →
HTML hata tespiti → SHA-256 → Duplikat kontrol → Sınıflandırma.
"""
import hashlib
import re
import json as _json

# ══════════════════════════════════════════════════════════════════
# Sonuç sabitleri
# ══════════════════════════════════════════════════════════════════
DOGRULANDI  = "DOGRULANDI"   # Gerçek dosya, güvenilir
SUPHE       = "SUPHE"        # Muhtemelen gerçek ama tam emin değil
YANLIS      = "YANLIS"       # HTML hata sayfası veya duplikat
DUPLIKAT    = "DUPLIKAT"     # Daha önce görülmüş SHA-256

# Daha önce görülmüş SHA-256'lar (oturum boyunca)
_sha256_cache: set = set()


def sha256_cache_sifirla():
    _sha256_cache.clear()


# ══════════════════════════════════════════════════════════════════
# Yardımcı: gerçek format tespiti
# ══════════════════════════════════════════════════════════════════

def _gercek_format_tespit(icerik_bytes: bytes, yol: str) -> str:
    """Dosyanın gerçek formatını magic byte + içerik analizi ile belirle."""
    if not icerik_bytes:
        return "bos"

    bas = icerik_bytes[:16]
    metin = icerik_bytes[:2000].decode("utf-8", errors="ignore").lower()

    # Binary formatlar (magic byte)
    if bas[:2] == b"PK":
        return "zip"
    if bas[:2] in (b"\x1f\x8b",):
        return "gzip"
    if bas[:4] == b"%PDF":
        return "pdf"
    if bas[:3] in (b"\xff\xd8\xff",):
        return "jpeg"
    if bas[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"

    # HTML hata sayfası
    if "<!doctype html" in metin[:300] or "<html" in metin[:300]:
        return "html"

    # Git formatları
    yol_l = yol.lower()
    if "/.git/head" in yol_l and metin.startswith("ref:"):
        return "git_head"
    if "/.git/config" in yol_l and "[core]" in metin:
        return "git_config"
    if "/.git/packed-refs" in yol_l and "# pack-refs" in metin:
        return "git_packed_refs"

    # .env
    if ("/.env" in yol_l or yol_l.endswith(".env")) and "=" in metin[:300]:
        return "env"

    # PHP
    if "<?php" in metin[:200] or "<?" in metin[:100]:
        return "php"

    # SQL dump
    sql_kw = ["create table", "insert into", "drop table", "charset="]
    if any(k in metin for k in sql_kw):
        return "sql"

    # JSON
    stripped = metin.lstrip()
    if stripped and stripped[0] in ("{", "["):
        try:
            _json.loads(icerik_bytes[:8000].decode("utf-8", errors="ignore"))
            return "json"
        except Exception:
            pass

    # XML / YAML — FIX-C: HTML içeriği YAML sayılmasın
    if "<?xml" in metin[:100] or "<urlset" in metin[:200]:
        return "xml"
    # HTML değilse YAML kontrol et
    _html_bas = metin[:300]
    if not ("<!doctype html" in _html_bas or "<html" in _html_bas):
        if metin.strip().startswith("---") or ": " in metin[:200]:
            return "yaml"

    # Python — FIX-D: HTML değilse Python syntax ara
    if not ("<!doctype html" in _html_bas or "<html" in _html_bas):
        if any(k in metin for k in ["def ", "import ", "class ", "from "]):
            return "python"

    # robots.txt
    if "user-agent:" in metin[:300] and "disallow:" in metin[:500]:
        return "robots"

    # SVN entries
    if yol_l.endswith("entries") and re.search(r"\d+\ndir\n", metin[:200]):
        return "svn_entries"

    # Genel metin
    try:
        icerik_bytes.decode("utf-8")
        return "text"
    except Exception:
        return "binary"


# ══════════════════════════════════════════════════════════════════
# Ana doğrulayıcı
# ══════════════════════════════════════════════════════════════════

def dogrula(response, yol: str) -> dict:
    """
    7 aşamalı Smart File Validator.

    Dönüş:
        {
          "sonuc":    DOGRULANDI | SUPHE | YANLIS | DUPLIKAT,
          "neden":    str,
          "format":   str,
          "sha256":   str,
          "boyut":    int,
          "puan":     float  # 0.0 – 1.0
        }
    """
    # ── Aşama 1: HTTP durum kodu ────────────────────────────────
    if response is None:
        return _ret(YANLIS, "bağlantı yok", "", b"", 0.0)
    if response.status_code != 200:
        return _ret(YANLIS, f"HTTP {response.status_code}", "", b"", 0.0)

    icerik = response.content
    boyut  = len(icerik)

    # ── Aşama 2: Boyut kontrolü ─────────────────────────────────
    if boyut < 20:
        return _ret(YANLIS, f"çok küçük ({boyut}B)", "bos", icerik, 0.0)

    # ── Aşama 3: Content-Type ───────────────────────────────────
    ct = response.headers.get("Content-Type", "").lower()
    yol_l = yol.lower()
    kaynak_uzantilari = (".env", ".php", ".sql", ".py", ".yaml", ".yml",
                         ".json", ".xml", ".ini", ".conf", ".cfg",
                         "/.git/", "/.svn/", "/.htaccess", "/.htpasswd")
    ct_html = "text/html" in ct
    kaynak_bekleniyor = any(yol_l.endswith(u) or u in yol_l
                            for u in kaynak_uzantilari)

    # ── Aşama 4: Gerçek format tespiti ──────────────────────────
    gercek_format = _gercek_format_tespit(icerik, yol)

    # HTML hata sayfası ama kaynak bekleniyor → YANLIS
    if gercek_format == "html" and kaynak_bekleniyor:
        return _ret(YANLIS, f"HTML hata sayfası döndü ({yol})",
                    "html", icerik, 0.0)

    # HTML beklenen yol değil ama HTML geldi ve uzantı yok → YANLIS
    if gercek_format == "html" and not yol_l.endswith((".html", ".htm", "/")):
        metin200 = icerik[:200].decode("utf-8", errors="ignore").lower()
        hata_kw  = ["404", "not found", "page not found", "error",
                    "bulunamadı", "access denied", "403"]
        if any(k in metin200 for k in hata_kw):
            return _ret(YANLIS, "HTML hata sayfası (404/403)", "html", icerik, 0.0)

    # ── Aşama 5: SHA-256 hesapla ────────────────────────────────
    sha = hashlib.sha256(icerik).hexdigest()

    # ── Aşama 6: Duplikat kontrolü ──────────────────────────────
    if sha in _sha256_cache:
        return _ret(DUPLIKAT,
                    "aynı SHA-256 daha önce görüldü (sunucu tek sayfa döndürüyor)",
                    gercek_format, icerik, 0.0, sha)
    _sha256_cache.add(sha)

    # ── Aşama 7: Puan & sınıflandırma ───────────────────────────
    puan = _puan_hesapla(gercek_format, yol_l, icerik, boyut, ct)

    if puan >= 0.5:
        sonuc = DOGRULANDI
    elif puan >= 0.25:
        sonuc = SUPHE
    else:
        sonuc = YANLIS

    neden = f"format={gercek_format} puan={puan:.0%} boyut={boyut}B"
    return _ret(sonuc, neden, gercek_format, icerik, puan, sha)


# ══════════════════════════════════════════════════════════════════
# Puan hesaplama
# ══════════════════════════════════════════════════════════════════

def _puan_hesapla(fmt: str, yol: str, icerik: bytes, boyut: int, ct: str) -> float:
    puan = 0.0
    metin = icerik[:3000].decode("utf-8", errors="ignore").lower()

    FORMAT_PUAN = {
        "git_head": 0.9, "git_config": 0.9, "git_packed_refs": 0.85,
        "env": 0.85, "php": 0.8, "sql": 0.85, "python": 0.75,
        "json": 0.65, "xml": 0.65, "yaml": 0.65,
        "robots": 0.7, "svn_entries": 0.8,
        "zip": 0.6, "gzip": 0.6, "pdf": 0.5,
        "text": 0.3, "binary": 0.3, "html": 0.0,
    }
    puan = FORMAT_PUAN.get(fmt, 0.2)

    # Kritik anahtar kelimeler → bonus
    kritik = ["password", "secret", "token", "api_key", "db_pass",
              "private_key", "aws_", "mysql", "postgres", "redis"]
    if any(k in metin for k in kritik):
        puan = min(1.0, puan + 0.15)

    # Çok küçük dosya → ceza
    if boyut < 100:
        puan *= 0.5

    return round(puan, 3)


def _ret(sonuc, neden, fmt, icerik, puan, sha=None):
    if sha is None and icerik:
        sha = hashlib.sha256(icerik).hexdigest()
    return {
        "sonuc":  sonuc,
        "neden":  neden,
        "format": fmt,
        "sha256": sha or "",
        "boyut":  len(icerik),
        "puan":   puan,
    }
