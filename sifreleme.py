# -*- coding: utf-8 -*-
"""SQL_VEYAT v303 — AES-256-GCM Şifreleme
PBKDF2 anahtar türetme + GCM (güvenlik etiketli) mod.
BUG-C3 FIX: Elle tag ayırma kaldırıldı — AESGCM birleşik çıktı.
BUG-P8 FIX: Kullanılmayan base64, hashlib importları kaldırıldı."""
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
import config as CFG

def anahtar_turet(parola, tuz=None):
    """PBKDF2-HMAC-SHA256 ile 256-bit anahtar türet."""
    if tuz is None:
        tuz = os.urandom(CFG.PBKDF2_TUZ_BOYUT)
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=tuz,
        iterations=CFG.PBKDF2_TUR,
    )
    return kdf.derive(parola.encode("utf-8")), tuz

def dosya_sifrele(giris_yolu, cikis_yolu, parola):
    """Dosyayı AES-256-GCM ile şifrele.
    BUG-C3 FIX: Elle tag/ciphertext ayırma kaldırıldı.
    AESGCM.encrypt() çıktısı (ciphertext+tag birleşik) direkt yazılıyor.
    Çıktı formatı: [16B tuz][12B IV][şifreli_veri+16B_tag]"""
    anahtar, tuz = anahtar_turet(parola)
    iv = os.urandom(CFG.SIFRELEME_IV_BOYUT)
    with open(giris_yolu, "rb") as f:
        veri = f.read()
    aesgcm = AESGCM(anahtar)
    # encrypt() → ciphertext + 16B auth_tag (birleşik, ayırma)
    sifreli = aesgcm.encrypt(iv, veri, None)
    with open(cikis_yolu, "wb") as f:
        f.write(tuz + iv + sifreli)
    return len(sifreli) - 16  # gerçek veri boyutu (tag hariç)

def dosya_coz(giris_yolu, cikis_yolu, parola):
    """Şifreli dosyayı AES-256-GCM ile çöz.
    BUG-C3 FIX: Yeni format ile uyumlu — tuz+iv+sifreli_birlesik."""
    with open(giris_yolu, "rb") as f:
        data = f.read()
    tuz      = data[:16]
    iv       = data[16:28]
    sifreli  = data[28:]   # ciphertext + tag birleşik
    anahtar, _ = anahtar_turet(parola, tuz)
    aesgcm = AESGCM(anahtar)
    try:
        veri = aesgcm.decrypt(iv, sifreli, None)
    except Exception:
        raise ValueError("Yanlış parola veya bozuk dosya")
    with open(cikis_yolu, "wb") as f:
        f.write(veri)
    return len(veri)

def govde_sifrele(govde, parola):
    """Byte govdesini AES-256-GCM ile şifrele."""
    anahtar, tuz = anahtar_turet(parola)
    iv = os.urandom(CFG.SIFRELEME_IV_BOYUT)
    aesgcm = AESGCM(anahtar)
    sifreli = aesgcm.encrypt(iv, govde, None)
    return tuz + iv + sifreli

def govde_coz(sifreli, parola):
    """Şifreli govdeyi AES-256-GCM ile çöz."""
    tuz = sifreli[:16]
    iv = sifreli[16:28]
    ciphertext_tag = sifreli[28:]
    anahtar, _ = anahtar_turet(parola, tuz)
    aesgcm = AESGCM(anahtar)
    return aesgcm.decrypt(iv, ciphertext_tag, None)
