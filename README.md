# SQL VEYAT v2.400.7

> **Açık kaynak** — v1.600.0'dan itibaren tüm kaynak dosyalar şifresiz (`.py`) olarak yayınlanır.
> Loader / `.enc` / `.aes256.key` derdi bitti: dosyaları okuyabilir, düzenleyebilir, katkı verebilirsiniz.

**v2.400.7 — Instagram/WhatsApp Kararlılık:** Instagram ve WhatsApp için klon yerine marka şablonu kullanılıyor — "sayfa ulaşılamıyor" hatası tamamen çözüldü.

---

## 🆕 Son Güncellemeler

<h3><span style="color:#ff1744">■ v2.400.7 — Instagram/WhatsApp Kararlılık</span></h3>

<span style="color:#00ff41">✔ **Instagram/WhatsApp şablon**</span> — Bu iki site için klon yerine marka şablonu kullanılıyor. Artık "Üzgünüz, bu sayfaya ulaşılamıyor" hatası görünmeyecek.

<span style="color:#00ff41">✔ **Gerçekçi tasarım**</span> — Instagram şablonu gerçek Instagram logosu (inline SVG), "Log in" butonu, "Forgot password?" linki ile birebir.

<span style="color:#00ff41">✔ **Bağımsız çalışma**</span> — Şablonlar tamamen bağımsız, harici JavaScript/CSS yok, API hatası yok.

<h3><span style="color:#ff1744">■ v2.400.6 — Bağımsız Klon</span></h3>

<span style="color:#00ff41">✔ **Harici JS/CSS temizliği**</span> — Klon alınan sayfalardan harici JavaScript ve CSS dosyaları kaldırılıyor. Artık API istekleri yapılmıyor, "sayfa ulaşılamıyor" hatası yok.

<span style="color:#00ff41">✔ **Bağımsız çalışma**</span> — Instagram/WhatsApp klonları orijinal siteye bağımlı olmadan çalışıyor. Sadece HTML + inline JS + bizim form yakalayıcı.

<h3><span style="color:#ff1744">■ v2.400.5 — Instagram Gerçekçi Şablon</span></h3>

<span style="color:#00ff41">✔ **Inline SVG logo**</span> — Instagram logosu artık Wikimedia'dan yüklenmiyor, doğrudan SVG olarak gömülü. Her yerde çalışır.

<span style="color:#00ff41">✔ **Gerçekçi tasarım**</span> — Instagram'ın gerçek login sayfası birebir taklit ediliyor: "Log in" butonu, "Forgot password?" linki, "Sign up" bağlantısı.

<h3><span style="color:#ff1744">■ v2.400.4 — Instagram/WhatsApp Düzeltmesi</span></h3>

<span style="color:#00ff41">✔ **API istekleri düzeltildi**</span> — Instagram/WhatsApp'ın `/api/graphql`, `/ajax/` gibi API istekleri artık orijinal siteye 302 yönlendirilmiyor (CORS hatası veriyordu). Bunun yerine boş JSON response döndürülüyor.

<span style="color:#00ff41">✔ **"Sayfa ulaşılamıyor" hatası çözüldü**</span> — SPA'lar artık doğru çalışıyor, login sayfası görünüyor.

<h3><span style="color:#ff1744">■ v2.400.3 — Gerçek Login Sayfaları</span></h3>

<span style="color:#00ff41">✔ **Gerçek klon**</span> — Instagram, WhatsApp dahil tüm siteler için gerçek login sayfaları kullanılıyor. Artık sahte/çizim şablonlar yok.

<span style="color:#00ff41">✔ **SPA desteği**</span> — Instagram/WhatsApp gibi JavaScript ile render edilen siteler de klonlanıyor. API istekleri yakalanıp işleniyor.

<h3><span style="color:#ff1744">■ v2.400.2 — Klon Önbellek Sistemi</span></h3>

<span style="color:#00ff41">✔ **Klon önbelleği**</span> — Phishing klonları ilk seferde indirilir, `~/.config/sql_veyat/phishing_klon/` dizinine kaydedilir. Sonraki seferlerde internete gitmez, kayıtlı klon kullanılır.

<span style="color:#00ff41">✔ **Klon yönetimi menüsü**</span> — Phishing menüsünde `[C]` seçeneği ile kayıtlı klonlar listelenebilir ve silinebilir.

<span style="color:#00ff41">✔ **Hızlı erişim**</span> — Aynı site için tekrar tekrar indirme yok; önbellekten anında yüklenir.

<h3><span style="color:#ff1744">■ v2.400.1 — Phishing Yaması (SPA Düzeltmesi)</span></h3>

