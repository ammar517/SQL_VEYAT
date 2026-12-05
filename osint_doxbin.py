#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
FBI_OSINT_BOT_V0.5
Public-source OSINT Telegram bot — case-based workflow.

SAFE SCOPE:
- Searches public web pages for a person/name supplied by the user.
- Collects public URLs/snippets only.
- Creates a unique 5-or-7-digit case number for each research case.
- Stores cases locally in SQLite.
- Allows reopening a case by its case number.
- Exports a case as TXT.
- PDF export is available when reportlab is installed.
- Does NOT retrieve Turkish national ID numbers, leaked databases, private
  account data, passwords, precise private addresses, or hidden/private data.
- A public result is never treated as proof that two profiles belong to
  the same person.

Install:
    pip install -U python-telegram-bot aiohttp
    # optional PDF:
    pip install reportlab

Set your bot token:
    export BOT_TOKEN='YOUR_NEW_BOT_TOKEN'

Run:
    python FBI_OSINT_BOT_V0.5.py
"""

import asyncio
import hashlib
import html
import logging
import os
import random
import re
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from urllib.parse import quote_plus

import aiohttp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# V1.600.0: Kullanıcı token girişi — gömülü token yerine
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS = set()  # Kullanıcı ID'leri (boş = herkes)

def _token_yukle():
    """Token yükle: env → dosya → giriş."""
    global BOT_TOKEN
    if BOT_TOKEN:
        return BOT_TOKEN
    # Dosyadan dene
    token_dosya = os.path.expanduser("~/.osint_bot_token")
    if os.path.exists(token_dosya):
        with open(token_dosya) as f:
            BOT_TOKEN = f.read().strip()
            return BOT_TOKEN
    return None

def _token_kaydet(token):
    """Token'ı dosyaya kaydet."""
    token_dosya = os.path.expanduser("~/.osint_bot_token")
    with open(token_dosya, "w") as f:
        f.write(token)

# V2.100.0-FIX: yollar çalışma dizinine göre değil, modülün bulunduğu
# klasöre göre çözülüyor. Başka dizinden çalıştırılınca DB "kaybolmuyor".
_BASE = Path(__file__).resolve().parent
DB_PATH = _BASE / "FBI_OSINT_BOT_V0.5.db"
LOG_PATH = _BASE / "FBI_OSINT_BOT_V0.5.log"
REPORT_DIR = _BASE / "osint_reports"
REPORT_DIR.mkdir(exist_ok=True)

MAX_CONCURRENT = 6
REQUEST_TIMEOUT = 10
MAX_NAME_LENGTH = 120

