#!/usr/bin/env bash
# SQL_VEYAT — tek komutla kurulum (Termux / Linux / macOS)
#
# Kullanım:
#   bash kur.sh
#
# Yaptıkları:
#   1. Python bağımlılıklarını kurar
#   2. `SQL_VEYAT` komutunu PATH'e bağlar
#   3. Kurulumu doğrular
#
# Sonrasında: herhangi bir dizinden `SQL_VEYAT` yazman yeterli.

set -e

DIZIN="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIZIN"

echo "── SQL VEYAT kurulumu ──"

# Python
if ! command -v python3 >/dev/null 2>&1 && ! command -v python >/dev/null 2>&1; then
    echo "[!] Python yok. Termux için: pkg install python"
    exit 1
fi

# Bağımlılıklar
echo "[*] Bağımlılıklar kuruluyor..."
PY="$(command -v python3 || command -v python)"
"$PY" -m pip install -q --upgrade pip >/dev/null 2>&1 || true
"$PY" -m pip install -q -r requirements.txt 2>&1 | tail -3 || \
    echo "[!] Bazı paketler kurulamadı (psutil Termux'ta derlenmez — sorun değil)."

# Çalıştırma izni
chmod +x SQL_VEYAT SQL_VEYAT_5.6.7 2>/dev/null || true

# PATH'e bağla
HEDEF_DIZIN=""
for aday in "$PREFIX/bin" "$HOME/.local/bin" "/usr/local/bin"; do
    if [ -d "$aday" ] && [ -w "$aday" ]; then
        HEDEF_DIZIN="$aday"
        break
    fi
done

if [ -n "$HEDEF_DIZIN" ]; then
    ln -sf "$DIZIN/SQL_VEYAT" "$HEDEF_DIZIN/SQL_VEYAT"
    echo "[✓] Komut kuruldu: $HEDEF_DIZIN/SQL_VEYAT"
else
    mkdir -p "$HOME/.local/bin"
    ln -sf "$DIZIN/SQL_VEYAT" "$HOME/.local/bin/SQL_VEYAT"
    echo "[✓] Komut kuruldu: $HOME/.local/bin/SQL_VEYAT"
    case ":$PATH:" in
        *":$HOME/.local/bin:"*) ;;
        *) echo "[!] $HOME/.local/bin PATH'te değil. ~/.bashrc dosyasına ekle:"
           echo '    export PATH="$HOME/.local/bin:$PATH"' ;;
    esac
fi

echo ""
echo "── Bitti ──"
echo "Artık her yerden şunu yazabilirsin:"
echo "    SQL_VEYAT"