<span style="color:#00ff41">✔ **SPA tespiti**</span> — Instagram, WhatsApp gibi JavaScript ile render edilen siteler tespit edilip otomatik olarak marka şablonuna düşülüyor. Artık "Üzgünüz, bu sayfaya ulaşılamıyor" hatası görünmeyecek.

<span style="color:#00ff41">✔ **Instagram/WhatsApp**</span> — Bu iki site için klon yerine marka şablonu kullanılıyor (daha güvenilir).

<h3><span style="color:#ff1744">■ v2.400.0 — Phishing Yaması</span></h3>

<span style="color:#00ff41">✔ **Phishing düzeltmesi**</span> — Instagram, WhatsApp, X, TikTok, Facebook, Google için klon alma hataları giderildi. Artık tüm markalar sorunsuz çalışıyor.

<span style="color:#00ff41">✔ **Çoklu UA desteği**</span> — Farklı siteler farklı User-Agent'lar için farklı yanıtlar veriyor; artık mobil ve masaüstü UA sırayla deneniyor.

<span style="color:#00ff41">✔ **Hata toleransı**</span> — Facebook/WhatsApp'ın döndürdüğü 400 status kodu artık reddedilmiyor (sayfa kullanılabilir durumda). Sadece 5xx sunucu hataları reddediliyor.

<span style="color:#00ff41">✔ **Otomatik yedek**</span> — Klon alınamazsa otomatik olarak marka şablonuna düşülüyor; kullanıcı hiç müdahale etmiyor.

<span style="color:#00ff41">✔ **Güncel URL'ler**</span> — TikTok `/login/phone-or-email`, Facebook `/login`, Google `/signin` gibi güncel login URL'leri kullanılıyor.

<span style="color:#00e5ff">💡 **HTTPS açıklaması**</span> — trycloudflare.com linkleri HTTPS kullanır ancak sertifika geçici olduğu için tarayıcı "Bağlantı Güvenli Değil" uyarısı gösterebilir. Bu normal; "Gelişmiş" → "Devam et" ile açılabiliyor.

<h3><span style="color:#ff1744">■ v2.300.0 — THE-DARK AI</span></h3>

<span style="color:#00ff41">✔ **THE-DARK AI**</span> — Sansürsüz yerel AI sohbet (Qwen3-4B), köprü modülü (sohbet + bellek + model seçimi).

<span style="color:#00ff41">✔ **VEYAT-AI prompt**</span> — Tamamen sansürsüz, kişilikli, 100+ dil desteği, kod yazabilen.

<span style="color:#00ff41">✔ **td komutu**</span> — Artık sohbet.mjs kullanıyor (CLI yerine, daha güvenilir).

<h3><span style="color:#ff1744">■ v2.201.0 — SQLi + OSINT</span></h3>

<span style="color:#00ff41">✔ **SQLi motoru**</span> — Bağımsız, stdlib-only, 3 katmanlı doğrulama (boolean + time + error), blind extraction, .onion Tor desteği.

<span style="color:#00ff41">✔ **Hydra**</span> — Socket tabanlı brute-force (HTTP/SSH/FTP), kendi sözlüğü, pip yok.

<span style="color:#00ff41">✔ **BeEF**</span> — XSS payload generator + hook linki, stdlib-only.

<span style="color:#00ff41">✔ **Sherlock**</span> — Kullanıcı adı → 30+ site OSINT (urllib), paralel kontrol.

<span style="color:#00ff41">✔ **Uzantı veritabanı**</span> — ccTLD/gTLD/.onion + yeni nesil uzantılar, ülke/kategori bilgisi.

<span style="color:#00ff41">✔ **IDN domain**</span> — `örneksite.com` gibi Türkçe domain'ler artık kabul ediliyor.

<span style="color:#00ff41">✔ **Güncelleme düzeltmesi**</span> — Güncelleme ekranı boot'tan sonra gösteriliyor (eskiden siliniyordu); urllib yedeği.

<h3><span style="color:#ff1744">■ v2.200.0 — Büyük Güncelleme</span></h3>

<span style="color:#00ff41">✔ **OTP modülü**</span> — Telegram/TikTok/WhatsApp/Instagram/X/Discord/Facebook için fake numara ile giriş; 153 ülke, gerçek numara (5sim) + ücretsiz public numaralar.

<span style="color:#00ff41">✔ **2 yeni RAT**</span> — AndroRAT (Java, APK derler) ve bağımlılıksız Python ajan. Ayrı çalışırlar.

