# SQL VEYAT v1.600.0

![screenshot](screenshot.jpg)

> **Eğitim amaçlıdır** — SQL VEYAT, öğrenme ve pratik yapmak için geliştirilmiştir.
> Kullanım büyük ölçüde **kullanıcının sorumluluğundadır**.

---

## Kurulum

### Termux (Android)

```bash
pkg update && pkg upgrade -y
pkg install python git wget curl libjpeg-turbo zlib -y

git clone https://github.com/ammar517/SQL_VEYAT.git
cd SQL_VEYAT

pip install -r requirements.txt

cp .env.example .env
nano .env
# ADMIN_SIFRE=senin_sifren

./SQL_VEYAT_5.6.7
```

### Linux / VDS

```bash
sudo apt update && sudo apt install -y python3 python3-pip git curl

cd ~/SQL_VEYAT
pip3 install -r requirements.txt

cp .env.example .env && nano .env

./SQL_VEYAT_5.6.7
```

---

## Kullanım

### İlk Çalıştırma

```bash
# 1. En son sürümü indir (her zaman yap!)
git pull

# 2. Çalıştır
bash SQL_VEYAT_5.6.7
```

> **ÖNEMLİ:** Her zaman `bash SQL_VEYAT_5.6.7` ile çalıştırın.
> `python3 SQL_VEYAT_5.6.7` veya `python3 SQL_VEYAT.py` yazmayın.

### RAT Oturumu (Kalıcı Erişim)

```bash
# Belirli bir session'a doğrudan bağlan
bash SQL_VEYAT_5.6.7 -r session_xxx
```

### Güncelleme (Yeni Sürüm Çıktığında)

```bash
# Mevcut klasördeyken:
git pull

# Eski önbelleği temizle (gerekirse):
rm -rf __pycache__/

# Tekrar çalıştır:
bash SQL_VEYAT_5.6.7
```

> **Not:** Repoda kaynak dosyalar şifreli (`.enc`) olarak tutulur.
> Launcher (`SQL_VEYAT_5.6.7`) otomatik olarak `loader.py` üzerinden
> `.enc` dosyayı çözer ve bellekte çalıştırır. Siz sadece
> `bash SQL_VEYAT_5.6.7` yazmanız yeterlidir.

---

## Hata Sebepleri ve Çözümleri

### `python3: can't open file 'SQL_VEYAT.py': No such file or directory`
**Sebep:** Repoda `SQL_VEYAT.py` (açık kaynak) gitignore'da — sadece şifreli
`SQL_VEYAT.py.enc` var.

**Çözüm:** `./SQL_VEYAT_5.6.7` kullanın. Launcher otomatik olarak
`loader.py` üzerinden `.enc` dosyayı çözüp bellekte çalıştırır.

```bash
./SQL_VEYAT_5.6.7
```

### `SyntaxError: invalid syntax` (SQL_VEYAT_5.6.7 dosyası)
**Sebep:** `SQL_VEYAT_5.6.7` bir **bash** scripti, Python dosyası değil.
`python3 SQL_VEYAT_5.6.7` ile çalıştırılmış.

**Çözüm:** Doğru şekilde çalıştırın:

```bash
chmod +x SQL_VEYAT_5.6.7
./SQL_VEYAT_5.6.7
# veya
bash SQL_VEYAT_5.6.7
```

### `SyntaxError: Non-UTF-8 code starting with '\xc6'` (SQL_VEYAT.py.enc)
**Sebep:** `.enc` dosyası AES-256-CBC ile şifreli binary veri. Doğrudan
`python3 SQL_VEYAT.py.enc` ile çalıştırılmış.

**Çözüm:** Loader üzerinden çalıştırın:

```bash
./SQL_VEYAT_5.6.7
# veya
python3 loader.py SQL_VEYAT.py.enc
```

### `[HATA] Anahtar dosyası bulunamadı: .aes256.key`
**Sebep:** AES-256 anahtar dosyası repoya dahil değil (gizli dosya).

**Çözüm:** `.aes256.key` dosyasını repo köküne kopyalayın.
Anahtar, `encrypt_sources.py` ile oluşturulur:

```bash
python3 encrypt_sources.py
```

### `ModuleNotFoundError: No module named 'cryptography'`
**Sebep:** `cryptography` paketi eksik.

**Çözüm:**

```bash
pip install -r requirements.txt
```

### `ModuleNotFoundError: No module named 'dotenv'`
**Sebep:** `python-dotenv` paketi eksik.

**Çözüm:**

```bash
pip install python-dotenv
```

### Sistem sürekli eski versiyon açıyor
**Sebep:** Eski `SQL_VEYAT.py` (açık kaynak) yeni `.enc` dosyalarının
üstüne yazılmış veya `__pycache__` eski `.pyc` dosyaları tutuyor.

**Çözüm:**

```bash
# Eski pycache temizle
rm -rf __pycache__/

# Doğru launcher ile çalıştır
./SQL_VEYAT_5.6.7
```

### `Permission denied` (SQL_VEYAT_5.6.7)
**Sebep:** Launcher dosyasına execute izni yok (git bazen `+x` iznini kaybeder).

**Çözüm:**

```bash
chmod +x SQL_VEYAT_5.6.7
./SQL_VEYAT_5.6.7
# veya (chmod gerekmez)
bash SQL_VEYAT_5.6.7
```

---

## Modüller

| Modül | Açıklama |
|-------|----------|
| `SQL_VEYAT.py` | Ana sistem — birleşik SQL veri keşfi |
| `detayli_kaynak.py` | Detaylı kaynak tarama (V203 düzeltmeleri) |
| `smart_validator.py` | Akıllı doğrulama + SHA-256 cache |
| `motor.py` | Ana motor |
| `rat_framework.py` | Uzak Erişim (RAT) framework |
| `rat_sistemi.py` | RAT sistemi |
| `ddos_sistemi.py` | DDoS sistemi |
| `sms_bomber.py` | SMS bombardımanı |
| `osint_doxbin.py` | OSINT + DoxBin |
| `doxbin_ai.py` | DoxBin AI |
| `api_scanner.py` | API keşif |
| `redworm_attack.py` | RedWorm saldırı |
| `zphisher_modul.py` | Zphisher modülü |
| `c2_sunucu.py` | C2 sunucu |
| `konum_bulma.py` | Konum bulma |
| `dogrulama.py` | Doğrulama |
| `rapor.py` | Raporlama |
| `oto_report.py` | Otomatik rapor |
| `otomatik_ihbar.py` | Otomatik ihbar |
| `otomatik_kurulum.py` | Otomatik kurulum |
| `evidence_engine.py` | Kanıt motoru |
| `sorgu_paneli.py` | Sorgu paneli |
| `yeni_moduller.py` | Yeni modüller (40+) |
| `modul_veritabani.py` | Modül veritabanı |
| `config.py` | Yapılandırma |
| `core.py` | Çekirdek |
| `ai_keys.py` | AI key yönetimi |
| `codex_ai.py` | Codex AI |
| `loader.py` | AES-256-CBC decoder |
| `encrypt_sources.py` | Kaynak şifreleme |
| `sifreleme.py` | Şifreleme yardımcıları |
| `db_sifrele.py` | DB şifreleme |

---

## Destek

- **Telegram:** [t.me/+CCJ6lpyYEgkxYmRk](https://t.me/+CCJ6lpyYEgkxYmRk)
- **E-posta:** [sql.veyat@gmail.com](mailto:sql.veyat@gmail.com)
- **Geliştirici:** @BY_SADRAZAM
