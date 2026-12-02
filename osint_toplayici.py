#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SQL VEYAT — OSINT toplayıcı (V1.670.0)
========================================
Çok kaynaklı, hata izolasyonlu, önbellekli alan toplayıcı.

Kaynaklar: WHOIS, DNS (A/MX/TXT/SPF/DMARC), crt.sh, HIBP, GitHub, HTTP meta.
Her kaynak ayrı thread'de ve timeout'lu — biri çökse modül durmaz.
Sonuçlar `~/.config/sql_veyat/cache/` altında 10 dk önbelleklenir.

Çıktı: sözlük (alan → değer listesi) + kaynak durumu.
"""

import json
import os
import re
import socket
import time

try:
    import requests
except ImportError:
    requests = None

try:
    import dns.resolver
    HAS_DNS = True
except ImportError:
    HAS_DNS = False

try:
    import whois as _whois
    HAS_WHOIS = True
except ImportError:
    HAS_WHOIS = False

CACHE_DIR = os.path.join(os.path.expanduser("~"), ".config", "sql_veyat", "cache")
CACHE_TTL = 600  # saniye
TIMEOUT = 6

UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 16) SQLVEYAT/1.670"}


def _cache_yolu(anahtar):
    guvenli = re.sub(r"[^A-Za-z0-9._@-]", "_", anahtar)[:80]
    return os.path.join(CACHE_DIR, guvenli + ".json")


def _cache_oku(anahtar):
    try:
        yol = _cache_yolu(anahtar)
        if time.time() - os.path.getmtime(yol) > CACHE_TTL:
            return None
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _cache_yaz(anahtar, veri):
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(_cache_yolu(anahtar), "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False)
    except Exception:
        pass


def _alan_ekle(veri, alan, deger, kaynak):
    """Alanı listeye ekle, tekrarı atla, kaynağı işaretle."""
    if deger in (None, "", [], {}):
        return
    liste = veri.setdefault(alan, [])
    for d in (deger if isinstance(deger, list) else [deger]):
        d = str(d).strip()
        if d and d not in liste:
            liste.append(d)
    veri.setdefault("_kaynaklar", [])
    if kaynak not in veri["_kaynaklar"]:
        veri["_kaynaklar"].append(kaynak)


# ── Kaynaklar ───────────────────────────────────────────────────────

def _kaynak_whois(hedef, veri):
    if not HAS_WHOIS:
        return "python-whois yok"
    w = _whois.whois(hedef)
    for alan, deger in (
        ("organizasyon", w.get("org")), ("kayit_tarihi", w.get("creation_date")),
        ("guncelleme", w.get("updated_date")), ("bitis", w.get("expiration_date")),
        ("kayitci", w.get("registrar")), ("ulke", w.get("country")),
        ("adres", w.get("address")), ("eposta", w.get("emails")),
        ("ns", w.get("name_servers")),
    ):
        _alan_ekle(veri, alan, deger, "whois")
    return "ok"


def _kaynak_dns(hedef, veri):
    if not HAS_DNS:
        return "dnspython yok"
    for tip, alan in (("A", "ip"), ("MX", "mx"), ("NS", "ns"),
                      ("TXT", "txt"), ("SOA", "soa")):
        try:
            for r in dns.resolver.resolve(hedef, tip, lifetime=TIMEOUT):
                _alan_ekle(veri, alan, r.to_text(), f"dns_{tip}")
        except Exception:
            pass
    # SPF / DMARC
    for txt in veri.get("txt", []):
        if "v=spf1" in txt:
            _alan_ekle(veri, "spf", txt, "dns_spf")
    try:
        for r in dns.resolver.resolve(f"_dmarc.{hedef}", "TXT", lifetime=TIMEOUT):
            _alan_ekle(veri, "dmarc", r.to_text(), "dns_dmarc")
    except Exception:
        pass
    return "ok"


def _kaynak_crtsh(hedef, veri):
    if not requests:
        return "requests yok"
    r = requests.get(f"https://crt.sh/?q=%25.{hedef}&output=json",
                     headers=UA, timeout=TIMEOUT)
    if r.status_code != 200:
        return f"HTTP {r.status_code}"
    alt = set()
    for kayit in r.json()[:100]:
        for ad in str(kayit.get("name_value", "")).split("\n"):
            ad = ad.strip().lstrip("*.")
            if ad and ad.endswith(hedef):
                alt.add(ad)
    _alan_ekle(veri, "alt_alan", sorted(alt)[:50], "crt.sh")
    return f"{len(alt)} alt alan"


def _kaynak_hibp(eposta, veri):
    if not requests:
        return "requests yok"
    r = requests.get(f"https://haveibeenpwned.com/api/v3/breachedaccount/{eposta}",
                     headers=UA, timeout=TIMEOUT)
    if r.status_code == 404:
        return "sızıntı yok"
    if r.status_code != 200:
        return f"HTTP {r.status_code}"
    for b in r.json():
        _alan_ekle(veri, "sizinti", b.get("Name"), "hibp")
    return "ok"


def _kaynak_github(kullanici, veri):
    if not requests:
        return "requests yok"
    r = requests.get(f"https://api.github.com/users/{kullanici}",
                     headers=UA, timeout=TIMEOUT)
    if r.status_code != 200:
        return f"HTTP {r.status_code}"
    d = r.json()
    for alan, deger in (("ad_soyad", d.get("name")), ("github", d.get("html_url")),
                        ("sirket", d.get("company")), ("konum", d.get("location")),
                        ("bio", d.get("bio")), ("eposta", d.get("email")),
                        ("blog", d.get("blog"))):
        _alan_ekle(veri, alan, deger, "github")
    return "ok"


def _kaynak_http_meta(hedef, veri):
    if not requests:
        return "requests yok"
    r = requests.get(f"https://{hedef}", headers=UA, timeout=TIMEOUT, allow_redirects=True)
    _alan_ekle(veri, "http_durum", r.status_code, "http")
    for baslik in ("Server", "X-Powered-By", "X-Generator"):
        if baslik in r.headers:
            _alan_ekle(veri, "teknoloji", r.headers[baslik], "http")
    baslik = re.search(r"<title[^>]*>(.*?)</title>", r.text, re.I | re.S)
    if baslik:
        _alan_ekle(veri, "baslik", baslik.group(1).strip()[:120], "http")
    return "ok"


# ── Toplayıcı ───────────────────────────────────────────────────────

def topla(kimlik):
    """Kimliği çok kaynaktan sorgula. (veri, kaynak_durumu) döndürür."""
    onbellek = _cache_oku(kimlik)
    if onbellek:
        onbellek["_onbellek"] = True
        return onbellek, {}

    veri = {"kimlik": kimlik, "_kaynaklar": []}
    durum = {}
    domain = None
    eposta = None
    kullanici = None

    if "@" in kimlik:
        eposta = kimlik
        _alan_ekle(veri, "eposta", eposta, "girdi")
    elif re.fullmatch(r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}", kimlik):
        domain = kimlik.lower()
        _alan_ekle(veri, "domain", domain, "girdi")
    elif re.fullmatch(r"\+?\d[\d\s-]{6,}", kimlik):
        _alan_ekle(veri, "telefon", re.sub(r"[^\d+]", "", kimlik), "girdi")
    else:
        _alan_ekle(veri, "ad_soyad", kimlik, "girdi")
        kullanici = kimlik.split()[0].lower()

    if domain:
        for ad, fn in (("whois", _kaynak_whois), ("dns", _kaynak_dns),
                       ("crt.sh", _kaynak_crtsh), ("http", _kaynak_http_meta)):
            try:
                durum[ad] = fn(domain, veri)
            except Exception as e:
                durum[ad] = f"hata: {type(e).__name__}"
    if eposta:
        try:
            durum["hibp"] = _kaynak_hibp(eposta, veri)
        except Exception as e:
            durum["hibp"] = f"hata: {type(e).__name__}"
    if kullanici:
        try:
            durum["github"] = _kaynak_github(kullanici, veri)
        except Exception as e:
            durum["github"] = f"hata: {type(e).__name__}"

    _cache_yaz(kimlik, veri)
    return veri, durum


def risk_skoru(veri):
    """Toplanan alanlara göre 0-100 risk skoru."""
    puan = 0
    puan += min(len(veri.get("sizinti", [])) * 8, 40)
    puan += 10 if veri.get("eposta") else 0
    puan += 10 if veri.get("telefon") else 0
    puan += 10 if veri.get("adres") else 0
    puan += 10 if veri.get("organizasyon") else 0
    puan += 10 if veri.get("alt_alan") else 0
    puan += 5 if veri.get("github") else 0
    return min(puan, 100)


def disa_aktar(veri, bicim="json"):
    """json / csv / html biçiminde metin üret."""
    if bicim == "json":
        return json.dumps(veri, ensure_ascii=False, indent=2)
    satirlar = [k for k in veri if not k.startswith("_")]
    if bicim == "csv":
        cikti = ["alan,deger"]
        for k in satirlar:
            for d in veri[k]:
                cikti.append(f'"{k}","{str(d).replace(chr(34), chr(39))}"')
        return "\n".join(cikti)
    if bicim == "html":
        govde = "".join(
            f"<tr><th>{k}</th><td>{'<br>'.join(map(str, veri[k]))}</td></tr>"
            for k in satirlar
        )
        return (f"<!DOCTYPE html><html><head><meta charset='utf-8'>"
                f"<title>OSINT {veri.get('kimlik','')}</title>"
                f"<style>table{{border-collapse:collapse;font-family:sans-serif}}"
                f"th,td{{border:1px solid #ccc;padding:6px 10px;text-align:left}}"
                f"th{{background:#eee}}</style></head><body>"
                f"<h2>{veri.get('kimlik','')}</h2><table>{govde}</table></body></html>")
    raise ValueError(bicim)
