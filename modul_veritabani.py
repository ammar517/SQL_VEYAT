#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SQL VEYAT v500 — MODULE DATABASE
5 kategori, 38 modül. Her modül bir hedefe karşı çalışır,
kaynak kod + gizli dosyaları + site bilgilerini çalar,
sonucu AI ile analiz eder ve tam rapor üretir.
"""
import os
import re
import time
import json
import socket
import subprocess
import threading
from datetime import datetime

import requests as _req

import config as CFG
import core


# ═══════════════════════════════════════════════════════════════════
# MODÜL VERİTABANI — 5 KATEGORİ / 38 MODÜL
# ═══════════════════════════════════════════════════════════════════
MODUL_VERITABANI = {
    "01. INTELLIGENCE & OSINT": {
        "DOXBİN": "Kişi ve kimlik kayıtlarını indeksler.",
        "OSINT": "Açık kaynaklardan istihbarat toplar.",
        "TELEGRAM INTEL": "Telegram kullanıcı ve kanal bilgilerini inceler.",
        "PHONE INTEL": "Telefon numarası kayıtlarını analiz eder.",
        "DOMAIN INTEL": "Alan adı bilgilerini ve bağlantılarını çıkarır.",
        "IP TRACKER": "IP adresi konum ve ağ bilgilerini analiz eder.",
        "EMAIL INTEL": "E-posta adreslerinin açık kaynak izlerini araştırır.",
        "USERNAME FINDER": "Kullanıcı adlarının platformlar arasındaki izlerini bulur.",
    },
    "02. ATTACK & EXPLOIT": {
        "SQL INJECTION": "SQL açıklarını tespit eder ve veri erişim risklerini inceler.",
        "XSS ENGINE": "Web uygulamalarındaki kod enjeksiyonu açıklarını analiz eder.",
        "DDOS ENGINE": "Trafik yoğunluğu ve hizmet kesintisi senaryolarını yönetir.",
        "BRUTE FORCE LAB": "Parola dayanıklılığını ve deneme saldırısı risklerini değerlendirir.",
        "CSRF ANALYZER": "İstek sahteciliği açıklarını araştırır.",
        "LFI/RFI SCANNER": "Dosya erişim güvenlik açıklarını tespit eder.",
        "SSRF ANALYZER": "Sunucu taraflı istek güvenliğini inceler.",
        "PATH TRAVERSAL": "Dosya yolu güvenlik açıklarını araştırır.",
    },
    "03. DATA INTELLIGENCE": {
        "DATABASE SCANNER": "Veritabanı yapılandırmalarını analiz eder.",
        "DATA LEAK FINDER": "Veri sızıntısı belirtilerini araştırır.",
        "API SCANNER": "API uç noktalarını ve erişim izinlerini inceler.",
        "JSON EXTRACTOR": "JSON verilerini ayrıştırır ve sınıflandırır.",
        "COOKIE ANALYZER": "Çerez güvenliği ve oturum yapılandırmasını inceler.",
        "HASH ANALYZER": "Hash türlerini tanımlar ve güvenliğini değerlendirir.",
        "LOG EXTRACTOR": "Sistem kayıtlarını çıkarır ve analiz eder.",
        "CONFIG AUDITOR": "Yapılandırma dosyalarındaki hassas bilgi risklerini bulur.",
    },
    "04. NETWORK & SYSTEM": {
        "PORT SCANNER": "Açık portları ve servisleri belirler.",
        "NETWORK MAPPER": "Ağ topolojisini çıkarır.",
        "PACKET ANALYZER": "Ağ paketlerini inceler.",
        "FIREWALL ANALYZER": "Güvenlik duvarı kurallarını değerlendirir.",
        "WAF DETECTOR": "Web uygulama güvenlik duvarı yapılandırmasını inceler.",
        "DNS ANALYZER": "DNS kayıtlarını ve yapılandırmalarını araştırır.",
        "SSL INSPECTOR": "SSL/TLS sertifikalarını kontrol eder.",
        "SUBDOMAIN FINDER": "Alan adlarının alt alan adlarını keşfeder.",
    },
    "05. ADVANCED SECURITY": {
        "CVE DATABASE": "Bilinen güvenlik açıklarını listeler.",
        "MALWARE ANALYZER": "Zararlı yazılım davranışlarını inceler.",
        "SESSION ANALYZER": "Oturum yönetimi açıklarını araştırır.",
        "ACCESS CONTROL": "Yetkilendirme hatalarını belirler.",
        "PRIVILEGE AUDITOR": "Yetki yükseltme risklerini değerlendirir.",
        "INCIDENT RESPONSE": "Saldırı izlerini inceler ve olay raporu oluşturur.",
        "VULNERABILITY REPORT": "Tespit edilen açıkları önem derecesine göre raporlar.",
        "SECURITY SCORE": "Hedef sistemin güvenlik durumunu puanlar.",
    },
    # ═══════════════════════════════════════════════════════════════
    # V310 ADVANCED CYBER MODULES
    # ═══════════════════════════════════════════════════════════════
    "06. RAT & REMOTE ACCESS": {
        "REMOTE ACCESS CONTROL": "Uzak cihaz bağlantılarını yönetir; durum, bağlantı geçmişi, erişim izinleri ve oturum bilgilerini tek merkezden görüntüler.",
        "RAT INTELLIGENCE": "RAT (Remote Access Trojan) tehdit ailelerinin çalışma prensiplerini, kalıcılık ve ağ izlerini inceler (HaxRat vb.).",
        "DEVICE MONITORING": "Cihazların CPU, bellek, çalışan servisler, bağlantı geçmişi ve sistem olaylarını izler.",
        "REMOTE FILE MANAGER": "Uzak cihazlarda dosya/klasör listesi, boyut, tür ve değişiklik geçmişini görüntüler.",
    },
    "07. ZERO-DAY & EXPLOIT INTELLIGENCE": {
        "ZERO-DAY INTELLIGENCE": "Çözümlenmemiş açıkları, etkilenen yazılımları, CVE kayıtlarını ve üretici yamalarını sınıflandırır.",
        "ZERO-CLICK RESEARCH": "Kullanıcı etkileşimi olmadan tetiklenen açıkları (Pegasus vb.) ve saldırı yüzeylerini inceler.",
        "EXPLOIT DATABASE": "Bilinen exploit kayıtlarını, etkilenen sürümleri, önem dereceleri ve yamaları toplar.",
        "CVE INTELLIGENCE": "CVE numaraları üzerinden açıkların geçmişini, CVSS puanlarını ve güncellemelerini gösterir.",
    },
    "08. MOBILE INTELLIGENCE": {
        "ANDROID FORENSICS": "Android cihaz sistem kayıtlarını, uygulama izinlerini, kurulum geçmişini ve güvenlik olaylarını inceler.",
        "IOS SECURITY ANALYZER": "iOS güvenlik mimarisini, uygulama izinlerini ve bilinen zafiyetleri değerlendirir.",
        "MOBILE APP ANALYZER": "APK/uygulama paketlerini, izinleri, manifest ve gömülü hassas bilgi risklerini raporlar.",
        "SPYWARE DETECTOR": "Pegasus/HaxRat gibi tehdit aileleriyle ilişkili göstergeleri ve şüpheli davranışları araştırır.",
    },
    "09. DATA & NETWORK OPERATIONS": {
        "DATA LEAK INTELLIGENCE": "Veri sızıntısı kayıtlarını ve ihlal duyurularını araştırır; kaynak, tarih, etkilenen hizmet ve riski raporlar.",
        "NETWORK ATTACK ANALYZER": "Ağ saldırılarının trafik özelliklerini, bağlantı davranışlarını ve firewall kayıtlarını inceler.",
        "DNS INTELLIGENCE": "DNS kayıtlarını, alan adı ilişkilerini, yönlendirme değişikliklerini ve şüpheli davranışları analiz eder.",
        "BOTNET INTELLIGENCE": "Botnet mimarilerini, C2 iletişim modellerini ve yayılma risklerini araştırır.",
    },
    "10. ADVANCED THREAT OPERATIONS": {
        "C2 TRAFFIC ANALYZER": "Command & Control iletişimlerinin ağ göstergelerini, bağlantı sıklığını ve trafik örüntülerini raporlar.",
        "PERSISTENCE DETECTOR": "Kalıcılık sağlayan zararlı yazılım göstergelerini, başlangıç kayıtlarını ve servis değişikliklerini araştırır.",
        "THREAT HUNTING": "Bilinmeyen tehditleri davranış analizi ve IoC eşleştirmeyle avlar.",
        "DETECTION ENGINE": "Çoklu modül bulgularını birleştirerek bütüncül tehdit tespiti yapar.",
    },
    # ═══════════════════════════════════════════════════════════════
    # V310 ADVANCED CYBER MODULE DATABASE — 45 TEHDİT MODÜLÜ
    # ═══════════════════════════════════════════════════════════════
    "11. MALWARE FAMILIES": {
        "SPYWARE": "Gizli gözetim ve kullanıcı faaliyetlerinin izlenmesi.",
        "INFOSTEALER": "Parola, hesap ve hassas bilgi hırsızlığı.",
        "KEYLOGGER": "Klavye girişlerinin kaydedilmesi.",
        "RANSOMWARE": "Dosyaların şifrelenmesi ve fidye saldırıları.",
        "WIPER MALWARE": "Dosyaların ve sistem verilerinin yok edilmesi.",
        "ROOTKIT": "İşletim sisteminde gizlenmeye yönelik zararlı bileşenler.",
        "BACKDOOR": "Gizli erişim mekanizmaları.",
        "BANKING TROJAN": "Finansal hesapları hedefleyen zararlı yazılımlar.",
        "SMS TROJAN": "SMS ve mobil mesajlaşma sistemlerini hedefleyen zararlı yazılımlar.",
        "CLIPBOARD HIJACKER": "Pano verilerinin manipülasyonu.",
        "CRYPTOJACKER": "Cihaz kaynaklarının izinsiz kripto madenciliğinde kullanılması.",
        "FILELESS MALWARE": "Dosya oluşturmadan çalışan zararlı yazılımlar.",
        "DROPPER": "Zararlı bileşenleri sisteme taşıyan yazılımlar.",
        "WORM": "Ağlar üzerinden kendiliğinden yayılabilen zararlı yazılımlar.",
        "BOOTKIT": "İşletim sistemi açılış mekanizmasını hedefleyen tehditler.",
        "WEB SHELL": "Sunucu üzerinde komut çalıştırma erişimi sağlayan zararlı bileşenler.",
        "CRYPTO MALWARE": "Kriptografik kaynakları kötüye kullanan zararlı yazılımlar.",
    },
    "12. ATTACK VECTORS": {
        "PHISHING": "Kimlik bilgilerini hedefleyen oltalama saldırıları.",
        "DNS SPOOFING": "DNS yönlendirme manipülasyonu.",
        "ARP SPOOFING": "Yerel ağ iletişiminin manipülasyonu.",
        "MITM ATTACK": "İki taraf arasındaki iletişime müdahale.",
        "SESSION HIJACKING": "Oturum güvenliğini hedefleyen saldırılar.",
        "CREDENTIAL THEFT": "Kimlik bilgisi hırsızlığı.",
        "EMAIL BOMBER": "E-posta gönderim sistemlerinin kötüye kullanılması.",
        "SUPPLY CHAIN ATTACK": "Yazılım tedarik zincirinin hedef alınması.",
        "DATA EXFILTRATION": "Yetkisiz veri dışarı aktarımı.",
    },
    "13. EXPLOIT & PRIVILEGE": {
        "ZERO-CLICK EXPLOIT": "Kullanıcı etkileşimi gerektirmeyen güvenlik açıkları.",
        "ZERO-DAY EXPLOIT": "Henüz yamalanmamış güvenlik açıklarından yararlanılması.",
        "PRIVILEGE ESCALATION": "Yetki yükseltme saldırıları.",
        "MOBILE EXPLOIT": "Mobil işletim sistemlerindeki güvenlik açıkları.",
        "NETWORK EXPLOIT": "Ağ servislerini hedefleyen güvenlik açıkları.",
    },
    "14. WEB & INJECTION": {
        "SQL INJECTION": "Veritabanı sorgularının manipülasyonu.",
        "XSS": "Web uygulamalarında istemci taraflı kod enjeksiyonu.",
        "SSRF": "Sunucu taraflı istek güvenliği açıkları.",
        "LFI / RFI": "Dosya erişim ve dahil etme açıkları.",
        "BRUTE FORCE": "Parola güvenliğini hedefleyen deneme saldırıları.",
    },
    "15. MOBILE & C2 OPERATIONS": {
        "MOBILE SPYWARE": "Mobil cihazlara yönelik casus yazılım tehditleri.",
        "MOBILE BANKER": "Mobil finansal bilgileri hedefleyen zararlı yazılımlar.",
        "C2 – COMMAND & CONTROL": "Zararlı yazılım komuta ve kontrol altyapısı.",
        "PERSISTENCE": "Sistemde kalıcılık sağlamaya yönelik mekanizmalar.",
        "EVASION": "Güvenlik ve tespit mekanizmalarından kaçınma teknikleri.",
    },
}

KATEGORILER = list(MODUL_VERITABANI.keys())
TOPLAM_MODUL = sum(len(v) for v in MODUL_VERITABANI.values())


# ═══════════════════════════════════════════════════════════════════
# YARDIMCI: HİT TABANLI ANALİZ (her modül kendi imzalarını arar)
# ═══════════════════════════════════════════════════════════════════
# Her modül için: (arama deseni, önem, açıklama)
MODUL_IMZALAR = {
    "SQL INJECTION": [
        (r"(?i)(sqlstate|mysql_fetch|sqlsrv|ORA-\d{5}|PostgreSQL.*ERROR|SQLite.*error)", "YÜKSEK", "SQL hata mesajı sızıntısı"),
        (r"(?i)(union\s+select|information_schema|sleep\(|benchmark\(|pg_sleep)", "KRİTİK", "SQL injection payload izi"),
        (r"(?i)(db_password|db_pass|database_password|db_user|db_host)", "YÜKSEK", "DB kimlik bilgisi"),
        (r"(?i)(mysqli_|PDOStatement|->query\(|execute\()", "ORTA", "DB sorgu kodu"),
        (r"(?i)(db_password|database.*error|sql.*injection)", "YÜKSEK", "SQLi izi"),
    ],
    "XSS ENGINE": [
        (r"(?i)(<script|onerror=|onload=|javascript:|document\.cookie|eval\()", "YÜKSEK", "XSS payload / DOM izi"),
        (r"(?i)(innerHTML|outerHTML|insertAdjacentHTML|document\.write)", "ORTA", "DOM manipülasyonu"),
        (r"(?i)(content-security-policy|xss-protection)", "DÜŞÜK", "XSS koruma başlığı"),
    ],
    "LFI/RFI SCANNER": [
        (r"(?i)(\.\./|\.\.\\|%2e%2e%2f|/etc/passwd|/etc/shadow|win\.ini|boot\.ini)", "KRİTİK", "Path traversal / LFI izi"),
        (r"(?i)(file_get_contents|fopen\(|include\(|require\(|readfile\()", "YÜKSEK", "Dosya erişim fonksiyonu"),
        (r"(?i)(http://|https://|ftp://).*(include|file|page|doc)", "YÜKSEK", "RFI (uzak dosya) izi"),
    ],
    "PATH TRAVERSAL": [
        (r"(\.\./|\.\.\\|%2e%2e|%252e%252e|\.\.%2f)", "KRİTİK", "Path traversal deseni"),
        (r"(?i)(/etc/passwd|/etc/shadow|C:\\windows|win\.ini)", "KRİTİK", "Sistem dosyası erişimi"),
    ],
    "CSRF ANALYZER": [
        (r"(?i)(csrf|xsrf|_token|authenticity_token)", "ORTA", "CSRF token'ı (koruma var)"),
        (r"(?i)(form.*method=['\"]?post|fetch\(.*/api)", "DÜŞÜK", "POST form (CSRF riski)"),
    ],
    "SSRF ANALYZER": [
        (r"(?i)(169\.254\.169\.254|metadata\.google|127\.0\.0\.1|localhost)", "YÜKSEK", "SSRF / metadata endpoint"),
        (r"(?i)(url=|redirect=|next=|dest=|target=).*(http|//)", "ORTA", "URL parametresi (SSRF riski)"),
    ],
    "BRUTE FORCE LAB": [
        (r"(?i)(/login|/wp-login|/admin|/signin|/auth|/password)", "ORTA", "Login endpoint (brute riski)"),
        (r"(?i)(attempts|rate.?limit|captcha|429)", "DÜŞÜK", "Brute koruması (rate limit/captcha)"),
    ],
    "DDOS ENGINE": [
        (r"(?i)(cloudflare|fastly|akamai|incapsula|imperva)", "DÜŞÜK", "DDoS koruması (CDN/WAF)"),
    ],
    "DATABASE SCANNER": [
        (r"(?i)(mysql|postgres|postgresql|mongodb|sqlite|oracle|mssql|maria)", "ORTA", "Veritabanı türü"),
        (r"(?i)(db_|database_|dsn=|jdbc:|mongodb://|postgres://)", "YÜKSEK", "DB bağlantı dizesi"),
    ],
    "DATA LEAK FINDER": [
        (r"(?i)(\b\d{11}\b|\b\d{3}-\d{2}-\d{4}\b)", "YÜKSEK", "TCKN / SSN benzeri numara"),
        (r"(?i)([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", "ORTA", "E-posta sızıntısı"),
        (r"(?i)(\b\d{13,19}\b)", "ORTA", "Kart numarası"),
        (r"(?i)(api[_-]?key|secret|token|passwd|credential)", "YÜKSEK", "Gizli bilgi anahtarı"),
    ],
    "API SCANNER": [
        (r"(?i)(/api/v\d|/api/|swagger|openapi|/graphql)", "ORTA", "API endpoint"),
        (r"(?i)(authorization|bearer|api-key|x-api-key)", "YÜKSEK", "API auth başlığı"),
    ],
    "JSON EXTRACTOR": [
        (r"(\{\s*\"[^\"]+\"\s*:\s*[^}]+\})", "DÜŞÜK", "JSON nesne"),
        (r"(?i)(\"(id|name|email|phone|address|token)\"\s*:)", "ORTA", "JSON hassas alan"),
    ],
    "COOKIE ANALYZER": [
        (r"(?i)(set-cookie|sessionid|jsessionid|phpsessid|csrf)", "ORTA", "Oturum çerezi"),
        (r"(?i)(secure|httponly|samesite)", "DÜŞÜK", "Çerez güvenlik bayrağı"),
    ],
    "HASH ANALYZER": [
        (r"\b[a-f0-9]{32}\b", "ORTA", "MD5 hash"),
        (r"\b[a-f0-9]{40}\b", "ORTA", "SHA1 hash"),
        (r"\b[a-f0-9]{64}\b", "ORTA", "SHA256 hash"),
        (r"\$2[aby]\$\d{2}\$", "YÜKSEK", "bcrypt hash"),
    ],
    "LOG EXTRACTOR": [
        (r"(?i)(\[\d{4}-\d{2}-\d{2}|access\.log|error\.log)", "DÜŞÜK", "Log satırı"),
        (r"(?i)(GET|POST) .+ HTTP/\d\.\d\s+\d{3}", "ORTA", "HTTP istek logu"),
    ],
    "CONFIG AUDITOR": [
        (r"(?i)(\.env|wp-config|config\.php|settings\.py|\.yaml|\.yml)", "YÜKSEK", "Config dosyası"),
        (r"(?i)(DEBUG\s*=\s*True|debug\s*:\s*true)", "YÜKSEK", "Debug modu açık"),
        (r"(?i)(secret_key|SECRET_KEY|app_key|private_key)", "KRİTİK", "Gizli anahtar config"),
    ],
    "PORT SCANNER": [
        (r"(?i)(open port|port \d+|listening)", "ORTA", "Port bilgisi"),
    ],
    "WAF DETECTOR": [
        (r"(?i)(server:\s*(cloudflare|nginx|apache)|x-powered-by|cf-ray|__cf_bm)", "DÜŞÜK", "WAF/CDN tespiti"),
    ],
    "DNS ANALYZER": [
        (r"(?i)(ns\s+\w+|dns|mail\s+\w+|mx\s+\d+)", "DÜŞÜK", "DNS kayıt deseni"),
    ],
    "SSL INSPECTOR": [
        (r"(?i)(ssl|tls|certificate|issuer|subject|expires)", "DÜŞÜK", "SSL/TLS bilgi deseni"),
    ],
    "SUBDOMAIN FINDER": [
        (r"(?i)([a-z0-9-]+\.[a-z0-9-]+\.[a-z]{2,})", "DÜŞÜK", "Subdomain deseni"),
    ],
    "CVE DATABASE": [
        (r"\bCVE-\d{4}-\d{4,7}\b", "KRİTİK", "Bilinen CVE"),
        (r"(?i)(vulnerability|exploit|cve-)", "ORTA", "Zafiyet referansı"),
    ],
    "MALWARE ANALYZER": [
        (r"(?i)(eval\(|atob\(|base64|ob_start|gzinflate|str_rot13)", "YÜKSEK", "Obfuscated JS/PHP (malware izi)"),
        (r"(?i)(document\.cookie|localStorage|navigator\.userAgent)", "ORTA", "Malware veri toplama"),
    ],
    "SESSION ANALYZER": [
        (r"(?i)(session|token|jwt|bearer|refresh)", "ORTA", "Oturum yönetimi"),
        (r"(?i)(sessionid|jsessionid|remember_me)", "YÜKSEK", "Oturum çerezi sızıntısı"),
    ],
    "ACCESS CONTROL": [
        (r"(?i)(403|401|forbidden|unauthorized|permission denied)", "ORTA", "Yetkilendirme hatası"),
        (r"(?i)(/admin|/internal|/debug|/console)", "YÜKSEK", "Gizli admin erişimi"),
    ],
    "PRIVILEGE AUDITOR": [
        (r"(?i)(role|permission|admin|superuser|root)", "ORTA", "Yetki seviyesi"),
        (r"(?i)(id=1|user_id=1|admin)", "YÜKSEK", "IDOR / yetki yükseltme riski"),
    ],
    "INCIDENT RESPONSE": [
        (r"(?i)(attack|intrusion|breach|exploit|payload)", "ORTA", "Saldırı izi"),
    ],
    "VULNERABILITY REPORT": [
        (r"(?i)(vulnerab|zafiyet|cve-|exploit)", "ORTA", "Zafiyet deseni"),
    ],
    "SECURITY SCORE": [
        (r"(?i)(content-security-policy|x-frame-options|x-content-type-options|strict-transport)", "DÜŞÜK", "Güvenlik başlığı (pozitif)"),
    ],
    "DOXBİN": [
        (r"(?i)(\b\d{11}\b|tckn|national.?id|identity)", "YÜKSEK", "Kimlik no"),
        (r"(?i)([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", "ORTA", "E-posta"),
    ],
    "OSINT": [
        (r"(?i)(about|contact|team|company|address|phone)", "DÜŞÜK", "Hakkında/bilgi sayfası"),
    ],
    "TELEGRAM INTEL": [
        (r"(?i)(t\.me/|telegram|tg://)", "ORTA", "Telegram izi"),
    ],
    "PHONE INTEL": [
        (r"(?i)(\+90|\b05\d{9}\b|\b\d{10}\b)", "ORTA", "Telefon numarası"),
    ],
    "DOMAIN INTEL": [
        (r"(?i)(www\.|@BY|server:|x-powered-by)", "DÜŞÜK", "Domain/sunucu bilgisi"),
    ],
    "IP TRACKER": [
        (r"(\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b)", "DÜŞÜK", "IP adresi"),
    ],
    "EMAIL INTEL": [
        (r"(?i)([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", "ORTA", "E-posta izi"),
    ],
    "USERNAME FINDER": [
        (r"(?i)(/user/|/profile/|username=|@[\w]+)", "ORTA", "Kullanıcı adı izi"),
    ],
    "NETWORK MAPPER": [
        (r"(?i)(\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/\d{1,2}\b|subnet|gateway)", "DÜŞÜK", "Ağ/topoloji deseni"),
    ],
    "PACKET ANALYZER": [
        (r"(?i)(tcp|udp|icmp|packet|syn|ack)", "DÜŞÜK", "Paket deseni"),
    ],
    "FIREWALL ANALYZER": [
        (r"(?i)(iptables|firewall|allow|deny|drop|ufw)", "DÜŞÜK", "Firewall kuralı"),
    ],
    # ═══════════════════════════════════════════════════════════════
    # V310 ADVANCED CYBER MODULES — İMZALAR
    # ═══════════════════════════════════════════════════════════════
    "REMOTE ACCESS CONTROL": [
        (r"(?i)(session|token|bearer|jwt|refresh|auth)", "ORTA", "Uzak erişim oturum izi"),
        (r"(?i)(/admin|/panel|/console|/remote)", "YÜKSEK", "Uzak yönetim paneli"),
        (r"(?i)(websocket|wss?://|socket\.io)", "ORTA", "Gerçek zamanlı bağlantı"),
    ],
    "RAT INTELLIGENCE": [
        (r"(?i)(haxrat|rat|backdoor|keylog|screenshot|remote.?access)", "YÜKSEK", "RAT tehdit ailesi izi"),
        (r"(?i)(persist|autorun|startup|registry|launchd|crontab)", "YÜKSEK", "Kalıcılık göstergesi"),
        (r"(?i)(beacon|check.?in|c2|command.?and.?control)", "KRİTİK", "RAT C2 davranışı"),
    ],
    "DEVICE MONITORING": [
        (r"(?i)(cpu|memory|ram|process|service|uptime)", "DÜŞÜK", "Cihaz izleme deseni"),
        (r"(?i)(/proc/|systemctl|ps\s|top\s)", "ORTA", "Sistem olayı izi"),
    ],
    "REMOTE FILE MANAGER": [
        (r"(?i)(/upload|/download|/files|/storage|file_manager)", "ORTA", "Dosya yönetimi endpoint"),
        (r"(?i)(multipart/form-data|file_get_contents|fopen)", "ORTA", "Dosya erişim izi"),
    ],
    "ZERO-DAY INTELLIGENCE": [
        (r"\bCVE-\d{4}-\d{4,7}\b", "KRİTİK", "CVE / zero-day kaydı"),
        (r"(?i)(zero.?day|unpatched|0day|exploit)", "YÜKSEK", "Zero-day referansı"),
        (r"(?i)(advisory|patch|vulnerability|bulletin)", "ORTA", "Güvenlik duyurusu"),
    ],
    "ZERO-CLICK RESEARCH": [
        (r"(?i)(pegasus|zero.?click|exploit.?kit|message.?app|media.?engine)", "KRİTİK", "Zero-click / casus yazılım"),
        (r"(?i)(imageio|libheif|libtiff|safari|whatsapp|signal)", "YÜKSEK", "Saldırı yüzeyi bileşeni"),
    ],
    "EXPLOIT DATABASE": [
        (r"\bCVE-\d{4}-\d{4,7}\b", "KRİTİK", "Exploit/CVE kaydı"),
        (r"(?i)(exploit|poc|metasploit|msf|payload)", "YÜKSEK", "Exploit deseni"),
        (r"(?i)(cvss|severity|critical|high)", "ORTA", "Önem derecesi"),
    ],
    "CVE INTELLIGENCE": [
        (r"\bCVE-\d{4}-\d{4,7}\b", "KRİTİK", "CVE numarası"),
        (r"(?i)(cvss|cwe-\d+|affected|mitigation)", "ORTA", "CVE detay alanı"),
    ],
    "ANDROID FORENSICS": [
        (r"(?i)(android|apk|manifest|permission|package\.name)", "ORTA", "Android adli izi"),
        (r"(?i)(/data/data/|shared_prefs|/sdcard|logcat)", "YÜKSEK", "Android veri yolu"),
        (r"(?i)(uses-permission|android:exported)", "ORTA", "APK manifest izi"),
    ],
    "IOS SECURITY ANALYZER": [
        (r"(?i)(ios|ipa|plist|sandbox|keychain)", "ORTA", "iOS güvenlik deseni"),
        (r"(?i)(entitlements|code.?signature|jailbreak)", "YÜKSEK", "iOS güvenlik yapılandırması"),
    ],
    "MOBILE APP ANALYZER": [
        (r"(?i)(androidmanifest|uses-permission|<activity|<service|<receiver)", "YÜKSEK", "APK manifest bileşeni"),
        (r"(?i)(hardcoded|api_key|secret|password\s*=)", "KRİTİK", "Gömülü hassas bilgi"),
        (r"(?i)(debuggable|allowsBackup|exported)", "ORTA", "APK güvenlik bayrağı"),
    ],
    "SPYWARE DETECTOR": [
        (r"(?i)(pegasus|haxrat|spyware|stalkerware|casus)", "KRİTİK", "Casus yazılım ailesi"),
        (r"(?i)(unknown.?app|suspicious|unusual.?connection)", "YÜKSEK", "Şüpheli uygulama davranışı"),
    ],
    "DATA LEAK INTELLIGENCE": [
        (r"(?i)(breach|leak|data.?exposure|ihlal|sızıntı)", "YÜKSEK", "Veri sızıntısı deseni"),
        (r"(?i)(\b\d{11}\b|[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}|\b\d{13,19}\b)", "YÜKSEK", "Sızan PII/TCN/kart"),
    ],
    "NETWORK ATTACK ANALYZER": [
        (r"(?i)(ddos|syn.?flood|amplification|traffic.?spike)", "YÜKSEK", "Ağ saldırısı deseni"),
        (r"(?i)(blocked|dropped|attack|intrusion)", "ORTA", "Firewall saldırı kaydı"),
    ],
    "DNS INTELLIGENCE": [
        (r"(?i)(ns\s+\w+|mx\s+\d+|cname|txt\s+|dnssec)", "ORTA", "DNS kayıt deseni"),
        (r"(?i)(subdomain|wildcard|redirect|c2\.|beacon\.)", "YÜKSEK", "Şüpheli DNS davranışı"),
    ],
    "BOTNET INTELLIGENCE": [
        (r"(?i)(botnet|bot|zombie|ddos.?network)", "YÜKSEK", "Botnet deseni"),
        (r"(?i)(c2|command.?and.?control|beacon|callback)", "KRİTİK", "Botnet C2 modeli"),
    ],
    "C2 TRAFFIC ANALYZER": [
        (r"(?i)(beacon|check.?in|c2|long.?polling|dns.?tunnel)", "KRİTİK", "C2 trafik deseni"),
        (r"(?i)(repeated.?request|periodic|interval)", "ORTA", "Şüpheli bağlantı sıklığı"),
    ],
    "PERSISTENCE DETECTOR": [
        (r"(?i)(autorun|startup|launchd|crontab|registry|scheduled.?task|init\.d)", "KRİTİK", "Kalıcılık mekanizması"),
        (r"(?i)(new.?service|service.?added|daemon|background.?process)", "YÜKSEK", "Şüpheli servis değişikliği"),
    ],
    "THREAT HUNTING": [
        (r"(?i)(ioc|indicator|threat|anomaly|behavioral)", "ORTA", "Tehdit avı deseni"),
        (r"(?i)(unusual|anomalous|deviation|outlier)", "ORTA", "Anomali göstergesi"),
    ],
    "DETECTION ENGINE": [
        (r"(?i)(detection|alert|signature|rule|correlation)", "ORTA", "Tespit motoru deseni"),
        (r"(?i)(critical|high|severity|escalat)", "YÜKSEK", "Tespit önem derecesi"),
    ],
    # ═══════════════════════════════════════════════════════════════
    # 45 TEHDİT MODÜLÜ — İMZALAR
    # ═══════════════════════════════════════════════════════════════
    "SPYWARE": [
        (r"(?i)(spyware|stalkerware|pegasus|gizli.?gözetim|screenshot|keylog)", "KRİTİK", "Casus yazılım izi"),
        (r"(?i)(navigator\.|getUserMedia|geolocation|clipboard)", "ORTA", "Gözetim API kullanımı"),
    ],
    "INFOSTEALER": [
        (r"(?i)(infostealer|password.?steal|credential.?harvest|formgrab)", "KRİTİK", "Bilgi hırsızı izi"),
        (r"(?i)(document\.cookie|localStorage|input\[type=password\])", "YÜKSEK", "Parola/hesap toplama"),
    ],
    "KEYLOGGER": [
        (r"(?i)(keylog|keydown|keypress|onkeyup|keyboard.?event)", "KRİTİK", "Klavye kaydedici izi"),
        (r"(?i)(addEventLister.*key|document\.onkey)", "YÜKSEK", "Klavye olayı dinleme"),
    ],
    "RANSOMWARE": [
        (r"(?i)(ransom|\.locked|\.encrypted|\.crypt|bitcoin.?address|fidye)", "KRİTİK", "Fidye yazılımı izi"),
        (r"(?i)(RCPT?A\.txt|README.*decrypt|payment.?instruction)", "YÜKSEK", "Fidye notu"),
    ],
    "WIPER MALWARE": [
        (r"(?i)(wiper|shred|dd\s+if=|diskpart|clean.?all)", "KRİTİK", "Silici yazılım izi"),
        (r"(?i)(rm\s+-rf|del\s+/f|format\s+c:)", "YÜKSEK", "Veri yok etme komutu"),
    ],
    "ROOTKIT": [
        (r"(?i)(rootkit|ldpreload|drvfs|kernel.?module|syscall.?hook)", "KRİTİK", "Rootkit izi"),
        (r"(?i)(/dev/mem|/proc/kallsyms|insmod|lsmod)", "YÜKSEK", "Çekirdek gizlenme"),
    ],
    "BACKDOOR": [
        (r"(?i)(backdoor|reverse.?shell|nc\s+-e|/dev/tcp|bash\s+-i)", "KRİTİK", "Gizli erişim izi"),
        (r"(?i)(cron|at\s+now|/etc/rc|startup)", "YÜKSEK", "Backdoor kalıcılık"),
    ],
    "BANKING TROJAN": [
        (r"(?i)(banking|trojan.?banker|emotet|trickbot|danebot)", "KRİTİK", "Banka trojanı izi"),
        (r"(?i)(iban|swift|bic|account.?number|wire.?transfer)", "YÜKSEK", "Finansal veri"),
    ],
    "SMS TROJAN": [
        (r"(?i)(sms|telephony|gsm|sim|readSms|sendTextMessage)", "YÜKSEK", "SMS trojanı izi"),
        (r"(?i)(content:///sms|telephony\.intent)", "YÜKSEK", "SMS erişim URI"),
    ],
    "CLIPBOARD HIJACKER": [
        (r"(?i)(clipboard|navigator\.clipboard|onpaste|pasteboard)", "YÜKSEK", "Pano manipülasyonu izi"),
        (r"(?i)(replace.*clipboard|crypto.?address.*replace)", "KRİTİK", "Pano hırsızlığı (crypto)"),
    ],
    "CRYPTOJACKER": [
        (r"(?i)(cryptonight|monero|coinhive|stratum://|web.?miner)", "KRİTİK", "Kripto madencisi izi"),
        (r"(?i)(worker.*hash|sha256.*mine|difficulty)", "YÜKSEK", "Madencilik kodu"),
    ],
    "FILELESS MALWARE": [
        (r"(?i)(fileless|powershell|vbscript|wmi|in.?memory)", "KRİTİK", "Dosyasız malware izi"),
        (r"(?i)(iex\s*\(|invoke-expression|base64.*decode)", "YÜKSEK", "Bellek içi kod"),
    ],
    "DROPPER": [
        (r"(?i)(dropper|payload|stage2|second.?stage)", "KRİTİK", "Dropper izi"),
        (r"(?i)(write.*file.*temp|download.*execute)", "YÜKSEK", "Bileşen taşıma"),
    ],
    "WORM": [
        (r"(?i)(worm|self.?replicat|propagat|spread.*network)", "KRİTİK", "Solucan izi"),
        (r"(?i)(smb.*share|usb.*mount|autorun)", "YÜKSEK", "Yayılma mekanizması"),
    ],
    "BOOTKIT": [
        (r"(?i)(bootkit|boot.?sector|mbr|firmware.?infect|uefi)", "KRİTİK", "Bootkit izi"),
        (r"(?i)(/dev/sda|boot.?loader|grub|efi)", "YÜKSEK", "Açılış hedefi"),
    ],
    "WEB SHELL": [
        (r"(?i)(c99|r57|ws\.php|shell\.php|eval\(\$_(POST|GET))", "KRİTİK", "Web shell izi"),
        (r"(?i)(system\(\$_|exec\(\$_|passthru\(\$_)", "KRİTİK", "Komut çalıştırma"),
    ],
    "CRYPTO MALWARE": [
        (r"(?i)(crypto.?malware|aes.?encrypt|rsa.?key|cipher)", "YÜKSEK", "Kripto malware izi"),
        (r"(?i)(key.?exchange|cipher.?suite|iv\s*=)", "ORTA", "Kriptografik işlemler"),
    ],
    "PHISHING": [
        (r"(?i)(phish|login\.page|fake.?login|credential.?form)", "KRİTİK", "Oltalama izi"),
        (r"(?i)(action=.*/login|type=password.*submit)", "YÜKSEK", "Kimlik formu"),
    ],
    "DNS SPOOFING": [
        (r"(?i)(dns.?spoof|dns.?cache.?poison|dns.?hijack)", "KRİTİK", "DNS sahteciliği izi"),
        (r"(?i)(ns\s+\d|dns.?record.*tamper)", "YÜKSEK", "DNS manipülasyonu"),
    ],
    "ARP SPOOFING": [
        (r"(?i)(arp.?spoof|arp.?poison|arp.?cache)", "KRİTİK", "ARP sahteciliği izi"),
        (r"(?i)(mac\s+address.*spoof|llc.*frame)", "YÜKSEK", "ARP manipülasyonu"),
    ],
    "MITM ATTACK": [
        (r"(?i)(man.?in.?the.?middle|mitm|proxy.*inject|sslstrip)", "KRİTİK", "MITM izi"),
        (r"(?i)(intercept|relay.*attack|transparent.?proxy)", "YÜKSEK", "İletişim müdahalesi"),
    ],
    "SESSION HIJACKING": [
        (r"(?i)(session.?hijack|session.?fixation|token.?theft)", "KRİTİK", "Oturum hırsızlığı izi"),
        (r"(?i)(jsessionid|sessionid.*steal|cookie.?theft)", "YÜKSEK", "Oturum çerezi hırsızlığı"),
    ],
    "CREDENTIAL THEFT": [
        (r"(?i)(credential.?theft|password.?spray|pass.?hash|ntlm)", "KRİTİK", "Kimlik hırsızlığı izi"),
        (r"(?i)(username.*password.*steal|auth.*bypass)", "YÜKSEK", "Kimlik toplama"),
    ],
    "EMAIL BOMBER": [
        (r"(?i)(email.?bomber|mail.?flood|spam.?bot|smtp.*flood)", "YÜKSEK", "E-posta bombardımanı izi"),
        (r"(?i)(smtp.*send|mail.*flood|bulk.?email)", "ORTA", "E-posta gönderim kötüye kullanımı"),
    ],
    "SUPPLY CHAIN ATTACK": [
        (r"(?i)(supply.?chain|dependency.?confusion|typosquat|npm.?inject)", "KRİTİK", "Tedarik zinciri izi"),
        (r"(?i)(package.*inject|vendor.*backdoor|third.?party.*malware)", "YÜKSEK", "Bağımlılık zafiyeti"),
    ],
    "DATA EXFILTRATION": [
        (r"(?i)(exfil|data.?theft|outbound.*sensitive|tunnel.*data)", "KRİTİK", "Veri dışa aktarım izi"),
        (r"(?i)(base64.*upload|dns.*tunnel|steganograph)", "YÜKSEK", "Gizli veri aktarımı"),
    ],
    "ZERO-CLICK EXPLOIT": [
        (r"(?i)(zero.?click|0day.?click|exploit.*no.?interaction)", "KRİTİK", "Zero-click izi"),
        (r"(?i)(pegasus.*exploit|message.?app.*0day|media.*engine.*vuln)", "KRİTİK", "Zero-click casus yazılım"),
    ],
    "ZERO-DAY EXPLOIT": [
        (r"\bCVE-\d{4}-\d{4,7}\b", "KRİTİK", "Zero-day CVE"),
        (r"(?i)(unpatched|0day|zero.?day.?exploit|poc)", "KRİTİK", "Zero-day exploit"),
    ],
    "PRIVILEGE ESCALATION": [
        (r"(?i)(priv.?esc|uid=0|sudo.*suid|setuid|capsh)", "KRİTİK", "Yetki yükseltme izi"),
        (r"(?i)(suid.*root|kernel.*exploit|dirty.?cow)", "KRİTİK", "Yetki yükseltme exploit"),
    ],
    "MOBILE EXPLOIT": [
        (r"(?i)(mobile.?exploit|android.*0day|ios.*exploit|jailbreak.*exploit)", "KRİTİK", "Mobil exploit izi"),
        (r"(?i)(apk.*inject|ipa.*tamper|framework.*exploit)", "YÜKSEK", "Mobil OS zafiyeti"),
    ],
    "NETWORK EXPLOIT": [
        (r"(?i)(network.?exploit|service.*exploit|port.*exploit)", "KRİTİK", "Ağ exploit izi"),
        (r"(?i)(msf.*exploit|metasploit.*network|nmap.*exploit)", "YÜKSEK", "Ağ servis exploit"),
    ],
    # V2.100.0-FIX: "SQL INJECTION" burada ikinci kez tanımlanıyordu ve
    # yukarıdaki 4 imzayı eziyordu. Tekrar tanım kaldırıldı; eksik imza
    # yukarıdaki birleşik bloğa eklendi.
    "XSS": [
        (r"(?i)(<script|onerror=|javascript:|document\.cookie|eval\()", "KRİTİK", "XSS payload"),
        (r"(?i)(innerHTML|document\.write|insertAdjacentHTML)", "YÜKSEK", "DOM XSS"),
    ],
    "SSRF": [
        (r"(?i)(169\.254\.169\.254|metadata\.google|localhost.*redirect)", "KRİTİK", "SSRF izi"),
        (r"(?i)(url=.*http|redirect=.*internal)", "YÜKSEK", "SSRF riski"),
    ],
    "LFI / RFI": [
        (r"(\.\./|\.\.\\|%2e%2e%2f|/etc/passwd|/etc/shadow)", "KRİTİK", "LFI/RFI izi"),
        (r"(?i)(file_get_contents|include.*http|require.*url)", "YÜKSEK", "Dosya erişim açığı"),
    ],
    "BRUTE FORCE": [
        (r"(?i)(brute.?force|password.?spray|credential.?stuffing|hydra)", "KRİTİK", "Brute force izi"),
        (r"(?i)(/login|/wp-login|/admin.*attempts)", "ORTA", "Login hedefi"),
    ],
    "MOBILE SPYWARE": [
        (r"(?i)(mobile.?spyware|android.*spy|ios.*spy|pegasus.*mobile)", "KRİTİK", "Mobil casus izi"),
        (r"(?i)(sms.*read|contact.*sync|location.*track.*app)", "YÜKSEK", "Mobil gözetim"),
    ],
    "MOBILE BANKER": [
        (r"(?i)(mobile.?banker|sms.*intercept.*bank|iban.*steal.*mobile)", "KRİTİK", "Mobil banka trojanı izi"),
        (r"(?i)(overlay.*login|fake.*bank.*app)", "YÜKSEK", "Mobil finans hırsızlığı"),
    ],
    "C2 – COMMAND & CONTROL": [
        (r"(?i)(c2|command.?and.?control|beacon|check.?in.*server)", "KRİTİK", "C2 altyapısı izi"),
        (r"(?i)(long.?polling|dns.*beacon|covert.*channel)", "YÜKSEK", "C2 iletişim modeli"),
    ],
    "PERSISTENCE": [
        (r"(?i)(autorun|startup|launchd|crontab|registry.*run|init\.d|systemd.*enable)", "KRİTİK", "Kalıcılık mekanizması"),
        (r"(?i)(new.?service|daemon.*add|background.*persist)", "YÜKSEK", "Kalıcılık değişikliği"),
    ],
    "EVASION": [
        (r"(?i)(evasion|obfuscation|packer|anti.?debug|anti.?vm|anti.?sandbox)", "KRİTİK", "Kaçınma tekniği izi"),
        (r"(?i)(xor.*decode|base64.*layer|string.*encrypt)", "YÜKSEK", "Obfuscation"),
    ],
}


def _modul_tara(modul_adi, icerik_metin):
    """Bir modülün imzalarını icerikte tara. [(önem, açıklama, örnek), ...] döndür."""
    bulgular = []
    imzalar = MODUL_IMZALAR.get(modul_adi, [])
    for desen, onem, aciklama in imzalar:
        m = re.search(desen, icerik_metin)
        if m:
            # eşleşmenin etrafından kısa örnek al
            g = m.group(0)
            if len(g) > 60:
                g = g[:60] + "…"
            bulgular.append((onem, aciklama, g))
    return bulgular


# ═══════════════════════════════════════════════════════════════════
# HEDEF VERİ TOPLAMA (kaynak kod + gizli dosya + site bilgisi)
# ═══════════════════════════════════════════════════════════════════
def _hedef_veri_topla(parsed, out_dir, durum=None):
    """Hedeften kaynak kod + gizli dosyaları indir, metin olarak birleştir."""
    import detayli_kaynak as dk

    toplanan = []
    try:
        av = dk.DetayliKaynakCekici(parsed, out_dir, durum=durum)
        # tüm dosyaları indir
        av.tam_tarama()
    except Exception as e:
        if durum:
            durum.log("MOD", f"tarama hatası: {e}")

    # indirilen dosyaları oku
    kod_dir = os.path.join(out_dir, "detay_kaynak")
    if os.path.isdir(kod_dir):
        for root, _, files in os.walk(kod_dir):
            for f in files:
                fp = os.path.join(root, f)
                try:
                    if os.path.getsize(fp) < 500 * 1024:  # 500KB altı
                        with open(fp, "r", encoding="utf-8", errors="ignore") as fh:
                            toplanan.append(fh.read())
                except Exception:
                    pass
    return "\n\n".join(toplanan)


# ═══════════════════════════════════════════════════════════════════
# TEK MODÜL ÇALIŞTIR (hedefe karşı)
# ═══════════════════════════════════════════════════════════════════
def _calistir(modul_adi, parsed, out_dir, durum=None, hedef=None, kategori=None):
    """Tek modülü çalıştır, sonuç dict döndür. İşlem kaydı + süre ölçer."""
    if durum:
        durum.log("MOD", f"{modul_adi} çalışıyor...")
    t0 = time.time()
    icerik = _hedef_veri_topla(parsed, out_dir, durum)
    bulgular = _modul_tara(modul_adi, icerik)
    sure = time.time() - t0
    if durum:
        durum.log("MOD", f"{modul_adi} → {len(bulgular)} bulgu ({sure:.1f}s)")
    # Ayrıntılı işlem kaydı
    if hedef:
        islem_kaydet(hedef, kategori or "", modul_adi, len(bulgular), sure)
    return {
        "modul": modul_adi,
        "bulgu_sayisi": len(bulgular),
        "bulgular": bulgular,
    }


# ═══════════════════════════════════════════════════════════════════
# KATEGORİ ÇALIŞTIR (kategori içindeki tüm modüller)
# ═══════════════════════════════════════════════════════════════════
def _kategori_calistir(kategori, parsed, out_dir, durum=None, hedef=None):
    moduller = MODUL_VERITABANI[kategori]
    sonuclar = []
    for m in moduller:
        sonuclar.append(_calistir(m, parsed, out_dir, durum, hedef=hedef, kategori=kategori))
    return sonuclar


# ═══════════════════════════════════════════════════════════════════
# RAPOR
# ═══════════════════════════════════════════════════════════════════
_ONEM_SIRASI = {"KRİTİK": 0, "YÜKSEK": 1, "ORTA": 2, "DÜŞÜK": 3}


def _rapor_yaz(out_dir, hedef, sonuclar):
    """TXT + JSON rapor üret."""
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    # önem sırasına göre sırala
    tum_bulgular = []
    for s in sonuclar:
        for onem, aciklama, ornek in s["bulgular"]:
            tum_bulgular.append((s["modul"], onem, aciklama, ornek))
    # V2.100.0-FIX: _ONEM_SIRISA yazım hatası → _ONEM_SIRASI
    tum_bulgular.sort(key=lambda x: _ONEM_SIRASI.get(x[1], 9))

    # skor
    skor = 0
    for _, onem, _, _ in tum_bulgular:
        skor += {"KRİTİK": 25, "YÜKSEK": 15, "ORTA": 8, "DÜŞÜK": 3}.get(onem, 0)
    skor = min(100, skor)

    # TXT
    txt_yolu = os.path.join(out_dir, f"v500_rapor_{stamp}.txt")
    with open(txt_yolu, "w", encoding="utf-8") as f:
        f.write("═" * 60 + "\n")
        f.write("SQL VEYAT v500 — MODULE DATABASE RAPORU\n")
        f.write("═" * 60 + "\n")
        f.write(f"Hedef      : {hedef}\n")
        f.write(f"Tarih      : {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n")
        f.write(f"Toplam Bulgu: {len(tum_bulgular)}\n")
        f.write(f"GÜVENLİK SKORU: {skor}/100\n")
        f.write("═" * 60 + "\n\n")
        if tum_bulgular:
            for modul, onem, aciklama, ornek in tum_bulgular:
                f.write(f"[{onem}] {modul}\n")
                f.write(f"    {aciklama}\n")
                f.write(f"    Örnek: {ornek}\n\n")
        else:
            f.write("Bulgu bulunamadı.\n")

    # JSON
    json_yolu = os.path.join(out_dir, f"v500_rapor_{stamp}.json")
    with open(json_yolu, "w", encoding="utf-8") as f:
        json.dump({
            "hedef": hedef,
            "tarih": datetime.now().isoformat(),
            "skor": skor,
            "toplam_bulgu": len(tum_bulgular),
            "bulgular": [
                {"modul": m, "onem": o, "aciklama": a, "ornek": e}
                for m, o, a, e in tum_bulgular
            ],
            "modul_sonuçları": sonuclar,
        }, f, ensure_ascii=False, indent=2)

    # Merkezi raporlama — tüm çalıştırmalar birikir
    merkezi_rapor_guncelle(hedef, skor, len(tum_bulgular), sonuclar)

    return txt_yolu, json_yolu, skor, len(tum_bulgular)


# ═══════════════════════════════════════════════════════════════════
# AI ANALİZ (modül sonuçlarını AI'a sor)
# ═══════════════════════════════════════════════════════════════════
def _ai_analiz(hedef, sonuclar, SQL_VEYAT_modul):
    """Sonuçları AI'a gönder, analiz döndür."""
    ozet = []
    for s in sonuclar:
        if s["bulgular"]:
            ozet.append(f"{s['modul']}: {len(s['bulgular'])} bulgu")
            for onem, aciklama, ornek in s["bulgular"][:3]:
                ozet.append(f"  [{onem}] {aciklama}")
    if not ozet:
        return "Hedefte belirgin bulgu bulunamadı."
    metin = "\n".join(ozet)
    # V2.100.0-FIX: SQL_VEYAT_modul verilmezse ana modülü kendimiz buluruz
    if SQL_VEYAT_modul is None:
        import sys
        SQL_VEYAT_modul = sys.modules.get("SQL_VEYAT") or sys.modules.get("__main__")
    if SQL_VEYAT_modul is None or not hasattr(SQL_VEYAT_modul, "_ai_sor"):
        return "AI çekirdeği bulunamadı (SQL_VEYAT yüklenmemiş)."
    return SQL_VEYAT_modul._ai_sor(
        f"Hedef: {hedef}\n\nMODULE DATABASE tarama sonuçları:\n{metin}\n\n"
        f"Bunları analiz et. Hangi açıklar en kritik? e-devlet/mhrs/eba gibi "
        f"güvenli sitelere karşı hangi modüllerle veri çalınır? Türkçe, kısa ve net.",
        system_prompt="Sen SQL VEYAT v500 MODULE DATABASE uzmanısın. "
                      "Siber güvenlik tarama sonuçlarını analiz et. Her zaman Türkçe yanıtla."
    )


