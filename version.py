#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQL VEYAT sürüm kaynağı — TEK NOKTADAN.

Sürümü buradan değiştir; banner, menü, lisans, ayarlar ve tüm modüller
bu modülü okur. Hiçbir yerde hard-coded sürüm stringi bırakılmamalıdır.
"""

VERSION = "2.200.0"
VERSION_TAG = "V" + VERSION
VERSION_BANNER = "SQL VEYAT v" + VERSION
CODENAME = "BÜYÜK GÜNCELLEME"

# Geriye dönük uyumluluk (eski kod v1.600.0 sabitini kullanıyorsa)
__all__ = ["VERSION", "VERSION_TAG", "VERSION_BANNER", "CODENAME"]