# Search engines are used only to discover public pages.
# We do not claim that a result belongs to the searched person.
SEARCH_SOURCES = {
    "Google": "https://www.google.com/search?q={q}",
    "Bing": "https://www.bing.com/search?q={q}",
    "DuckDuckGo": "https://html.duckduckgo.com/html/?q={q}",
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"),
              logging.StreamHandler()],
)
log = logging.getLogger("fbi-osint-v05")


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS cases (
                case_no TEXT PRIMARY KEY,
                owner_id INTEGER NOT NULL,
                created_ts INTEGER NOT NULL,
                start_seen_ts INTEGER,
                name TEXT NOT NULL,
                surname TEXT DEFAULT '',
                social_accounts TEXT DEFAULT '',
                known_info TEXT DEFAULT '',
                photo_notes TEXT DEFAULT '',
                detailed_notes TEXT DEFAULT '',
                results TEXT DEFAULT ''
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS starts (
                telegram_user INTEGER PRIMARY KEY,
                first_start_ts INTEGER NOT NULL
            )
        """)
        db.commit()


def first_start(user_id: int) -> int:
    now = int(time.time())
    with sqlite3.connect(DB_PATH) as db:
        row = db.execute(
            "SELECT first_start_ts FROM starts WHERE telegram_user=?",
            (user_id,),
        ).fetchone()
        if row:
            return int(row[0])
        db.execute(
            "INSERT INTO starts(telegram_user, first_start_ts) VALUES (?, ?)",
            (user_id, now),
        )
        db.commit()
    return now


def is_admin(user_id: Optional[int]) -> bool:
    return user_id in ADMIN_IDS


def new_case_no() -> str:
    # Collision-safe random 5- or 7-digit case number.
    with sqlite3.connect(DB_PATH) as db:
        for _ in range(100):
            digits = random.choice((5, 7))
            value = str(random.randint(10 ** (digits - 1), 10 ** digits - 1))
            if not db.execute(
                "SELECT 1 FROM cases WHERE case_no=?", (value,)
            ).fetchone():
                return value
    raise RuntimeError("Yeni dosya numarası üretilemedi.")


def normalize_name(value: str) -> Optional[str]:
    value = re.sub(r"\s+", " ", value.strip())
    if not value or len(value) > MAX_NAME_LENGTH:
        return None
    if any(ch in value for ch in "<>"):
        return None
    return value


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass
class SearchResult:
    source: str
    url: str
    status: str
    snippet: str = ""


async def search_source(
    session: aiohttp.ClientSession,
    sem: asyncio.Semaphore,
    source: str,
    template: str,
    query: str,
) -> SearchResult:
    url = template.format(q=quote_plus(query))
    async with sem:
        try:
            async with session.get(
                url,
                allow_redirects=True,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
                headers={
                    "User-Agent": "FBI-OSINT-BOT-V0.5 public-research-client",
                    "Accept": "text/html,application/xhtml+xml",
                },
            ) as r:
                body = await r.text(errors="ignore")
                # Keep only a compact, non-sensitive excerpt for the report.
                clean = re.sub(r"<[^>]+>", " ", body)
                clean = re.sub(r"\s+", " ", clean).strip()
                snippet = clean[:500]
                return SearchResult(source, str(r.url), str(r.status), snippet)
        except asyncio.TimeoutError:
            return SearchResult(source, url, "TIMEOUT")
        except aiohttp.ClientError:
            return SearchResult(source, url, "ERROR")
        except Exception:
            log.exception("search failure: %s", source)
            return SearchResult(source, url, "ERROR")


async def public_web_search(name: str, surname: str, accounts: str, known: str):
    query = " ".join(x for x in [name, surname, accounts, known] if x).strip()
    sem = asyncio.Semaphore(MAX_CONCURRENT)
    connector = aiohttp.TCPConnector(limit=MAX_CONCURRENT, ttl_dns_cache=300)

    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = [
            search_source(session, sem, src, template, query)
            for src, template in SEARCH_SOURCES.items()
        ]
        return await asyncio.gather(*tasks)


def save_case(
    case_no: str,
    owner_id: int,
    name: str,
    surname: str,
    social_accounts: str,
    known_info: str,
    photo_notes: str,
    detailed_notes: str,
    results,
    start_ts: int,
) -> None:
    result_text = "\n".join(
        f"[{r.source}] {r.status} {r.url}\n{r.snippet}"
        for r in results
    )
    with sqlite3.connect(DB_PATH) as db:
        db.execute("""
            INSERT OR REPLACE INTO cases
            (case_no, owner_id, created_ts, start_seen_ts, name, surname,
             social_accounts, known_info, photo_notes, detailed_notes, results)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            case_no, owner_id, int(time.time()), start_ts, name, surname,
            social_accounts, known_info, photo_notes, detailed_notes,
            result_text,
        ))
        db.commit()


def get_case(case_no: str):
    with sqlite3.connect(DB_PATH) as db:
        return db.execute(
            "SELECT * FROM cases WHERE case_no=?", (case_no,)
        ).fetchone()


def format_case(row) -> str:
    if not row:
        return "❌ Dosya bulunamadı."

    (
        case_no, owner_id, created_ts, start_ts, name, surname,
        social_accounts, known_info, photo_notes, detailed_notes, results
    ) = row

    return (
        "🕵️ <b>FBI_OSINT_BOT_V0.5 — DOSYA</b>\n\n"
        f"İSİM: {html.escape(name)}\n"
        f"SOYADI: {html.escape(surname)}\n"
        "TR NO: <i>Toplanmaz — bu sürümde kapalı</i>\n"
        f"SOSYAL MEDYA HESAPLARI: {html.escape(social_accounts or '')}\n"
        "KİŞİ ÖZ GEÇMİŞ: <i>Yalnızca kullanıcı tarafından sağlanan "
        "veya açık kaynakta doğrulanabilen bilgiler</i>\n"
        f"KİŞİ HAKKINDA BİLİNEN BİLGİLER: {html.escape(known_info or '')}\n"
        f"KİŞİ OSİNT NUMARASI: <code>{case_no}</code>\n"
        f"KİŞİNİN DETAYLI OSİNT BİLGİLERİ: {html.escape(detailed_notes or '')}\n"
        f"DAHA ÖNCE BU BOTA /START VERMİŞMİ? : "
        f"<code>{time.strftime('%Y-%m-%d %H:%M:%S %z', time.localtime(start_ts))}</code>\n\n"
        "<b>PUBLIC SONUÇLAR</b>\n"
        f"<pre>{html.escape(results[-5000:])}</pre>\n\n"
        "⚠️ Açık kaynak sonucu kimlik eşleşmesi kanıtı değildir."
    )