<span style="color:#00ff41">✔ **Telegram OSINT**</span> — 28.45M kayıtlık yerel veri (Release'ten otomatik indirme / manuel yol), SQLite indeksli sorgu.

<span style="color:#00ff41">✔ **Fotoğraf analiz**</span> — EXIF (GPS/tarih/cihaz) + EXIF silinse içerik analizi ve ters görsel arama.

<span style="color:#00ff41">✔ **Bağla**</span> — APK ↔ terminal yerel kod eşleşmesi; oturum terminal kapanana dek açık.

<span style="color:#00ff41">✔ **Güncelleme + dil**</span> — açılışta TR/EN dil seçimi; GitHub'da yeni sürüm varsa güncelle/kal sorusu.

<span style="color:#00ff41">✔ **Oturumlar**</span> — `SQL_VEYAT -s` tüm oturumları listeler; anonim kullanım/hata logu.

<span style="color:#00e5ff">🎨 **Tema**</span> — koyu, parlamasız menü; sol-üst çekmece + alt erişim çubuğu. Admin şifresiz.

<span style="color:#00ff41">✔ **Çıkış düzeltmesi**</span> — Ctrl+C / 0 / q artık her yerden temiz çıkar.

<h3><span style="color:#ff1744">■ v2.100.0 — Platform & Sağlamlık</span></h3>

<span style="color:#00ff41">✔ **Windows desteği**</span> — ekran temizleme, `nmap.exe` arama, yorumlayıcı adı ve ZAP yolu platforma göre çözülür.

<span style="color:#00ff41">✔ **Yol güvenliği**</span> — hedef adlarındaki `:` `?` `*` temizlenir; uzun dosya adları kırpılır (<span style="color:#ff9100">WinError 206 bitti</span>).

<span style="color:#00ff41">✔ **Ajanlar**</span> — Termux komutları Windows'ta `cmd.exe`'ye çevrilir; WhatsApp/galeri yolları platforma göre seçilir.

<span style="color:#00ff41">✔ **Hata düzeltmeleri**</span> — ezilen modül imzaları, tanımsız değişkenler, bozuk format dizeleri, her zaman `True` dönen cloudflared kontrolü.

<span style="color:#00e5ff">🧹 **Temizlik**</span> — ölü kod ve kullanılmayan importlar ayıklandı.

<h3><span style="color:#ff1744">■ Phishing düzeltmeleri</span></h3>

<span style="color:#00ff41">✔ **Port çakışması**</span> — <span style="color:#ff9100">`Address already in use`</span> bitti. Port doluysa otomatik boş port seçilir, tünel gerçek porta bağlanır.

<span style="color:#00ff41">✔ **Login sayfası hataları**</span> — SPA siteleri (Instagram/Facebook) artık bozulmuyor: varlık/API istekleri orijinal siteye yönlendirilir, klon mobil UA ile çekilir.

<span style="color:#00ff41">✔ **2 adımlı giriş**</span> — Instagram'da kullanıcı adı ilk adımda kaydedilir, şifre ikinci adımda tamamlanır.

---

## ⚖️ Yasal Sorumluluk Reddi

SQL VEYAT **eğitim ve yetkili test (pentest)** amacıyla geliştirilmiştir.

- Aracın ürettiği tarama sonuçları, bulgular, raporlar ve otomatik işlemler **garanti edilmez**;
  yanlış/eksik sonuç olabilir.
- Aracın hedef sistemlerde yaptığı **her türlü işlem (tarama, istek, yük, oturum, veri keşfi)
  tamamen kullanıcının sorumluluğundadır.**
- Hedef sistemde izin/limit aşımı, servis kesintisi, IP bloklanması, veri değişimi gibi
  sonuçlardan geliştirici sorumlu tutulamaz.
- Ticari/üçüncü parti servislerin (AI API'leri, SMS/e-posta servisleri, Telegram, ücretsiz
  proxy'ler vb.) kullanım koşulları ve kotaları kullanıcıya aittir.
- Yalnızca **yetkiniz olan** sistemlerde kullanın.

> Özet: **Her şey kullanıcının sorumluluğundadır.** Kullanmadan önce ilgili sistemde test
> izniniz olduğundan emin olun.

---

## Kurulum

### Gereksinimler

- Python 3.9+
- git, curl, wget
- Termux'ta ek olarak: `libjpeg-turbo`, `zlib`
- Windows'ta: Python 3.9+ (PATH'te), `nmap`/`sqlmap` isteğe bağlı

### Termux (Android)

```bash
pkg update && pkg upgrade -y
pkg install python git wget curl libjpeg-turbo zlib -y

git clone https://github.com/ammar517/SQL_VEYAT.git
cd SQL_VEYAT

bash kur.sh          # bağımlılıklar + SQL_VEYAT komutu
cp .env.example .env && nano .env   # ADMIN_SIFRE=...

SQL_VEYAT            # artık her yerden çalışır
```

> `kur.sh` bir kez çalıştırılır. Sonrasında klasöre girmeden `SQL_VEYAT` yazman yeterli.

### Linux / VDS

```bash
sudo apt update && sudo apt install -y python3 python3-pip git curl

git clone https://github.com/ammar517/SQL_VEYAT.git
cd SQL_VEYAT

pip3 install -r requirements.txt

cp .env.example .env && nano .env

bash SQL_VEYAT_5.6.7
```

### Windows

```bat
git clone https://github.com/ammar517/SQL_VEYAT.git
cd SQL_VEYAT

python -m pip install -r requirements.txt

copy .env.example .env
notepad .env
:: ADMIN_SIFRE=...

python SQL_VEYAT.py
```

> Windows'ta `python`/`py` kullanın (`python3` yok). `nmap`/`sqlmap` PATH'te yoksa
> ilgili modüller atlanır, ana program çalışmaya devam eder.

### Sadece Python ile çalıştırma

Launcher'a gerek yok — `.env` dosyasını yükledikten sonra doğrudan çalıştırabilirsiniz:

```bash
set -a; . ./.env; set +a
python3 SQL_VEYAT.py
```

---

## Kullanım

### İlk Çalıştırma

```bash
git pull            # her zaman en son sürümü çek
bash SQL_VEYAT_5.6.7
```

> `bash SQL_VEYAT_5.6.7` kullanın. `python3 SQL_VEYAT_5.6.7` yazarsanız `SyntaxError` alırsınız
> (launcher bir bash scriptidir). Windows'ta launcher yerine `python SQL_VEYAT.py` kullanın.

### Uzak Erişim Oturumu

```bash
bash SQL_VEYAT_5.6.7 -r session_xxx
```

### Güncelleme

```bash
git pull
rm -rf __pycache__/
bash SQL_VEYAT_5.6.7
```

---

## Sık Karşılaşılan Sorunlar

### `SyntaxError: invalid syntax` (SQL_VEYAT_5.6.7)
`SQL_VEYAT_5.6.7` bir bash scriptidir, Python değil.

```bash
chmod +x SQL_VEYAT_5.6.7
bash SQL_VEYAT_5.6.7
```

### `ModuleNotFoundError: No module named 'X'`
Eksik paket var.

```bash
pip install -r requirements.txt
```

### `ADMIN_SIFRE` uyarısı / giriş yapamıyorum
`.env` dosyası yok veya `ADMIN_SIFRE` boş. Fallback şifre **yoktur**.

```bash
cp .env.example .env
nano .env          # ADMIN_SIFRE=guclu_bir_sifre
```

### Sistem eski sürümü açıyor
Eski `__pycache__` kalıntısı olabilir.

```bash
rm -rf __pycache__/
git pull
bash SQL_VEYAT_5.6.7
```

### `Permission denied`
```bash
chmod +x SQL_VEYAT_5.6.7
```

### Windows'ta `python3` bulunamadı
Windows'ta yorumlayıcı adı `python3` değil `python`'dur.

```bat
python SQL_VEYAT.py
```

### Windows'ta `WinError 206` (dosya adı çok uzun)
v2.100.0'da uzun URL yolları ve dosya adları otomatik kırpılır; güncel sürümü çekin.

```bat
git pull
```

### `.enc` / `.aes256.key` dosyaları hâlâ duruyor
v1.600.0'da kaynaklar açıktır; eski sürümden gelen `.enc` dosyaları zararsızdır, silebilirsiniz:

```bash
rm -f *.enc
```

---

## Modüller

| Modül | Açıklama |
|-------|----------|
| `SQL_VEYAT.py` | Ana sistem — birleşik SQL veri keşfi |
| `detayli_kaynak.py` | Detaylı kaynak tarama |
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
| `sifreleme.py` | Dosya şifreleme yardımcıları |
| `db_sifrele.py` | SQLite DB şifreleme |
| `loader.py` | Eski `.enc` loader (uyumluluk) |
| `encrypt_sources.py` | Kaynakları tekrar `.enc` yapmak isteyenler için |

---

## Katkı

Fork'layın, dal açın, PR gönderin. Kaynak açık — düzeltmeler memnuniyetle karşılanır.

---

## Destek

- **Telegram:** [t.me/+CCJ6lpyYEgkxYmRk](https://t.me/+CCJ6lpyYEgkxYmRk)
- **E-posta:** [sql.veyat@gmail.com](mailto:sql.veyat@gmail.com)
- **Geliştirici:** @BY_SADRAZAM
