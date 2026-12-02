#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL VEYAT çoklu dil katmanı.

Tüm arayüz stringleri `t("anahtar")` üzerinden gelir. Dil tercihi
`~/.config/sql_veyat/settings.json` altında saklanır ve açılışta okunur.

Eksik anahtar sessizce boş dönmez: `t()` çağrısı anahtarı kaydeder,
`missing_keys()` ile testte doğrulanır.
"""

import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".config", "sql_veyat")
SETTINGS_DOSYASI = os.path.join(CONFIG_DIR, "settings.json")

DILLER = ("tr", "en")
VARSAYILAN_DIL = "tr"

_aktif_dil = VARSAYILAN_DIL
_eksik = set()
_sozluk = {}


def _sozluk_yukle(dil):
    """Dil sözlüğünü dosyadan yükle (önbellekli)."""
    if dil in _sozluk:
        return _sozluk[dil]
    yol = os.path.join(BASE_DIR, f"{dil}.json")
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
    except Exception as e:
        print(f"[i18n] {yol} yüklenemedi: {e}", file=sys.stderr)
        veri = {}
    _sozluk[dil] = veri
    return veri


def _ayarlari_oku():
    try:
        with open(SETTINGS_DOSYASI, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _ayarlari_yaz(veri):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(SETTINGS_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def set_language(dil, kaydet=True):
    """Aktif dili değiştir. `kaydet` True ise tercih kalıcılaşır."""
    global _aktif_dil
    if dil not in DILLER:
        dil = VARSAYILAN_DIL
    _aktif_dil = dil
    _sozluk_yukle(dil)
    if kaydet:
        ayar = _ayarlari_oku()
        ayar["language"] = dil
        _ayarlari_yaz(ayar)
    return dil


def load_language():
    """Kayıtlı dili yükle; yoksa varsayılanı döndür (kaydetmeden)."""
    global _aktif_dil
    dil = _ayarlari_oku().get("language", VARSAYILAN_DIL)
    if dil not in DILLER:
        dil = VARSAYILAN_DIL
    _aktif_dil = dil
    _sozluk_yukle(dil)
    return dil


def get_language():
    return _aktif_dil


def dil_kayitli_mi():
    """Dil daha önce seçilip kaydedilmiş mi?"""
    return _ayarlari_oku().get("language") in DILLER


def t(anahtar, **kwargs):
    """Anahtarı aktif dilde çevir. Bulunamazsa anahtarın kendisi döner."""
    sozluk = _sozluk_yukle(_aktif_dil)
    deger = sozluk.get(anahtar)
    if deger is None:
        # Varsayılan dilde de yoksa eksik olarak kaydet
        if anahtar not in _sozluk_yukle(VARSAYILAN_DIL):
            _eksik.add(anahtar)
        deger = _sozluk_yukle(VARSAYILAN_DIL).get(anahtar, anahtar)
    if kwargs:
        try:
            return deger.format(**kwargs)
        except (KeyError, IndexError):
            return deger
    return deger


def missing_keys():
    """Çevirisi eksik anahtarlar (testte kullanılır)."""
    return sorted(_eksik)


def anahtar_seti(dil):
    """Bir dilin tüm anahtarları."""
    return set(_sozluk_yukle(dil))


def anahtar_esit_mi():
    """tr ve en anahtar setleri eşit mi? (test için)"""
    return anahtar_seti("tr") == anahtar_seti("en")


def ayar_oku(anahtar, varsayilan=None):
    return _ayarlari_oku().get(anahtar, varsayilan)


def ayar_yaz(anahtar, deger):
    ayar = _ayarlari_oku()
    ayar[anahtar] = deger
    return _ayarlari_yaz(ayar)
