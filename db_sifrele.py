#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V1.600.0 [4.2]: SQLite DB AES-256 şifreleme
Kullanım:
  python3 db_sifrele.py sifrele <dosya.db> <parola>
  python3 db_sifrele.py coz <dosya.db.enc> <parola>
"""
import sys
from sifreleme import dosya_sifrele, dosya_coz

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Kullanım: python3 db_sifrele.py <sifrele|coz> <dosya> <parola>")
        sys.exit(1)
    islem, dosya, parola = sys.argv[1], sys.argv[2], sys.argv[3]
    if islem == "sifrele":
        cikis = dosya + ".enc" if not dosya.endswith(".enc") else dosya
        dosya_sifrele(dosya, cikis, parola)
        print(f"[OK] Şifrelendi: {cikis}")
    elif islem == "coz":
        giris = dosya
        cikis = dosya.replace(".enc", "")
        dosya_coz(giris, cikis, parola)
        print(f"[OK] Çözüldü: {cikis}")
    else:
        print("Hatalı işlem: sifrele veya coz")
        sys.exit(1)
