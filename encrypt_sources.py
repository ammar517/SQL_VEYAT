#!/usr/bin/env python3
"""
AES-256-CBC ile kaynak dosyalarını şifrele.
Kullanım: python3 encrypt_sources.py
Anahtar: .aes256.key dosyasından okunur (base64, 32 byte)
Çıktı: her dosyanın yanına <dosya>.enc eklenir
"""
import os
import base64
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding as sym_padding

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KEY_FILE = os.path.join(BASE_DIR, ".aes256.key")

# Şifrelenecek dosya uzantıları
SOURCE_EXTS = {'.py', '.sh', '.js'}

# Atlanacak dizinler
SKIP_DIRS = {'nmap_kismi', 'the-dark_extract', '__pycache__', 'sonuclar',
             'rat_exfil', 'osint_reports', 'prompts'}


def load_key():
    with open(KEY_FILE, 'rb') as f:
        return base64.b64decode(f.read().strip())


def encrypt_file(src_path, key):
    """AES-256-CBC ile dosyayı şifrele, .enc olarak kaydet.
    Format: [16-byte IV][ciphertext]"""
    with open(src_path, 'rb') as f:
        plaintext = f.read()

    # PKCS7 padding
    padder = sym_padding.PKCS7(128).padder()
    padded = padder.update(plaintext) + padder.finalize()

    iv = os.urandom(16)
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    enc = cipher.encryptor()
    ciphertext = enc.update(padded) + enc.finalize()

    enc_path = src_path + '.enc'
    with open(enc_path, 'wb') as f:
        f.write(iv + ciphertext)

    return enc_path


def main():
    key = load_key()
    print(f"Anahtar yüklendi: {len(key)} bytes")
    print(f"Anahtar (base64): {base64.b64encode(key).decode()[:8]}...")
    print()

    encrypted = []
    skipped = []

    for root, dirs, files in os.walk(BASE_DIR):
        # Atlanacak dizinleri filtrele
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

        for fname in files:
            # .enc, .key, .gitignore, .pyc, .log, .db, .json, .txt, .png atla
            ext = os.path.splitext(fname)[1].lower()
            if ext not in SOURCE_EXTS:
                continue
            # loader.py ve encrypt_sources.py kendisi de şifrelensin
            # ama şifreleme scripti çalışırken okunabilir
            full = os.path.join(root, fname)
            rel = os.path.relpath(full, BASE_DIR)

            try:
                enc_path = encrypt_file(full, key)
                rel_enc = os.path.relpath(enc_path, BASE_DIR)
                encrypted.append(rel_enc)
                print(f"  [OK] {rel} -> {rel_enc}")
            except Exception as e:
                skipped.append((rel, str(e)))
                print(f"  [SKIP] {rel}: {e}")

    print(f"\nToplam şifrelenen dosya: {len(encrypted)}")
    if skipped:
        print(f"Atlanan: {len(skipped)}")


if __name__ == '__main__':
    main()
