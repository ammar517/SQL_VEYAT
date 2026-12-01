# -*- coding: utf-8 -*-
"""SQL_VEYAT v303 — Evidence & Risk Engine
Evidence Collector: Bulguları saklar ve sınıflandırır.
Risk Correlation:   Birbiriyle ilişkili bulguları değerlendirir.
CVSS Calculator:    Her açığa CVSS v3.1 tabanlı risk puanı verir.
Change Detection:   Önceki tarama JSON'uyla karşılaştırır.
"""
import json
import os
import time
import hashlib

# ══════════════════════════════════════════════════════════════════
# CVSS v3.1 — Basitleştirilmiş hesaplayıcı
# ══════════════════════════════════════════════════════════════════

CVSS_KATEGORI = {
    # (Attack Vector, Privileges Required, Impact) → temel skor
    "git_acik":          {"av": "N", "pr": "N", "ui": "N", "s": "C", "c": "H", "i": "H", "a": "N"},
    "env_acik":          {"av": "N", "pr": "N", "ui": "N", "s": "U", "c": "H", "i": "H", "a": "N"},
    "sql_dump":          {"av": "N", "pr": "N", "ui": "N", "s": "U", "c": "H", "i": "N", "a": "N"},
    "sqli_zafiyeti":     {"av": "N", "pr": "N", "ui": "N", "s": "C", "c": "H", "i": "H", "a": "H"},
    "php_kaynak":        {"av": "N", "pr": "N", "ui": "N", "s": "U", "c": "H", "i": "N", "a": "N"},
    "admin_panel":       {"av": "N", "pr": "L", "ui": "N", "s": "U", "c": "H", "i": "H", "a": "H"},
    "api_bilgi_sizinti": {"av": "N", "pr": "N", "ui": "N", "s": "U", "c": "L", "i": "N", "a": "N"},
    "backup_dosya":      {"av": "N", "pr": "N", "ui": "N", "s": "U", "c": "H", "i": "N", "a": "N"},
    "genel_bulgu":       {"av": "N", "pr": "N", "ui": "R", "s": "U", "c": "L", "i": "N", "a": "N"},
}

# CVSS v3.1 temel skor tablosu (AV:N PR:N UI:N S:C C:H I:H A:N = 9.3 gibi)
# Basitleştirilmiş katsayılar
_AV  = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.20}
_PR  = {"N": 0.85, "L": 0.62, "H": 0.27}
_UI  = {"N": 0.85, "R": 0.62}
_S_C = {"U": False, "C": True}
_CIA = {"N": 0.00, "L": 0.22, "H": 0.56}


def cvss_hesapla(kategori: str) -> dict:
    """CVSS v3.1 temel skoru hesapla."""
    vec = CVSS_KATEGORI.get(kategori, CVSS_KATEGORI["genel_bulgu"])
    av  = _AV[vec["av"]]
    pr  = _PR[vec["pr"]]
    ui  = _UI[vec["ui"]]
    scope_changed = _S_C[vec["s"]]
    c   = _CIA[vec["c"]]
    i   = _CIA[vec["i"]]
    a   = _CIA[vec["a"]]

    iss = 1 - (1 - c) * (1 - i) * (1 - a)
    if scope_changed:
        impact = 7.52 * (iss - 0.029) - 3.25 * ((iss - 0.02) ** 15)
    else:
        impact = 6.42 * iss

    if impact <= 0:
        temel = 0.0
    else:
        expl = 8.22 * av * pr * ui
        if scope_changed:
            temel = min(10.0, 1.08 * (impact + expl))
        else:
            temel = min(10.0, impact + expl)
        temel = round(temel, 1)

    if temel == 0.0:
        risk = "BİLGİ"
    elif temel < 4.0:
        risk = "DÜŞÜK"
    elif temel < 7.0:
        risk = "ORTA"
    elif temel < 9.0:
        risk = "YÜKSEK"
    else:
        risk = "KRİTİK"

    return {"skor": temel, "risk": risk, "vektor": vec}


# ══════════════════════════════════════════════════════════════════
# Evidence Collector
# ══════════════════════════════════════════════════════════════════

