#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V1.600.0 — ÇOKLU AI KEY YÖNETİMİ
==================================
Her yapay zekayı destekler: CyberNeurova, OpenAI, Anthropic, Gemini,
Groq, DeepSeek, Mistral, Ollama (yerel), ve diğerleri.

Kullanım:
  from ai_keys import AIKeyStore
  store = AIKeyStore()
  store.ekle("cyberneurova", "cn_key_...")
  store.listele()
  store.sil("openai", 0)
  store.aktif_kullan("groq")  → CFG.AI_KEYS'e yazar
"""
import os
import json
import time
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AI_KEYS_FILE = os.path.join(BASE_DIR, ".ai_keys.json")

# Desteklenen AI platformları + varsayılan endpoint/model bilgileri
AI_PLATFORMLARI = {
    "cyberneurova": {
        "ad": "CyberNeurova",
        "env": "CYBERNEUROVA_API_KEY",
        "endpoint": "https://api.cyberneurova.ai/v1/chat/completions",
        "model": "cyberneurova-latest",
        "auth": "bearer",  # Authorization: Bearer <key>
    },
    "openai": {
        "ad": "OpenAI (GPT-4o)",
        "env": "OPENAI_API_KEY",
        "endpoint": "https://api.openai.com/v1/chat/completions",
        "model": "gpt-4o",
        "auth": "bearer",
    },
    "anthropic": {
        "ad": "Anthropic (Claude)",
        "env": "ANTHROPIC_API_KEY",
        "endpoint": "https://api.anthropic.com/v1/messages",
        "model": "claude-sonnet-4-5",
        "auth": "header",  # x-api-key: <key>
    },
    "gemini": {
        "ad": "Google Gemini",
        "env": "GEMINI_API_KEY",
        "endpoint": "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent",
        "model": "gemini-3.8-flash",
        "auth": "query",  # ?key=<key>
    },
    "groq": {
        "ad": "Groq (Llama/Mixtral)",
        "env": "GROQ_API_KEY",
        "endpoint": "https://api.groq.com/openai/v1/chat/completions",
        "model": "openai/gpt-oss-120b",
        "auth": "bearer",
    },
    "deepseek": {
        "ad": "DeepSeek",
        "env": "DEEPSEEK_API_KEY",
        "endpoint": "https://api.deepseek.com/chat/completions",
        "model": "deepseek-chat",
        "auth": "bearer",
    },
    "mistral": {
        "ad": "Mistral AI",
        "env": "MISTRAL_API_KEY",
        "endpoint": "https://api.mistral.ai/v1/chat/completions",
        "model": "mistral-large-latest",
        "auth": "bearer",
    },
    "ollama": {
        "ad": "Ollama (Yerel)",
        "env": "OLLAMA_HOST",
        "endpoint": "http://localhost:11434/api/chat",
        "model": "llama3",
        "auth": "none",  # key opsiyonel (yerel)
    },
    "custom": {
        "ad": "Özel / Diğer",
        "env": "",
        "endpoint": "",
        "model": "",
        "auth": "bearer",
    },
}


class AIKeyStore:
    """Çoklu AI key deposu — .ai_keys.json dosyasında saklanır."""

    def __init__(self, yol=AI_KEYS_FILE):
        self.yol = yol

    # ── OKUMA / YAZMA ──────────────────────────────────────────
    def _yukle(self):
        try:
            if os.path.exists(self.yol):
                with open(self.yol, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception:
            pass
        return {"anahtarlar": {}}

    def _kaydet(self, veri):
        tmp = self.yol + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(veri, f, indent=2, ensure_ascii=False)
        os.replace(tmp, self.yol)

    # ── CRUD ───────────────────────────────────────────────────
    def ekle(self, platform, anahtar, model=None, endpoint=None):
        """Yeni AI key ekle. platform: AI_PLATFORMLARI anahtarı."""
        if platform not in AI_PLATFORMLARI:
            return False, f"Bilinmeyen platform: {platform}"
        veri = self._yukle()
        if platform not in veri["anahtarlar"]:
            veri["anahtarlar"][platform] = []
        kayit = {
            "anahtar": anahtar,
            "model": model or AI_PLATFORMLARI[platform]["model"],
            "endpoint": endpoint or AI_PLATFORMLARI[platform]["endpoint"],
            "eklenme": datetime.now().isoformat(),
        }
        veri["anahtarlar"][platform].append(kayit)
        self._kaydet(veri)
        return True, f"✔ {AI_PLATFORMLARI[platform]['ad']} key eklendi (toplam {len(veri['anahtarlar'][platform])})"

    def sil(self, platform, indeks=0):
        """Belirli indeksteki key'i sil."""
        veri = self._yukle()
        if platform in veri["anahtarlar"] and 0 <= indeks < len(veri["anahtarlar"][platform]):
            silinen = veri["anahtarlar"][platform].pop(indeks)
            self._kaydet(veri)
            return True, f"✔ Key silindi: {silinen['anahtar'][:8]}..."
        return False, "Key bulunamadı"

    def listele(self):
        """Tüm key'leri listele → [(platform, indeks, anahtar, model, tarih)]"""
        veri = self._yukle()
        sonuc = []
        for platform, kayitlar in veri["anahtarlar"].items():
            for i, k in enumerate(kayitlar):
                sonuc.append((platform, i, k.get("anahtar", ""),
                              k.get("model", ""), k.get("eklenme", "")))
        return sonuc

    def say(self, platform=None):
        """Key sayısı (platform bazlı veya toplam)."""
        veri = self._yukle()
        if platform:
            return len(veri["anahtarlar"].get(platform, []))
        return sum(len(v) for v in veri["anahtarlar"].values())

    def aktif_kullan(self, platform):
        """Depodaki key'leri CFG.AI_KEYS'e yaz (motor kullanır).
        Geri dönüş: bool (en az 1 key yazıldı mı?)"""
        import config as CFG
        veri = self._yukle()
        kayitlar = veri["anahtarlar"].get(platform, [])
        if not kayitlar:
            return False
        CFG.AI_KEYS[platform] = [k["anahtar"] for k in kayitlar]
        # Model/endpoint de güncelle (custom olabilir)
        if platform == "groq":
            CFG.GROQ_MODEL = kayitlar[0].get("model", CFG.GROQ_MODEL)
            CFG.GROQ_API_URL = kayitlar[0].get("endpoint", CFG.GROQ_API_URL)
        elif platform == "gemini":
            CFG.GEMINI_API_URL = kayitlar[0].get("endpoint", CFG.GEMINI_API_URL)
        return True

    def tumunu_yukle(self):
        """Tüm platformlardaki key'leri CFG.AI_KEYS'e yaz.
        Geri dönüş: yüklene platform sayısı."""
        import config as CFG
        veri = self._yukle()
        sayac = 0
        for platform, kayitlar in veri["anahtarlar"].items():
            if kayitlar:
                CFG.AI_KEYS[platform] = [k["anahtar"] for k in kayitlar]
                if platform == "groq":
                    CFG.GROQ_MODEL = kayitlar[0].get("model", CFG.GROQ_MODEL)
                    CFG.GROQ_API_URL = kayitlar[0].get("endpoint", CFG.GROQ_API_URL)
                elif platform == "gemini":
                    CFG.GEMINI_API_URL = kayitlar[0].get("endpoint", CFG.GEMINI_API_URL)
                sayac += 1
        return sayac