# ═══════════════════════════════════════════════════════════════════
# V310 MİMARİ — İŞLEM KAYDI + MERKEZİ RAPORLAMA + MODÜLER GÜNCELLEME
# ═══════════════════════════════════════════════════════════════════
ISLEM_KAYDI_DOSYA = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".modul_islem_kaydi.jsonl")
MERKEZI_RAPOR_DOSYA = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".modul_merkezi_rapor.json")
SURUM = "v1.800.0"


def islem_kaydet(hedef, kategori, modul, bulgu_sayisi, sure_s):
    """Ayrıntılı işlem kaydı (JSONL) — her modül çalışması loglanır."""
    try:
        with open(ISLEM_KAYDI_DOSYA, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "zaman": datetime.now().isoformat(),
                "sürüm": SURUM,
                "hedef": hedef,
                "kategori": kategori,
                "modul": modul,
                "bulgu_sayisi": bulgu_sayisi,
                "sure_saniye": round(sure_s, 2),
            }, ensure_ascii=False) + "\n")
    except Exception:
        pass


def merkezi_rapor_guncelle(hedef, skor, toplam_bulgu, sonuclar):
    """Merkezi raporlama — tüm çalıştırmalar tek JSON'da birikir."""
    try:
        mevcut = []
        if os.path.exists(MERKEZI_RAPOR_DOSYA):
            with open(MERKEZI_RAPOR_DOSYA, "r", encoding="utf-8") as f:
                mevcut = json.load(f)
        mevcut.append({
            "zaman": datetime.now().isoformat(),
            "hedef": hedef,
            "skor": skor,
            "toplam_bulgu": toplam_bulgu,
            "moduller": {s["modul"]: s["bulgu_sayisi"] for s in sonuclar},
        })
        # son 50 kaydı tut
        mevcut = mevcut[-50:]
        with open(MERKEZI_RAPOR_DOSYA, "w", encoding="utf-8") as f:
            json.dump(mevcut, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def merkezi_rapor_oku():
    """Merkezi raporu oku."""
    try:
        if os.path.exists(MERKEZI_RAPOR_DOSYA):
            with open(MERKEZI_RAPOR_DOSYA, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return []


def surum_bilgisi():
    """Modüler güncelleme altyapısı — sürüm + modül sayacı."""
    return {
        "surum": SURUM,
        "kategori_sayisi": len(KATEGORILER),
        "toplam_modul": TOPLAM_MODUL,
        "kategoriler": {k: len(v) for k, v in MODUL_VERITABANI.items()},
    }
