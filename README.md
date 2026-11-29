# 🗄 SQL VEYAT v1.600.0

> **İnteraktif Pentest & OSINT Terminal Aracı** — Termux / Linux / VDS için 40+ modüllü, tek hedef odaklı (single-target) penetrasyon testi ve açık kaynak istihbaratı aracı.
>
> Geliştirici: **@BY_SADRAZAM**

[![Telegram](https://img.shields.io/badge/Telegram-%40SQL_VEYAT-26A5E4?logo=telegram&logoColor=white)](https://t.me/+CCJ6lpyYEgkxYmRk)
[![GitHub](https://img.shields.io/badge/GitHub-SQL_VEYAT-181717?logo=github&logoColor=white)](https://github.com/SQLVEYAT/SQL_VEYAT)

![screenshot](screenshot.jpg)

---

## 📢 Telegram Kanalı

Güncellemeler, yeni modüller ve duyurular için Telegram kanalımıza katılın:

**[👉 https://t.me/+CCJ6lpyYEgkxYmRk](https://t.me/+CCJ6lpyYEgkxYmRk)**

---

## 📋 İçindekiler

- [Özellikler](#-özellikler)
- [Kurulum](#-kurulum)
  - [Termux (Android)](#-termux-android)
  - [Linux / VDS](#-linux--vds)
- [Kullanım](#-kullanım)
  - [Başlatma](#başlatma)
  - [Ana Menü](#-ana-menü)
  - [Menü Navigasyonu](#-menü-navigasyonu)
  - [Lisans / Admin](#-lisans--admin)
  - [Otomatik Araç Kurulumu](#-otomatik-araç-kurulumu)
  - [Şifreli Kaynak (AES-256) Modu](#-şifreli-kaynak-aes-256-modu)
  - [Kalıcı Erişim (RAT)](#-kalıcı-erişim-rat)
- [Proje Yapısı](#-proje-yapısı)
- [Bağımlılıklar](#-bağımlılıklar)
- [Yapılandırma](#-yapılandırma)
- [Sık Sorulan Sorular](#-sık-sorulan-sorular)

---

## ✨ Özellikler

SQL VEYAT, **yetkili (pentest) amaçlı** kullanılmak üzere tasarlanmış, tek hedefe odaklanan interaktif bir terminal aracıdır. Kullanıcı hedef URL/IP'yi kendisi girer; araç o hedef üzerinde tanımlı modülleri çalıştırır.

> 📌 **Not:** Bu araç bir "saldırı" aracı değil, **pentest (penetrasyon testi)** ve **OSINT (açık kaynak istihbaratı)** aracıdır. Kullanıcı hedefi kendisi seçer; tüm modüller o hedef üzerinde çalışır.

| # | Modül | Açıklama |
|---|-------|----------|
| 1 | 🗄 SQL | SQL enjeksiyon tespiti + veri keşfi + kaynak kod analizi |
| 2 | 💣 DDOS | Rate-limited yük testi + kaynak IP gizleme |
| 3 | 📱 SMS | SMS bombardımanı + konum paylaşım linki |
| 4 | 🕵 OSİNT DOXBİN | OSINT tarama + veri sızıntı analizi + AI |
| 5 | 📡 TELEGRAM OSİNT | Telegram kullanıcı/kanal keşfi |
| 6 | 📍 KONUM BULMA | Konum paylaşma linki oluşturma |
| 7 | 🔎 NMAP YAPAY ZEKA | NMAP tarama + AI destekli zafiyet analizi |
| 8 | 🤖 DANIŞMAN | AI danışman + pentest stratejisi üretimi |
| 9 | 🧩 MODULE DATABASE | 101 modül + otomatik araç kurulumu |
| 10 | 🐀 UZAK ERİŞİM | Uzak erişim (RAT) — Pegasus / HAXRAT / Zero-Click |
| 11 | 🇹🇷 SORGU PANELİ | Türkiye API + e-devlet sorgu paneli |
| 12 | 🚨 OTOMATİK İHBAR | 112 ihbar + otomatik bildirim |
| 13 | 📨 OTO REPORT | Otomatik rapor / şikayet oluşturma |
| 14 | 🎣 ZPHISHER | Zero-Click phishing simülasyonu |
| 15 | 🤖 CODEX AI | Kod analizi + pentest asistanı |
| 16 | 🕵 DOXBİN AI | Doxbin + AI destekli analiz |
| 17 | 📦 YENİ MODÜLLER (36+) | Evil-MDNS, Cobalt Strike, Hashcat, Cloudsploit, GitLeaks, vb. |
| * | 🔑 LİSANS / ADMIN | Lisans yönetimi + admin panel |
| 0 | 🚪 Çıkış | Programdan çık |

**Ekstra özellikler:**

- 🎹 **Ok tuşu navigasyonu** veya 🔢 **sayı + Enter** — iki menü modu
- 🌐 **Dil seçimi** (TR / EN)
- 🎨 **Tema desteği** (`.tema.json`)
- 🔐 **AES-256-CBC kaynak şifreleme** — `.enc` dosyalar + `loader.py` (anahtar repo dışında)
- 💾 **SQLite veritabanı** (`FBI_OSINT_BOT_V0.5.db` — OSINT kayıt veritabanı)
- 📊 **Otomatik raporlama** (`osint_reports/`, `sonuclar/`)
- 📦 **19 araç otomatik kurulumu** (sqlmap, nmap, hashcat, ...)
- 📱 **Termux uyumlu** — Android'de doğrudan çalışır

---

## 🚀 Kurulum

### 📱 Termux (Android)

```bash
# 1. Temel paketleri kur
pkg update && pkg upgrade -y
pkg install python git wget curl libjpeg-turbo zlib -y

# 2. Proje klasörüne git (veya klonla)
cd ~
# git clone https://github.com/SQLVEYAT/SQL_VEYAT.git
cd SQL_VEYAT

# 3. Python bağımlılıklarını kur
pip install -r requirements.txt

# 4. Admin şifresini ayarla
cp .env.example .env
nano .env
# ADMIN_SIFRE=senin_sifren  → en az 6 karakter

# 5. Çalıştır
python3 SQL_VEYAT.py
```

### 🐧 Linux / VDS

```bash
# 1. Temel paketler (Debian/Ubuntu)
sudo apt update && sudo apt install -y python3 python3-pip git curl

# 2. Proje klasörüne git
cd ~/SQL_VEYAT

# 3. Bağımlılıklar
pip3 install -r requirements.txt

# 4. Admin şifresi
cp .env.example .env && nano .env

# 5. Çalıştır
python3 SQL_VEYAT.py
```

> 💡 **İpucu:** İlk çalıştırmada menüden **9 → MODULE DATABASE** veya **araç kurulumu** ile 19 aracı (sqlmap, nmap, hashcat, commix, ...) tek tıkla kurabilirsiniz.

---

## 📖 Kullanım

### Başlatma

```bash
# Ana menü
python3 SQL_VEYAT.py
# veya launcher ile:
./SQL_VEYAT_5.6.7

# Şifreli (AES-256) kaynak modu:
./loader.sh                      # varsayılan: SQL_VEYAT.py.enc
./loader.sh motor.py.enc         # belirli bir .enc dosyası
python3 loader.py SQL_VEYAT.py.enc
```

### 🎮 Ana Menü

İlk açılışta dil seçimi yapılır, ardından ana menü açılır:

```
╔══════════════════════════════════════════════════════════╗
║              ANA MENÜ — SQL VEYAT v1.600.0              ║
╠══════════════════════════════════════════════════════════╣
║  1 🗄 SQL              2 💣 DDOS                       ║
║  3 📱 SMS              4 🕵 OSİNT DOXBİN               ║
║  5 📡 TELEGRAM OSİNT   6 📍 KONUM BULMA                ║
║  ...                                                    ║
║  * 🔑 LİSANS / ADMIN   0 🚪 Çıkış                     ║
╚══════════════════════════════════════════════════════════╝
```

### 🎮 Menü Navigasyonu

| Tuş | İşlev |
|-----|-------|
| `↑` `↓` | Ok tuşlarıyla gezinme |
| `Enter` / `Space` | Seçili öğeyi çalıştır |
| `1`-`9`, `0`, `*` | Doğrudan modül numarası |
| `q` / `Ctrl+C` | Çıkış |
| `M` | Menü modu değiştir (ok tuşları ↔ sayı) |

> Menü modu tercihi `.menu_mod.txt` dosyasına kaydedilir.

### 🔑 Lisans / Admin

Menüden `*` tuşu ile açılır:

1. **LİSANS AKTİF ET** — Lisans anahtarı gir
2. **ADMIN PANEL** — `admin` / `ADMIN_SIFRE` ile giriş
   - Lisans uzatma / silme
   - Admin şifresi değiştirme
3. **LİSANS BİLGİSİ** — Detaylı durum

> ⚠️ Admin şifresi **yalnızca** `ADMIN_SIFRE` env değişkeninden okunur (fallback yok).
> `export ADMIN_SIFRE="guzel_sifreniz"` veya `.env` dosyası kullanın.

### 🔧 Otomatik Araç Kurulumu

Menü **9 (MODULE DATABASE)** veya **araç kurulumu** ekranından 19 araç tek tıkla kurulur:

- **10 SQLi aracı:** sqlmap, nosqlmap, bbqsql, commix, xsstrike, ...
- **9 Nmap/zafiyet aracı:** nmap, nikto, whatweb, ...

Kurulum `pkg`, `pip`, `git clone` ile otomatik yapılır; indirme boyutu ve logu ekranda gösterilir.

### 🔐 Şifreli Kaynak (AES-256) Modu

Kaynak dosyalar AES-256-CBC ile şifrelenir; repo'ya sadece `.enc` dosyaları commit edilir. Bu yapı **anahtar yönetimi** amaçlıdır — anahtar dosyası (` .aes256.key`) repo dışında tutulur, anahtar olmadan `.enc` dosyaları okunamaz. Bu, malware'deki "gizli kaynak" deseninden farklıdır: anahtar kullanıcı tarafından sağlanır ve repo'da bulunmaz.

```
.aes256.key        → 32 bayt anahtar (repo'ya commit edilmez)
*.py.enc           → Şifreli kaynak dosyaları
loader.py / .sh    → Anahtar ile çöz ve bellekte çalıştır
```

**Kullanım:**

```bash
# Ana programı şifreli modda çalıştır
./loader.sh

# Tek bir modülü çalıştır
./loader.sh motor.py.enc

# Yeni anahtar üret + tüm .py dosyalarını şifrele
python3 encrypt_sources.py
```

> Anahtar (` .aes256.key`) repo'ya **commit edilmez**. Kaynak dosyalar `.gitignore` ile gizlenir.

### 🔁 Kalıcı Erişim (Uzak Erişim / RAT)

Uzak erişim (RAT) oturumuna doğrudan bağlanmak için:

```bash
./SQL_VEYAT_5.6.7 -r session_xxx
# Örnek:
./SQL_VEYAT_5.6.7 -r session_8e4fe9f0-8afc-4b0a-ae03-9163d976c5f7
```

Çıkışta son 3 aktif oturum + erişim kodu ekranda gösterilir.

---

## 📁 Proje Yapısı

```
SQL_VEYAT/
├── SQL_VEYAT.py            # Ana program (menü + orkestrasyon)
├── SQL_VEYAT_5.6.7         # Bash launcher
├── loader.py / loader.sh   # AES-256 şifreli kaynak loader
├── encrypt_sources.py      # Kaynak şifreleme aracı
├── config.py               # Konfigürasyon
├── core.py                 # Çekirdek işlemler
├── motor.py                # Motor (tarama/analiz)
├── sifreleme.py            # Şifreleme yardımcıları
├── otomatik_kurulum.py     # 19 araç otomatik kurulumu
├── detayli_kaynak.py       # Kaynak kod toplama (SQLi)
├── smart_validator.py      # Akıllı doğrulama / dedup
├── dogrulama.py            # Doğrulama
├── evidence_engine.py      # Kanıt motoru
├── modul_veritabani.py     # 101 modül veritabanı
├── ddos_sistemi.py         # DDOS modülü
├── konum_bulma.py          # Konum bulma
├── osint_doxbin.py         # OSINT + Doxbin
├── doxbin_ai.py            # Doxbin AI
├── codex_ai.py             # Codex AI
├── ai_keys.py              # AI API anahtarları
├── c2_sunucu.py            # C2 sunucu
├── rat_sistemi.py          # RAT (cihaz)
├── rat_framework.py        # RAT framework
├── rat_exfil/              # RAT exfiltration
├── sorgu_paneli.py         # Türkiye sorgu paneli
├── otomatik_ihbar.py       # Otomatik ihbar
├── oto_report.py           # Otomatik rapor
├── zphisher_modul.py       # Zphisher
├── sms_bomber.py           # SMS bombardımanı
├── redworm_attack.py       # RedWorm
├── api_scanner.py          # API scanner
├── rapor.py                # Raporlama
├── yeni_moduller.py        # 36+ yeni modül
├── db_sifrele.py           # DB şifreleme
├── nmap_kismi/             # Nmap (kismi) kurulum
├── prompts/                # AI promptları
├── osint_reports/          # OSINT raporları (çıktı)
├── sonuclar/               # Tarama sonuçları (çıktı)
├── FBI_OSINT_BOT_V0.5.db   # SQLite veritabanı (OSINT kayıtları)
├── .env.example            # Env şablonu
├── .gitignore
├── .lisans.json            # Lisans durumu
├── .menu_mod.txt           # Menü modu tercihi
├── .tema.json              # Tema
└── requirements.txt
```

---

## 📦 Bağımlılıklar

`requirements.txt`:

```
flask>=2.3.0
requests>=2.28.0
rich>=13.0.0
qrcode>=7.4
pillow>=9.0.0
aiohttp>=3.9.0
python-telegram-bot>=20.0
pyzipper>=0.3.6
cryptography>=41.0.0
twilio>=8.0.0
python-dotenv>=1.0.0
```

**Termux için ek sistem paketleri:**

```bash
pkg install libjpeg-turbo zlib
```

---

## ⚙️ Yapılandırma

| Dosya / Env | Açıklama |
|-------------|----------|
| `.env` → `ADMIN_SIFRE` | Admin şifresi (en az 6 karakter, zorunlu) |
| `.lisans.json` | Lisans durumu (otomatik oluşturulur) |
| `.tema.json` | Tema tercihi |
| `.menu_mod.txt` | Menü navigasyon modu |
| `.aes256.key` | AES-256 anahtar (32 bayt, repo dışı) |
| `FBI_OSINT_BOT_V0.5.db` | SQLite veritabanı (OSINT kayıtları) |

---

## ❓ Sık Sorulan Sorular

**Q: Admin şifresini nereden ayarlıyorum?**
A: `cp .env.example .env` ardından `.env` içinde `ADMIN_SIFRE=...` değerini değiştirin. Fallback yoktur — env tanımlı değilse admin girişi uyarı verir.

**Q: Şifreli kaynak modunu nasıl kullanırım?**
A: `./loader.sh` çalıştırın. Anahtar `.aes256.key` dosyasında olmalı. Yeni anahtar + şifreleme için `python3 encrypt_sources.py`.

**Q: 19 aracı nasıl kurarım?**
A: Ana menü → **9 (MODULE DATABASE)** → araç kurulumu. Otomatik `pkg`/`pip`/`git` ile kurulur.

**Q: Termux'ta `libjpeg` hatası alıyorum.**
A: `pkg install libjpeg-turbo zlib -y` çalıştırın, sonra `pip install -r requirements.txt`.

**Q: Kalıcı uzak erişim (RAT) nasıl çalışır?**
A: `./SQL_VEYAT_5.6.7 -r session_xxx` ile doğrudan oturuma bağlanın. Çıkışta son 3 oturum + erişim kodu gösterilir.

**Q: Bu bir saldırı aracı mı?**
A: Hayır. SQL VEYAT bir **pentest (penetrasyon testi)** ve **OSINT** aracıdır. Kullanıcı hedefi kendisi seçer; araç o hedef üzerinde tanımlı modülleri çalıştırır. "Saldırı" değil, "yetkili test" amaçlıdır.

**Q: `FBI_OSINT_BOT_V0.5.db` nedir?**
A: SQLite veritabanıdır; OSINT tarama kayıtlarını saklar. "FBI" kısaltması, veritabanının FBI OSINT bot formatında tutulmasından gelir — FBI kurumunun kendisine ait bir dosya değildir.

---

## 📄 Lisans

MIT — Geliştirici: **@BY_SADRAZAM**