# ═══════════════════════ TERMUX / RICH UI ═══════════════════════

def _maskle(anahtar):
    """Key maskesi: ilk 4 + ... + son 4"""
    if len(anahtar) <= 8:
        return anahtar[:2] + "•" * 4
    return anahtar[:4] + "•" * 8 + anahtar[-4:]


def ekran_ai_key_yonetimi(console, BASLIK="bold #ff1744", CERCEVE="bold #ff1744"):
    """V1.600.0: Admin panelinden çağrılan AI key yönetim ekranı."""
    from rich.panel import Panel
    from rich import box as rich_box
    store = AIKeyStore()

    while True:
        console.clear()
        # Platform listesi
        satirlar = []
        idx = 0
        for kod, p in AI_PLATFORMLARI.items():
            sayi = store.say(kod)
            durum = f"[bold #00ff41]{sayi} key[/]" if sayi else "[dim]boş[/]"
            satirlar.append(f"  [bold #ff1744][{idx}][/] {p['ad']}  {durum}")
            idx += 1

        metin = (
            f"[{BASLIK}]🤖 AI KEY YÖNETİMİ[/{BASLIK}]\n\n"
            f"  Toplam key: [bold #ffe600]{store.say()}[/]\n\n"
            f"[{BASLIK}]PLATFORMLAR[/{BASLIK}]\n"
            + "\n".join(satirlar) +
            f"\n\n[{BASLIK}]İŞLEMLER[/{BASLIK}]\n"
            f"  [bold #ff1744][E][/]  KEY EKLE\n"
            f"  [bold #ff1744][L][/]  KEY LİSTELE / DETAY\n"
            f"  [bold #ff1744][S][/]  KEY SİL\n"
            f"  [bold #ff1744][U][/]  TÜMÜNÜ MOTOR'A YÜKLE (CFG.AI_KEYS)\n"
            f"  [bold #ff1744][0][/]  GERİ\n"
        )
        console.print(Panel(metin, title="🤖 AI KEY YÖNETİMİ",
                           box=rich_box.DOUBLE, border_style=CERCEVE, padding=(1, 2)))
        secim = console.input(f"\n[bold #ff1744]→[/] İşlem: ").strip().upper()

        if secim == "0":
            return
        elif secim == "E":
            # Platform seç
            console.print(f"\n[bold #ffe600]Platform seç:[/]")
            for i, (kod, p) in enumerate(AI_PLATFORMLARI.items()):
                console.print(f"  [bold #ff1744][{i}][/] {p['ad']}")
            p_sec = console.input(f"[bold #ff1744]→[/] Platform no: ").strip()
            try:
                platform = list(AI_PLATFORMLARI.keys())[int(p_sec)]
            except (ValueError, IndexError):
                console.print(f"[bold #ff1744]✘ Geçersiz seçim[/]")
                time.sleep(1)
                continue
            anahtar = console.input(f"[bold #ff1744]→[/] API Key: ").strip()
            if not anahtar:
                console.print(f"[bold #ff1744]✘ Key boş olamaz[/]")
                time.sleep(1)
                continue
            model_g = console.input(f"[bold #ff1744]→[/] Model (boş=varsayılan): ").strip()
            endpoint_g = console.input(f"[bold #ff1744]→[/] Endpoint (boş=varsayılan): ").strip()
            ok, msg = store.ekle(platform, anahtar,
                                  model=model_g or None,
                                  endpoint=endpoint_g or None)
            console.print(f"\n[bold #{'00ff41' if ok else 'ff1744'}]{msg}[/]")
            time.sleep(1.5)
        elif secim == "L":
            kayitlar = store.listele()
            if not kayitlar:
                console.print(f"\n[bold #ffe600]Henüz key eklenmemiş.[/]")
                time.sleep(1.5)
                continue
            console.print(f"\n[bold #ffe600]KAYITLI KEY'LER:[/]")
            for platform, i, anahtar, model, tarih in kayitlar:
                p_ad = AI_PLATFORMLARI.get(platform, {}).get("ad", platform)
                console.print(
                    f"  [bold #ff1744]{p_ad}[/] [{i}] {_maskle(anahtar)} "
                    f"[dim]model={model} eklenme={tarih[:10]}[/]"
                )
            console.input(f"\n[bold #ffe600]Geri için Enter...[/]")
        elif secim == "S":
            kayitlar = store.listele()
            if not kayitlar:
                console.print(f"\n[bold #ffe600]Silinecek key yok.[/]")
                time.sleep(1.5)
                continue
            console.print(f"\n[bold #ffe600]Silinecek key'i seç:[/]")
            for n, (platform, i, anahtar, model, tarih) in enumerate(kayitlar):
                p_ad = AI_PLATFORMLARI.get(platform, {}).get("ad", platform)
                console.print(f"  [bold #ff1744][{n}][/] {p_ad} [{i}] {_maskle(anahtar)}")
            s_sec = console.input(f"[bold #ff1744]→[/] No (boş=vazgeç): ").strip()
            if not s_sec:
                continue
            try:
                platform, i, _, _, _ = kayitlar[int(s_sec)]
            except (ValueError, IndexError):
                console.print(f"[bold #ff1744]✘ Geçersiz seçim[/]")
                time.sleep(1)
                continue
            ok, msg = store.sil(platform, i)
            console.print(f"\n[bold #{'00ff41' if ok else 'ff1744'}]{msg}[/]")
            time.sleep(1.5)
        elif secim == "U":
            sayac = store.tumunu_yukle()
            console.print(f"\n[bold #00ff41]✔ {sayac} platformun key'i CFG.AI_KEYS'e yüklendi.[/]")
            console.print(f"  Motor artık bu key'leri kullanacak (rate-limit fallback ile).")
            time.sleep(1.5)
