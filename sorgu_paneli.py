#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SQL VEYAT v340 — TÜRKİYE SORGU PANELİ
API fallback zinciri: her sorguda önce 1. API, cevap alamazsa 2.'ye geç.
API adresleri ekranda görünmez (sadece sonuç gösterilir).
"""
import json
import requests as _req

import config as CFG

TIMEOUT = 20
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "tr",
}


def _api_cagirt(url, timeout=TIMEOUT):
    """Tek API çağrısı. (başarılı: bool, veri: str) döndür."""
    try:
        r = _req.get(url, headers=HEADERS, timeout=timeout)
        if r.status_code == 200:
            metin = r.text.strip()
            if metin and metin not in ("null", "[]", "{}", "no result", "Sonuç bulunamadı", "Sonuc bulunamadi"):
                return True, metin
    except Exception:
        pass
    return False, ""


def sorgu_yap(sorgu_tipi, deger, deger2=None, deger3=None):
    """V1.600.0: API zinciriyle sorgu yap. 1. API dene, olmazsa 2.'ye geç.
    Ölü API (searchulp.xyz) otomatik atlanır.
    Döndür: (başarılı: bool, sonuç_metni: str, kullanılan_api: str)
    """
    zincir = CFG.SORGU_APILER.get(sorgu_tipi, [])
    if not zincir:
        return False, "Sorgu tipi bulunamadı.", ""

    for i, url_sablon in enumerate(zincir):
        # V1.600.0: Ölü API kontrolü — searchulp.xyz anahtarı reddedilirse atla
        if "searchulp.xyz" in url_sablon:
            # Hızlı ping: API canlı mı?
            try:
                ping_url = "https://searchulp.xyz/api/ping"
                r = _req.get(ping_url, headers=HEADERS, timeout=5)
                if r.status_code != 200:
                    continue  # Ölü — atla
            except Exception:
                continue  # Bağlantı yok — atla

        # Parametre doldur
        try:
            url = url_sablon.format(q=deger, ad=deger, soyad=deger2 or "", dogum=deger3 or "",
                                     il=deger or "", ilce=deger2 or "")
        except (KeyError, IndexError):
            url = url_sablon.format(q=deger)

        # Boş parametreleri temizle
        url = url.replace("&ad=", "&ad=").replace("&soyad=&", "&").replace("&dogum=&", "&")
        url = url.replace("&il=&", "&").replace("&ilce=&", "&")

        basarili, veri = _api_cagirt(url)
        if basarili:
            return True, veri, f"API-{i+1}"
    return False, "Tüm API'ler cevap vermedi (rate limit veya geçici hata).", ""


def sonuc_goster(sonuc_metni, baslik="SONUÇ"):
    """Sonucu panel olarak yazdır (JSON ise formatla)."""
    # JSON ise okunabilir yap
    try:
        veri = json.loads(sonuc_metni)
        if isinstance(veri, dict):
            satirlar = []
            for k, v in veri.items():
                if isinstance(v, (dict, list)):
                    v = json.dumps(v, ensure_ascii=False, indent=2)
                satirlar.append(f"  {k}: {v}")
            return "\n".join(satirlar)
        elif isinstance(veri, list):
            if not veri:
                return "  (boş liste)"
            satirlar = []
            for i, eleman in enumerate(veri[:50]):
                if isinstance(eleman, dict):
                    ozet = " | ".join(f"{k}={v}" for k, v in list(eleman.items())[:8])
                    satirlar.append(f"  [{i+1}] {ozet}")
                else:
                    satirlar.append(f"  [{i+1}] {eleman}")
            if len(veri) > 50:
                satirlar.append(f"  ... +{len(veri)-50} daha")
            return "\n".join(satirlar)
    except (json.JSONDecodeError, TypeError):
        pass
    # Ham metin
    return f"  {sonuc_metni[:2000]}"
