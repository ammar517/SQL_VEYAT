#!/bin/bash
# SQL_VEYAT Loader — bash sarmalayıcı
# Kullanım: ./loader.sh [dosya.enc] [arg1 arg2 ...]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="${1:-$SCRIPT_DIR/SQL_VEYAT.py.enc}"
shift 2>/dev/null

if [ ! -f "$TARGET" ]; then
    echo "[HATA] Dosya bulunamadı: $TARGET" >&2
    exit 1
fi

exec python3 "$SCRIPT_DIR/loader.py" "$TARGET" "$@"