def export_txt(row) -> Path:
    case_no = row[0]
    out = REPORT_DIR / f"FBI_OSINT_{case_no}.txt"
    (
        _case_no, _owner, created, start_ts, name, surname,
        accounts, known, photo_notes, details, results
    ) = row
    text = (
        "FBI_OSINT_BOT_V0.5\n"
        "PUBLIC OSINT CASE REPORT\n"
        "========================================\n"
        f"İSİM: {name}\n"
        f"SOYADI: {surname}\n"
        "TR NO: TOPLANMAZ\n"
        f"SOSYAL MEDYA HESAPLARI: {accounts}\n"
        f"KİŞİ HAKKINDA BİLİNEN BİLGİLER: {known}\n"
        f"KİŞİ OSİNT NUMARASI: {case_no}\n"
        f"KİŞİNİN DETAYLI OSİNT BİLGİLERİ: {details}\n"
        f"İLK /START ZAMANI: "
        f"{time.strftime('%Y-%m-%d %H:%M:%S %z', time.localtime(start_ts))}\n"
        f"DOSYA OLUŞTURMA ZAMANI: "
        f"{time.strftime('%Y-%m-%d %H:%M:%S %z', time.localtime(created))}\n\n"
        "PUBLIC SEARCH RESULTS\n"
        "----------------------------------------\n"
        f"{results}\n\n"
        "NOT: Public sonuçlar kişinin kimliğini kesin olarak doğrulamaz.\n"
    )
    out.write_text(text, encoding="utf-8")
    return out


def export_pdf(row) -> Optional[Path]:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.pdfbase import pdfmetrics
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
    except ImportError:
        return None

    case_no = row[0]
    out = REPORT_DIR / f"FBI_OSINT_{case_no}.pdf"
    (
        _case_no, _owner, created, start_ts, name, surname,
        accounts, known, photo_notes, details, results
    ) = row

    # Try common Unicode fonts so Turkish characters render correctly.
    font = None
    for fp in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ):
        if os.path.exists(fp):
            font = fp
            break
    if not font:
        return None

    pdfmetrics.registerFont(TTFont("OSINTFont", font))
    styles = getSampleStyleSheet()
    styles["Normal"].fontName = "OSINTFont"
    styles["Title"].fontName = "OSINTFont"

    doc = SimpleDocTemplate(str(out), pagesize=A4)
    story = [
        Paragraph("FBI_OSINT_BOT_V0.5 — PUBLIC OSINT DOSYASI",
                  styles["Title"]),
        Spacer(1, 12),
    ]
    fields = [
        ("İSİM", name),
        ("SOYADI", surname),
        ("TR NO", "TOPLANMAZ"),
        ("SOSYAL MEDYA HESAPLARI", accounts),
        ("KİŞİ HAKKINDA BİLİNEN BİLGİLER", known),
        ("KİŞİ OSİNT NUMARASI", case_no),
        ("DETAYLI OSİNT BİLGİLERİ", details),
        ("İLK /START ZAMANI",
         time.strftime("%Y-%m-%d %H:%M:%S %z", time.localtime(start_ts))),
    ]
    for key, value in fields:
        story.append(Paragraph(f"<b>{html.escape(key)}:</b> "
                               f"{html.escape(str(value or ''))}",
                               styles["Normal"]))
        story.append(Spacer(1, 6))
    story.append(Spacer(1, 8))
    story.append(Paragraph("<b>PUBLIC SONUÇLAR</b>", styles["Normal"]))
    for line in results.splitlines():
        story.append(Paragraph(html.escape(line), styles["Normal"]))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "Not: Public sonuçlar kişinin kimliğini kesin olarak doğrulamaz.",
        styles["Normal"]
    ))
    doc.build(story)
    return out


def menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔎 /OSINT ON", callback_data="help_osint")],
        [InlineKeyboardButton("📁 Dosya numarası", callback_data="help_case")],
        [InlineKeyboardButton("🛡️ Sistem durumu", callback_data="status")],
        [InlineKeyboardButton("ℹ️ Hakkında", callback_data="about")],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or not update.message:
        return
    ts = first_start(update.effective_user.id)
    await update.message.reply_text(
        "🕵️ <b>FBI_OSINT_BOT_V0.5</b>\n\n"
        "Kişi adıyla public kaynak araştırması yapan dosya tabanlı OSINT botu.\n\n"
        "<b>Kullanım:</b>\n"
        "/osint_on — adım adım araştırma başlat\n"
        "/dosya 12345 — kayıtlı dosyayı aç\n"
        "/txt 12345 — TXT raporu oluştur\n"
        "/pdf 12345 — PDF raporu oluştur\n\n"
        "Her dosyaya benzersiz 5 veya 7 haneli numara verilir.\n"
        "TR kimlik numarası, sızdırılmış/veri tabanı kayıtları ve private "
        "veriler toplanmaz.\n\n"
        f"Bu Telegram hesabının ilk /start zamanı: "
        f"<code>{time.strftime('%Y-%m-%d %H:%M:%S %z', time.localtime(ts))}</code>",
        parse_mode="HTML",
        reply_markup=menu(),
    )


async def osint_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.effective_user:
        return

    context.user_data["osint_step"] = "name"
    context.user_data["osint"] = {}
    await update.message.reply_text(
        "🔎 <b>/OSINT ON</b>\n\n"
        "1/5 — Aranacak kişinin <b>ismi zorunludur</b>.\n"
        "İsim yoksa araştırma başlatılmaz.",
        parse_mode="HTML",
    )


async def text_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return
    step = context.user_data.get("osint_step")
    if not step:
        return

    value = update.message.text.strip()
    if value.lower() in {"yok", "yoktur", "-", "none"}:
        value = ""

    if step == "name":
        name = normalize_name(value)
        if not name:
            await update.message.reply_text(
                "❌ İsim zorunlu. Lütfen geçerli bir isim yaz."
            )
            return
        context.user_data["osint"]["name"] = name
        context.user_data["osint_step"] = "surname"
        await update.message.reply_text(
            "2/5 — Soyadı varsa yaz; yoksa <b>YOK</b> yaz.",
            parse_mode="HTML",
        )
        return

    if step == "surname":
        context.user_data["osint"]["surname"] = value
        context.user_data["osint_step"] = "accounts"
        await update.message.reply_text(
            "3/5 — Bilinen/eski @ sosyal medya hesaplarını yaz; "
            "yoksa <b>YOK</b> yaz.",
            parse_mode="HTML",
        )
        return

    if step == "accounts":
        context.user_data["osint"]["accounts"] = value
        context.user_data["osint_step"] = "known"
        await update.message.reply_text(
            "4/5 — Kişi hakkında zaten bildiğin, <b>public</b> ve "
            "hassas olmayan bilgileri yaz; yoksa <b>YOK</b>.",
            parse_mode="HTML",
        )
        return

    if step == "known":
        context.user_data["osint"]["known"] = value
        context.user_data["osint_step"] = "photo"
        await update.message.reply_text(
            "5/5 — Fotoğraf/hangi public profilin aynı kişiye ait "
            "olabileceğine dair not varsa yaz; yoksa <b>YOK</b>.\n"
            "Not: Fotoğraftan gizli konum, özel adres veya kimlik "
            "belgesi çıkarmaya çalışılmaz.",
            parse_mode="HTML",
        )
        return

    if step == "photo":
        data = context.user_data["osint"]
        data["photo"] = value
        context.user_data["osint_step"] = None

        await update.message.chat.send_action(ChatAction.TYPING)
        await update.message.reply_text(
            "🌐 Public kaynaklar araştırılıyor...\n"
            "Sonuçlar kimlik kanıtı olarak değerlendirilmez."
        )

        started = time.monotonic()
        results = await public_web_search(
            data["name"], data["surname"], data["accounts"], data["known"]
        )
        elapsed = time.monotonic() - started

        case_no = new_case_no()
        start_ts = first_start(update.effective_user.id)

        details = (
            f"Fotoğraf/not: {data['photo']}\n"
            f"Arama süresi: {elapsed:.2f}s\n"
            "Kaynak tipi: public web araması"
        )
        save_case(
            case_no,
            update.effective_user.id,
            data["name"],
            data["surname"],
            data["accounts"],
            data["known"],
            data["photo"],
            details,
            results,
            start_ts,
        )
        row = get_case(case_no)
        await update.message.reply_text(
            format_case(row),
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        await update.message.reply_text(
            f"📁 Dosya numarası: <code>{case_no}</code>\n"
            f"/dosya {case_no}\n"
            f"/txt {case_no}\n"
            f"/pdf {case_no}",
            parse_mode="HTML",
        )


async def case_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not context.args:
        await update.message.reply_text("Kullanım: /dosya 12345")
        return
    no = context.args[0]
    if not re.fullmatch(r"\d{5}|\d{7}", no):
        await update.message.reply_text("❌ Dosya numarası 5 veya 7 haneli olmalı.")
        return
    row = get_case(no)
    if not row:
        await update.message.reply_text("❌ Dosya bulunamadı.")
        return
    await update.message.reply_text(
        format_case(row), parse_mode="HTML", disable_web_page_preview=True
    )


async def txt_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not context.args:
        await update.message.reply_text("Kullanım: /txt 12345")
        return
    row = get_case(context.args[0])
    if not row:
        await update.message.reply_text("❌ Dosya bulunamadı.")
        return
    path = export_txt(row)
    with path.open("rb") as f:
        await update.message.reply_document(f, caption=f"📄 {path.name}")


async def pdf_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not context.args:
        await update.message.reply_text("Kullanım: /pdf 12345")
        return
    row = get_case(context.args[0])
    if not row:
        await update.message.reply_text("❌ Dosya bulunamadı.")
        return
    path = export_pdf(row)
    if not path:
        await update.message.reply_text(
            "PDF için reportlab kurulu değil:\n"
            "pip install reportlab"
        )
        return
    with path.open("rb") as f:
        await update.message.reply_document(f, caption=f"📄 {path.name}")


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🛡️ <b>SİSTEM DURUMU</b>\n\n"
        "OSINT: <code>PUBLIC WEB</code>\n"
        f"Arama motoru sayısı: <code>{len(SEARCH_SOURCES)}</code>\n"
        f"Concurrency: <code>{MAX_CONCURRENT}</code>\n"
        f"Timeout: <code>{REQUEST_TIMEOUT}s</code>\n"
        "Dosya numarası: <code>5/7 hane, benzersiz</code>\n"
        "TXT: <code>ON</code>\n"
        "PDF: <code>reportlab varsa ON</code>\n"
        "TR kimlik no: <code>OFF</code>\n"
        "Private/leaked DB: <code>OFF</code>",
        parse_mode="HTML",
    )