class EvidenceCollector:
    """Tüm bulguları toplar, puanlar ve dışa aktarır."""

    def __init__(self, host: str, out_dir: str):
        self.host    = host
        self.out_dir = out_dir
        self.bulgular: list[dict] = []
        self._sha_goruldu: set = set()

    def ekle(self, yol: str, icerik: bytes, format_: str,
             puan: float, sha256: str, kaynak: str = "tarama"):
        """Yeni bulgu ekle."""
        # SHA-256 duplikat kontrolü
        if sha256 and sha256 in self._sha_goruldu:
            return
        if sha256:
            self._sha_goruldu.add(sha256)

        kategori = self._kategori_belirle(yol, format_, icerik)
        cvss     = cvss_hesapla(kategori)

        bulgu = {
            "id":        len(self.bulgular) + 1,
            "yol":       yol,
            "format":    format_,
            "boyut":     len(icerik),
            "sha256":    sha256,
            "puan":      puan,
            "kategori":  kategori,
            "cvss_skor": cvss["skor"],
            "cvss_risk": cvss["risk"],
            "kaynak":    kaynak,
            "zaman":     time.strftime("%Y-%m-%d %H:%M:%S"),
            "onizleme":  icerik[:200].decode("utf-8", errors="ignore"),
        }
        self.bulgular.append(bulgu)

    def _kategori_belirle(self, yol: str, fmt: str, icerik: bytes) -> str:
        yol_l = yol.lower()
        metin = icerik[:1000].decode("utf-8", errors="ignore").lower()

        if "/.git" in yol_l:
            return "git_acik"
        if ".env" in yol_l or ("env" == fmt and "=" in metin):
            return "env_acik"
        if fmt == "sql" or yol_l.endswith(".sql"):
            return "sql_dump"
        if "sqli" in yol_l or "union select" in metin:
            return "sqli_zafiyeti"
        if fmt == "php":
            return "php_kaynak"
        if any(k in yol_l for k in ["/admin", "/panel", "/phpmyadmin"]):
            return "admin_panel"
        if any(k in yol_l for k in ["swagger", "openapi", "graphql"]):
            return "api_bilgi_sizinti"
        if any(yol_l.endswith(x) for x in [".zip", ".tar.gz", ".bak"]):
            return "backup_dosya"
        return "genel_bulgu"

    # ── Risk korelasyonu ──────────────────────────────────────────
    def risk_korelasyon(self) -> list[dict]:
        """Birden fazla bulgu bir arada daha tehlikeli mi? İlişkilendir."""
        koreler = []
        kategoriler = {b["kategori"] for b in self.bulgular}

        # .git + .env birlikte → tam kaynak + sır kombinasyonu
        if "git_acik" in kategoriler and "env_acik" in kategoriler:
            koreler.append({
                "kombo":   "git_acik + env_acik",
                "aciklama": "Kaynak kod + ortam değişkenleri birlikte sızdı",
                "cvss":    9.8,
                "risk":    "KRİTİK",
            })

        # SQLi + admin panel → tam ele geçirme
        if "sqli_zafiyeti" in kategoriler and "admin_panel" in kategoriler:
            koreler.append({
                "kombo":   "sqli_zafiyeti + admin_panel",
                "aciklama": "SQL enjeksiyonu + yönetici arayüzü = sistem ele geçirme riski",
                "cvss":    10.0,
                "risk":    "KRİTİK",
            })

        # SQL dump + .env → kimlik bilgisi sızıntısı
        if "sql_dump" in kategoriler and "env_acik" in kategoriler:
            koreler.append({
                "kombo":   "sql_dump + env_acik",
                "aciklama": "Veritabanı yedeği + bağlantı bilgileri birlikte erişilebilir",
                "cvss":    9.1,
                "risk":    "KRİTİK",
            })

        return koreler

    def json_kaydet(self) -> str:
        """Tüm bulguları JSON olarak kaydet."""
        fp = os.path.join(self.out_dir, "evidence.json")
        veri = {
            "host":    self.host,
            "zaman":   time.strftime("%Y-%m-%d %H:%M:%S"),
            "toplam":  len(self.bulgular),
            "bulgular": self.bulgular,
            "korelasyon": self.risk_korelasyon(),
        }
        with open(fp, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)
        return fp

    def ozet(self) -> dict:
        kritik = sum(1 for b in self.bulgular if b["cvss_risk"] == "KRİTİK")
        yuksek = sum(1 for b in self.bulgular if b["cvss_risk"] == "YÜKSEK")
        orta   = sum(1 for b in self.bulgular if b["cvss_risk"] == "ORTA")
        dusuk  = sum(1 for b in self.bulgular
                     if b["cvss_risk"] in ("DÜŞÜK", "BİLGİ"))
        return {
            "toplam":  len(self.bulgular),
            "kritik":  kritik,
            "yuksek":  yuksek,
            "orta":    orta,
            "dusuk":   dusuk,
            "max_cvss": max((b["cvss_skor"] for b in self.bulgular), default=0.0),
        }


# ══════════════════════════════════════════════════════════════════
# Change Detection
# ══════════════════════════════════════════════════════════════════

def degisim_tespiti(onceki_json: str, yeni_collector: EvidenceCollector) -> dict:
    """Önceki tarama JSON'uyla yeni taramayı karşılaştır."""
    if not os.path.exists(onceki_json):
        return {"durum": "ilk_tarama", "yeni": [], "kaybolan": [], "degisen": []}

    with open(onceki_json, "r", encoding="utf-8") as f:
        onceki = json.load(f)

    onceki_yollar = {b["yol"]: b for b in onceki.get("bulgular", [])}
    yeni_yollar   = {b["yol"]: b for b in yeni_collector.bulgular}

    yeni     = [y for y in yeni_yollar   if y not in onceki_yollar]
    kaybolan = [y for y in onceki_yollar if y not in yeni_yollar]
    degisen  = [
        y for y in yeni_yollar
        if y in onceki_yollar and
        yeni_yollar[y]["sha256"] != onceki_yollar[y].get("sha256", "")
    ]

    return {
        "durum":    "karsilastirma",
        "yeni":     yeni,
        "kaybolan": kaybolan,
        "degisen":  degisen,
        "ozet":     f"+{len(yeni)} yeni  -{len(kaybolan)} kaybolan  ~{len(degisen)} değişen",
    }
