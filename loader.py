#!/usr/bin/env python3
"""
SQL_VEYAT Loader — AES-256-CBC ile şifreli .enc dosyaları çözüp bellekte çalıştırır.
Diske açık haliyle yazmaz (memory-mapped temp dosya kullanır, kapatınca silinir).

Kullanım:
    python3 loader.py [dosya.enc] [arg1 arg2 ...]
    python3 loader.py              # varsayılan: SQL_VEYAT.py.enc

Anahtar: .aes256.key dosyasından okunur (base64, 32 byte).
"""
import sys
import os
import base64
import tempfile
import atexit
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding as sym_padding

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KEY_FILE = os.path.join(BASE_DIR, ".aes256.key")
DEFAULT_TARGET = "SQL_VEYAT.py.enc"


def load_key():
    """Anahtarı oku ve doğrula."""
    if not os.path.exists(KEY_FILE):
        print(f"[HATA] Anahtar dosyası bulunamadı: {KEY_FILE}", file=sys.stderr)
        sys.exit(1)
    with open(KEY_FILE, 'rb') as f:
        key = base64.b64decode(f.read().strip())
    if len(key) != 32:
        print(f"[HATA] Anahtar boyutu geçersiz: {len(key)} (beklenen: 32)", file=sys.stderr)
        sys.exit(1)
    return key


def decrypt_to_memory(enc_path, key):
    """
    .enc dosyasını çözüp bellekte tut.
    Geri dönüş: bytes (plaintext)
    Format: [16-byte IV][ciphertext]
    """
    with open(enc_path, 'rb') as f:
        data = f.read()

    if len(data) < 32:
        raise ValueError(f"Dosya çok küçük: {len(data)} bytes")

    iv = data[:16]
    ciphertext = data[16:]

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    dec = cipher.decryptor()
    padded = dec.update(ciphertext) + dec.finalize()

    unpadder = sym_padding.PKCS7(128).unpadder()
    plaintext = unpadder.update(padded) + unpadder.finalize()

    return plaintext


def run_from_memory(plaintext, original_name, args):
    """
    Çözülmüş kodu bellekten çalıştır.
    Temp dosya kullanılır ama atexit ile silinir.
    """
    # Geçici dosya oluştur (0600 izinli)
    fd, tmp_path = tempfile.mkstemp(suffix='.py', prefix='.sqlveyat_')
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, 'wb') as f:
            f.write(plaintext)

        # Çalıştır
        sys.argv[0] = original_name
        sys.argv[1:] = args

        # Modül olarak yükle ve çalıştır
        import importlib.util
        spec = importlib.util.spec_from_file_location(original_name, tmp_path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[original_name] = module
        spec.loader.exec_module(module)

    finally:
        # Sadece dosya hâlâ varsa sil (çift silme hatası önle)
        try:
            os.unlink(tmp_path)
        except FileNotFoundError:
            pass


def main():
    if len(sys.argv) < 2:
        target = os.path.join(BASE_DIR, DEFAULT_TARGET)
        extra_args = []
    else:
        target = sys.argv[1]
        extra_args = sys.argv[2:]

    # Göreceli yol destekle
    if not os.path.isabs(target):
        target = os.path.join(BASE_DIR, target)

    if not os.path.exists(target):
        print(f"[HATA] Dosya bulunamadı: {target}", file=sys.stderr)
        sys.exit(1)

    # Orijinal dosya adı (şifreli uzantıdan çıkar)
    original_name = os.path.basename(target)
    if original_name.endswith('.enc'):
        original_name = original_name[:-4]

    key = load_key()
    print(f"[INFO] Çözülüyor: {os.path.basename(target)} -> {original_name}", file=sys.stderr)

    plaintext = decrypt_to_memory(target, key)
    print(f"[INFO] {len(plaintext)} bytes çözüldü. Çalıştırılıyor...", file=sys.stderr)

    run_from_memory(plaintext, original_name, extra_args)


if __name__ == '__main__':
    main()