async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id if update.effective_user else None
    if not is_admin(uid):
        await update.message.reply_text("⛔ Yetkin yok.")
        return
    await update.message.reply_text(
        "🔐 <b>ADMIN</b>\n"
        f"Admin ID: <code>{uid}</code>\n"
        "Bu bot FBI/CJIS/NCIC/NGI sistemlerine bağlı değildir.",
        parse_mode="HTML",
    )


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "help_osint":
        await query.message.reply_text(
            "Başlatmak için: /osint_on"
        )
    elif query.data == "help_case":
        await query.message.reply_text(
            "Kayıtlı dosyayı açmak için: /dosya 12345"
        )
    elif query.data == "status":
        await status(update, context)
    elif query.data == "about":
        await query.message.reply_text(
            "Bu bir kolluk kuvveti/FBI sistemi değildir. "
            "Yalnızca public web araştırması yapar; private veya sızdırılmış "
            "verilere erişmez."
        )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    log.exception("Unhandled Telegram error", exc_info=context.error)


def main():
    # V1.600.0: Token yükle (env → dosya → giriş)
    global BOT_TOKEN
    if not BOT_TOKEN:
        BOT_TOKEN = _token_yukle()
    if not BOT_TOKEN:
        # Kullanıcıdan token iste
        import getpass
        print("🤖 OSINT Telegram Botu için token gerekli.")
        print("   BotFather'dan (@BotFather) yeni bot oluştur → token'ı al.")
        BOT_TOKEN = getpass.getpass("Bot Token (görünmez): ").strip()
        if BOT_TOKEN:
            _token_kaydet(BOT_TOKEN)
            print("  ✔ Token kaydedildi (~/.osint_bot_token)")
        else:
            raise SystemExit("Token boş — çıkılıyor.")

    init_db()
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("osint_on", osint_on))
    app.add_handler(CommandHandler("dosya", case_cmd))
    app.add_handler(CommandHandler("txt", txt_cmd))
    app.add_handler(CommandHandler("pdf", pdf_cmd))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CallbackQueryHandler(callback))
    app.add_handler(
        # Text messages are interpreted only while an OSINT wizard is active.
        __import__("telegram.ext", fromlist=["MessageHandler"]).MessageHandler(
            __import__("telegram.ext", fromlist=["filters"]).filters.TEXT
            & ~__import__("telegram.ext", fromlist=["filters"]).filters.COMMAND,
            text_input,
        )
    )
    app.add_error_handler(error_handler)

    log.info("FBI_OSINT_BOT_V0.5 starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
