#!/usr/bin/env python3
# === [.env loader] ===
import os as _env_os
try:
    from dotenv import load_dotenv as _load_env
    _load_env()
except ImportError:
    # fallback: قراءة يدوية للـ .env بدون الحاجة للمكتبة
    try:
        if _env_os.path.exists('.env'):
            with open('.env', 'r', encoding='utf-8') as _ef:
                for _ln in _ef:
                    _ln = _ln.strip()
                    if not _ln or _ln.startswith('#') or '=' not in _ln: continue
                    _k, _v = _ln.split('=', 1)
                    _k = _k.strip(); _v = _v.strip().strip('"').strip("'")
                    _env_os.environ.setdefault(_k, _v)
    except Exception:
        pass
# === [end .env loader] ===


# ══════════════════════════════════════════════════════════════════
#   Telegram Log Handler — يبعت الأخطاء لأيدي الأدمن
# ══════════════════════════════════════════════════════════════════
import logging as _logging
import sys as _sys
import traceback as _traceback

_logging.basicConfig(
    level=_logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[_logging.StreamHandler(_sys.stdout)]
)

class _TelegramLogHandler(_logging.Handler):
    def __init__(self, token, admin_id):
        super().__init__(level=_logging.ERROR)
        self._token = token
        self._admin_id = admin_id

    def emit(self, record):
        try:
            msg = self.format(record)
            msg = msg[:3000]
            import requests as _req
            _req.post(
                f"https://api.telegram.org/bot{self._token}/sendMessage",
                data={"chat_id": self._admin_id, "text": f"🚨 <b>خطأ في البوت:</b>\n<code>{msg}</code>", "parse_mode": "HTML"},
                timeout=5
            )
        except Exception:
            pass

def _setup_tg_logging(token, admin_id):
    if not token or not admin_id:
        return
    handler = _TelegramLogHandler(token, admin_id)
    _logging.getLogger().addHandler(handler)
    # إرسال رسالة تأكيد البدء
    try:
        import requests as _req
        _req.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": admin_id, "text": "✅ <b>البوت اشتغل بنجاح!</b>\n🕒 " + __import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S'), "parse_mode": "HTML"},
            timeout=5
        )
    except Exception:
        pass


# ══════════════════════════════════════════════════════════════════
#   🔥 MCV FUND PRO — النسخة الاحترافية V6
#   ✨ دعم متعدد المواقع | قناة الطلبات | عداد الطلبات | قاعدة البيانات
#   🎯 عجلة حظ محسنة | إضافة قنوات | دعم مواقع متعددة
#   🛍️ متجر مستقل بمنتجات خاصة | موافقة أدمن على كل الطلبات
#   📦 يتطلب: pyTelegramBotAPI >= 4.32 | Python 3.7+
# ══════════════════════════════════════════════════════════════════

import telebot
import threading
import time
import sqlite3
import random
import string
import requests
import math
import json
import os
from datetime import datetime, date
from concurrent.futures import ThreadPoolExecutor, as_completed
from telebot import types, apihelper
from telebot.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice

import logging as _logging
import sys as _sys
_logging.basicConfig(
    level=_logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[_logging.StreamHandler(_sys.stdout)]
)
_logging.getLogger("urllib3").setLevel(_logging.WARNING)
print("=" * 50)
print("🚀 البوت بدأ التشغيل...")
print("=" * 50)

# تفعيل الـ Middleware قبل إنشاء البوت
apihelper.ENABLE_MIDDLEWARE = True

# ══════════════════════════════════════════════════════════════════
#   1. الإعدادات الافتراضية
# ══════════════════════════════════════════════════════════════════
class config:
    BOT_TOKEN = _env_os.getenv("BOT_TOKEN", "8608887988:AAEEoogX6b_Y1yb9ASmboOYQAJu_cq3Tt5c") 
    ADMIN_IDS = [int(x) for x in _env_os.getenv("ADMIN_IDS", "8202070583").split(",") if x.strip().isdigit()]
    BOT_NAME           = "بوت فليكس"
    BOT_USERNAME       = "XOU_J_bot"
    DB_PATH            = "abdalla.db"
    REFERRAL_POINTS    = 50
    WELCOME_POINTS     = 10
    DAILY_GIFT_POINTS  = 5
    WEEKLY_GIFT_POINTS = 50
    POINTS_PER_1000    = 10
    TRACK_MESSAGES     = True

# ── العملات المدعومة ──────────────────────────────────────────
CURRENCY_OPTIONS = {
    "points":  {"name": "نقاط",        "symbol": "نقطة",  "emoji": ""},
    "stars":   {"name": "نجوم تيليجرام","symbol": "نجمة",  "emoji": ""},
    "usd":     {"name": "دولار",        "symbol": "$",      "emoji": ""},
    "egp":     {"name": "جنيه مصري",   "symbol": "ج.م",    "emoji": ""},
    "sar":     {"name": "ريال سعودي",  "symbol": "ر.س",    "emoji": ""},
    "aed":     {"name": "درهم اماراتي","symbol": "د.إ",    "emoji": ""},
}

def get_bot_name():
    """جلب اسم البوت من قاعدة البيانات أو الإعداد الافتراضي"""
    try:
        name = db.get_config("bot_name", "")
        return name if name else config.BOT_NAME
    except:
        return config.BOT_NAME

def get_currency():
    """جلب العملة الحالية من الإعدادات"""
    try:
        c = db.get_config("currency_type", "points")
        return CURRENCY_OPTIONS.get(c, CURRENCY_OPTIONS["points"])
    except:
        return CURRENCY_OPTIONS["points"]

def fmt_currency(amount, show_symbol=True):
    """تنسيق المبلغ بالعملة الحالية"""
    cur = get_currency()
    if show_symbol:
        return f"{amount:,} {cur['symbol']}"
    return f"{amount:,}"


# ══════════════════════════════════════════════════════════════════
#   2. دعم مواقع SMM متعددة
# ══════════════════════════════════════════════════════════════════
class smm:
    STATUS_MAP = {
        "Pending": "قيد الانتظار",
        "In progress": "قيد التنفيذ",
        "Completed": "مكتمل",
        "Partial": "مكتمل جزئياً",
        "Canceled": "ملغي",
        "Processing": "جاري المعالجة",
        "pending": "قيد الانتظار",
        "inprogress": "قيد التنفيذ",
        "completed": "مكتمل",
        "partial": "مكتمل جزئياً",
        "canceled": "ملغي",
    }

    @classmethod
    def _get_sites(cls):
        """إرجاع قائمة المواقع المتاحة"""
        try:
            conn = db.get_conn()
            rows = conn.execute(
                "SELECT * FROM smm_sites WHERE is_active=1 ORDER BY id"
            ).fetchall()
            conn.close()
            return rows
        except:
            return []

    @classmethod
    def _get_default_site(cls):
        """الموقع الافتراضي"""
        sites = cls._get_sites()
        if sites:
            return sites[0]
        return None

    @classmethod
    def _post(cls, url, api_key, action, **params):
        data = {"key": api_key, "action": action, **params}
        for attempt in range(2):
            try:
                session = requests.Session()
                adapter = requests.adapters.HTTPAdapter(
                    pool_connections=20,
                    pool_maxsize=50,
                    max_retries=0
                )
                session.mount("http://", adapter)
                session.mount("https://", adapter)
                r = session.post(url, data=data, timeout=(5, 15))  # connect=5s, read=15s
                r.raise_for_status()
                return r.json()
            except requests.exceptions.Timeout:
                if attempt == 0:
                    continue
                return {"error": "انتهت مهلة الاتصال بالموقع"}
            except requests.exceptions.ConnectionError:
                return {"error": "تعذّر الاتصال بالموقع، تحقق من الـ URL"}
            except Exception as e:
                return {"error": str(e)}
        return {"error": "فشل الاتصال"}

    @classmethod
    def get_balance(cls, site_id=None):
        """رصيد موقع معين أو الافتراضي"""
        try:
            if site_id:
                conn = db.get_conn()
                site = conn.execute("SELECT * FROM smm_sites WHERE id=?", (site_id,)).fetchone()
                conn.close()
            else:
                site = cls._get_default_site()
            if not site:
                return 0.0
            r = cls._post(site["api_url"], site["api_key"], "balance")
            return float(r.get("balance", 0))
        except:
            return 0.0

    @classmethod
    def create_order(cls, svc_api_id, link, qty, site_id=None):
        """إنشاء طلب"""
        try:
            site = None
            if site_id:
                conn = db.get_conn()
                site = conn.execute("SELECT * FROM smm_sites WHERE id=? AND is_active=1", (site_id,)).fetchone()
                conn.close()
            if not site:
                site = cls._get_default_site()
            if not site:
                # محاولة أخيرة — أي موقع حتى لو مش نشط
                conn = db.get_conn()
                site = conn.execute("SELECT * FROM smm_sites ORDER BY id LIMIT 1").fetchone()
                conn.close()
            if not site:
                return {"error": "لا يوجد موقع API مضاف، أضف موقع من لوحة الأدمن"}
            return cls._post(site["api_url"], site["api_key"], "add",
                             service=svc_api_id, link=link, quantity=qty)
        except Exception as e:
            return {"error": str(e)}

    @classmethod
    def get_status(cls, order_id, site_id=None):
        """حالة الطلب"""
        try:
            if site_id:
                conn = db.get_conn()
                site = conn.execute("SELECT * FROM smm_sites WHERE id=?", (site_id,)).fetchone()
                conn.close()
            else:
                site = cls._get_default_site()
            if not site:
                return {}
            return cls._post(site["api_url"], site["api_key"], "status", order=order_id)
        except:
            return {}

    @classmethod
    def get_services_list(cls, site_id=None):
        """قائمة خدمات الموقع"""
        try:
            if site_id:
                conn = db.get_conn()
                site = conn.execute("SELECT * FROM smm_sites WHERE id=?", (site_id,)).fetchone()
                conn.close()
            else:
                site = cls._get_default_site()
            if not site:
                return []
            r = cls._post(site["api_url"], site["api_key"], "services")
            return r if isinstance(r, list) else []
        except:
            return []

    @classmethod
    def get_service_info(cls, svc_id, site_id=None):
        """معلومات خدمة معينة"""
        services = cls.get_services_list(site_id)
        sid = str(svc_id).strip()
        for s in services:
            if str(s.get("service", "")).strip() == sid:
                return s
        return None

    @classmethod
    def arabic_status(cls, s):
        return cls.STATUS_MAP.get(s, s)


# ══════════════════════════════════════════════════════════════════
#   3. قاعدة البيانات
# ══════════════════════════════════════════════════════════════════
class DictRow(dict):
    """صف يدعم الوصول بالاسم والفهرس الرقمي و .get() معاً."""
    __slots__ = ("_keys",)

    def __init__(self, keys, values):
        super().__init__(zip(keys, values))
        self._keys = keys

    def __getitem__(self, key):
        if isinstance(key, int):
            return super().__getitem__(self._keys[key])
        return super().__getitem__(key)


def _dict_row_factory(cursor, row):
    keys = [col[0] for col in cursor.description]
    return DictRow(keys, row)


class db:
    lock = threading.Lock()

    @classmethod
    def _conn(cls):
        return cls.get_conn()

    @classmethod
    def get_conn(cls):
        conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
        conn.row_factory = _dict_row_factory
        conn.execute("PRAGMA journal_mode=WAL")   # ✅ FIX: يمنع database is locked مع threads
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @classmethod
    def init_db(cls):
        conn = cls.get_conn()
        c = conn.cursor()

        # ── المستخدمون ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id            INTEGER UNIQUE NOT NULL,
                username         TEXT DEFAULT '',
                full_name        TEXT DEFAULT '',
                balance          REAL    DEFAULT 0.0,
                points           INTEGER DEFAULT 0,
                referral_code    TEXT    UNIQUE,
                referred_by      INTEGER,
                join_date        TEXT    DEFAULT CURRENT_TIMESTAMP,
                is_banned        INTEGER DEFAULT 0,
                last_daily_gift  TEXT    DEFAULT '',
                last_weekly_gift TEXT    DEFAULT '',
                last_wheel_spin  TEXT    DEFAULT ''
            )
        """)
        # ── [v49 merge] إضافة عمود top_level لو غير موجود ──
        try:
            c.execute("ALTER TABLE users ADD COLUMN top_level INTEGER DEFAULT 1")
        except sqlite3.OperationalError:
            pass  # العمود موجود بالفعل


        # ── الطلبات ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id       INTEGER NOT NULL,
                service_id    TEXT    NOT NULL,
                service_name  TEXT    DEFAULT '',
                app_name      TEXT    DEFAULT '',
                link          TEXT    NOT NULL,
                quantity      INTEGER NOT NULL,
                charge        REAL    NOT NULL DEFAULT 0,
                points_used   INTEGER DEFAULT 0,
                status        TEXT    DEFAULT 'pending',
                pending_approval INTEGER DEFAULT 1,
                api_order_id  TEXT,
                site_id       INTEGER DEFAULT NULL,
                notified_done INTEGER DEFAULT 0,
                created_at    TEXT    DEFAULT CURRENT_TIMESTAMP,
                updated_at    TEXT    DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── مواقع SMM ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS smm_sites (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL,
                api_url    TEXT NOT NULL,
                api_key    TEXT NOT NULL,
                is_active  INTEGER DEFAULT 1,
                is_default INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── الإعدادات ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS config (
                key   TEXT PRIMARY KEY,
                value TEXT
            )
        """)

        # ── القنوات الإجبارية ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS mandatory_channels (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id      TEXT UNIQUE NOT NULL,
                channel_name    TEXT NOT NULL,
                channel_url     TEXT NOT NULL,
                target_members  INTEGER DEFAULT 0,
                current_members INTEGER DEFAULT 0,
                added_at        TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── قنوات النقاط ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS points_channels (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id    TEXT UNIQUE NOT NULL,
                channel_name  TEXT NOT NULL,
                channel_url   TEXT NOT NULL,
                points_reward INTEGER DEFAULT 20,
                added_at      TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS user_channel_points (
                user_id    INTEGER NOT NULL,
                channel_id TEXT NOT NULL,
                earned_at  TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, channel_id)
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS mandatory_joins (
                user_id    INTEGER NOT NULL,
                channel_id TEXT NOT NULL,
                joined_at  TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, channel_id)
            )
        """)

        # ── الأقسام (Apps) ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS apps (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL,
                is_active  INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── خدمات الأقسام ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS app_services (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                app_id           INTEGER NOT NULL,
                name             TEXT NOT NULL,
                emoji            TEXT DEFAULT '',
                api_service_id   TEXT NOT NULL,
                site_id          INTEGER DEFAULT NULL,
                points_per_1000  INTEGER NOT NULL DEFAULT 10,
                min_qty          INTEGER NOT NULL DEFAULT 100,
                max_qty          INTEGER NOT NULL DEFAULT 100000,
                rate_per_1000    REAL    DEFAULT 0.5,
                is_active        INTEGER DEFAULT 1,
                created_at       TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (app_id) REFERENCES apps(id) ON DELETE CASCADE
            )
        """)

        # ── روابط الدعوة ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS invite_links (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                code          TEXT UNIQUE NOT NULL,
                points_reward INTEGER NOT NULL,
                max_uses      INTEGER DEFAULT 0,
                current_uses  INTEGER DEFAULT 0,
                is_active     INTEGER DEFAULT 1,
                created_at    TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS user_invite_claims (
                user_id     INTEGER NOT NULL,
                invite_code TEXT NOT NULL,
                claimed_at  TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, invite_code)
            )
        """)

        # ── كوبونات الخصم ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS coupons (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                code        TEXT    NOT NULL UNIQUE,
                discount    INTEGER NOT NULL DEFAULT 10,
                max_uses    INTEGER DEFAULT -1,
                used_count  INTEGER DEFAULT 0,
                is_active   INTEGER DEFAULT 1,
                created_at  TEXT    DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS coupon_uses (
                user_id    INTEGER NOT NULL,
                coupon_id  INTEGER NOT NULL,
                used_at    TEXT    DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, coupon_id)
            )
        """)

        # ── طلبات شحن الرصيد ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS recharge_requests (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                amount      REAL    DEFAULT 0,
                points      INTEGER DEFAULT 0,
                method      TEXT    DEFAULT 'vodafone',
                photo_id    TEXT    DEFAULT '',
                status      TEXT    DEFAULT 'pending',
                note        TEXT    DEFAULT '',
                created_at  TEXT    DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS store_products (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                description TEXT DEFAULT '',
                emoji       TEXT DEFAULT '🛍️',
                price       INTEGER NOT NULL DEFAULT 0,
                stock       INTEGER DEFAULT -1,
                is_active   INTEGER DEFAULT 1,
                created_at  TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── طلبات المتجر ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS store_orders (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id          INTEGER NOT NULL,
                product_id       INTEGER NOT NULL,
                product_name     TEXT DEFAULT '',
                points_used      INTEGER DEFAULT 0,
                status           TEXT DEFAULT 'pending_approval',
                pending_approval INTEGER DEFAULT 1,
                notified_done    INTEGER DEFAULT 0,
                created_at       TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── سجل الإحالات ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS referral_log (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                referrer_id     INTEGER NOT NULL,
                referred_id     INTEGER NOT NULL,
                points_awarded  INTEGER NOT NULL,
                created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(referrer_id, referred_id)
            )
        """)

        # ── جوائز عجلة الحظ ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS wheel_prizes (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                points     INTEGER NOT NULL,
                weight     REAL    NOT NULL DEFAULT 10,
                emoji      TEXT    DEFAULT '',
                label      TEXT    DEFAULT '',
                is_active  INTEGER DEFAULT 1,
                created_at TEXT    DEFAULT CURRENT_TIMESTAMP
            )
        """)

        n = c.execute("SELECT COUNT(*) FROM wheel_prizes").fetchone()[0]
        if n == 0:
            defaults = [
                (10,  30, '🟤', 'عادي'),
                (25,  20, '⚪', 'جيد'),
                (50,  15, '🟢', 'ممتاز'),
                (100, 10, '🔵', 'رائع'),
                (200,  6, '🟡', 'كبير'),
                (500,  3, '🟠', 'ضخم'),
                (1000, 1, '🔴', 'جائزة كبرى'),
            ]
            for pts, w, em, lbl in defaults:
                c.execute("INSERT INTO wheel_prizes (points,weight,emoji,label) VALUES(?,?,?,?)",
                          (pts, w, em, lbl))

        # ── الخدمات المجانية ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS free_services (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                name           TEXT NOT NULL,
                description    TEXT DEFAULT '',
                api_service_id TEXT DEFAULT '',
                site_id        INTEGER DEFAULT NULL,
                daily_limit    INTEGER DEFAULT 1,
                min_qty        INTEGER DEFAULT 100,
                max_qty        INTEGER DEFAULT 1000,
                is_active      INTEGER DEFAULT 1,
                created_at     TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS user_free_claims (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id      INTEGER NOT NULL,
                service_id   INTEGER NOT NULL,
                claim_date   TEXT NOT NULL,
                quantity     INTEGER DEFAULT 0,
                link         TEXT DEFAULT '',
                api_order_id TEXT DEFAULT '',
                status       TEXT DEFAULT 'pending',
                created_at   TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── الأدمنية المتعددة ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS extra_admins (
                tg_id      INTEGER PRIMARY KEY,
                full_name  TEXT DEFAULT '',
                added_at   TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── قنوات الطلبات ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS order_channels (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT UNIQUE NOT NULL,
                channel_name TEXT NOT NULL,
                is_active  INTEGER DEFAULT 1,
                added_at   TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── قنوات سجل المستخدمين (مستخدم جديد / حظر / ضغطات / إحالة) ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS users_log_channels (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id   TEXT UNIQUE NOT NULL,
                channel_name TEXT NOT NULL,
                is_active    INTEGER DEFAULT 1,
                added_at     TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── تقييمات الطلبات ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS order_ratings (
                order_id   INTEGER PRIMARY KEY,
                user_id    INTEGER NOT NULL,
                stars      INTEGER NOT NULL,
                rated_at   TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── خدمات VIP ──
        c.execute("""
            CREATE TABLE IF NOT EXISTS mall_apps (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL,
                emoji      TEXT DEFAULT '',
                is_active  INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS mall_services (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                mall_app_id      INTEGER NOT NULL,
                name             TEXT NOT NULL,
                emoji            TEXT DEFAULT '',
                api_service_id   TEXT NOT NULL,
                site_id          INTEGER DEFAULT NULL,
                points_per_1000  INTEGER NOT NULL DEFAULT 10,
                min_qty          INTEGER NOT NULL DEFAULT 100,
                max_qty          INTEGER NOT NULL DEFAULT 100000,
                rate_per_1000    REAL    DEFAULT 0.5,
                is_active        INTEGER DEFAULT 1,
                created_at       TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (mall_app_id) REFERENCES mall_apps(id) ON DELETE CASCADE
            )
        """)

        # ── الإعدادات الافتراضية ──
        defaults = {
            "service_id":                "",
            "service_name":              "تمويل قنوات وجروبات",
            "service_min":               "100",
            "service_max":               "100000",
            "updates_channel":           "",
            "support_username":          "@support",
            "bot_active":                "1",
            "rate_per_1000":             "0.5",
            "points_per_1000":           "10",
            "referral_points":           "50",
            "daily_gift_points":         "5",
            "weekly_gift_points":        "50",
            "welcome_points":            "10",
            "wheel_cooldown_hrs":        "6",
            "free_svc_enabled":          "1",
            "free_services_daily_limit": "1",
            "points_charge_info":        "لشحن النقاط تواصل مع الدعم",
            "charge_vodafone_info":      "فودافون كاش: 0123456789",
            "charge_usdt_address":       "أضف عنوان USDT هنا",
            "charge_stars_info":         "نجوم: تواصل مع @support",
            "charge_agent_info":         "",
            "charge_agent_username":     "",
            "auto_approve_orders":       "0",
            "terms_text":                "",
            "low_points_alert":          "50",
            "daily_report_enabled":      "1",
            "currency_type":             "points",
            "ban_notify_admin":          "1",
            "custom_welcome_msg":        "",
            "inactive_reminder_enabled": "0",
            "inactive_reminder_days":    "7",
            "inactive_reminder_msg":     "",
        }
        for k, v in defaults.items():
            c.execute("INSERT OR IGNORE INTO config(key,value) VALUES(?,?)", (k, v))

        # ── موقع افتراضي (SMMParty) ──
        n2 = c.execute("SELECT COUNT(*) FROM smm_sites").fetchone()[0]
        if n2 == 0:
            c.execute("""INSERT INTO smm_sites (name, api_url, api_key, is_active, is_default)
                VALUES (?, ?, ?, 1, 1)""",
                ("SMMParty", "https://smmparty.com/api/v2", _env_os.getenv("SMM_API_KEY", "d7ab98d24cdd1c95804bc75b26edc456")))

        conn.commit()
        conn.close()

    # ─── إضافة أعمدة قديمة إن لم تكن موجودة ─────────────────────
    @classmethod
    def _safe_add_col(cls, table, col, typ):
        try:
            conn = cls.get_conn()
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typ}")
            conn.commit()
            conn.close()
        except:
            pass

    # ─── المستخدمون ──────────────────────────────────────────────
    @classmethod
    def get_user(cls, tg_id):
        conn = cls.get_conn()
        u = conn.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()
        conn.close()
        return u

    @classmethod
    def ensure_user(cls, tg_id, full_name="", username=""):
        """يرجع المستخدم، ولو مش موجود يسجله تلقائياً"""
        u = cls.get_user(tg_id)
        if not u:
            cls.create_user(tg_id, username, full_name)
            u = cls.get_user(tg_id)
        return u

    @classmethod
    def create_user(cls, tg_id, username, full_name, ref_code=None):
        my_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        referred_by = None
        if ref_code:
            conn = cls.get_conn()
            r = conn.execute("SELECT tg_id FROM users WHERE referral_code=?", (ref_code,)).fetchone()
            conn.close()
            if r and r["tg_id"] != tg_id:
                referred_by = r["tg_id"]
        conn = cls.get_conn()
        try:
            welcome_pts = int(cls.get_config("welcome_points", "10"))
            conn.execute("""INSERT INTO users(tg_id,username,full_name,referral_code,referred_by,points)
                VALUES(?,?,?,?,?,?)""",
                (tg_id, username or '', full_name or '', my_code, referred_by, welcome_pts))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return None
        # لا تعطي نقاط الإحالة هنا — ستُعطى بعد اشتراك المستخدم الجديد في القنوات الإجبارية
        conn.close()
        return referred_by

    @classmethod
    def get_or_create(cls, tg_id, username, full_name, ref_code=None):
        u = cls.get_user(tg_id)
        if not u:
            rb = cls.create_user(tg_id, username, full_name, ref_code)
            return cls.get_user(tg_id), rb, True
        return u, None, False

    @classmethod
    def update_user(cls, tg_id, **kw):
        if not kw:
            return
        fields = ", ".join(f"{k}=?" for k in kw)
        conn = cls.get_conn()
        conn.execute(f"UPDATE users SET {fields} WHERE tg_id=?", list(kw.values()) + [tg_id])
        conn.commit()
        conn.close()

    @classmethod
    def add_points(cls, tg_id, pts):
        conn = cls.get_conn()
        conn.execute("UPDATE users SET points=points+? WHERE tg_id=?", (pts, tg_id))
        conn.commit()
        conn.close()

    @classmethod
    def deduct_points(cls, tg_id, pts):
        conn = cls.get_conn()
        u = conn.execute("SELECT points FROM users WHERE tg_id=?", (tg_id,)).fetchone()
        if not u or u["points"] < pts:
            conn.close()
            return False
        conn.execute("UPDATE users SET points=points-? WHERE tg_id=?", (pts, tg_id))
        conn.commit()
        new_pts = u["points"] - pts
        conn.close()
        # إشعار انخفاض الرصيد
        try:
            threshold = int(db.get_config("low_points_alert", "50"))
            if threshold > 0 and new_pts <= threshold and u["points"] > threshold:
                threading.Thread(target=_send_low_points_alert,
                                 args=(tg_id, new_pts, threshold), daemon=True).start()
        except:
            pass
        return True

    @classmethod
    def claim_daily(cls, tg_id):
        today = date.today().isoformat()
        conn = cls.get_conn()
        u = conn.execute("SELECT last_daily_gift FROM users WHERE tg_id=?", (tg_id,)).fetchone()
        if not u or u["last_daily_gift"] == today:
            conn.close()
            return False, 0
        pts = int(cls.get_config("daily_gift_points", "5"))
        conn.execute("UPDATE users SET points=points+?,last_daily_gift=? WHERE tg_id=?",
                     (pts, today, tg_id))
        conn.commit()
        conn.close()
        return True, pts

    @classmethod
    def claim_weekly(cls, tg_id):
        today = date.today()
        conn = cls.get_conn()
        u = conn.execute("SELECT last_weekly_gift FROM users WHERE tg_id=?", (tg_id,)).fetchone()
        if not u:
            conn.close()
            return False, 0, 0
        last = u["last_weekly_gift"] or ""
        if last:
            try:
                d = date.fromisoformat(last)
                left = 7 - (today - d).days
                if left > 0:
                    conn.close()
                    return False, 0, left
            except:
                pass
        pts = int(cls.get_config("weekly_gift_points", "50"))
        conn.execute("UPDATE users SET points=points+?,last_weekly_gift=? WHERE tg_id=?",
                     (pts, today.isoformat(), tg_id))
        conn.commit()
        conn.close()
        return True, pts, 0

    @classmethod
    def can_spin(cls, tg_id):
        hrs = float(cls.get_config("wheel_cooldown_hrs", "6"))
        conn = cls.get_conn()
        u = conn.execute("SELECT last_wheel_spin FROM users WHERE tg_id=?", (tg_id,)).fetchone()
        conn.close()
        if not u or not u["last_wheel_spin"]:
            return True, 0
        try:
            last = datetime.fromisoformat(u["last_wheel_spin"])
            diff = (datetime.now() - last).total_seconds() / 3600
            left = hrs - diff
            if left > 0:
                return False, round(left, 1)
        except:
            pass
        return True, 0

    @classmethod
    def mark_spin(cls, tg_id):
        conn = cls.get_conn()
        conn.execute("UPDATE users SET last_wheel_spin=? WHERE tg_id=?",
                     (datetime.now().isoformat(), tg_id))
        conn.commit()
        conn.close()

    @classmethod
    def get_all_users(cls):
        conn = cls.get_conn()
        u = conn.execute("SELECT * FROM users WHERE is_banned=0").fetchall()
        conn.close()
        return u

    @classmethod
    def get_users_count(cls):
        conn = cls.get_conn()
        n = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        conn.close()
        return n

    @classmethod
    def get_top_referrers(cls, limit=5):
        conn = cls.get_conn()
        rows = conn.execute("""
            SELECT u.tg_id, u.full_name, u.username,
                   COUNT(r.referred_id) as ref_count,
                   COALESCE(SUM(r.points_awarded),0) as total_pts
            FROM users u
            LEFT JOIN referral_log r ON r.referrer_id = u.tg_id
            GROUP BY u.tg_id
            HAVING ref_count > 0
            ORDER BY ref_count DESC
            LIMIT ?
        """, (limit,)).fetchall()
        conn.close()
        return rows

    @classmethod
    def get_referral_count(cls, tg_id):
        conn = cls.get_conn()
        n = conn.execute("SELECT COUNT(*) FROM users WHERE referred_by=?", (tg_id,)).fetchone()[0]
        conn.close()
        return n

    @classmethod
    def get_referral_log_count(cls):
        conn = cls.get_conn()
        n = conn.execute("SELECT COUNT(*) FROM referral_log").fetchone()[0]
        conn.close()
        return n

    # ─── الطلبات ──────────────────────────────────────────────────
    @classmethod
    def create_order(cls, user_id, svc_id, svc_name, link, qty, charge, pts=0, api_id=None, app_name="", site_id=None):
        conn = cls.get_conn()
        cur = conn.cursor()
        cur.execute("""INSERT INTO orders(user_id,service_id,service_name,app_name,link,
            quantity,charge,points_used,api_order_id,status,site_id,pending_approval) VALUES(?,?,?,?,?,?,?,?,?,?,?,1)""",
            (user_id, svc_id, svc_name, app_name, link, qty, charge, pts, api_id, "pending", site_id))
        oid = cur.lastrowid
        conn.commit()
        conn.close()
        return oid

    @classmethod
    def get_user_orders(cls, tg_id, limit=10):
        conn = cls.get_conn()
        rows = conn.execute("SELECT * FROM orders WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
                            (tg_id, limit)).fetchall()
        conn.close()
        return rows

    @classmethod
    def get_user_orders_count(cls, tg_id):
        conn = cls.get_conn()
        n = conn.execute("SELECT COUNT(*) FROM orders WHERE user_id=?", (tg_id,)).fetchone()[0]
        conn.close()
        return n

    @classmethod
    def get_total_completed_orders(cls):
        conn = cls.get_conn()
        n1 = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        n2 = conn.execute("SELECT COUNT(*) FROM user_free_claims").fetchone()[0]
        base = int(cls.get_config("base_orders_count", "0"))
        conn.close()
        return n1 + n2 + base

    @classmethod
    def get_order(cls, oid):
        conn = cls.get_conn()
        o = conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
        conn.close()
        return o

    @classmethod
    def update_order(cls, oid, status, api_id=None):
        conn = cls.get_conn()
        if api_id:
            conn.execute("UPDATE orders SET status=?,api_order_id=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
                         (status, api_id, oid))
        else:
            conn.execute("UPDATE orders SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
                         (status, oid))
        conn.commit()
        conn.close()

    @classmethod
    def mark_notified(cls, oid):
        conn = cls.get_conn()
        conn.execute("UPDATE orders SET notified_done=1 WHERE id=?", (oid,))
        conn.commit()
        conn.close()

    @classmethod
    def approve_order(cls, oid):
        """موافقة على طلب SMM وتنفيذه"""
        conn = cls.get_conn()
        conn.execute("UPDATE orders SET pending_approval=0 WHERE id=?", (oid,))
        conn.commit()
        conn.close()

    @classmethod
    def reject_order(cls, oid):
        """رفض طلب SMM واسترداد النقاط"""
        conn = cls.get_conn()
        o = conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
        # ✅ FIX: نتحقق أن الطلب pending_approval=1 وليس مكتمل/ملغي → نمنع استرداد نقاط مزدوج
        if o and o["pending_approval"] == 1 and o["status"] not in ("completed", "canceled", "partial"):
            conn.execute("UPDATE users SET points=points+? WHERE tg_id=?",
                         (o["points_used"], o["user_id"]))
            conn.execute("UPDATE orders SET status='canceled', pending_approval=0 WHERE id=?", (oid,))
            conn.commit()
        conn.close()
        return o

    @classmethod
    def get_pending_orders(cls):
        """طلبات SMM تنتظر الموافقة"""
        conn = cls.get_conn()
        rows = conn.execute(
            "SELECT * FROM orders WHERE pending_approval=1 ORDER BY created_at DESC"
        ).fetchall()
        conn.close()
        return rows

    # ─── المتجر ───────────────────────────────────────────────────
    @classmethod
    def get_store_products(cls, only_active=True):
        conn = cls.get_conn()
        q = "SELECT * FROM store_products"
        if only_active:
            q += " WHERE is_active=1"
        q += " ORDER BY id"
        r = conn.execute(q).fetchall()
        conn.close()
        return r

    @classmethod
    def get_store_product(cls, pid):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM store_products WHERE id=?", (pid,)).fetchone()
        conn.close()
        return r

    @classmethod
    def add_store_product(cls, name, desc, emoji, price, stock=-1):
        conn = cls.get_conn()
        cur = conn.cursor()
        cur.execute("INSERT INTO store_products(name,description,emoji,price,stock) VALUES(?,?,?,?,?)",
                    (name, desc, emoji, price, stock))
        pid = cur.lastrowid
        conn.commit()
        conn.close()
        return pid

    @classmethod
    def delete_store_product(cls, pid):
        conn = cls.get_conn()
        conn.execute("DELETE FROM store_products WHERE id=?", (pid,))
        conn.commit()
        conn.close()

    @classmethod
    def toggle_store_product(cls, pid):
        conn = cls.get_conn()
        conn.execute("UPDATE store_products SET is_active=1-is_active WHERE id=?", (pid,))
        conn.commit()
        conn.close()

    @classmethod
    def create_store_order(cls, user_id, product_id, product_name, points):
        conn = cls.get_conn()
        cur = conn.cursor()
        cur.execute("""INSERT INTO store_orders(user_id,product_id,product_name,points_used)
                       VALUES(?,?,?,?)""", (user_id, product_id, product_name, points))
        oid = cur.lastrowid
        conn.commit()
        conn.close()
        return oid

    @classmethod
    def get_store_order(cls, oid):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM store_orders WHERE id=?", (oid,)).fetchone()
        conn.close()
        return r

    @classmethod
    def approve_store_order(cls, oid):
        conn = cls.get_conn()
        conn.execute("UPDATE store_orders SET pending_approval=0, status='approved' WHERE id=?", (oid,))
        conn.commit()
        conn.close()

    @classmethod
    def reject_store_order(cls, oid):
        conn = cls.get_conn()
        o = conn.execute("SELECT * FROM store_orders WHERE id=?", (oid,)).fetchone()
        # ✅ FIX: نتحقق من الحالة قبل استرداد النقاط — يمنع استرداد مزدوج
        if o and o["pending_approval"] == 1 and o["status"] not in ("approved", "rejected"):
            conn.execute("UPDATE users SET points=points+? WHERE tg_id=?",
                         (o["points_used"], o["user_id"]))
            conn.execute("UPDATE store_orders SET status='rejected', pending_approval=0 WHERE id=?", (oid,))
            conn.commit()
        conn.close()
        return o

    @classmethod
    def get_pending_store_orders(cls):
        conn = cls.get_conn()
        rows = conn.execute(
            "SELECT * FROM store_orders WHERE pending_approval=1 ORDER BY created_at DESC"
        ).fetchall()
        conn.close()
        return rows

    @classmethod
    def get_user_store_orders(cls, tg_id, limit=10):
        conn = cls.get_conn()
        rows = conn.execute("SELECT * FROM store_orders WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
                            (tg_id, limit)).fetchall()
        conn.close()
        return rows

    # ─── طلبات الشحن ──────────────────────────────────────────
    @classmethod
    def create_recharge_request(cls, user_id, method, photo_id="", amount=0):
        conn = cls.get_conn()
        cur = conn.cursor()
        cur.execute("INSERT INTO recharge_requests(user_id,method,photo_id,amount) VALUES(?,?,?,?)",
                    (user_id, method, photo_id, amount))
        rid = cur.lastrowid
        conn.commit()
        conn.close()
        return rid

    @classmethod
    def get_recharge_request(cls, rid):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM recharge_requests WHERE id=?", (rid,)).fetchone()
        conn.close()
        return r

    @classmethod
    def approve_recharge(cls, rid, points):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM recharge_requests WHERE id=?", (rid,)).fetchone()
        if r and r["status"] == "pending":
            conn.execute("UPDATE users SET points=points+? WHERE tg_id=?", (points, r["user_id"]))
            conn.execute("UPDATE recharge_requests SET status='approved', points=? WHERE id=?", (points, rid))
            conn.commit()
            r = conn.execute("SELECT * FROM recharge_requests WHERE id=?", (rid,)).fetchone()
        conn.close()
        return r

    @classmethod
    def reject_recharge(cls, rid, note=""):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM recharge_requests WHERE id=?", (rid,)).fetchone()
        if r and r["status"] == "pending":
            conn.execute("UPDATE recharge_requests SET status='rejected', note=? WHERE id=?", (note, rid))
            conn.commit()
        conn.close()
        return r

    @classmethod
    def get_pending_recharges(cls):
        conn = cls.get_conn()
        rows = conn.execute(
            "SELECT * FROM recharge_requests WHERE status='pending' ORDER BY created_at DESC"
        ).fetchall()
        conn.close()
        return rows

    # ─── كوبونات ──────────────────────────────────────────────
    @classmethod
    def get_coupon(cls, code):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM coupons WHERE code=? AND is_active=1", (code.upper(),)).fetchone()
        conn.close()
        return r

    @classmethod
    def get_coupon_by_id(cls, cid):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM coupons WHERE id=?", (cid,)).fetchone()
        conn.close()
        return r

    @classmethod
    def get_all_coupons(cls):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM coupons ORDER BY created_at DESC").fetchall()
        conn.close()
        return r

    @classmethod
    def add_coupon(cls, code, discount, max_uses=-1):
        conn = cls.get_conn()
        try:
            conn.execute("INSERT INTO coupons(code,discount,max_uses) VALUES(?,?,?)",
                         (code.upper(), discount, max_uses))
            conn.commit()
            result = True
        except:
            result = False
        conn.close()
        return result

    @classmethod
    def delete_coupon(cls, cid):
        conn = cls.get_conn()
        conn.execute("DELETE FROM coupons WHERE id=?", (cid,))
        conn.commit()
        conn.close()

    @classmethod
    def toggle_coupon(cls, cid):
        conn = cls.get_conn()
        conn.execute("UPDATE coupons SET is_active=1-is_active WHERE id=?", (cid,))
        conn.commit()
        conn.close()

    @classmethod
    def user_used_coupon(cls, user_id, coupon_id):
        conn = cls.get_conn()
        r = conn.execute("SELECT 1 FROM coupon_uses WHERE user_id=? AND coupon_id=?",
                         (user_id, coupon_id)).fetchone()
        conn.close()
        return r is not None

    @classmethod
    def mark_coupon_used(cls, user_id, coupon_id):
        conn = cls.get_conn()
        conn.execute("INSERT OR IGNORE INTO coupon_uses(user_id,coupon_id) VALUES(?,?)",
                     (user_id, coupon_id))
        conn.execute("UPDATE coupons SET used_count=used_count+1 WHERE id=?", (coupon_id,))
        conn.commit()
        conn.close()

    # ─── ليدربورد ─────────────────────────────────────────────
    @classmethod
    def get_leaderboard_points(cls, limit=10):
        conn = cls.get_conn()
        r = conn.execute(
            "SELECT tg_id, full_name, username, points FROM users ORDER BY points DESC LIMIT ?",
            (limit,)).fetchall()
        conn.close()
        return r

    @classmethod
    def get_leaderboard_orders(cls, limit=10):
        conn = cls.get_conn()
        r = conn.execute(
            "SELECT user_id, COUNT(*) as cnt, SUM(points_used) as total_pts FROM orders "
            "GROUP BY user_id ORDER BY cnt DESC LIMIT ?", (limit,)).fetchall()
        conn.close()
        return r

    # ─── إحصائيات التقرير ─────────────────────────────────────
    @classmethod
    def get_daily_stats(cls):
        conn = cls.get_conn()
        today = datetime.now().strftime("%Y-%m-%d")
        stats = {}
        stats["new_users"]    = conn.execute(
            "SELECT COUNT(*) FROM users WHERE join_date LIKE ?", (today+"%",)).fetchone()[0]
        stats["total_users"]  = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        stats["new_orders"]   = conn.execute(
            "SELECT COUNT(*) FROM orders WHERE created_at LIKE ?", (today+"%",)).fetchone()[0]
        stats["total_orders"] = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        stats["points_spent"] = conn.execute(
            "SELECT COALESCE(SUM(points_used),0) FROM orders WHERE created_at LIKE ?",
            (today+"%",)).fetchone()[0]
        stats["store_orders"] = conn.execute(
            "SELECT COUNT(*) FROM store_orders WHERE created_at LIKE ?", (today+"%",)).fetchone()[0]
        stats["recharges"]    = conn.execute(
            "SELECT COUNT(*) FROM recharge_requests WHERE status='approved' AND created_at LIKE ?",
            (today+"%",)).fetchone()[0]
        conn.close()
        return stats

    @classmethod
    def get_orders_stats(cls):
        conn = cls.get_conn()
        total   = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        today   = conn.execute("SELECT COUNT(*) FROM orders WHERE DATE(created_at)=DATE('now')").fetchone()[0]
        revenue = conn.execute("SELECT COALESCE(SUM(charge),0) FROM orders").fetchone()[0]
        trev    = conn.execute("SELECT COALESCE(SUM(charge),0) FROM orders WHERE DATE(created_at)=DATE('now')").fetchone()[0]
        tpts    = conn.execute("SELECT COALESCE(SUM(points_used),0) FROM orders").fetchone()[0]
        conn.close()
        return total, today, revenue, trev, tpts

    # ─── الإعدادات ────────────────────────────────────────────────
    @classmethod
    def get_config(cls, key, default=""):
        conn = cls.get_conn()
        r = conn.execute("SELECT value FROM config WHERE key=?", (key,)).fetchone()
        conn.close()
        return r["value"] if r else default

    @classmethod
    def set_config(cls, key, value):
        conn = cls.get_conn()
        conn.execute("INSERT OR REPLACE INTO config(key,value) VALUES(?,?)", (key, value))
        conn.commit()
        conn.close()

    @classmethod
    def get_all_config(cls):
        conn = cls.get_conn()
        rows = conn.execute("SELECT key, value FROM config ORDER BY key").fetchall()
        conn.close()
        return rows

    # ─── رموز تعبيرية مميزة للأزرار (Custom Emoji IDs) ────────────
    @classmethod
    def get_btn_emoji(cls, cb):
        """جلب ID الرمز التعبيري المميز المخصص لزر معين (callback_data)."""
        if not cb:
            return ""
        return cls.get_config(f"btn_emoji:{cb}", "")

    @classmethod
    def set_btn_emoji(cls, cb, emoji_id):
        """ضبط ID الرمز التعبيري لزر معين. لو emoji_id فارغ يتم الحذف."""
        if not cb:
            return
        key = f"btn_emoji:{cb}"
        if emoji_id:
            cls.set_config(key, str(emoji_id))
        else:
            conn = cls.get_conn()
            conn.execute("DELETE FROM config WHERE key=?", (key,))
            conn.commit()
            conn.close()

    @classmethod
    def list_btn_emojis(cls):
        """إرجاع dict {cb: emoji_id} لكل الأزرار المضبوطة."""
        conn = cls.get_conn()
        rows = conn.execute(
            "SELECT key, value FROM config WHERE key LIKE 'btn_emoji:%'"
        ).fetchall()
        conn.close()
        prefix = "btn_emoji:"
        return {r["key"][len(prefix):]: r["value"] for r in rows if r["value"]}

    @classmethod
    def clear_all_btn_emojis(cls):
        """مسح كل رموز الأزرار التعبيرية المميزة."""
        conn = cls.get_conn()
        conn.execute("DELETE FROM config WHERE key LIKE 'btn_emoji:%'")
        conn.commit()
        conn.close()

    # ─── القنوات الإجبارية ────────────────────────────────────────
    @classmethod
    def get_mandatory_channels(cls):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM mandatory_channels").fetchall()
        conn.close()
        return r

    @classmethod
    def add_mandatory_channel(cls, ch_id, name, url, target=0):
        conn = cls.get_conn()
        try:
            conn.execute("""INSERT INTO mandatory_channels(channel_id,channel_name,channel_url,target_members,current_members)
                VALUES(?,?,?,?,0)""", (ch_id, name, url, target))
            conn.commit()
            conn.close()
            return True
        except:
            conn.close()
            return False

    @classmethod
    def remove_mandatory_channel(cls, ch_id):
        conn = cls.get_conn()
        conn.execute("DELETE FROM mandatory_channels WHERE channel_id=?", (ch_id,))
        conn.commit()
        conn.close()

    @classmethod
    def record_join(cls, user_id, ch_id):
        conn = cls.get_conn()
        try:
            cur = conn.execute("INSERT OR IGNORE INTO mandatory_joins(user_id,channel_id) VALUES(?,?)",
                               (user_id, ch_id))
            if cur.rowcount > 0:
                conn.execute("UPDATE mandatory_channels SET current_members=current_members+1 WHERE channel_id=?", (ch_id,))
                conn.commit()
                r = conn.execute("SELECT target_members,current_members FROM mandatory_channels WHERE channel_id=?",
                                 (ch_id,)).fetchone()
                if r and r["target_members"] > 0 and r["current_members"] >= r["target_members"]:
                    conn.execute("DELETE FROM mandatory_channels WHERE channel_id=?", (ch_id,))
                    conn.commit()
        except:
            pass
        conn.close()

    # ─── قنوات النقاط ─────────────────────────────────────────────
    @classmethod
    def get_points_channels(cls):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM points_channels").fetchall()
        conn.close()
        return r

    @classmethod
    def add_points_channel(cls, ch_id, name, url, pts):
        conn = cls.get_conn()
        try:
            conn.execute("INSERT INTO points_channels(channel_id,channel_name,channel_url,points_reward) VALUES(?,?,?,?)",
                         (ch_id, name, url, pts))
            conn.commit()
            conn.close()
            return True
        except:
            conn.close()
            return False

    @classmethod
    def remove_points_channel(cls, ch_id):
        conn = cls.get_conn()
        conn.execute("DELETE FROM points_channels WHERE channel_id=?", (ch_id,))
        conn.commit()
        conn.close()

    @classmethod
    def has_channel_pts(cls, uid, ch_id):
        conn = cls.get_conn()
        r = conn.execute("SELECT 1 FROM user_channel_points WHERE user_id=? AND channel_id=?",
                         (uid, ch_id)).fetchone()
        conn.close()
        return r is not None

    @classmethod
    def mark_channel_pts(cls, uid, ch_id):
        conn = cls.get_conn()
        conn.execute("INSERT OR IGNORE INTO user_channel_points(user_id,channel_id) VALUES(?,?)", (uid, ch_id))
        conn.commit()
        conn.close()

    # ─── قنوات الطلبات ────────────────────────────────────────────
    @classmethod
    def get_order_channels(cls):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM order_channels WHERE is_active=1").fetchall()
        conn.close()
        return r

    @classmethod
    def add_order_channel(cls, ch_id, name):
        conn = cls.get_conn()
        try:
            conn.execute("INSERT INTO order_channels(channel_id,channel_name) VALUES(?,?)", (ch_id, name))
            conn.commit()
            conn.close()
            return True
        except:
            conn.close()
            return False

    @classmethod
    def remove_order_channel(cls, ch_id):
        conn = cls.get_conn()
        conn.execute("DELETE FROM order_channels WHERE channel_id=?", (ch_id,))
        conn.commit()
        conn.close()

    @classmethod
    def get_users_log_channels(cls):
        conn = cls.get_conn()
        try:
            r = conn.execute("SELECT * FROM users_log_channels WHERE is_active=1").fetchall()
        except:
            r = []
        conn.close()
        return r

    @classmethod
    def add_users_log_channel(cls, ch_id, name):
        conn = cls.get_conn()
        try:
            conn.execute("INSERT INTO users_log_channels(channel_id,channel_name) VALUES(?,?)", (ch_id, name))
            conn.commit()
            conn.close()
            return True
        except:
            conn.close()
            return False

    @classmethod
    def remove_users_log_channel(cls, ch_id):
        conn = cls.get_conn()
        conn.execute("DELETE FROM users_log_channels WHERE channel_id=?", (ch_id,))
        conn.commit()
        conn.close()

    # ─── أكواد الدعوة ─────────────────────────────────────────────
    @classmethod
    def create_invite(cls, code, pts, max_uses=0):
        conn = cls.get_conn()
        try:
            conn.execute("INSERT INTO invite_links(code,points_reward,max_uses) VALUES(?,?,?)",
                         (code, pts, max_uses))
            conn.commit()
            conn.close()
            return True
        except:
            conn.close()
            return False

    @classmethod
    def get_invites(cls):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM invite_links ORDER BY created_at DESC").fetchall()
        conn.close()
        return r

    @classmethod
    def delete_invite(cls, code):
        conn = cls.get_conn()
        conn.execute("DELETE FROM invite_links WHERE code=?", (code,))
        conn.commit()
        conn.close()

    @classmethod
    def claim_invite(cls, uid, code):
        conn = cls.get_conn()
        lnk = conn.execute("SELECT * FROM invite_links WHERE code=?", (code,)).fetchone()
        if not lnk:
            conn.close()
            return False, 0, "الكود غير موجود"
        if not lnk["is_active"]:
            conn.close()
            return False, 0, "الكود غير نشط"
        if lnk["max_uses"] > 0 and lnk["current_uses"] >= lnk["max_uses"]:
            conn.close()
            return False, 0, "الكود وصل للحد الأقصى"
        claimed = conn.execute("SELECT 1 FROM user_invite_claims WHERE user_id=? AND invite_code=?",
                               (uid, code)).fetchone()
        if claimed:
            conn.close()
            return False, 0, "استخدمت هذا الكود من قبل"
        pts = lnk["points_reward"]
        try:
            conn.execute("INSERT INTO user_invite_claims(user_id,invite_code) VALUES(?,?)", (uid, code))
            conn.execute("UPDATE invite_links SET current_uses=current_uses+1 WHERE code=?", (code,))
            conn.execute("UPDATE users SET points=points+? WHERE tg_id=?", (pts, uid))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return False, 0, "استخدمت هذا الكود من قبل"
        conn.close()
        return True, pts, ""

    # ─── الأقسام ──────────────────────────────────────────────────
    @classmethod
    def get_apps(cls, only_active=True):
        conn = cls.get_conn()
        q = "SELECT * FROM apps" + (" WHERE is_active=1" if only_active else "") + " ORDER BY sort_order,id"
        r = conn.execute(q).fetchall()
        conn.close()
        return r

    @classmethod
    def get_app(cls, app_id):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM apps WHERE id=?", (app_id,)).fetchone()
        conn.close()
        return r

    @classmethod
    def add_app(cls, name, emoji=""):
        conn = cls.get_conn()
        cur = conn.cursor()
        cur.execute("INSERT INTO apps(name,emoji) VALUES(?,?)", (name, emoji))
        aid = cur.lastrowid
        conn.commit()
        conn.close()
        return aid

    @classmethod
    def update_app(cls, app_id, name=None, emoji=None):
        fields = []
        params = []
        if name is not None:
            fields.append("name=?")
            params.append(name)
        if emoji is not None:
            fields.append("emoji=?")
            params.append(emoji)
        if not fields:
            return
        params.append(app_id)
        conn = cls.get_conn()
        conn.execute(f"UPDATE apps SET {', '.join(fields)} WHERE id=?", params)
        conn.commit()
        conn.close()

    @classmethod
    def delete_app(cls, app_id):
        conn = cls.get_conn()
        conn.execute("DELETE FROM app_services WHERE app_id=?", (app_id,))
        conn.execute("DELETE FROM apps WHERE id=?", (app_id,))
        conn.commit()
        conn.close()

    # ─── خدمات الأقسام ────────────────────────────────────────────
    @classmethod
    def get_app_services(cls, app_id, only_active=True):
        conn = cls.get_conn()
        q = "SELECT * FROM app_services WHERE app_id=?" + (" AND is_active=1" if only_active else "") + " ORDER BY id"
        r = conn.execute(q, (app_id,)).fetchall()
        conn.close()
        return r

    @classmethod
    def get_service(cls, sid):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM app_services WHERE id=?", (sid,)).fetchone()
        conn.close()
        return r

    @classmethod
    def add_service(cls, app_id, name, emoji, api_id, pts_per_1000, mn, mx, rate, site_id=None):
        conn = cls.get_conn()
        conn.execute("""INSERT INTO app_services(app_id,name,emoji,api_service_id,points_per_1000,min_qty,max_qty,rate_per_1000,site_id)
            VALUES(?,?,?,?,?,?,?,?,?)""", (app_id, name, emoji, api_id, pts_per_1000, mn, mx, rate, site_id))
        conn.commit()
        conn.close()

    @classmethod
    def update_service(cls, sid, name=None, emoji=None):
        fields = []
        params = []
        if name is not None:
            fields.append("name=?")
            params.append(name)
        if emoji is not None:
            fields.append("emoji=?")
            params.append(emoji)
        if not fields:
            return
        params.append(sid)
        conn = cls.get_conn()
        conn.execute(f"UPDATE app_services SET {', '.join(fields)} WHERE id=?", params)
        conn.commit()
        conn.close()

    @classmethod
    def delete_service(cls, sid):
        conn = cls.get_conn()
        conn.execute("DELETE FROM app_services WHERE id=?", (sid,))
        conn.commit()
        conn.close()

    # ─── خدمات VIP ───────────────────────────────────────────────
    @classmethod
    def get_mall_apps(cls, only_active=True):
        conn = cls.get_conn()
        q = "SELECT * FROM mall_apps" + (" WHERE is_active=1" if only_active else "") + " ORDER BY sort_order,id"
        r = conn.execute(q).fetchall()
        conn.close()
        return r

    @classmethod
    def get_mall_app(cls, app_id):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM mall_apps WHERE id=?", (app_id,)).fetchone()
        conn.close()
        return r

    @classmethod
    def add_mall_app(cls, name, emoji="🏪"):
        conn = cls.get_conn()
        cur = conn.cursor()
        cur.execute("INSERT INTO mall_apps(name,emoji) VALUES(?,?)", (name, emoji))
        aid = cur.lastrowid
        conn.commit()
        conn.close()
        return aid

    @classmethod
    def delete_mall_app(cls, app_id):
        conn = cls.get_conn()
        conn.execute("DELETE FROM mall_services WHERE mall_app_id=?", (app_id,))
        conn.execute("DELETE FROM mall_apps WHERE id=?", (app_id,))
        conn.commit()
        conn.close()

    @classmethod
    def get_mall_services(cls, app_id, only_active=True):
        conn = cls.get_conn()
        q = "SELECT * FROM mall_services WHERE mall_app_id=?" + (" AND is_active=1" if only_active else "") + " ORDER BY id"
        r = conn.execute(q, (app_id,)).fetchall()
        conn.close()
        return r

    @classmethod
    def get_mall_service(cls, sid):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM mall_services WHERE id=?", (sid,)).fetchone()
        conn.close()
        return r

    @classmethod
    def add_mall_service(cls, app_id, name, emoji, api_id, pts_per_1000, mn, mx, rate, site_id=None):
        conn = cls.get_conn()
        conn.execute("""INSERT INTO mall_services(mall_app_id,name,emoji,api_service_id,points_per_1000,min_qty,max_qty,rate_per_1000,site_id)
            VALUES(?,?,?,?,?,?,?,?,?)""", (app_id, name, emoji, api_id, pts_per_1000, mn, mx, rate, site_id))
        conn.commit()
        conn.close()

    @classmethod
    def delete_mall_service(cls, sid):
        conn = cls.get_conn()
        conn.execute("DELETE FROM mall_services WHERE id=?", (sid,))
        conn.commit()
        conn.close()

    # ─── مواقع SMM ────────────────────────────────────────────────
    @classmethod
    def get_smm_sites(cls, only_active=False):
        conn = cls.get_conn()
        q = "SELECT * FROM smm_sites" + (" WHERE is_active=1" if only_active else "") + " ORDER BY id"
        r = conn.execute(q).fetchall()
        conn.close()
        return r

    @classmethod
    def get_smm_site(cls, site_id):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM smm_sites WHERE id=?", (site_id,)).fetchone()
        conn.close()
        return r

    @classmethod
    def add_smm_site(cls, name, api_url, api_key):
        conn = cls.get_conn()
        cur = conn.cursor()
        cur.execute("INSERT INTO smm_sites(name,api_url,api_key) VALUES(?,?,?)", (name, api_url, api_key))
        sid = cur.lastrowid
        conn.commit()
        conn.close()
        return sid

    @classmethod
    def delete_smm_site(cls, site_id):
        conn = cls.get_conn()
        conn.execute("DELETE FROM smm_sites WHERE id=?", (site_id,))
        conn.commit()
        conn.close()

    @classmethod
    def toggle_smm_site(cls, site_id):
        conn = cls.get_conn()
        conn.execute("UPDATE smm_sites SET is_active=1-is_active WHERE id=?", (site_id,))
        conn.commit()
        conn.close()

    # ─── عجلة الحظ ────────────────────────────────────────────────
    @classmethod
    def get_wheel_prizes(cls, only_active=True):
        conn = cls.get_conn()
        q = "SELECT * FROM wheel_prizes" + (" WHERE is_active=1" if only_active else "") + " ORDER BY points ASC"
        r = conn.execute(q).fetchall()
        conn.close()
        return r

    @classmethod
    def add_wheel_prize(cls, pts, weight, emoji="", label=""):
        conn = cls.get_conn()
        conn.execute("INSERT INTO wheel_prizes(points,weight,emoji,label) VALUES(?,?,?,?)",
                     (pts, weight, emoji, label))
        conn.commit()
        conn.close()

    @classmethod
    def delete_wheel_prize(cls, pid):
        conn = cls.get_conn()
        conn.execute("DELETE FROM wheel_prizes WHERE id=?", (pid,))
        conn.commit()
        conn.close()

    @classmethod
    def toggle_wheel_prize(cls, pid):
        conn = cls.get_conn()
        conn.execute("UPDATE wheel_prizes SET is_active=1-is_active WHERE id=?", (pid,))
        conn.commit()
        conn.close()

    # ─── الخدمات المجانية ─────────────────────────────────────────
    @classmethod
    def get_free_services(cls, only_active=True):
        conn = cls.get_conn()
        q = "SELECT * FROM free_services" + (" WHERE is_active=1" if only_active else "") + " ORDER BY id"
        r = conn.execute(q).fetchall()
        conn.close()
        return r

    @classmethod
    def get_free_service(cls, sid):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM free_services WHERE id=?", (sid,)).fetchone()
        conn.close()
        return r

    @classmethod
    def add_free_service(cls, name, desc, api_id, daily_limit, mn, mx, site_id=None):
        conn = cls.get_conn()
        conn.execute("""INSERT INTO free_services(name,description,api_service_id,daily_limit,min_qty,max_qty,site_id)
            VALUES(?,?,?,?,?,?,?)""", (name, desc, api_id, daily_limit, mn, mx, site_id))
        conn.commit()
        conn.close()

    @classmethod
    def delete_free_service(cls, sid):
        conn = cls.get_conn()
        conn.execute("DELETE FROM free_services WHERE id=?", (sid,))
        conn.commit()
        conn.close()

    @classmethod
    def get_free_claim_count_today(cls, uid, sid):
        today = date.today().isoformat()
        conn = cls.get_conn()
        n = conn.execute("SELECT COUNT(*) FROM user_free_claims WHERE user_id=? AND service_id=? AND claim_date=?",
                         (uid, sid, today)).fetchone()[0]
        conn.close()
        return n

    @classmethod
    def get_free_claim_count_today_total(cls, uid):
        today = date.today().isoformat()
        conn = cls.get_conn()
        n = conn.execute("SELECT COUNT(*) FROM user_free_claims WHERE user_id=? AND claim_date=?",
                         (uid, today)).fetchone()[0]
        conn.close()
        return n

    @classmethod
    def add_free_claim(cls, uid, sid, qty, link, api_id="", status="pending"):
        today = date.today().isoformat()
        conn = cls.get_conn()
        conn.execute("""INSERT INTO user_free_claims(user_id,service_id,claim_date,quantity,link,api_order_id,status)
            VALUES(?,?,?,?,?,?,?)""", (uid, sid, today, qty, link, api_id, status))
        conn.commit()
        conn.close()

    # ─── الأدمنية ─────────────────────────────────────────────────
    @classmethod
    def get_extra_admins(cls):
        conn = cls.get_conn()
        r = conn.execute("SELECT * FROM extra_admins").fetchall()
        conn.close()
        return r

    @classmethod
    def add_extra_admin(cls, tg_id, full_name=""):
        conn = cls.get_conn()
        try:
            conn.execute("INSERT INTO extra_admins(tg_id,full_name) VALUES(?,?)", (tg_id, full_name))
            conn.commit()
            conn.close()
            return True
        except:
            conn.close()
            return False

    @classmethod
    def remove_extra_admin(cls, tg_id):
        conn = cls.get_conn()
        conn.execute("DELETE FROM extra_admins WHERE tg_id=?", (tg_id,))
        conn.commit()
        conn.close()

    # ─── تصدير/استيراد قاعدة البيانات ────────────────────────────
    @classmethod
    def export_db_json(cls):
        """تصدير قاعدة البيانات كاملة كـ JSON — كل الجداول تلقائياً"""
        conn = cls.get_conn()
        data = {
            "_meta": {
                "created_at": datetime.now().isoformat(),
                "version": "V6_FULL",
            }
        }
        # جلب كل الجداول الموجودة تلقائياً (بما فيها btn_emoji وكل حاجة)
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()]
        for table in tables:
            try:
                rows = conn.execute(f"SELECT * FROM {table}").fetchall()
                data[table] = [dict(r) for r in rows]
            except:
                data[table] = []
        conn.close()
        return json.dumps(data, ensure_ascii=False, indent=2, default=str)

    @classmethod
    def import_db_json(cls, json_str):
        """استيراد قاعدة البيانات كاملة من JSON — كل الجداول تلقائياً"""
        try:
            data = json.loads(json_str)
            conn = cls.get_conn()
            c = conn.cursor()

            # ── جلب الجداول الموجودة في قاعدة الهدف ──
            existing_tables = {r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()}

            total_inserted = 0
            users_count  = 0
            orders_count = 0

            for table, rows in data.items():
                if table.startswith("_"):   # تخطي _meta
                    continue
                if table not in existing_tables:
                    continue
                if not rows:
                    continue

                # جلب أعمدة الجدول الموجودة فعلاً في قاعدة الهدف
                target_cols = {r[1] for r in c.execute(
                    f"PRAGMA table_info({table})"
                ).fetchall()}

                for row in rows:
                    # استخدام الأعمدة المشتركة فقط (تجنب أعمدة غير موجودة)
                    cols   = [k for k in row.keys() if k in target_cols]
                    if not cols:
                        continue
                    vals   = [row[k] for k in cols]
                    ph     = ", ".join(["?"] * len(cols))
                    cn     = ", ".join(cols)
                    try:
                        c.execute(f"INSERT OR REPLACE INTO {table} ({cn}) VALUES ({ph})", vals)
                        total_inserted += 1
                    except:
                        pass

                if table == "users":
                    users_count = len(rows)
                if table == "orders":
                    orders_count = len(rows)

            conn.commit()
            conn.close()
            return True, (
                f"✅ تم الاستيراد الكامل بنجاح!\n\n"
                f"👥 المستخدمون: {users_count:,}\n"
                f"📦 الطلبات: {orders_count:,}\n"
                f"📊 إجمالي السجلات: {total_inserted:,}"
            )
        except Exception as e:
            try:
                conn.close()
            except:
                pass
            return False, f"خطأ في الاستيراد: {e}"

    @classmethod
    def _import_db_json_OLD(cls, json_str):
        """نسخة قديمة — غير مستخدمة"""
        try:
            data = json.loads(json_str)
            conn = cls.get_conn()
            c = conn.cursor()

            # ── الإعدادات ──
            if "config" in data:
                for row in data["config"]:
                    c.execute("INSERT OR REPLACE INTO config(key,value) VALUES(?,?)",
                              (row["key"], row["value"]))

            # ── مواقع SMM ──
            if "smm_sites" in data:
                c.execute("DELETE FROM smm_sites")
                for row in data["smm_sites"]:
                    c.execute("""INSERT OR IGNORE INTO smm_sites(name,api_url,api_key,is_active,is_default)
                        VALUES(?,?,?,?,?)""",
                        (row.get("name",""), row.get("api_url",""), row.get("api_key",""),
                         row.get("is_active",1), row.get("is_default",0)))

            # ── الأقسام ──
            if "apps" in data:
                c.execute("DELETE FROM apps")
                for row in data["apps"]:
                    try:
                        c.execute("INSERT OR IGNORE INTO apps(id,name,emoji,is_active,sort_order) VALUES(?,?,?,?,?)",
                                  (row.get("id"), row.get("name",""), row.get("emoji","📱"),
                                   row.get("is_active",1), row.get("sort_order",0)))
                    except:
                        c.execute("INSERT OR IGNORE INTO apps(id,name,is_active,sort_order) VALUES(?,?,?,?)",
                                  (row.get("id"), row.get("name",""),
                                   row.get("is_active",1), row.get("sort_order",0)))

            # ── خدمات الأقسام ──
            if "app_services" in data:
                c.execute("DELETE FROM app_services")
                for row in data["app_services"]:
                    c.execute("""INSERT OR IGNORE INTO app_services
                        (id,app_id,name,emoji,api_service_id,site_id,points_per_1000,min_qty,max_qty,rate_per_1000,is_active)
                        VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                        (row.get("id"), row.get("app_id"), row.get("name",""),
                         row.get("emoji",""), row.get("api_service_id",""),
                         row.get("site_id"), row.get("points_per_1000",10),
                         row.get("min_qty",100), row.get("max_qty",100000),
                         row.get("rate_per_1000",0.5), row.get("is_active",1)))

            # ── Mall Apps ──
            if "mall_apps" in data:
                c.execute("DELETE FROM mall_apps")
                for row in data["mall_apps"]:
                    try:
                        c.execute("INSERT OR IGNORE INTO mall_apps(id,name,emoji,is_active,sort_order) VALUES(?,?,?,?,?)",
                                  (row.get("id"), row.get("name",""), row.get("emoji",""),
                                   row.get("is_active",1), row.get("sort_order",0)))
                    except: pass

            if "mall_services" in data:
                c.execute("DELETE FROM mall_services")
                for row in data["mall_services"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO mall_services
                            (id,mall_app_id,name,emoji,api_service_id,site_id,points_per_1000,min_qty,max_qty,rate_per_1000,is_active)
                            VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                            (row.get("id"), row.get("mall_app_id"), row.get("name",""),
                             row.get("emoji",""), row.get("api_service_id",""),
                             row.get("site_id"), row.get("points_per_1000",10),
                             row.get("min_qty",100), row.get("max_qty",100000),
                             row.get("rate_per_1000",0.5), row.get("is_active",1)))
                    except: pass

            # ── جوائز العجلة ──
            if "wheel_prizes" in data:
                c.execute("DELETE FROM wheel_prizes")
                for row in data["wheel_prizes"]:
                    c.execute("INSERT INTO wheel_prizes(points,weight,emoji,label,is_active) VALUES(?,?,?,?,?)",
                              (row.get("points",10), row.get("weight",10),
                               row.get("emoji",""), row.get("label",""), row.get("is_active",1)))

            # ── الخدمات المجانية ──
            if "free_services" in data:
                for row in data["free_services"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO free_services
                            (name,description,api_service_id,site_id,daily_limit,min_qty,max_qty,is_active)
                            VALUES(?,?,?,?,?,?,?,?)""",
                            (row.get("name",""), row.get("description",""),
                             row.get("api_service_id",""), row.get("site_id"),
                             row.get("daily_limit",1), row.get("min_qty",100),
                             row.get("max_qty",1000), row.get("is_active",1)))
                    except: pass

            # ── منتجات المتجر ──
            if "store_products" in data:
                for row in data["store_products"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO store_products
                            (id,name,description,emoji,price,stock,is_active)
                            VALUES(?,?,?,?,?,?,?)""",
                            (row.get("id"), row.get("name",""), row.get("description",""),
                             row.get("emoji","🛍️"), row.get("price",0),
                             row.get("stock",-1), row.get("is_active",1)))
                    except: pass

            # ── القنوات الإجبارية ──
            if "mandatory_channels" in data:
                for row in data["mandatory_channels"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO mandatory_channels
                            (channel_id,channel_name,channel_url,target_members) VALUES(?,?,?,?)""",
                            (row.get("channel_id",""), row.get("channel_name",""),
                             row.get("channel_url",""), row.get("target_members",0)))
                    except: pass

            # ── قنوات النقاط ──
            if "points_channels" in data:
                for row in data["points_channels"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO points_channels
                            (channel_id,channel_name,channel_url,points_reward) VALUES(?,?,?,?)""",
                            (row.get("channel_id",""), row.get("channel_name",""),
                             row.get("channel_url",""), row.get("points_reward",20)))
                    except: pass

            # ── قنوات الطلبات ──
            if "order_channels" in data:
                for row in data["order_channels"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO order_channels
                            (channel_id,channel_name) VALUES(?,?)""",
                            (row.get("channel_id",""), row.get("channel_name","")))
                    except: pass

            # ── قنوات سجل المستخدمين ──
            if "users_log_channels" in data:
                for row in data["users_log_channels"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO users_log_channels
                            (channel_id,channel_name) VALUES(?,?)""",
                            (row.get("channel_id",""), row.get("channel_name","")))
                    except: pass

            # ── روابط الدعوة ──
            if "invite_links" in data:
                for row in data["invite_links"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO invite_links
                            (code,points_reward,max_uses,is_active) VALUES(?,?,?,?)""",
                            (row.get("code",""), row.get("points_reward",0),
                             row.get("max_uses",0), row.get("is_active",1)))
                    except: pass

            # ── الكوبونات ──
            if "coupons" in data:
                for row in data["coupons"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO coupons
                            (code,discount,max_uses,used_count,is_active) VALUES(?,?,?,?,?)""",
                            (row.get("code",""), row.get("discount",10),
                             row.get("max_uses",-1), row.get("used_count",0),
                             row.get("is_active",1)))
                    except: pass

            # ── الأدمنية الإضافية ──
            if "extra_admins" in data:
                for row in data["extra_admins"]:
                    try:
                        c.execute("INSERT OR IGNORE INTO extra_admins(tg_id,full_name) VALUES(?,?)",
                                  (row.get("tg_id"), row.get("full_name","")))
                    except: pass

            # ══════════════════════════════════════════
            #   المستخدمون والبيانات الحيّة
            # ══════════════════════════════════════════

            # ── المستخدمون ──
            if "users" in data:
                for row in data["users"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO users
                            (tg_id,username,full_name,balance,points,referral_code,
                             referred_by,join_date,is_banned,last_daily_gift,
                             last_weekly_gift,last_wheel_spin)
                            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (row.get("tg_id"), row.get("username",""),
                             row.get("full_name",""), row.get("balance",0.0),
                             row.get("points",0), row.get("referral_code",""),
                             row.get("referred_by"), row.get("join_date",""),
                             row.get("is_banned",0), row.get("last_daily_gift",""),
                             row.get("last_weekly_gift",""), row.get("last_wheel_spin","")))
                    except: pass

            # ── الطلبات ──
            if "orders" in data:
                for row in data["orders"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO orders
                            (id,user_id,service_id,service_name,app_name,link,quantity,
                             charge,points_used,status,pending_approval,api_order_id,
                             site_id,notified_done,created_at,updated_at)
                            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (row.get("id"), row.get("user_id"), row.get("service_id",""),
                             row.get("service_name",""), row.get("app_name",""),
                             row.get("link",""), row.get("quantity",0),
                             row.get("charge",0), row.get("points_used",0),
                             row.get("status","pending"), row.get("pending_approval",1),
                             row.get("api_order_id"), row.get("site_id"),
                             row.get("notified_done",0), row.get("created_at",""),
                             row.get("updated_at","")))
                    except: pass

            # ── طلبات المتجر ──
            if "store_orders" in data:
                for row in data["store_orders"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO store_orders
                            (id,user_id,product_id,product_name,points_used,status,
                             pending_approval,notified_done,created_at)
                            VALUES(?,?,?,?,?,?,?,?,?)""",
                            (row.get("id"), row.get("user_id"), row.get("product_id"),
                             row.get("product_name",""), row.get("points_used",0),
                             row.get("status","pending_approval"),
                             row.get("pending_approval",1), row.get("notified_done",0),
                             row.get("created_at","")))
                    except: pass

            # ── طلبات الشحن ──
            if "recharge_requests" in data:
                for row in data["recharge_requests"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO recharge_requests
                            (id,user_id,amount,points,method,photo_id,status,note,created_at)
                            VALUES(?,?,?,?,?,?,?,?,?)""",
                            (row.get("id"), row.get("user_id"), row.get("amount",0),
                             row.get("points",0), row.get("method",""),
                             row.get("photo_id",""), row.get("status","pending"),
                             row.get("note",""), row.get("created_at","")))
                    except: pass

            # ── سجل الإحالات ──
            if "referral_log" in data:
                for row in data["referral_log"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO referral_log
                            (referrer_id,referred_id,points_awarded,created_at)
                            VALUES(?,?,?,?)""",
                            (row.get("referrer_id"), row.get("referred_id"),
                             row.get("points_awarded",0), row.get("created_at","")))
                    except: pass

            # ── نقاط القنوات ──
            if "user_channel_points" in data:
                for row in data["user_channel_points"]:
                    try:
                        c.execute("INSERT OR IGNORE INTO user_channel_points(user_id,channel_id) VALUES(?,?)",
                                  (row.get("user_id"), row.get("channel_id","")))
                    except: pass

            # ── اشتراكات القنوات الإجبارية ──
            if "mandatory_joins" in data:
                for row in data["mandatory_joins"]:
                    try:
                        c.execute("INSERT OR IGNORE INTO mandatory_joins(user_id,channel_id) VALUES(?,?)",
                                  (row.get("user_id"), row.get("channel_id","")))
                    except: pass

            # ── استخدامات روابط الدعوة ──
            if "user_invite_claims" in data:
                for row in data["user_invite_claims"]:
                    try:
                        c.execute("INSERT OR IGNORE INTO user_invite_claims(user_id,invite_code) VALUES(?,?)",
                                  (row.get("user_id"), row.get("invite_code","")))
                    except: pass

            # ── استخدامات الكوبونات ──
            if "coupon_uses" in data:
                for row in data["coupon_uses"]:
                    try:
                        c.execute("INSERT OR IGNORE INTO coupon_uses(user_id,coupon_id) VALUES(?,?)",
                                  (row.get("user_id"), row.get("coupon_id")))
                    except: pass

            # ── الخدمات المجانية المستخدمة ──
            if "user_free_claims" in data:
                for row in data["user_free_claims"]:
                    try:
                        c.execute("""INSERT OR IGNORE INTO user_free_claims
                            (user_id,service_id,claim_date,quantity,link,api_order_id,status)
                            VALUES(?,?,?,?,?,?,?)""",
                            (row.get("user_id"), row.get("service_id"),
                             row.get("claim_date",""), row.get("quantity",0),
                             row.get("link",""), row.get("api_order_id",""),
                             row.get("status","pending")))
                    except: pass

            # ── تقييمات الطلبات ──
            if "order_ratings" in data:
                for row in data["order_ratings"]:
                    try:
                        c.execute("INSERT OR IGNORE INTO order_ratings(order_id,user_id,stars) VALUES(?,?,?)",
                                  (row.get("order_id"), row.get("user_id"), row.get("stars",5)))
                    except: pass

            conn.commit()
            conn.close()

            # إحصائيات
            users_count  = len(data.get("users", []))
            orders_count = len(data.get("orders", []))
            return True, (
                f"✅ تم الاستيراد الكامل بنجاح!\n\n"
                f"👥 المستخدمون: {users_count:,}\n"
                f"📦 الطلبات: {orders_count:,}"
            )
        except Exception as e:
            try:
                conn.close()
            except:
                pass
            return False, f"خطأ في الاستيراد: {e}"


# ══════════════════════════════════════════════════════════════════
#   4. عجلة الحظ — الرسم
# ══════════════════════════════════════════════════════════════════
def build_wheel_display(prizes, highlight_idx=None):
    if not prizes:
        return "لا توجد جوائز"
    lines = ["╔═══════════════════════╗"]
    for i, p in enumerate(prizes):
        em = p.get("emoji") or ""
        lbl = p.get("label") or f"{p['points']} نقطة"
        pts_str = f"{p['points']:,}"
        if highlight_idx is not None and i == highlight_idx:
            lines.append(f"║ ► {em} {pts_str:>6} — {lbl:<10} ◄ ║")
        else:
            lines.append(f"║   {em} {pts_str:>6} — {lbl:<10}   ║")
    lines.append("╚═══════════════════════╝")
    return "\n".join(lines)


def spin_animation_frames(prizes, winner_idx):
    frames = []
    n = len(prizes)
    for step in range(4):
        idx = (winner_idx + step + 1) % n
        frames.append(("🎡 العجلة تدور...", build_wheel_display(prizes, idx)))
    frames.append(("🎯 توقفت العجلة!", build_wheel_display(prizes, winner_idx)))
    return frames


# ══════════════════════════════════════════════════════════════════
#   5. الأزرار
# ══════════════════════════════════════════════════════════════════
# ══════════════════════════════════════════════════════════════════
#   دعم ألوان الأزرار الرسمية — Bot API 9.4
#   "success"=أخضر | "danger"=أحمر | "primary"=أزرق
# ══════════════════════════════════════════════════════════════════
class ColoredButton(InlineKeyboardButton):
    """زر ملوّن حقيقي — يستخدم حقل style الرسمي من Bot API 9.4
    + دعم icon_custom_emoji_id للرموز التعبيرية المميزة (Premium Custom Emoji)"""
    def __init__(self, text, callback_data=None, url=None, style=None,
                 icon_custom_emoji_id=None, **kwargs):
        super().__init__(text=text, callback_data=callback_data, url=url, **kwargs)
        self._btn_style = style
        self._icon_custom_emoji_id = icon_custom_emoji_id

    def to_dict(self):
        d = super().to_dict()
        if self._btn_style:
            d["style"] = self._btn_style
        if self._icon_custom_emoji_id:
            d["icon_custom_emoji_id"] = str(self._icon_custom_emoji_id)
        return d

    def to_json(self):
        import json
        return json.dumps(self.to_dict())


_STYLE_MAP = {
    "green": "success",   # أخضر
    "red":   "danger",    # أحمر
    "blue":  "primary",   # أزرق
}


# ─── ذاكرة مؤقتة لرموز الأزرار التعبيرية المميزة ─────────────
# يتم تحميلها مرة واحدة من قاعدة البيانات وتُحدَّث عند أي تعديل
_BTN_EMOJI_CACHE = None


def _load_btn_emoji_cache():
    """تحميل كل قيم btn_emoji:* من جدول config مرة واحدة"""
    global _BTN_EMOJI_CACHE
    try:
        _BTN_EMOJI_CACHE = db.list_btn_emojis()
    except Exception:
        _BTN_EMOJI_CACHE = {}


def _invalidate_btn_emoji_cache():
    """إبطال الكاش — تستدعى بعد كل set/clear لرمز زر"""
    global _BTN_EMOJI_CACHE
    _BTN_EMOJI_CACHE = None


def _resolve_btn_emoji(cb):
    """إرجاع ID الرمز التعبيري المميز المخصص لـ callback_data معين."""
    if not cb:
        return ""
    global _BTN_EMOJI_CACHE
    if _BTN_EMOJI_CACHE is None:
        _load_btn_emoji_cache()
    return _BTN_EMOJI_CACHE.get(cb, "") if _BTN_EMOJI_CACHE else ""


def _btn(text, cb=None, url=None, color="blue", emoji_id=None):
    """كل زر لازم له لون — green/red/blue.

    emoji_id : ID رمز تعبيري مميز (Telegram Premium Custom Emoji).
               • لو لم يُمرّر (None) → يقرأ تلقائياً من جدول الإعدادات
                 بالمفتاح "btn_emoji:<callback_data>".
               • لو "" → بدون رمز.
               • أي قيمة أخرى → تُستخدم كـ ID مباشرة.
    """
    style = _STYLE_MAP.get(color, "primary")
    if emoji_id is None:
        emoji_id = _resolve_btn_emoji(cb)
    return ColoredButton(
        text=text,
        callback_data=cb,
        url=url,
        style=style,
        icon_custom_emoji_id=(str(emoji_id) if emoji_id else None),
    )


def mk(*rows):
    m = InlineKeyboardMarkup()
    for row in rows:
        if row:  # تجنب الصفوف الفارغة
            m.row(*row)
    return m


class kb:
    # ─── القائمة الرئيسية ──────────────────────────────────────
    @classmethod
    def main_menu(cls, updates_ch=None, orders_count=0):
        services_label = db.get_config("menu_services_label", " الخدمات")
        collect_label = db.get_config("menu_collect_points_label", " تجميع نقاط")
        account_label = db.get_config("menu_account_label", " اداره الحساب")
        use_code_label = db.get_config("menu_use_code_label", " استخدام كود")
        transfer_label = db.get_config("menu_transfer_label", " تحويل نقاط")
        track_order_label = db.get_config("menu_track_order_label", " متابعه طلب")
        my_orders_label = db.get_config("menu_my_orders_label", " جميع طلباتي")
        channels_label = db.get_config("menu_channels_label", " قنوات البوت")
        updates_label = db.get_config("menu_updates_label", "الدعم الفني ↗")
        store_label = db.get_config("menu_store_label", " متجر البوت")
        terms_label = db.get_config("menu_terms_label", " الشروط")

        rows = [
            # ── صف 1: الخدمات (عرض كامل) ──
            [_btn(services_label, "my_services", color="red")],
            # ── صف 2: خدمات VIP ──
            [_btn("خدمات VIP", "mall_services", color="green")],
            # ── صف 3 ──
            [_btn(collect_label, "collect_section", color="red"),
             _btn(account_label, "my_account", color="red")],
            # ── صف 4 ──
            [_btn(use_code_label, "enter_invite_code", color="red"),
             _btn(transfer_label, "my_balance", color="red")],
            # ── صف 5 ──
            [_btn(track_order_label, "track_order", color="red"),
             _btn(my_orders_label, "my_orders", color="red")],
            # ── صف 6: ليدربورد + شحن ──
            [_btn("الليدربورد", "leaderboard", color="green"),
             _btn(" شحن الرصيد", "fund_start", color="green")],
            # ── [v49 merge] صف المستويات ──
            [_btn("🏅 مستواي", "top_level", color="green"),
             _btn("🏆 صدارة المستويات", "top_level_lb", color="green")],
            # ── صف 6: قنوات (أزرق) ──
            [_btn(channels_label, url=updates_ch, color="blue") if updates_ch
             else _btn(channels_label, "points_channels", color="blue"),
             _btn(updates_label, url=updates_ch, color="blue") if updates_ch
             else _btn(db.get_config("menu_updates_no_link_label", "الدعم الفني"), "support", color="blue")],
            # ── صف 7 ──
            [_btn(store_label, "store", color="blue"),
             _btn(terms_label, "terms", color="blue")],
            # ── صف 8: عداد الطلبات (أخضر) ──
            [_btn(f" عدد الطلبات المكتملة : {orders_count:,}", "my_orders", color="green")],
        ]
        return mk(*rows)

    # ─── تجميع النقاط ─────────────────────────────────────────
    @classmethod
    def collect_menu(cls):
        return mk(
            [_btn(" عجلة الحظ", "wheel_open", color="green")],
            [_btn(" الهدية اليومية", "daily_gift", color="green"),
             _btn(" الهدية الأسبوعية", "weekly_gift", color="green")],
            [_btn(" الاشتراك بالقنوات", "points_channels", color="blue")],
            [_btn(" رابط الإحالة الخاص بي", "my_referral_link", color="green")],
            [_btn(" كود دعوة", "enter_invite_code", color="blue")],
            [_btn(" أفضل 5 محيلين", "top_referrers", color="blue")],
            [_btn(" رجوع للقائمة", "back_main", color="blue")],
        )

    # ─── الخدمات المجانية ─────────────────────────────────────
    @classmethod
    def free_services_menu(cls, services, back_cb="back_main"):
        rows = []
        for s in services:
            limit = int(s.get('daily_limit', 1))
            limit_txt = "مرة واحدة يومياً" if limit == 1 else f"{limit} مرات يومياً"
            rows.append([_btn(
                f"🎁 {s['name']} | {s['min_qty']:,}-{s['max_qty']:,} | {limit_txt}",
                f"free_svc_{s['id']}", color="green")])
        rows.append([_btn(" رجوع", back_cb, color="blue")])
        return mk(*rows)

    # ─── متجر البوت ──────────────────────────────────────────
    @classmethod
    def store_products_keyboard(cls, products):
        rows = []
        for p in products:
            nm = f"{p['emoji']} {p['name']}" if p.get("emoji") else p['name']
            stock_txt = "" if p["stock"] == -1 else f" | {p['stock']:,} متبقي"
            rows.append([_btn(f"{nm}  —  {p['price']:,} نقطة{stock_txt}",
                              f"store_product_{p['id']}", color="blue")])
        rows.append([_btn("📦 طلباتي في المتجر", "my_store_orders", color="green")])
        rows.append([_btn(" رجوع للقائمة", "back_main", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_store_keyboard(cls, products):
        rows = []
        for p in products:
            nm = f"{p['emoji']} {p['name']}" if p.get("emoji") else p['name']
            st = "✅" if p["is_active"] else "❌"
            rows.append([_btn(f"{st} {nm}  —  {p['price']:,} نقطة",
                              f"adm_store_product_{p['id']}", color="blue" if p["is_active"] else "red")])
        rows.append([_btn("➕ إضافة منتج", "adm_add_store_product", color="green")])
        rows.append([_btn("📋 طلبات معلقة", "adm_pending_orders", color="green"),
                     _btn("💵 شحن معلق", "adm_pending_recharges", color="green")])
        rows.append([_btn(" رجوع", "adm_back", color="blue")])
        return mk(*rows)

    # ─── أقسام الخدمات ────────────────────────────────────────
    @classmethod
    def apps_keyboard(cls, apps, include_free=False):
        rows = []
        if include_free:
            rows.append([_btn(" الخدمات المجانية", "my_services_free", color="green")])
        pair = []
        for a in apps:
            txt = f"{a['emoji']} {a['name']}" if a.get('emoji') else a['name']
            pair.append(_btn(txt, f"app_{a['id']}", color="blue"))
            if len(pair) == 2:
                rows.append(pair)
                pair = []
        if pair:
            rows.append(pair)
        rows.append([_btn(" رجوع للقائمة", "back_main", color="blue")])
        return mk(*rows)

    @classmethod
    def app_services_keyboard(cls, app_id, services):
        rows = []
        for s in services:
            p = s["points_per_1000"]
            nm = f"{s['emoji']} {s['name']}" if s.get("emoji") else s['name']
            rows.append([_btn(f"{nm}  |  {p:,} نقطة / 1000", f"svc_{s['id']}", color="blue")])
        rows.append([_btn(" رجوع للأقسام", "my_services", color="blue")])
        return mk(*rows)

    # ─── خدمات VIP ───────────────────────────────────────────────
    @classmethod
    def mall_apps_keyboard(cls, apps):
        rows = []
        for a in apps:
            txt = f"{a['emoji']} {a['name']}" if a.get('emoji') else a['name']
            rows.append([_btn(txt, f"mall_app_{a['id']}", color="green")])
        rows.append([_btn(" رجوع للقائمة", "back_main", color="blue")])
        return mk(*rows)

    @classmethod
    def mall_services_keyboard(cls, app_id, services):
        rows = []
        for s in services:
            p = s["points_per_1000"]
            nm = f"{s['emoji']} {s['name']}" if s.get("emoji") else s['name']
            rows.append([_btn(f"{nm}  |  {p:,} نقطة / 1000", f"mall_svc_{s['id']}", color="green")])
        rows.append([_btn(" رجوع لخدمات VIP", "mall_services", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_mall_apps_keyboard(cls, apps):
        rows = []
        for a in apps:
            nm = f"{a['emoji']} {a['name']}" if a.get('emoji') else a['name']
            rows.append([_btn(nm, f"adm_mall_app_{a['id']}", color="blue")])
        rows.append([_btn("➕ إضافة قسم VIP", "adm_mall_add_app", color="green")])
        rows.append([_btn(" رجوع", "adm_back", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_mall_app_view(cls, app_id, services):
        rows = []
        for s in services:
            nm = f"{s['emoji']} {s['name']}" if s.get('emoji') else s['name']
            rows.append([_btn(f"{nm}  |  {s['points_per_1000']:,}/1000", f"adm_mall_svc_{s['id']}", color="blue")])
        rows.append([_btn("➕ إضافة خدمة", f"adm_mall_add_svc_{app_id}", color="green")])
        rows.append([_btn("🗑️ حذف القسم", f"adm_mall_del_app_{app_id}", color="red"),
                     _btn(" رجوع", "adm_mall_apps", color="blue")])
        return mk(*rows)

    # ─── تأكيد ────────────────────────────────────────────────
    @classmethod
    def confirm_keyboard(cls):
        return mk(
            [_btn(" تأكيد وإرسال الطلب", "order_confirm", color="green"),
             _btn(" إلغاء", "back_main", color="red")],
        )

    @classmethod
    def order_detail_keyboard(cls, oid):
        return mk(
            [_btn("🔄 تحديث الحالة", f"order_refresh_{oid}", color="blue")],
            [_btn(" رجوع للطلبات", "my_orders", color="blue")],
        )

    @classmethod
    def orders_list_keyboard(cls, orders):
        icons = {"pending": "⏳", "inprogress": "🔄", "completed": "✅",
                 "partial": "⚠️", "canceled": "❌"}
        rows = []
        for o in orders:
            ic = icons.get(o["status"].lower(), "•")
            rows.append([_btn(f"📦 طلب #{o['id']}  {ic}", f"order_detail_{o['id']}", color="blue")])
        rows.append([_btn(" رجوع", "back_main", color="blue")])
        return mk(*rows)

    # ─── الاشتراك الإجباري ────────────────────────────────────
    @classmethod
    def subscribe_keyboard(cls, channels, uid):
        rows = []
        for ch in channels:
            syn = f"mand_ch_{ch['channel_id']}"
            rows.append([_btn(f"📢 اشترك في  {ch['channel_name']}",
                              url=ch["channel_url"], color="blue",
                              emoji_id=db.get_btn_emoji(syn))])
        rows.append([_btn("✅ تحققت من الاشتراك", f"check_sub_{uid}", color="green")])
        return mk(*rows)

    @classmethod
    def points_ch_keyboard(cls, channels):
        rows = []
        for ch in channels:
            syn = f"pts_ch_{ch['channel_id']}"
            rows.append([_btn(f"⭐ {ch['channel_name']}  +{ch['points_reward']} نقطة",
                              url=ch["channel_url"], color="blue",
                              emoji_id=db.get_btn_emoji(syn))])
        rows.append([_btn(" جمّعت نقاطي", "collect_pts_now", color="green"),
                     _btn(" رجوع", "collect_section", color="blue")])
        return mk(*rows)

    # ─── عجلة الحظ ────────────────────────────────────────────
    @classmethod
    def wheel_keyboard(cls, can_spin):
        if can_spin:
            return mk(
                [_btn(" اضغط لتلف العجلة", "wheel_spin", color="green")],
                [_btn(" رجوع", "collect_section", color="blue")],
            )
        return mk([_btn(" رجوع", "collect_section", color="blue")])

    # ─── لوحة الأدمن ──────────────────────────────────────────
    @classmethod
    def admin_main(cls):
        return mk(
            [_btn(" إدارة الأقسام والخدمات", "adm_apps", color="blue")],
            [_btn(" قنوات إجبارية", "adm_mandatory", color="blue"),
             _btn(" قنوات النقاط", "adm_points_ch", color="blue")],
            [_btn(" قنوات الطلبات", "adm_order_channels", color="blue"),
             _btn(" مواقع SMM", "adm_smm_sites", color="blue")],
            [_btn("👥 قناة سجل المستخدمين", "adm_users_log_channels", color="blue")],
            [_btn(" الإحصائيات", "adm_stats", color="blue"),
             _btn(" إدارة المستخدمين", "adm_users", color="blue")],
            [_btn(" إذاعة جماعية", "adm_broadcast", color="green")],
            [_btn(" عجلة الحظ", "adm_wheel", color="green"),
             _btn(" الخدمات المجانية", "adm_free_svcs", color="green")],
            [_btn(" أكواد الدعوة", "adm_invite_links", color="green"),
             _btn("🎁 رابط نقاط سريع", "adm_gift_link", color="green")],
            [_btn(" إعدادات النقاط", "adm_pts_settings", color="blue"),
             _btn(" قناة التحديثات / الدعم", "adm_bot_settings", color="blue")],
            [_btn(" قاعدة البيانات", "adm_database", color="red"),
             _btn(" إدارة الأدمنية", "adm_admins", color="red")],
            [_btn(" إدارة المتجر", "adm_store", color="blue"),
             _btn(" طلبات معلقة", "adm_pending_orders", color="green")],
            [_btn(" إدارة خدمات VIP", "adm_mall_apps", color="green")],
            [_btn(" إيموجي مميزة للأزرار", "adm_btn_emojis", color="green")],
            [_btn(" خصم نقاط من الجميع", "adm_bulk_deduct", color="red"),
             _btn(" نوع العملة", "adm_currency", color="blue")],
            [_btn("🔢 رقم أساسي للطلبات", "adm_set_base_orders", color="blue")],
            [_btn(" إغلاق اللوحة", "adm_close", color="red")],
        )

    @classmethod
    def admin_apps_keyboard(cls, apps):
        rows = []
        for a in apps:
            nm = f"{a['emoji']} {a['name']}" if a.get("emoji") else a['name']
            rows.append([_btn(nm, f"adm_app_{a['id']}", color="blue")])
        rows.append([_btn("➕ إضافة قسم جديد", "adm_add_app", color="green")])
        rows.append([_btn(" رجوع", "adm_back", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_app_view(cls, app_id, services):
        rows = []
        for s in services:
            nm = f"{s['emoji']} {s['name']}" if s.get("emoji") else s['name']
            rows.append([_btn(f"{nm}  |  {s['points_per_1000']:,}/1000",
                              f"adm_svc_{s['id']}", color="blue")])
        rows.append([_btn("✏️ تعديل اسم القسم", f"adm_edit_app_{app_id}", color="blue")])
        rows.append([_btn("🎨 ضبط الإيموجي المميز للقسم", f"adm_btn_emo_e:app_{app_id}", color="green")])
        rows.append([_btn("➕ إضافة خدمة", f"adm_add_svc_{app_id}", color="green")])
        rows.append([_btn("🗑️ حذف القسم", f"adm_del_app_{app_id}", color="red"),
                     _btn(" رجوع", "adm_apps", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_svc_view(cls, sid, app_id):
        return mk(
            [_btn("✏️ تعديل اسم الخدمة", f"adm_edit_svc_{sid}", color="blue")],
            [_btn("🎨 ضبط الإيموجي المميز", f"adm_btn_emo_e:svc_{sid}", color="green")],
            [_btn("🗑️ حذف الخدمة", f"adm_del_svc_{sid}", color="red")],
            [_btn(" رجوع للقسم", f"adm_app_{app_id}", color="blue")],
        )

    @classmethod
    def admin_free_svcs(cls, services):
        rows = []
        for s in services:
            rows.append([_btn(f"🎁 {s['name']}  |  حد {s['daily_limit']} يومياً",
                              f"adm_free_svc_{s['id']}", color="blue")])
        rows.append([_btn("➕ إضافة خدمة مجانية", "adm_add_free_svc", color="green")])
        rows.append([_btn(" رجوع", "adm_back", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_free_svc_view(cls, sid):
        return mk(
            [_btn("🎨 ضبط الإيموجي المميز", f"adm_btn_emo_e:free_svc_{sid}", color="green")],
            [_btn("🗑️ حذف الخدمة المجانية", f"adm_del_free_{sid}", color="red")],
            [_btn(" رجوع", "adm_free_svcs", color="blue")],
        )

    @classmethod
    def admin_wheel(cls, prizes):
        rows = []
        total_w = sum(float(p["weight"]) for p in prizes if p["is_active"])
        for p in prizes:
            st = "✅" if p["is_active"] else "❌"
            chance = (float(p["weight"]) / total_w * 100) if (p["is_active"] and total_w) else 0
            lbl = p.get("label") or ""
            em = p.get("emoji") or ""
            dot_color = "green" if p["is_active"] else "red"
            rows.append([
                _btn(f"{st} {em} {p['points']} نقطة {lbl}  {chance:.0f}%",
                     f"adm_wheel_tog_{p['id']}", color=dot_color),
                _btn("🗑️", f"adm_wheel_del_{p['id']}", color="red"),
            ])
        rows.append([_btn("➕ إضافة جائزة", "adm_wheel_add", color="green")])
        rows.append([_btn(" رجوع", "adm_back", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_invite_links(cls, links):
        rows = []
        for lnk in links[:10]:
            rows.append([
                _btn(f"🎟️ {lnk['code']}  +{lnk['points_reward']}  {lnk['current_uses']}/{lnk['max_uses'] or '∞'}",
                     f"adm_del_invite_{lnk['code']}", color="blue"),
            ])
        rows.append([_btn("➕ إنشاء كود جديد", "adm_create_invite", color="green")])
        rows.append([_btn(" رجوع", "adm_back", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_users_kb(cls):
        return mk(
            [_btn("🔍 بحث عن مستخدم", "adm_search_user", color="blue")],
            [_btn(" رجوع", "adm_back", color="blue")],
        )

    @classmethod
    def admin_user_view(cls, uid, banned):
        return mk(
            [_btn("➕ إضافة نقاط", f"adm_add_pts_{uid}", color="green"),
             _btn("➖ خصم نقاط", f"adm_sub_pts_{uid}", color="red")],
            [_btn("✅ فك الحظر" if banned else "🚫 حظر",
                  f"adm_{'unban' if banned else 'ban'}_{uid}",
                  color="green" if banned else "red")],
            [_btn(" رجوع", "adm_users", color="blue")],
        )

    @classmethod
    def admin_admins_kb(cls, admins):
        rows = []
        for a in admins:
            rows.append([_btn(f"🗑️ إزالة  {a['full_name'] or a['tg_id']}",
                              f"adm_rem_admin_{a['tg_id']}", color="red")])
        rows.append([_btn("➕ إضافة أدمن", "adm_add_admin", color="green")])
        rows.append([_btn(" رجوع", "adm_back", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_smm_sites(cls, sites):
        rows = []
        for s in sites:
            dot_color = "green" if s["is_active"] else "red"
            rows.append([
                _btn(f"{'✅' if s['is_active'] else '❌'} {s['name']}",
                     f"adm_smm_site_{s['id']}", color=dot_color),
                _btn("🗑️", f"adm_del_smm_{s['id']}", color="red"),
            ])
        rows.append([_btn("➕ إضافة موقع SMM", "adm_add_smm_site", color="green")])
        rows.append([_btn(" رجوع", "adm_back", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_order_channels(cls, channels):
        rows = []
        for ch in channels:
            rows.append([_btn(f"🗑️ حذف {ch['channel_name']}",
                              f"adm_del_orch_{ch['channel_id']}", color="red")])
        rows.append([_btn("➕ إضافة قناة طلبات", "adm_add_orch", color="green")])
        rows.append([_btn(" رجوع", "adm_back", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_users_log_channels(cls, channels):
        rows = []
        for ch in channels:
            rows.append([_btn(f"🗑️ حذف {ch['channel_name']}",
                              f"adm_del_ulch_{ch['channel_id']}", color="red")])
        rows.append([_btn("➕ إضافة قناة سجل مستخدمين", "adm_add_ulch", color="green")])
        rows.append([_btn(" رجوع", "adm_back", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_database(cls):
        return mk(
            [_btn("📤 تصدير قاعدة البيانات (JSON)", "adm_db_export", color="blue")],
            [_btn("📥 استيراد قاعدة البيانات (JSON)", "adm_db_import", color="green")],
            [_btn("ℹ️ معلومات القاعدة", "adm_db_info", color="blue")],
            [_btn(" رجوع", "adm_back", color="blue")],
        )

    @classmethod
    def back(cls, cb="back_main"):
        return mk([_btn(" رجوع", cb, color="blue")])

    # ─── إيموجي مميزة للأزرار (Custom Emoji) ─────────────────
    @classmethod
    def admin_btn_emojis_main(cls, total_set=0):
        return mk(
            [_btn(f"📋 عرض/تعديل ({total_set:,} مضبوط)", "adm_btn_emo_groups", color="blue")],
            [_btn("🗑️ مسح كل الرموز", "adm_btn_emo_clear_all", color="red")],
            [_btn("ℹ️ مساعدة", "adm_btn_emo_help", color="blue")],
            [_btn(" رجوع", "adm_back", color="blue")],
        )

    @classmethod
    def admin_btn_emojis_groups(cls):
        rows = []
        for i, (group_name, _items) in enumerate(STATIC_BUTTON_REGISTRY):
            rows.append([_btn(group_name, f"adm_btn_emo_g_{i}_0", color="blue")])
        rows.append([_btn(" خدمات VIP (أقسام وخدمات)", "adm_btn_emo_mall", color="green")])
        rows.append([_btn(" رجوع", "adm_btn_emojis", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_btn_emojis_group(cls, group_idx, page=0, per_page=8):
        if group_idx < 0 or group_idx >= len(STATIC_BUTTON_REGISTRY):
            return cls.admin_btn_emojis_groups()
        _name, items = STATIC_BUTTON_REGISTRY[group_idx]
        emojis_set = db.list_btn_emojis()
        start = page * per_page
        end = start + per_page
        sub = items[start:end]
        rows = []
        for cb, label in sub:
            mark = "✅" if emojis_set.get(cb) else "▫️"
            rows.append([_btn(f"{mark} {label}", f"adm_btn_emo_e:{cb}",
                              color="green" if emojis_set.get(cb) else "blue")])
        # Pagination
        nav = []
        if page > 0:
            nav.append(_btn("⬅️ السابق", f"adm_btn_emo_g_{group_idx}_{page-1}", color="blue"))
        if end < len(items):
            nav.append(_btn("التالي ➡️", f"adm_btn_emo_g_{group_idx}_{page+1}", color="blue"))
        if nav:
            rows.append(nav)
        rows.append([_btn(" رجوع للأقسام", "adm_btn_emo_groups", color="blue")])
        return mk(*rows)

    @classmethod
    def admin_btn_emoji_edit(cls, cb, back_cb="adm_btn_emo_groups"):
        cur = db.get_btn_emoji(cb)
        rows = []
        if cur:
            rows.append([_btn("🗑️ حذف الرمز الحالي", f"adm_btn_emo_clr:{cb}", color="red")])
        rows.append([_btn("✏️ ضبط/تغيير الرمز", f"adm_btn_emo_set:{cb}", color="green")])
        rows.append([_btn(" رجوع", back_cb, color="blue")])
        return mk(*rows)


# ══════════════════════════════════════════════════════════════════
#   سجل الأزرار الثابتة لاستخدامه في لوحة الأدمن
# ══════════════════════════════════════════════════════════════════
STATIC_BUTTON_REGISTRY = [
    ("القائمة الرئيسية", [
        ("my_services",        " الخدمات"),
        ("mall_services",      " خدمات VIP"),
        ("fund_start",         " شحن مباشر"),
        ("collect_section",    " تجميع نقاط"),
        ("my_account",         " إدارة الحساب"),
        ("enter_invite_code",  " استخدام كود"),
        ("my_balance",         " تحويل / رصيد"),
        ("track_order",        " متابعة طلب"),
        ("my_orders",          " جميع الطلبات"),
        ("use_coupon",         " كوبون خصم"),
        ("leaderboard",        " الليدربورد"),
        ("points_channels",    " قنوات البوت"),
        ("support",            " الدعم"),
        ("store",              " متجر البوت"),
        ("terms",              " الشروط"),
        ("back_main",          " رجوع للقائمة"),
    ]),
    ("تجميع النقاط", [
        ("wheel_open",         " عجلة الحظ"),
        ("wheel_spin",         " لف العجلة"),
        ("daily_gift",         " الهدية اليومية"),
        ("weekly_gift",        " الهدية الأسبوعية"),
        ("my_referral_link",   " رابط الإحالة"),
        ("top_referrers",      " أفضل 5 محيلين"),
        ("collect_pts_now",    " جمعت نقاطي"),
    ]),
    ("خدمات VIP", [
        ("mall_services",      " خدمات VIP"),
    ]),
    ("الطلبات والمتجر", [
        ("my_store_orders",    "📦 طلباتي في المتجر"),
        ("order_confirm",      " تأكيد الطلب"),
        ("my_services_free",   " خدمات مجانية"),
    ]),
    ("لوحة الأدمن", [
        ("adm_apps",              "🗂️ إدارة الأقسام"),
        ("adm_mandatory",         "📢 قنوات إجبارية"),
        ("adm_points_ch",         "💎 قنوات النقاط"),
        ("adm_order_channels",    "📣 قنوات الطلبات"),
        ("adm_smm_sites",         "🌐 مواقع SMM"),
        ("adm_stats",             "📊 الإحصائيات"),
        ("adm_users",             "👥 المستخدمين"),
        ("adm_broadcast",         "📣 إذاعة"),
        ("adm_topup",             "🔋 شحن نقاط"),
        ("adm_wheel",             "🎡 عجلة الحظ (أدمن)"),
        ("adm_free_svcs",         "🎁 خدمات مجانية (أدمن)"),
        ("adm_invite_links",      "🎟️ أكواد دعوة"),
        ("adm_pts_settings",      "⭐ إعدادات النقاط"),
        ("adm_service_cfg",       "⚙️ إعدادات الخدمة"),
        ("adm_bot_settings",      "📡 إعدادات البوت"),
        ("adm_database",          "🗄️ قاعدة البيانات"),
        ("adm_admins",            "🛡️ الأدمنية"),
        ("adm_store",             "🛍️ المتجر (أدمن)"),
        ("adm_pending_orders",    "📋 طلبات معلقة"),
        ("adm_coupons",           "🎟️ كوبونات"),
        ("adm_alerts_settings",   "🔔 التنبيهات"),
        ("adm_btn_emojis",        "🎨 إيموجي الأزرار"),
        ("adm_close",             "🔒 إغلاق اللوحة"),
        ("adm_back",              " رجوع للأدمن"),
    ]),
]


# ══════════════════════════════════════════════════════════════════
#   6. تشغيل البوت
# ══════════════════════════════════════════════════════════════════
bot = telebot.TeleBot(config.BOT_TOKEN, parse_mode="HTML", threaded=True)
db.init_db()
# تفعيل إرسال الأخطاء لتيليغرام
_setup_tg_logging(config.BOT_TOKEN, config.ADMIN_IDS[0] if config.ADMIN_IDS else None)
# ── [v49 merge] sessions infra — سيتم تشغيلها بعد تعريف الدوال في الأسفل ──

db._safe_add_col("apps", "emoji", "TEXT DEFAULT ''")
USER_STATE = {}
_STATE_LOCK = threading.Lock()  # ✅ FIX: يمنع race condition عند قراءة/كتابة الـ state من threads مختلفة


@bot.middleware_handler(update_types=["callback_query"])
def notify_admin_on_user_callback(bot_instance, call):
    """يُشعر القناة بكل ضغطة زر من المستخدمين"""
    threading.Thread(target=_notify_admin_user_action, args=(call,), daemon=True).start()


@bot.middleware_handler(update_types=["message"])
def notify_channel_on_user_message(bot_instance, msg):
    """يُرسل كل رسالة من المستخدمين لقناة الإشعارات"""
    threading.Thread(target=_notify_user_message, args=(msg,), daemon=True).start()


def _notify_user_message(msg):
    try:
        if is_admin(msg.from_user.id):
            return
        u = msg.from_user
        uname = f"@{u.username}" if u.username else "—"
        # نوع الرسالة
        if msg.text:
            content = f"<b>النص:</b> {msg.text[:300]}"
        elif msg.photo:
            content = "<b>النوع:</b> 📷 صورة"
        elif msg.document:
            content = f"<b>النوع:</b> 📄 ملف — {msg.document.file_name or '—'}"
        elif msg.voice:
            content = "<b>النوع:</b> 🎤 رسالة صوتية"
        elif msg.video:
            content = "<b>النوع:</b> 🎥 فيديو"
        elif msg.sticker:
            content = f"<b>النوع:</b> 🎭 ستيكر — {msg.sticker.emoji or ''}"
        else:
            content = "<b>النوع:</b> رسالة أخرى"
        text = (
            f"<b>✉️ رسالة من مستخدم</b>\n\n"
            f"<b>الاسم:</b> {u.full_name}\n"
            f"<b>ID:</b> <code>{u.id}</code>\n"
            f"<b>اليوزر:</b> {uname}\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n"
            f"{content}\n"
            f"<b>الوقت:</b> {datetime.now().strftime('%H:%M:%S')}"
        )
        send_to_users_log_channels(text)
    except:
        pass


def get_state(uid):
    with _STATE_LOCK:
        return USER_STATE.get(uid, {"state": None, "data": {}})


def set_state(uid, s, **d):
    with _STATE_LOCK:
        USER_STATE[uid] = {"state": s, "data": d}


def clear_state(uid):
    with _STATE_LOCK:
        USER_STATE.pop(uid, None)


def is_admin(uid):
    if uid in config.ADMIN_IDS:
        return True
    conn = db.get_conn()
    r = conn.execute("SELECT 1 FROM extra_admins WHERE tg_id=?", (uid,)).fetchone()
    conn.close()
    return r is not None


def send(cid, text, markup=None, **kw):
    try:
        return bot.send_message(cid, text, reply_markup=markup, **kw)
    except Exception as e:
        print(f"[send error] {e}")
        return None


def edit(call, text, markup=None):
    try:
        bot.edit_message_text(text, call.message.chat.id,
                              call.message.message_id, reply_markup=markup, parse_mode="HTML")
    except Exception:
        try:
            bot.send_message(call.message.chat.id, text, reply_markup=markup, parse_mode="HTML")
        except Exception as e:
            print(f"[edit error] {e}")


# ── قاموس الأزرار لتوضيح الإشعار للأدمن ──────────────────────
_BUTTON_LABELS = {
    "my_services": "الخدمات",
    "mall_services": "خدمات VIP",
    "collect_section": "تجميع نقاط",
    "my_account": "إدارة الحساب",
    "enter_invite_code": "استخدام كود",
    "my_balance": "تحويل نقاط",
    "track_order": "متابعة طلب",
    "my_orders": "جميع طلباتي",
    "points_channels": "قنوات النقاط",
    "leaderboard": "الليدربورد",
    "fund_start": "شحن الرصيد",
    "store": "متجر البوت",
    "terms": "الشروط",
    "daily_gift": "الهدية اليومية",
    "weekly_gift": "الهدية الأسبوعية",
    "wheel_open": "عجلة الحظ",
    "wheel_spin": "لف العجلة",
    "my_referral_link": "رابط الإحالة",
    "order_confirm": "تأكيد الطلب",
    "mall_order_confirm": "تأكيد طلب VIP",
    "back_main": "رجوع للقائمة",
    "transfer_points_start": "تحويل نقاط",
    "transfer_do_confirm": "تأكيد التحويل",
    "collect_pts_now": "جمّع نقاط القنوات",
    "support": "الدعم الفني",
    "free_services": "الخدمات المجانية",
}


def _notify_admin_user_action(call: CallbackQuery):
    """إشعار الأدمن بضغطة زر من مستخدم — في thread منفصل"""
    try:
        # لا تُرسل إشعار للأدمنية أنفسهم
        if is_admin(call.from_user.id):
            return
        # لا تُرسل للأزرار الإدارية
        cb = call.data or ""
        if cb.startswith("adm_") or cb.startswith("check_sub_") or cb == "back_main":
            return
        label = _BUTTON_LABELS.get(cb, "")
        if not label:
            # أزرار ديناميكية مثل svc_, app_, order_detail_
            if cb.startswith("svc_"):
                label = "اختار خدمة"
            elif cb.startswith("app_"):
                label = "اختار قسم"
            elif cb.startswith("mall_app_"):
                label = "اختار قسم VIP"
            elif cb.startswith("mall_svc_"):
                label = "اختار خدمة VIP"
            elif cb.startswith("order_detail_"):
                label = "تفاصيل طلب"
            elif cb.startswith("store_product_"):
                label = "عرض منتج"
            elif cb.startswith("store_buy_"):
                label = "شراء منتج"
            elif cb.startswith("order_refresh_") or cb.startswith("track_refresh_"):
                label = "تحديث طلب"
            else:
                return  # لا تُرسل لأزرار مجهولة
        u = call.from_user
        uname = f"@{u.username}" if u.username else "—"
        text = (
            f"<b>👆 ضغط مستخدم على زر</b>\n\n"
            f"<b>الزر:</b> {label}\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n"
            f"<b>الاسم:</b> {u.full_name}\n"
            f"<b>ID:</b> <code>{u.id}</code>\n"
            f"<b>اليوزر:</b> {uname}\n"
            f"<b>الوقت:</b> {datetime.now().strftime('%H:%M:%S')}"
        )
        # ── إرسال لقناة سجل المستخدمين ──
        send_to_users_log_channels(text)
    except:
        pass





def _award_referral_if_pending(new_user_id):
    """تعطي نقاط الإحالة للمحيل بعد اشتراك المستخدم الجديد في القنوات الإجبارية"""
    try:
        user = db.get_user(new_user_id)
        if not user or not user.get("referred_by"):
            return
        referred_by = user["referred_by"]
        conn = db.get_conn()
        exists = conn.execute(
            "SELECT 1 FROM referral_log WHERE referrer_id=? AND referred_id=?",
            (referred_by, new_user_id)
        ).fetchone()
        if exists:
            conn.close()
            return
        pts = int(db.get_config("referral_points", "50"))
        conn.execute(
            "INSERT OR IGNORE INTO referral_log(referrer_id,referred_id,points_awarded) VALUES(?,?,?)",
            (referred_by, new_user_id, pts)
        )
        conn.execute("UPDATE users SET points=points+? WHERE tg_id=?", (pts, referred_by))
        conn.commit()
        conn.close()
        new_user = db.get_user(new_user_id)
        try:
            bot.send_message(referred_by,
                f"<b>إحالة مؤكدة! ✅</b>\n\n"
                f"{new_user['full_name'] if new_user else str(new_user_id)} اشترك في القنوات الإجبارية.\n"
                f"حصلت على <b>{pts}</b> نقطة!", parse_mode="HTML")
        except:
            pass
    except:
        pass


def check_subs(uid):
    channels = db.get_mandatory_channels()
    missing = []
    for ch in channels:
        try:
            m = bot.get_chat_member(ch["channel_id"], uid)
            if m.status in ("left", "kicked"):
                missing.append(ch)
            else:
                db.record_join(uid, ch["channel_id"])
        except:
            missing.append(ch)
    return len(missing) == 0, missing


def welcome_text(user, ref_count):
    joined = str(user["join_date"])[:10] if user["join_date"] else "—"
    pts_per_k = int(db.get_config("points_per_1000", "10"))
    can_fund = user["points"] * 1000 // pts_per_k if pts_per_k else 0
    cur = get_currency()
    cur_name = cur["name"]
    cur_sym = cur["symbol"]
    return (
        f"<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>\n"
        f"        <b>{get_bot_name()}</b>\n"
        f"<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        f"<b>المعرف:</b>  <code>{user['tg_id']}</code>\n"
        f"<b>الاسم:</b>  {user['full_name']}\n"
        f"<b>اليوزر:</b>  @{user['username'] or '—'}\n\n"
        f"<b>الرصيد:</b>  <b>{user['points']:,}</b> {cur_sym}\n"
        f"<b>الإحالات:</b>  <b>{ref_count}</b>\n"
        f"<b>يمكنك تمويل:</b>  <b>{can_fund:,}</b> وحدة\n\n"
        f"<b>عضو منذ:</b>  {joined}\n"
        f"<b>━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>"
    )


# ── إشعار انخفاض الرصيد ─────────────────────────────────────
def _send_low_points_alert(tg_id, pts, threshold):
    try:
        bot.send_message(tg_id,
            f"<b>⚠️ تنبيه: رصيدك منخفض!</b>\n\n"
            f"رصيدك الحالي: <b>{pts:,}</b> نقطة\n\n"
            f"<i>اشحن رصيدك الآن للاستمرار في استخدام الخدمات 🔋</i>",
            reply_markup=mk([_btn("🔋 شحن الآن", "back_main", color="green")]),
            parse_mode="HTML")
    except:
        pass


# ── إشعار حظر المستخدم للأدمن ─────────────────────────────────
def _notify_admin_ban(tg_id, full_name, username, banned_by_id):
    if db.get_config("ban_notify_admin", "1") != "1":
        return
    uname = "@" + username if username else "—"
    text = (
        "<b>🚫 تم حظر مستخدم</b>\n\n"
        f"<b>المستخدم:</b> {full_name}\n"
        f"<b>المعرف:</b> <code>{tg_id}</code>\n"
        f"<b>اليوزر:</b> {uname}\n"
        f"<b>بواسطة أدمن:</b> <code>{banned_by_id}</code>\n"
        f"<b>الوقت:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    all_admins = list(config.ADMIN_IDS) + [a["tg_id"] for a in db.get_extra_admins()]
    for aid in all_admins:
        if aid == banned_by_id:
            continue
        try:
            bot.send_message(aid, text, parse_mode="HTML")
        except:
            pass


# ── التقرير اليومي ───────────────────────────────────────────
def send_daily_report():
    if db.get_config("daily_report_enabled", "1") != "1":
        return
    stats = db.get_daily_stats()
    text = (
        f"<b>📊 التقرير اليومي — {datetime.now().strftime('%Y-%m-%d')}</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"👤 مستخدمون جدد: <b>{stats['new_users']:,}</b> | الإجمالي: {stats['total_users']:,}\n"
        f"📦 طلبات اليوم: <b>{stats['new_orders']:,}</b> | الإجمالي: {stats['total_orders']:,}\n"
        f"🛍️ طلبات المتجر: <b>{stats['store_orders']:,}</b>\n"
        f"⭐ نقاط مُنفقة: <b>{stats['points_spent']:,}</b>\n"
        f"💵 شحن مؤكد: <b>{stats['recharges']:,}</b> طلب\n"
        f"<b>━━━━━━━━━━━━━━━</b>"
    )
    all_admins = list(config.ADMIN_IDS) + [a["tg_id"] for a in db.get_extra_admins()]
    for aid in all_admins:
        try:
            bot.send_message(aid, text, parse_mode="HTML")
        except:
            pass


def daily_report_loop():
    """يبعت التقرير كل يوم الساعة 8 صباحاً"""
    import time as _time
    from datetime import timedelta
    while True:
        now = datetime.now()
        target = now.replace(hour=8, minute=0, second=0, microsecond=0)
        if now >= target:
            target = target + timedelta(days=1)
        wait = (target - now).total_seconds()
        _time.sleep(max(wait, 1))
        send_daily_report()


def send_to_users_log_channels(text, markup=None):
    """إرسال رسالة لقنوات سجل المستخدمين (مستخدم جديد / حظر / ضغطات / إحالة)"""
    channels = db.get_users_log_channels()
    for ch in channels:
        try:
            bot.send_message(ch["channel_id"], text, reply_markup=markup, parse_mode="HTML")
        except Exception as e:
            print(f"[users_log_channel error] {ch['channel_id']}: {e}")


def notify_order_channels(order_id, user, service_name, app_name, link, qty, pts_used):
    """إرسال تفاصيل الطلب لقنوات الطلبات"""
    channels = db.get_order_channels()
    if not channels:
        return
    full_name = user.get('full_name', '—')
    tg_id = user.get('tg_id', '—')
    username = user.get('username', '')
    uname_txt = f"({username})" if username else ""
    bot_link = f"https://t.me/{config.BOT_USERNAME.lstrip('@')}"
    order_ref = f"F-{order_id:07d}"
    text = (
        f"<b>✅ تم اكتمال الطلب بنجاح!</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"<b>رقم الطلب:</b> #{order_ref}\n"
        f"<b>المستخدم:</b> {full_name} {uname_txt} (<code>{tg_id}</code>)\n"
        f"<b>القسم:</b> {app_name or '—'}\n"
        f"<b>الخدمة:</b> {service_name}\n"
        f"<b>الكمية:</b> {qty:,}\n"
        f"<b>النقاط:</b> {pts_used:,}\n"
        f"<b>التاريخ:</b> {datetime.now().strftime('%d-%m-%Y %H:%M')}\n"
        f"<b>━━━━━━━━━━━━━━━</b>"
    )
    markup = mk([ColoredButton(text="🤖 دخول البوت", url=bot_link, style="success")])
    for ch in channels:
        try:
            bot.send_message(ch["channel_id"], text, reply_markup=markup)
        except Exception as e:
            print(f"[order_channel error] {ch['channel_id']}: {e}")


def _notify_admin_approve_order(order_id, user, service_name, app_name, link, qty, pts_used, order_type="smm"):
    """إشعار الأدمن بطلب جديد يحتاج موافقة"""
    text = (
        f"<b>🔔 طلب جديد يحتاج موافقتك #{order_id}</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"<b>المستخدم:</b> {user.get('full_name', '—')} (<code>{user.get('tg_id', '—')}</code>)\n"
        f"<b>القسم:</b> {app_name or '—'}\n"
        f"<b>الخدمة:</b> {service_name}\n"
        f"<b>الرابط:</b> <code>{link}</code>\n"
        f"<b>الكمية:</b> {qty:,}\n"
        f"<b>النقاط:</b> {pts_used:,}\n"
        f"<b>━━━━━━━━━━━━━━━</b>"
    )
    markup = mk(
        [_btn("✅ موافقة وتنفيذ", f"adm_approve_{order_type}_{order_id}", color="green"),
         _btn("❌ رفض", f"adm_reject_{order_type}_{order_id}", color="red")],
    )
    all_admins = list(config.ADMIN_IDS) + [a["tg_id"] for a in db.get_extra_admins()]
    for aid in all_admins:
        try:
            bot.send_message(aid, text, reply_markup=markup)
        except Exception as e:
            print(f"[admin_notify error] {aid}: {e}")


def _notify_admin_approve_store_order(order_id, user, product_name, pts):
    """إشعار الأدمن بطلب متجر جديد"""
    text = (
        f"<b>🛍️ طلب متجر جديد #{order_id}</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"<b>المستخدم:</b> {user.get('full_name', '—')} (<code>{user.get('tg_id', '—')}</code>)\n"
        f"<b>المنتج:</b> {product_name}\n"
        f"<b>النقاط:</b> {pts:,}\n"
        f"<b>━━━━━━━━━━━━━━━</b>"
    )
    markup = mk(
        [_btn("✅ موافقة وتسليم", f"adm_approve_store_{order_id}", color="green"),
         _btn("❌ رفض", f"adm_reject_store_{order_id}", color="red")],
    )
    all_admins = list(config.ADMIN_IDS) + [a["tg_id"] for a in db.get_extra_admins()]
    for aid in all_admins:
        try:
            bot.send_message(aid, text, reply_markup=markup)
        except Exception as e:
            print(f"[admin_store_notify error] {aid}: {e}")


def notify_admin_new_user(user_msg):
    u = user_msg.from_user
    total = db.get_users_count()
    text = (
        f"<b>👤 مستخدم جديد دخل البوت</b>\n\n"
        f"<b>الاسم:</b> {u.full_name}\n"
        f"<b>المعرف:</b> @{u.username or '—'}\n"
        f"<b>الـ ID:</b> <code>{u.id}</code>\n\n"
        f"<b>إجمالي المستخدمين:</b> {total}"
    )
    # ── إرسال لقناة سجل المستخدمين ──
    send_to_users_log_channels(text)


# ══════════════════════════════════════════════════════════════════
#   7. معالجات المستخدم
# ══════════════════════════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════
# 🔑 نظام Pyrogram Sessions — منقول من v49 ومعدّل لـ SQLite
# ═══════════════════════════════════════════════════════════════
import asyncio
import random as _rnd_sess
import re as _re_sess
import time as _time_sess
import threading as _thr_sess

try:
    from pyrogram import Client, enums
    from pyrogram.types import Message as PyroMessage
    from pyrogram.errors import (
        ApiIdInvalid, PhoneNumberInvalid, PhoneCodeInvalid,
        PhoneCodeExpired, SessionPasswordNeeded, PasswordHashInvalid,
        FloodWait, UserDeactivated, AuthKeyUnregistered,
    )
    _PYROGRAM_OK = True
except ImportError as _e:
    print(f"[sessions] ⚠️ pyrogram غير مثبّت: {_e}\n   ثبّته بـ: pip install pyrogram tgcrypto pyromod")
    _PYROGRAM_OK = False

API_ID = int(_env_os.getenv("API_ID", "30666915") or "30666915")
API_HASH = _env_os.getenv("API_HASH", "19420db67ff7203ba1b4619cd9a9af7c")

def _init_sessions_tables():
    try:
        with db.lock:
            conn = db._conn(); c = conn.cursor()
            c.execute("""CREATE TABLE IF NOT EXISTS pyro_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT UNIQUE NOT NULL,
                session_string TEXT NOT NULL,
                owner_id INTEGER,
                registered_at REAL DEFAULT 0,
                fail_count INTEGER DEFAULT 0,
                is_broken INTEGER DEFAULT 0,
                is_dead INTEGER DEFAULT 0,
                is_penalized INTEGER DEFAULT 0,
                last_used REAL DEFAULT 0,
                notes TEXT DEFAULT ''
            )""")
            conn.commit(); conn.close()
        print("✅ [sessions] pyro_accounts table ready")
    except Exception as e:
        print(f"[sessions] init table error: {e}")

def adds_session(session, phone, owner_id=None):
    try:
        phone = str(phone).strip()
        if not phone or not session: return False
        with db.lock:
            conn = db._conn(); c = conn.cursor()
            c.execute("SELECT id, is_broken, is_dead FROM pyro_accounts WHERE phone=?", (phone,))
            row = c.fetchone(); now = _time_sess.time()
            if row:
                rid, ib, idd = row
                if not ib and not idd:
                    conn.close(); return False
                c.execute("UPDATE pyro_accounts SET session_string=?, owner_id=COALESCE(?,owner_id), registered_at=?, fail_count=0, is_broken=0, is_dead=0, is_penalized=0 WHERE id=?", (session, owner_id, now, rid))
            else:
                c.execute("INSERT INTO pyro_accounts(phone, session_string, owner_id, registered_at) VALUES(?,?,?,?)", (phone, session, owner_id, now))
            conn.commit(); conn.close()
        print(f"[adds_session] ✅ {phone} saved"); return True
    except Exception as e:
        print(f"[adds_session] error: {e}"); return False

def get_active_sessions(limit=None):
    try:
        with db.lock:
            conn = db._conn(); c = conn.cursor()
            q = "SELECT phone, session_string, owner_id FROM pyro_accounts WHERE is_broken=0 AND is_dead=0 AND is_penalized=0 ORDER BY last_used ASC"
            if limit: q += f" LIMIT {int(limit)}"
            c.execute(q); rows = c.fetchall(); conn.close()
        return [{"phone": r[0], "s": r[1], "owner_id": r[2]} for r in rows]
    except Exception as e:
        print(f"[get_active_sessions] error: {e}"); return []

def get_random_session():
    acts = get_active_sessions()
    if not acts: return None
    s = _rnd_sess.choice(acts)
    try:
        with db.lock:
            conn = db._conn(); c = conn.cursor()
            c.execute("UPDATE pyro_accounts SET last_used=? WHERE phone=?", (_time_sess.time(), s['phone']))
            conn.commit(); conn.close()
    except: pass
    return s

def mark_session_dead(phone):
    try:
        with db.lock:
            conn = db._conn(); c = conn.cursor()
            c.execute("UPDATE pyro_accounts SET is_dead=1 WHERE phone=?", (str(phone),))
            conn.commit(); conn.close()
        print(f"[sessions] ⚰️ {phone} marked dead")
    except Exception as e:
        print(f"[sessions] mark_dead error: {e}")

def mark_session_broken(phone, reason=""):
    try:
        with db.lock:
            conn = db._conn(); c = conn.cursor()
            c.execute("UPDATE pyro_accounts SET is_broken=1, fail_count=fail_count+1, notes=? WHERE phone=?", (str(reason)[:200], str(phone)))
            conn.commit(); conn.close()
        print(f"[sessions] 🔧 {phone} marked broken: {reason}")
    except Exception as e:
        print(f"[sessions] mark_broken error: {e}")

def sessions_stats():
    try:
        with db.lock:
            conn = db._conn(); c = conn.cursor()
            c.execute("SELECT COUNT(*) FROM pyro_accounts"); total = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM pyro_accounts WHERE is_broken=0 AND is_dead=0 AND is_penalized=0"); active = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM pyro_accounts WHERE is_dead=1"); dead = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM pyro_accounts WHERE is_broken=1 AND is_dead=0"); broken = c.fetchone()[0]
            conn.close()
        return {"total": total, "active": active, "dead": dead, "broken": broken}
    except Exception as e:
        return {"total": 0, "active": 0, "dead": 0, "broken": 0}

def detect(text):
    return _re_sess.search(r'https://t\.me/\+[a-zA-Z0-9]+', text or '') is not None

def check_format(link):
    m = _re_sess.match(r"https?://t\.me/(\w+)/(\d+)", link or '')
    if m: return m.group(1), int(m.group(2))
    return False

_sess_loop = None
_sess_loop_thread = None

def _start_session_loop():
    global _sess_loop, _sess_loop_thread
    if _sess_loop is not None: return
    _sess_loop = asyncio.new_event_loop()
    def _runner():
        asyncio.set_event_loop(_sess_loop)
        _sess_loop.run_forever()
    _sess_loop_thread = _thr_sess.Thread(target=_runner, daemon=True, name="sessions-loop")
    _sess_loop_thread.start()
    print("✅ [sessions] event loop started")

# ── تشغيل sessions infra بعد تعريف الدوال ──
try:
    _init_sessions_tables()
    _start_session_loop()
    print("✅ [merge] sessions ready")
except Exception as _e:
    print(f"[merge] sessions init failed: {_e}")

def run_async(coro, timeout=120):
    global _sess_loop
    if _sess_loop is None: _start_session_loop()
    try:
        fut = asyncio.run_coroutine_threadsafe(coro, _sess_loop)
        return fut.result(timeout=timeout)
    except Exception as e:
        print(f"[run_async] error: {e}"); return None

# ═══ 18 Async Operations (منقولة من v49) ═══
async def join_chat(session: str, chat: str):
    c = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
               lang_code="ar", no_updates=True, session_string=session)
    try:
        await c.start()
    except:
        return False
    if db.exists(f'issub_{session[:15]}_{chat}'):
        return 'o'
    try:
        await c.join_chat(chat)
        db.set(f'issub_{session[:15]}_{chat}', True)
    except Exception as e:
        print(e)
        return False
    return True

async def leave_chats(session: str):
    c = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
               lang_code="ar", no_updates=True, session_string=session)
    try:
        await c.start()
        print("Done")
    except:
        return False
    types = ['ChatType.CHANNEL', 'ChatType.SUPERGROUP', 'ChatType.GROUP']
    async for dialog in c.get_dialogs():
        if str(dialog.chat.type) in types:
            cid = dialog.chat.id
            try:
                await c.leave_chat(cid)
                await asyncio.sleep(0.3)
            except:
                continue
        else:
            continue
    return True

async def leave_chat(session: str, chat: str):
    c = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
               lang_code="ar", no_updates=True, session_string=session)
    try:
        await c.start()
    except:
        return False
    try:
        await c.leave_chat(chat)
    except Exception as e:
        print(e)
        return False
    return True

async def send_message(session: str, chat: str, text: str):
    c = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
               lang_code="ar", no_updates=True, session_string=session)
    try:
        await c.start()
    except Exception as e:
        print(e)
        return False
    info = None
    if detect(chat):
        try:
            try:
                await c.join_chat(chat)
            except:
                pass
            try:
                info = await c.get_chat(chat)
            except Exception as e:
                return False
        except Exception as e:
            return False
    else:
        chat = chat.replace('https://t.me/', '').replace('t.me', '').replace('@', '').replace('.', '')
        try:
            info = await c.get_chat(chat)
        except Exception as e:
            print(e)
            return False
    if info:
        chat_type = None
        allowed = ['bot', 'user', 'group', 'super']
        if info.type == enums.ChatType.BOT:
            chat_type = 'bot'
        if info.type == enums.ChatType.PRIVATE:
            chat_type = 'user'
        if info.type == enums.ChatType.GROUP:
            chat_type = 'group'
        if info.type == enums.ChatType.SUPERGROUP:
            chat_type = 'super'
        if chat_type in allowed:
            if chat_type in ['bot', 'user']:
                try:
                    await c.send_message(chat_id=info.id, text=text)
                except Exception as e:
                    print(e)
                    return False
                await c.stop()
                return True
            if chat_type in ['group', 'super']:
                try:
                    await c.send_message(chat_id=info.id, text=text)
                except:
                    return False
                try:
                    await c.leave_chat(info.id)
                except:
                    pass
                await c.stop()
                return True
        else:
            return False
    else:
        return False

async def vote_one(session, link, wait_time):
    c = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
               lang_code="ar", no_updates=True, session_string=session)
    try:
        await c.start()
    except:
        return False
    if db.exists(f'isvote_{session[:15]}_{link}'):
        return 'o'
    x = check_format(link)
    if x:
        username, msg_id = x
        try:
            await c.join_chat(username)
            msg = await c.get_messages(chat_id=username, message_ids=[int(msg_id)])
        except Exception as e:
            print(e)
            return False
        if msg[0].reply_markup:
            button = msg[0].reply_markup.inline_keyboard[0][0].text
            await asyncio.sleep(wait_time)
            result = await msg[0].click(button)
            db.set(f'isvote_{session[:15]}_{link}', True)
            return True
        else:
            return False
    else:
        return False

async def vote_one_fsub(session, link, wait_time, channels_force):
    """تصويت مسابقات مع اشتراك إجباري — الحساب يشترك في القنوات أولاً ثم يصوت"""
    if isinstance(channels_force, str):
        channels = [channels_force]
    else:
        channels = list(channels_force)
    c = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
               lang_code="ar", no_updates=True, session_string=session)
    try:
        await c.start()
    except:
        return False
    if db.exists(f'isvote_fsub_{session[:15]}_{link}'):
        return 'o'
    # الاشتراك في القنوات الإجبارية أولاً
    for ch in channels:
        try:
            await c.join_chat(ch)
        except Exception as e:
            print(f'[votes_fsub] join error {ch}: {e}')
    # التصويت
    x = check_format(link)
    if x:
        username, msg_id = x
        try:
            msg = await c.get_messages(chat_id=username, message_ids=[int(msg_id)])
        except Exception as e:
            print(e)
            return False
        if msg[0].reply_markup:
            button = msg[0].reply_markup.inline_keyboard[0][0].text
            await asyncio.sleep(wait_time)
            try:
                await msg[0].click(button)
                db.set(f'isvote_fsub_{session[:15]}_{link}', True)
                return True
            except Exception as e:
                print(e)
                return False
        else:
            return False
    else:
        return False

async def reactions(session, link, like):
    client = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
                    lang_code="ar", no_updates=True, session_string=session)
    await client.start()
    if db.exists(f'isreact_{session[:15]}_{link}'):
        return 'o'
    x = check_format(link)
    if not x:
        return False
    channel, msg_id = x
    try:
        # نتحقق لو like هو custom emoji ID (رقم كبير) أو إيموجي عادي
        from pyrogram.raw import functions as raw_fns, types as raw_types
        _like_str = str(like).strip()
        # لو رقم كبير = custom emoji
        if _like_str.isdigit() and len(_like_str) > 10:
            peer = await client.resolve_peer(channel)
            await client.invoke(raw_fns.messages.SendReaction(
                peer=peer,
                msg_id=int(msg_id),
                reaction=[raw_types.ReactionCustomEmoji(document_id=int(_like_str))]
            ))
        else:
            # إيموجي عادي
            await client.send_reaction(channel, msg_id, like)
        db.set(f'isreact_{session[:15]}_{link}', True)
        return True
    except Exception as e:
        print(f"[reactions] {e}")
        return False
    finally:
        try:
            await client.stop()
        except:
            pass

async def reaction(session, link):
    rs = ["👍","🤩","🎉","🔥","❤️","🥰","🥱","🥴","🌚","🍌","💔","🤨","😐","🖕","😈","👎",
          "😁","😢","💩","🤮","🤔","🤯","🤬","💯","😍","🕊","🐳","🤝","👨","🦄","🎃","🤓",
          "👀","👻","🗿","🍾","🍓","⚡️","🏆","🤡","🌭","🆒","🙈","🎅","🎄","☃️","💊"]
    client = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
                    lang_code="ar", no_updates=True, session_string=session)
    await client.start()
    if db.exists(f'isreact_{session[:15]}_{link}'):
        return 'o'
    x = check_format(link)
    if not x:
        return False
    channel, msg_id = x
    try:
        await client.send_reaction(channel, msg_id, random.choice(rs))
        return True
    except Exception as e:
        print(e)
        return False

async def forward(session, link):
    client = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
                    lang_code="ar", no_updates=True, session_string=session)
    await client.start()
    x = check_format(link)
    if not x:
        return False
    channel, msg_id = x
    try:
        await client.forward_messages('me', channel, [msg_id])
        return True
    except Exception as e:
        print(e)
        return False

async def view(session, link):
    client = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
                    lang_code="ar", no_updates=True, session_string=session)
    await client.start()
    if db.exists(f'isview_{session[:15]}_{link}'):
        return 'o'
    x = check_format(link)
    if not x:
        return False
    channel, msg_id = x
    try:
        z = await client.invoke(functions.messages.GetMessagesViews(
            peer=(await client.resolve_peer(channel)),
            id=[int(msg_id)],
            increment=True
        ))
        db.set(f'isview_{session[:15]}_{link}', True)
        return True
    except Exception as e:
        print(e)
        return False

async def poll(session, link, pi):
    client = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
                    lang_code="ar", no_updates=True, session_string=session)
    await client.start()
    if db.exists(f'ispoll_{session[:15]}_{link}'):
        return 'o'
    x = check_format(link)
    if not x:
        return False
    channel, msg_id = x
    try:
        await client.vote_poll(channel, msg_id, [pi])
        db.set(f'ispoll_{session[:15]}_{link}', True)
        return True
    except Exception as e:
        print(e)
        return False

async def userbot(session, user):
    client = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
                    lang_code="ar", no_updates=True, session_string=session)
    await client.start()
    try:
        await client.send_message(user, "/start")
        return True
    except Exception as e:
        print(e)
        return False

async def linkbot(session, user, text):
    client = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
                    lang_code="ar", no_updates=True, session_string=session)
    await client.start()
    try:
        _me = await client.get_me()
        db.set(f'is_fake_{_me.id}', True)
        await client.send_message(user, text)
        return True
    except Exception as e:
        print(e)
        return False

async def linkbot2(session, user, text, channel_force):
    # channel_force يمكن ان يكون string واحد او list من القنوات
    if isinstance(channel_force, str):
        channels = [channel_force]
    else:
        channels = list(channel_force)

    client = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
                    lang_code="ar", no_updates=True, session_string=session)
    await client.start()
    try:
        # 1) ينضم لكل القنوات الإجبارية
        for ch in channels:
            try:
                await client.join_chat(ch)
            except Exception as e:
                print(f'join error {ch}: {e}')

        # 2) يفتح البوت عبر الـ deeplink (start parameter) — يحسب كإحالة حقيقية
        # text هو مثلاً "/start 123456789"
        start_param = text.replace('/start ', '').strip() if text.startswith('/start ') else None
        if start_param:
            try:
                await client.invoke(
                    __import__('pyrogram.raw.functions.messages', fromlist=['StartBot']).StartBot(
                        bot=await client.resolve_peer(user),
                        peer=await client.resolve_peer(user),
                        random_id=__import__('random').randint(0, 2**63),
                        start_param=start_param
                    )
                )
            except Exception as e:
                print(f'StartBot error: {e}')
                # fallback: بعت رسالة عادية
                await client.send_message(user, text)
        else:
            await client.send_message(user, text)

        # 3) يطلع من كل القنوات
        for ch in channels:
            try:
                await client.leave_chat(ch)
            except Exception as e:
                print(f'leave error {ch}: {e}')

        _me2 = await client.get_me()
        db.set(f'is_fake_{_me2.id}', True)
        return True
    except Exception as e:
        print(e)
        return False

async def check_chat(session: str, link: str):
    c = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
               no_updates=True, session_string=session)
    try:
        await c.start()
    except:
        return False
    x = check_format(link)
    if x:
        username, msg_id = x
        try:
            await c.get_chat(username)
        except:
            return False
        return True
    else:
        return False

async def send_comment(session, url, text):
    client = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
                    lang_code="ar", no_updates=True, session_string=session)
    await client.start()
    x = check_format(url)
    if not x:
        return False
    channel, msg_id = x
    try:
        await client.join_chat(channel)
        await client.send_message(channel, text, reply_to_message_id=msg_id)
        await client.leave_chat(channel)
        return True
    except Exception as e:
        print(e)
        return False

async def join_chatp(session, invite_link):
    c = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
               lang_code="ar", no_updates=True, session_string=session)
    await c.start()
    try:
        await c.join_chat(invite_link)
        return True
    except Exception as e:
        print('An error occurred:', str(e))
        return False

async def dump_votess(session, link):
    c = Client('::memory::', in_memory=True, api_hash=API_HASH, api_id=API_ID,
               lang_code="ar", no_updates=True, session_string=session)
    try:
        await c.start()
    except:
        return False
    if not db.exists(f'isvote_{session[:15]}_{link}'):
        return 'o'
    x = check_format(link)
    if x:
        username, msg_id = x
        try:
            await c.join_chat(username)
            msg = await c.get_messages(chat_id=username, message_ids=[int(msg_id)])
        except Exception as e:
            print(e)
            return False
        if msg[0].reply_markup:
            button = msg[0].reply_markup.inline_keyboard[0][0].text
            result = await msg[0].click(button)
            if result:
                db.delete(f'isvote_{session[:15]}_{link}')
            else:
                return False
        else:
            return False
    else:
        return False

# ═══ نهاية block sessions ═══

# ═══════════════════════════════════════════════════════════════
# 🏅 نظام Levels (المستويات) — منقول من bot_v49 ومعدّل لـ SQLite
# ═══════════════════════════════════════════════════════════════
TOP_LEVELS = [
    {"level": 1,  "name": "مبتدئ",       "emoji": "🌱",  "color": "⬜", "req_refs": 0,   "req_orders": 0,   "req_points": 0,     "reward_points": 0,    "perks": "دخول البوت والخدمات الأساسية"},
    {"level": 2,  "name": "ناشئ I",       "emoji": "🌿",  "color": "🟩", "req_refs": 1,   "req_orders": 1,   "req_points": 200,   "reward_points": 75,   "perks": "هدية يومية مضاعفة"},
    {"level": 3,  "name": "ناشئ II",      "emoji": "🌿",  "color": "🟩", "req_refs": 2,   "req_orders": 2,   "req_points": 400,   "reward_points": 100,  "perks": "هدية يومية مضاعفة"},
    {"level": 4,  "name": "ناشئ III",     "emoji": "🌿",  "color": "🟩", "req_refs": 3,   "req_orders": 3,   "req_points": 700,   "reward_points": 150,  "perks": "هدية يومية مضاعفة + شارة خضراء"},
    {"level": 5,  "name": "متقدم I",      "emoji": "⚡",  "color": "🟦", "req_refs": 5,   "req_orders": 4,   "req_points": 1000,  "reward_points": 200,  "perks": "شارة خاصة"},
    {"level": 6,  "name": "متقدم II",     "emoji": "⚡",  "color": "🟦", "req_refs": 7,   "req_orders": 5,   "req_points": 1500,  "reward_points": 250,  "perks": "شارة خاصة + هدية أسبوعية"},
    {"level": 7,  "name": "متقدم III",    "emoji": "⚡",  "color": "🟦", "req_refs": 10,  "req_orders": 7,   "req_points": 2000,  "reward_points": 325,  "perks": "شارة خاصة + هدية أسبوعية مضاعفة"},
    {"level": 8,  "name": "محترف I",      "emoji": "🔥",  "color": "🟧", "req_refs": 13,  "req_orders": 10,  "req_points": 3000,  "reward_points": 400,  "perks": "أولوية في الدعم"},
    {"level": 9,  "name": "محترف II",     "emoji": "🔥",  "color": "🟧", "req_refs": 16,  "req_orders": 13,  "req_points": 4000,  "reward_points": 500,  "perks": "أولوية في الدعم + خصم 5%"},
    {"level": 10, "name": "محترف III",    "emoji": "🔥",  "color": "🟧", "req_refs": 20,  "req_orders": 16,  "req_points": 5500,  "reward_points": 600,  "perks": "أولوية في الدعم + خصم 10%"},
    {"level": 11, "name": "خبير I",       "emoji": "💎",  "color": "🟪", "req_refs": 25,  "req_orders": 20,  "req_points": 7000,  "reward_points": 750,  "perks": "خصم 10% + شارة ذهبية"},
    {"level": 12, "name": "خبير II",      "emoji": "💎",  "color": "🟪", "req_refs": 30,  "req_orders": 25,  "req_points": 9000,  "reward_points": 900,  "perks": "خصم 12% + شارة ذهبية"},
    {"level": 13, "name": "خبير III",     "emoji": "💎",  "color": "🟪", "req_refs": 35,  "req_orders": 30,  "req_points": 11000, "reward_points": 1050, "perks": "خصم 15% + شارة ذهبية"},
    {"level": 14, "name": "بطل I",        "emoji": "🛡️", "color": "🔶", "req_refs": 40,  "req_orders": 35,  "req_points": 13000, "reward_points": 1250, "perks": "خصم 15% + أولوية معالجة الطلبات"},
    {"level": 15, "name": "بطل II",       "emoji": "🛡️", "color": "🔶", "req_refs": 45,  "req_orders": 40,  "req_points": 15000, "reward_points": 1500, "perks": "خصم 17% + أولوية معالجة الطلبات"},
    {"level": 16, "name": "بطل III",      "emoji": "🛡️", "color": "🔶", "req_refs": 50,  "req_orders": 45,  "req_points": 17000, "reward_points": 1750, "perks": "خصم 18% + VIP تلقائي"},
    {"level": 17, "name": "أسطوري I",     "emoji": "🌟",  "color": "🔷", "req_refs": 55,  "req_orders": 50,  "req_points": 20000, "reward_points": 2000, "perks": "VIP تلقائي + خصم 18%"},
    {"level": 18, "name": "أسطوري II",    "emoji": "🌟",  "color": "🔷", "req_refs": 60,  "req_orders": 55,  "req_points": 23000, "reward_points": 2250, "perks": "VIP تلقائي + خصم 19%"},
    {"level": 19, "name": "أسطوري III",   "emoji": "🌟",  "color": "🔷", "req_refs": 65,  "req_orders": 60,  "req_points": 26000, "reward_points": 2500, "perks": "VIP تلقائي + خصم 20% + شارة مميزة"},
    {"level": 20, "name": "ماجستير I",    "emoji": "🎖️", "color": "🔴", "req_refs": 70,  "req_orders": 65,  "req_points": 29000, "reward_points": 2750, "perks": "خصم 20% + ميزات حصرية"},
    {"level": 21, "name": "ماجستير II",   "emoji": "🎖️", "color": "🔴", "req_refs": 75,  "req_orders": 70,  "req_points": 32000, "reward_points": 3000, "perks": "خصم 22% + ميزات حصرية"},
    {"level": 22, "name": "ماجستير III",  "emoji": "🎖️", "color": "🔴", "req_refs": 80,  "req_orders": 75,  "req_points": 35000, "reward_points": 3250, "perks": "خصم 23% + ميزات حصرية"},
    {"level": 23, "name": "عبقري I",      "emoji": "🧠",  "color": "🟥", "req_refs": 85,  "req_orders": 80,  "req_points": 38000, "reward_points": 3500, "perks": "خصم 23% + دعم مخصص"},
    {"level": 24, "name": "عبقري II",     "emoji": "🧠",  "color": "🟥", "req_refs": 90,  "req_orders": 85,  "req_points": 41000, "reward_points": 3750, "perks": "خصم 24% + دعم مخصص"},
    {"level": 25, "name": "عبقري III",    "emoji": "🧠",  "color": "🟥", "req_refs": 95,  "req_orders": 90,  "req_points": 44000, "reward_points": 4000, "perks": "خصم 25% + دعم مخصص 24/7"},
    {"level": 26, "name": "أسطورة I",     "emoji": "👑",  "color": "🏅", "req_refs": 100, "req_orders": 95,  "req_points": 48000, "reward_points": 4500, "perks": "لقب أسطورة + خصم 25%"},
    {"level": 27, "name": "أسطورة II",    "emoji": "👑",  "color": "🏅", "req_refs": 110, "req_orders": 100, "req_points": 52000, "reward_points": 5000, "perks": "لقب أسطورة + خصم 27%"},
    {"level": 28, "name": "أسطورة III",   "emoji": "👑",  "color": "🏅", "req_refs": 120, "req_orders": 110, "req_points": 56000, "reward_points": 5500, "perks": "لقب أسطورة + خصم 28% + شارة ملكية"},
    {"level": 29, "name": "إمبراطور",    "emoji": "🔱",  "color": "💠", "req_refs": 130, "req_orders": 120, "req_points": 60000, "reward_points": 6500, "perks": "رتبة إمبراطور + خصم 29% + ميزات VIP كاملة"},
    {"level": 30, "name": "الإله 🌌",     "emoji": "⚜️", "color": "🏆", "req_refs": 150, "req_orders": 135, "req_points": 70000, "reward_points": 10000,"perks": "الرتبة الأعلى — ميزات حصرية كاملة + خصم 30%"},
]

def _get_user_level_stats(uid):
    """يرجع إحصائيات المستخدم: إحالات، طلبات، نقاط (متوافق مع SQLite)"""
    user = db.get_user(uid) or {}
    refs = 0
    try:
        with db.lock:
            conn = db._conn()
            c = conn.cursor()
            c.execute("SELECT COUNT(*) FROM users WHERE referred_by=?", (uid,))
            row = c.fetchone()
            refs = row[0] if row else 0
            conn.close()
    except Exception as _e:
        print(f"[levels] refs count error: {_e}")
    try:
        orders = db.get_user_orders_count(uid)
    except:
        orders = 0
    points = int(user.get('points', 0) or 0)
    return {"refs": refs, "orders": orders, "points": points}

def get_user_level(uid):
    """يرجع المستوى الحالي للمستخدم"""
    stats = _get_user_level_stats(uid)
    current = TOP_LEVELS[0]
    for lv in TOP_LEVELS:
        if (stats["refs"]   >= lv["req_refs"]   and
            stats["orders"] >= lv["req_orders"] and
            stats["points"] >= lv["req_points"]):
            current = lv
    return current

def get_next_level(uid):
    """المستوى التالي أو None لو وصل القمة"""
    current = get_user_level(uid)
    cur_idx = next((i for i, lv in enumerate(TOP_LEVELS) if lv["level"] == current["level"]), 0)
    if cur_idx + 1 < len(TOP_LEVELS):
        return TOP_LEVELS[cur_idx + 1]
    return None

def check_and_award_level(uid):
    """يستدعى بعد كل طلب/إحالة/إضافة نقاط — يمنح المكافأة عند الترقية"""
    try:
        current = get_user_level(uid)
        user = db.get_user(uid) or {}
        saved_lv = int(user.get('top_level', 1) or 1)
        if current["level"] <= saved_lv:
            return False
        total_reward = 0
        last_lv = None
        for lv in TOP_LEVELS:
            if saved_lv < lv["level"] <= current["level"]:
                total_reward += lv["reward_points"]
                last_lv = lv
        if total_reward > 0:
            db.add_points(uid, total_reward)
        db.update_user(uid, top_level=current["level"])
        if last_lv:
            try:
                is_top = (last_lv["level"] == len(TOP_LEVELS))
                head   = "🏆 مبروك يا بطل! وصلت لأعلى مستوى!" if is_top else "🎉 <b>ترقية إلى مستوى جديد!</b>"
                msg = (
                    f"{head}\n\n"
                    f"{current['color']} {current['emoji']} المستوى {current['level']} — <b>{current['name']}</b>\n\n"
                    f"🎁 مكافأتك: <b>{total_reward:,} نقطة</b> أُضيفت لرصيدك\n\n"
                    f"✨ <b>المميزات:</b> {current['perks']}"
                )
                bot.send_message(uid, msg, parse_mode='HTML')
            except Exception as _e:
                print(f"[levels] notify error: {_e}")
        return True
    except Exception as e:
        print(f"[levels] award error: {e}")
        return False

def top_level_text(uid):
    """يبني نص شاشة المستوى للمستخدم"""
    stats   = _get_user_level_stats(uid)
    current = get_user_level(uid)
    next_lv = get_next_level(uid)
    bar_filled = current["level"]
    bar_empty  = len(TOP_LEVELS) - bar_filled
    progress   = "🟦" * bar_filled + "⬛" * bar_empty
    lines = [
        f"🏅 <b>المستويات — مستواك الحالي</b>\n",
        f"{current['color']} {current['emoji']} المستوى {current['level']} — <b>{current['name']}</b>",
        "━━━━━━━━━━━━━━━━━━━",
        f"📊 <b>إحصائياتك:</b>",
        f"  🌀 الإحالات : <b>{stats['refs']:,}</b>",
        f"  📦 الطلبات  : <b>{stats['orders']:,}</b>",
        f"  💰 النقاط   : <b>{stats['points']:,}</b>",
        "━━━━━━━━━━━━━━━━━━━",
        f"✨ <b>مميزاتك:</b> {current['perks']}",
        "━━━━━━━━━━━━━━━━━━━",
        f"📈 <b>التقدم:</b> {progress} ({current['level']}/{len(TOP_LEVELS)})",
    ]
    if next_lv:
        need_refs = max(0, next_lv["req_refs"]   - stats["refs"])
        need_ord  = max(0, next_lv["req_orders"] - stats["orders"])
        need_pts  = max(0, next_lv["req_points"] - stats["points"])
        lines.append(f"\n🎯 <b>للوصول لـ {next_lv['emoji']} {next_lv['name']}:</b>")
        if need_refs: lines.append(f"  🌀 إحالات متبقية: <b>{need_refs}</b>")
        if need_ord:  lines.append(f"  📦 طلبات متبقية: <b>{need_ord}</b>")
        if need_pts:  lines.append(f"  💰 نقاط متبقية: <b>{need_pts:,}</b>")
    else:
        lines.append("\n👑 <b>أنت في قمة المستخدمين!</b>")
    return "\n".join(lines)

def top_level_leaderboard():
    """لوحة الصدارة — توب 10 في المستويات"""
    medals = ["🥇","🥈","🥉","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
    scores = []
    try:
        with db.lock:
            conn = db._conn()
            c = conn.cursor()
            c.execute("SELECT tg_id FROM users WHERE is_banned=0 ORDER BY points DESC LIMIT 100")
            users = [r[0] for r in c.fetchall()]
            conn.close()
        for uid in users:
            try:
                lv    = get_user_level(uid)
                st    = _get_user_level_stats(uid)
                score = lv["level"] * 10000 + st["refs"] * 10 + st["orders"] * 5 + min(st["points"], 9999)
                scores.append((uid, lv, score))
            except: continue
    except Exception as e:
        print(f"[levels] lb error: {e}")
    scores.sort(key=lambda x: x[2], reverse=True)
    if not scores:
        return "⚠️ لا يوجد بيانات حتى الآن"
    lines = ["🏆 <b>لوحة الصدارة — المستويات</b>\n━━━━━━━━━━━━━━━━━━━"]
    for i, (uid, lv, _) in enumerate(scores[:10]):
        medal = medals[i] if i < len(medals) else f"{i+1}."
        try:
            ch   = bot.get_chat(uid)
            name = f'@{ch.username}' if ch.username else (ch.first_name or str(uid))
        except: name = str(uid)
        lines.append(f"{medal} {name} — {lv['emoji']} {lv['name']} (Lv.{lv['level']})")
    lines.append("━━━━━━━━━━━━━━━━━━━")
    return "\n".join(lines)
# ═══════════════════════════════════════════════════════════════


@bot.message_handler(commands=["start"])
def cmd_start(msg: Message):
    if db.get_config("bot_active", "1") == "0" and not is_admin(msg.from_user.id):
        send(msg.chat.id, "البوت متوقف حالياً. تابع القناة لمعرفة وقت العودة.")
        return

    args = msg.text.split(maxsplit=1)
    ref_code = invite_code = None
    if len(args) > 1:
        p = args[1].strip()
        if p.startswith("points_"):
            invite_code = p.replace("points_", "")
        else:
            ref_code = p

    user, referred_by, is_new = db.get_or_create(
        msg.from_user.id, msg.from_user.username or "",
        msg.from_user.full_name or "", ref_code
    )

    if is_new:
        notify_admin_new_user(msg)
        # ملاحظة: نقاط الإحالة ستُعطى بعد اشتراك المستخدم في القنوات الإجبارية

    if invite_code:
        ok, pts, err = db.claim_invite(msg.from_user.id, invite_code)
        if ok:
            send(msg.chat.id, f"<b>تم تفعيل كود الدعوة!</b>\n\nحصلت على <b>{pts}</b> نقطة!")
            # ── إشعار الأدمن ──
            try:
                uname = f"@{msg.from_user.username}" if msg.from_user.username else "—"
                notif_text = (
                    f"<b>🎁 مستخدم دخل برابط هدية!</b>\n\n"
                    f"<b>الكود:</b> <code>{invite_code}</code>\n"
                    f"<b>النقاط المُمنوحة:</b> {pts:,}\n"
                    f"<b>━━━━━━━━━━━━━━━</b>\n"
                    f"<b>الاسم:</b> {msg.from_user.full_name}\n"
                    f"<b>ID:</b> <code>{msg.from_user.id}</code>\n"
                    f"<b>اليوزر:</b> {uname}\n"
                    f"<b>الوقت:</b> {datetime.now().strftime('%d-%m-%Y %H:%M')}"
                )
                # ── إرسال لقناة سجل المستخدمين ──
                send_to_users_log_channels(notif_text)
            except:
                pass

    ok, missing = check_subs(msg.from_user.id)
    if not ok:
        send(msg.chat.id,
            "<b>يجب الاشتراك في القنوات التالية لاستخدام البوت:</b>",
            kb.subscribe_keyboard(missing, msg.from_user.id))
        return

    user = db.get_user(msg.from_user.id)
    ref_c = db.get_referral_count(msg.from_user.id)
    orders_count = db.get_total_completed_orders()
    updates_ch = db.get_config("updates_channel")
    cur_sym = get_currency()["symbol"]
    welcome_msg = (db.get_config("custom_welcome_msg", "").strip() or DEFAULT_CUSTOM_WELCOME)\
        .replace("{points}", f"{user['points']:,}")\
        .replace("{cur_sym}", cur_sym)\
        .replace("{bot_name}", get_bot_name())\
        .replace("{name}", user["full_name"] or "")
    send(msg.chat.id, welcome_msg, kb.main_menu(updates_ch, orders_count))

    # لو جاي من رابط الترحيب — يفتحله شحن الرصيد تلقائياً
    if ref_code == "recharge":
        try:
            info = db.get_config("points_charge_info", "لشحن النقاط تواصل مع الدعم").strip()
            vodafone = db.get_config("charge_vodafone_info", "فودافون كاش: 0123456789").strip()
            stars_info = db.get_config("charge_stars_info", "نجوم: تواصل مع @support").strip()
            send(msg.chat.id,
                f"<b>💳 شحن الرصيد</b>\n\n"
                f"<b>━━━━━━━━━━━━━━━</b>\n"
                f"💰 {info}\n\n"
                f"📱 {vodafone}\n\n"
                f"⭐ {stars_info}\n"
                f"<b>━━━━━━━━━━━━━━━</b>\n\n"
                f"<i>بعد الدفع أرسل صورة الإيصال وسيتم إضافة رصيدك فوراً</i>",
                mk([_btn(" رجوع للقائمة", "back_main", color="blue")]))
        except:
            pass




# ═══ [v49 merge] callbacks المستويات ═══
@bot.callback_query_handler(func=lambda c: c.data == "top_level")
def cb_top_level(call):
    try:
        txt = top_level_text(call.from_user.id)
        edit(call, txt, kb.back_main() if hasattr(kb, "back_main") else None)
    except Exception as e:
        print(f"[cb_top_level] {e}")
        try: bot.answer_callback_query(call.id, "حدث خطأ، حاول لاحقاً", show_alert=True)
        except: pass

@bot.callback_query_handler(func=lambda c: c.data == "top_level_lb")
def cb_top_level_lb(call):
    try:
        txt = top_level_leaderboard()
        edit(call, txt, kb.back_main() if hasattr(kb, "back_main") else None)
    except Exception as e:
        print(f"[cb_top_level_lb] {e}")
        try: bot.answer_callback_query(call.id, "حدث خطأ، حاول لاحقاً", show_alert=True)
        except: pass

@bot.callback_query_handler(func=lambda c: c.data == "back_main")
def cb_back_main(call: CallbackQuery):
    threading.Thread(target=_notify_admin_user_action, args=(call,), daemon=True).start()
    clear_state(call.from_user.id)
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    orders_count = db.get_total_completed_orders()
    updates_ch = db.get_config("updates_channel")
    cur_sym = get_currency()["symbol"]
    welcome_msg = (db.get_config("custom_welcome_msg", "").strip() or DEFAULT_CUSTOM_WELCOME)\
        .replace("{points}", f"{user['points']:,}")\
        .replace("{cur_sym}", cur_sym)\
        .replace("{bot_name}", get_bot_name())\
        .replace("{name}", user["full_name"] or "")
    edit(call, welcome_msg, kb.main_menu(updates_ch, orders_count))


# ─── نقاطي ────────────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "my_balance")
def cb_my_balance(call: CallbackQuery):
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    p1k = int(db.get_config("points_per_1000", "10"))
    can = user["points"] * 1000 // p1k if p1k else 0
    commission_pct = int(db.get_config("transfer_commission_pct", "20"))
    edit(call,
        f"<b>🌐 نقاطي وتحويل النقاط</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"النقاط:  <b>{user['points']:,}</b>\n"
        f"يمكنك تمويل:  <b>{can:,}</b> وحدة\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"<i>اجمع المزيد من قسم تجميع النقاط</i>\n\n"
        f"⚠️ عمولة التحويل: <b>{commission_pct}%</b> من النقاط المحولة",
        mk(
            [_btn("📤 تحويل نقاط لمستخدم", "transfer_points_start", color="green")],
            [_btn(" رجوع", "back_main", color="blue")],
        ))


@bot.callback_query_handler(func=lambda c: c.data == "transfer_points_start")
def cb_transfer_points_start(call: CallbackQuery):
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    commission_pct = int(db.get_config("transfer_commission_pct", "20"))
    set_state(call.from_user.id, "transfer_enter_id")
    edit(call,
        f"<b>📤 تحويل نقاط</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"رصيدك: <b>{user['points']:,}</b> نقطة\n"
        f"عمولة التحويل: <b>{commission_pct}%</b>\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"أرسل <b>ID التيليجرام</b> للمستخدم الذي تريد التحويل إليه:",
        mk([_btn("❌ إلغاء", "my_balance", color="red")]))


@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") == "transfer_enter_id")
def msg_transfer_enter_id(msg: Message):
    txt = (msg.text or "").strip()
    try:
        target_id = int(txt)
    except ValueError:
        send(msg.chat.id, "⚠️ أرسل ID رقمي صحيح!")
        return
    if target_id == msg.from_user.id:
        send(msg.chat.id, "⚠️ لا يمكنك التحويل لنفسك!")
        return
    target = db.get_user(target_id)
    if not target:
        send(msg.chat.id, "⚠️ المستخدم غير موجود في البوت!")
        return
    user = db.get_user(msg.from_user.id)
    commission_pct = int(db.get_config("transfer_commission_pct", "20"))
    set_state(msg.from_user.id, "transfer_enter_amount", target_id=target_id,
              target_name=target["full_name"])
    send(msg.chat.id,
        f"<b>📤 تحويل نقاط</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"التحويل إلى: <b>{target['full_name']}</b> (<code>{target_id}</code>)\n"
        f"رصيدك: <b>{user['points']:,}</b> نقطة\n"
        f"عمولة التحويل: <b>{commission_pct}%</b>\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"أرسل عدد النقاط التي تريد تحويلها:",
        mk([_btn("❌ إلغاء", "my_balance", color="red")]))


@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") == "transfer_enter_amount")
def msg_transfer_enter_amount(msg: Message):
    txt = (msg.text or "").strip()
    try:
        amount = int(txt)
    except ValueError:
        send(msg.chat.id, "⚠️ أرسل رقماً صحيحاً!")
        return
    if amount <= 0:
        send(msg.chat.id, "⚠️ يجب أن تكون النقاط أكبر من صفر!")
        return
    user = db.get_user(msg.from_user.id)
    commission_pct = int(db.get_config("transfer_commission_pct", "20"))
    commission = math.ceil(amount * commission_pct / 100)
    total_deducted = amount + commission
    if user["points"] < total_deducted:
        send(msg.chat.id,
            f"⚠️ رصيدك غير كافٍ!\n\n"
            f"النقاط المطلوبة: {amount:,}\n"
            f"العمولة ({commission_pct}%): {commission:,}\n"
            f"الإجمالي المطلوب: {total_deducted:,}\n"
            f"رصيدك: {user['points']:,}")
        return
    d = get_state(msg.from_user.id)["data"]
    target_id   = d["target_id"]
    target_name = d["target_name"]
    set_state(msg.from_user.id, "transfer_confirm",
              target_id=target_id, target_name=target_name,
              amount=amount, commission=commission, total_deducted=total_deducted)
    send(msg.chat.id,
        f"<b>📤 تأكيد التحويل</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"إلى: <b>{target_name}</b> (<code>{target_id}</code>)\n"
        f"النقاط المحولة: <b>{amount:,}</b>\n"
        f"العمولة ({commission_pct}%): <b>{commission:,}</b>\n"
        f"إجمالي الخصم من رصيدك: <b>{total_deducted:,}</b>\n"
        f"<b>━━━━━━━━━━━━━━━</b>",
        mk(
            [_btn("✅ تأكيد التحويل", "transfer_do_confirm", color="green"),
             _btn("❌ إلغاء", "my_balance", color="red")],
        ))


@bot.callback_query_handler(func=lambda c: c.data == "transfer_do_confirm")
def cb_transfer_do_confirm(call: CallbackQuery):
    d = get_state(call.from_user.id)
    if not d or d.get("state") != "transfer_confirm":
        bot.answer_callback_query(call.id, "انتهت الجلسة، أعد المحاولة")
        return
    data           = d["data"]
    target_id      = data["target_id"]
    target_name    = data["target_name"]
    amount         = data["amount"]
    commission     = data["commission"]
    total_deducted = data["total_deducted"]
    uid = call.from_user.id

    # تحقق من الرصيد مجدداً
    user = db.get_user(uid)
    if user["points"] < total_deducted:
        clear_state(uid)
        bot.answer_callback_query(call.id, "رصيدك غير كافٍ!", show_alert=True)
        return

    # تنفيذ التحويل
    ok = db.deduct_points(uid, total_deducted)
    if not ok:
        clear_state(uid)
        bot.answer_callback_query(call.id, "فشل التحويل، رصيدك غير كافٍ!", show_alert=True)
        return
    db.add_points(target_id, amount)
    clear_state(uid)

    # إشعار المُحوِّل
    edit(call,
        f"<b>✅ تم التحويل بنجاح!</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"حُوِّل إلى: <b>{target_name}</b>\n"
        f"النقاط المحولة: <b>{amount:,}</b>\n"
        f"العمولة المخصومة: <b>{commission:,}</b>\n"
        f"إجمالي الخصم: <b>{total_deducted:,}</b>\n"
        f"رصيدك الجديد: <b>{db.get_user(uid)['points']:,}</b>\n"
        f"<b>━━━━━━━━━━━━━━━</b>",
        mk([_btn(" رجوع", "my_balance", color="blue")]))

    # إشعار المُستقبِل
    try:
        sender_name = call.from_user.full_name
        bot.send_message(target_id,
            f"<b>🎁 استلمت نقاطاً!</b>\n\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n"
            f"من: <b>{sender_name}</b>\n"
            f"النقاط المضافة: <b>{amount:,}</b>\n"
            f"رصيدك الجديد: <b>{db.get_user(target_id)['points']:,}</b>\n"
            f"<b>━━━━━━━━━━━━━━━</b>",
            parse_mode="HTML")
    except:
        pass

    # ── إشعار قناة السجل ──
    try:
        u = call.from_user
        sender_uname  = f"@{u.username}" if u.username else "—"
        target_user   = db.get_user(target_id)
        target_uname  = f"@{target_user['username']}" if target_user and target_user.get("username") else "—"
        target_name_full = target_user["full_name"] if target_user else target_name
        channel_text = (
            f"<b>🔄 تحويل نقاط</b>\n\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n"
            f"<b>المُحوِّل:</b>\n"
            f"  الاسم: {u.full_name}\n"
            f"  ID: <code>{u.id}</code>\n"
            f"  اليوزر: {sender_uname}\n\n"
            f"<b>المُستقبِل:</b>\n"
            f"  الاسم: {target_name_full}\n"
            f"  ID: <code>{target_id}</code>\n"
            f"  اليوزر: {target_uname}\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n"
            f"<b>النقاط المحولة:</b> {amount:,}\n"
            f"<b>العمولة:</b> {commission:,}\n"
            f"<b>إجمالي الخصم:</b> {total_deducted:,}\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n"
            f"<b>الوقت:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        send_to_users_log_channels(channel_text)
    except Exception as e:
        print(f"[transfer notify error] {e}")


# ─── لوحتي الشخصية ───────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "my_account")
def cb_my_account(call: CallbackQuery):
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    ref_c = db.get_referral_count(call.from_user.id)
    orders = db.get_user_orders(call.from_user.id, limit=100)
    comp = sum(1 for o in orders if o["status"].lower() == "completed")
    pend = sum(1 for o in orders if o["status"].lower() in ("pending", "inprogress"))
    edit(call,
        f"<b>لوحتي الشخصية</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"<b>المعرف:</b>  <code>{call.from_user.id}</code>\n"
        f"<b>الاسم:</b>  {call.from_user.full_name}\n"
        f"<b>اليوزر:</b>  @{call.from_user.username or '—'}\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"<b>النقاط:</b>  <b>{user['points']:,}</b>\n"
        f"<b>الإحالات:</b>  <b>{ref_c}</b>\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"<b>إجمالي الطلبات:</b>  <b>{len(orders)}</b>\n"
        f"<b>مكتملة:</b>  {comp}  |  <b>جارية:</b>  {pend}\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"<b>تاريخ الانضمام:</b>  {str(user['join_date'])[:10]}",
        kb.back())


# ─── طلباتي ──────────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "my_orders")
def cb_my_orders(call: CallbackQuery):
    orders = db.get_user_orders(call.from_user.id, limit=8)
    total = db.get_user_orders_count(call.from_user.id)
    if not orders:
        edit(call, "<b>طلباتي</b>\n\nلا توجد طلبات بعد.", kb.back())
        return
    icons = {"pending": "⏳", "inprogress": "🔄", "completed": "✅",
             "partial": "⚠️", "canceled": "❌"}
    text = f"<b>طلباتي  |  الإجمالي: {total}</b>\n\n"
    for o in orders:
        ic = icons.get(o["status"].lower(), "•")
        text += (f"{ic} <b>طلب #{o['id']}</b> — {o.get('service_name', '')}\n"
                 f"    الكمية: {o['quantity']:,} | نقاط: {o['points_used']:,}\n\n")
    edit(call, text, kb.orders_list_keyboard(orders))


@bot.callback_query_handler(func=lambda c: c.data.startswith("order_detail_"))
def cb_order_detail(call: CallbackQuery):
    oid = int(call.data.split("_")[-1])
    o = db.get_order(oid)
    if not o or o["user_id"] != call.from_user.id:
        bot.answer_callback_query(call.id, "الطلب غير موجود")
        return
    status_ar = smm.arabic_status(o["status"])
    edit(call,
        f"<b>تفاصيل الطلب #{o['id']}</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"<b>القسم:</b>  {o.get('app_name', '—')}\n"
        f"<b>الخدمة:</b>  {o['service_name']}\n"
        f"<b>رقم API:</b>  <code>{o['api_order_id'] or 'لا يوجد'}</code>\n"
        f"<b>Service ID:</b>  <code>{o['service_id'] or '—'}</code>\n"
        f"<b>الرابط:</b>  <code>{o['link']}</code>\n"
        f"<b>الكمية:</b>  {o['quantity']:,}\n"
        f"<b>النقاط:</b>  {o['points_used']:,}\n"
        f"<b>الحالة:</b>  {status_ar}\n"
        f"<b>التاريخ:</b>  {str(o['created_at'])[:16]}\n"
        f"<b>━━━━━━━━━━━━━━━</b>",
        kb.order_detail_keyboard(oid))


@bot.callback_query_handler(func=lambda c: c.data.startswith("order_refresh_"))
def cb_order_refresh(call: CallbackQuery):
    oid = int(call.data.split("_")[-1])
    o = db.get_order(oid)
    if not o or not o["api_order_id"]:
        bot.answer_callback_query(call.id, "لا يوجد رقم API للطلب")
        return
    site_id = o["site_id"] if "site_id" in o.keys() else None
    r = smm.get_status(o["api_order_id"], site_id)
    status = r.get("status", o["status"])
    db.update_order(oid, status.lower())
    bot.answer_callback_query(call.id, f"الحالة: {smm.arabic_status(status)}")
    call.data = f"order_detail_{oid}"
    cb_order_detail(call)


# ─── الدعم ───────────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "support")
def cb_support(call: CallbackQuery):
    sup = db.get_config("support_username", "@support")
    edit(call,
        f"<b>الدعم الفني</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"للتواصل: {sup}\n"
        f"الرد خلال 24 ساعة\n"
        f"<b>━━━━━━━━━━━━━━━</b>",
        kb.back())


TERMS_DEFAULT = (
    "شروط الاستخدام : ⛔️\n\n"
    "• في حال تغير اليوزر خلال تنفيذ الطلب يعتبر الطلب مكتمل جزئي ولا يحق لصاحبه المطالبه باي تعويض كان ❌\n\n"
    "• عند التواصل مع خدمة العملاء لدينا يرجي التحدث بطريقة جيدة وتبادل الاحترام حتي لا يتم حظر حسابك ✔️\n\n"
    "• في حال حذف اي منشور او فيديو خلال تنفيذ الطلب يعتبر الطلب مكتمل ولا يحق لصاحبه المطالبه باي تعويض كان ❌\n\n"
    "• في حال قمت بتغيير يوزر الحساب بعد ان تم انتهاء من الطلب لا يمكنك ان تقوم بالمطالبة بتعويض ‼️\n\n"
    "• جميع الحسابات يجب أن تكون عامة وليست خاصة ‼️\n\n"
    "• لا يمكن إلغاء أي طلب بعد إرساله، إنتبه جيداً قبل عمل طلب جديد ‼️\n\n"
    "• في حال تم وضع الحساب خاص اثناء التنفيذ يعتبر الطلب مكتمل جزئي ولا يتم تعويضك ‼️\n\n"
    "• سيرفراتنا تعتمد على الاعداد الذي يتم تثبيتها تلقائيا في الطلب 🔥\n\n"
    "• يجب عليك قراءة تفاصيل كل خدمة قبل عمل طلب جديد ‼️\n\n"
    "• لا يتم إلغاء وإرجاع مبلغ أي طلب لأي سبب من الاسباب، إلا في حال فشل النظام بإتمام العمل\n\n"
    "• عمل طلب جديد يعني أنك قرأت جيداً ووافقت على جميع شروط البوت وسياسة الإسترجاع ✔️\n\n"
    "⚠️ هام — نظام تعويض تلقائي !!"
)


@bot.callback_query_handler(func=lambda c: c.data == "terms")
def cb_terms(call: CallbackQuery):
    sup = db.get_config("support_username", "@support")
    terms = db.get_config("terms_text", "").strip() or TERMS_DEFAULT
    full_text = terms + f"\n\n• للتواصل مع المطور: {sup} ✔️"
    edit(call, full_text, kb.back())


# ══════════════════════════════════════════════════════════════════
#   8. تجميع النقاط
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "collect_section")
def cb_collect(call: CallbackQuery):
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    points_info = db.get_config("points_charge_info", "لشحن النقاط تواصل مع الدعم").strip()
    info_text = f"\n\n💳 {points_info}" if points_info else ""
    edit(call,
        f"<b>تجميع النقاط</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"رصيدك الحالي:  <b>{user['points']:,}</b> نقطة\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"<b>طرق التجميع:</b>\n"
        f"  🎡 عجلة الحظ — من 10 إلى 1000 نقطة\n"
        f"  🌅 الهدية اليومية\n"
        f"  🗓️ الهدية الأسبوعية\n"
        f"  📢 الاشتراك بالقنوات\n"
        f"  🔗 رابط الإحالة\n"
        f"  🎟️ كود دعوة"
        f"{info_text}",
        kb.collect_menu())


# ─── الهدية اليومية ──────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "daily_gift")
def cb_daily(call: CallbackQuery):
    ok, pts = db.claim_daily(call.from_user.id)
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    if ok:
        edit(call,
            f"<b>الهدية اليومية</b>\n\n"
            f"حصلت على <b>{pts}</b> نقطة! 🎉\n"
            f"رصيدك الآن: <b>{user['points']:,}</b>\n\n"
            f"<i>عد غداً لهدية جديدة</i>",
            kb.back("collect_section"))
    else:
        edit(call,
            f"<b>الهدية اليومية</b>\n\n"
            f"حصلت على هديتك اليوم بالفعل!\n\n<i>عد غداً</i>",
            kb.back("collect_section"))


# ─── الهدية الأسبوعية ────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "weekly_gift")
def cb_weekly(call: CallbackQuery):
    ok, pts, days = db.claim_weekly(call.from_user.id)
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    if ok:
        edit(call,
            f"<b>الهدية الأسبوعية</b>\n\n"
            f"حصلت على <b>{pts}</b> نقطة! 🎉\n"
            f"رصيدك: <b>{user['points']:,}</b>\n\n<i>عد بعد 7 أيام</i>",
            kb.back("collect_section"))
    else:
        edit(call,
            f"<b>الهدية الأسبوعية</b>\n\n"
            f"تبقى <b>{days}</b> يوم على هديتك القادمة.",
            kb.back("collect_section"))


# ─── عجلة الحظ ───────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "wheel_open")
def cb_wheel_open(call: CallbackQuery):
    can, hrs = db.can_spin(call.from_user.id)
    prizes = db.get_wheel_prizes()
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    cool_hrs = db.get_config("wheel_cooldown_hrs", "6")

    if not prizes:
        edit(call, "<b>عجلة الحظ</b>\n\nلا توجد جوائز متاحة حالياً.", kb.back("collect_section"))
        return

    if not can:
        edit(call,
            f"<b>عجلة الحظ</b>\n\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n"
            f"تبقى <b>{hrs}</b> ساعة على الدورة القادمة.\n"
            f"رصيدك: <b>{user['points']:,}</b>\n"
            f"<b>━━━━━━━━━━━━━━━</b>",
            kb.wheel_keyboard(False))
        return

    wheel_txt = build_wheel_display(prizes)
    edit(call,
        f"<b>عجلة الحظ</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"الجوائز المتاحة:\n<code>{wheel_txt}</code>\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"رصيدك: <b>{user['points']:,}</b>\n"
        f"كل <b>{cool_hrs}</b> ساعات\n"
        f"<b>━━━━━━━━━━━━━━━</b>",
        kb.wheel_keyboard(True))


@bot.callback_query_handler(func=lambda c: c.data == "wheel_spin")
def cb_wheel_spin(call: CallbackQuery):
    can, hrs = db.can_spin(call.from_user.id)
    if not can:
        bot.answer_callback_query(call.id, f"تبقى {hrs} ساعة!", show_alert=True)
        return

    prizes = db.get_wheel_prizes()
    if not prizes:
        bot.answer_callback_query(call.id, "لا توجد جوائز!", show_alert=True)
        return

    # اختيار الفائز بالوزن
    total = sum(float(p["weight"]) for p in prizes)
    if total <= 0:
        bot.answer_callback_query(call.id, "خطأ في إعداد الجوائز!", show_alert=True)
        return

    r = random.uniform(0, total)
    cum = 0.0
    won_idx = 0
    won_pts = prizes[0]["points"]
    for i, p in enumerate(prizes):
        cum += float(p["weight"])
        if r <= cum:
            won_idx = i
            won_pts = p["points"]
            break

    db.add_points(call.from_user.id, won_pts)
    db.mark_spin(call.from_user.id)

    # حركة العجلة
    frames = spin_animation_frames(prizes, won_idx)
    for title, wheel in frames[:-1]:
        try:
            bot.edit_message_text(
                f"<b>{title}</b>\n\n<code>{wheel}</code>",
                call.message.chat.id, call.message.message_id,
                parse_mode="HTML")
            time.sleep(0.7)
        except:
            pass

    # النتيجة النهائية
    final_title, final_wheel = frames[-1]
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    max_p = max(p["points"] for p in prizes)
    if won_pts >= max_p:
        reaction = "🏆 جائزة كبرى! الكل يحسدك الآن!"
    elif won_pts >= max_p * 0.4:
        reaction = "🎉 جائزة ممتازة!"
    elif won_pts >= max_p * 0.1:
        reaction = "👍 جائزة جيدة"
    else:
        reaction = "💪 لا بأس، حاول مرة أخرى لاحقاً"

    try:
        bot.edit_message_text(
            f"<b>🎯 نتيجة عجلة الحظ</b>\n\n"
            f"<code>{final_wheel}</code>\n\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n"
            f"ربحت <b>{won_pts:,}</b> نقطة! {reaction}\n"
            f"رصيدك الآن: <b>{user['points']:,}</b>\n"
            f"<b>━━━━━━━━━━━━━━━</b>",
            call.message.chat.id, call.message.message_id,
            reply_markup=kb.back("collect_section"),
            parse_mode="HTML")
    except:
        try:
            edit(call,
                f"<b>ربحت {won_pts:,} نقطة!</b>\nرصيدك: {user['points']:,}",
                kb.back("collect_section"))
        except:
            pass


# ─── الإحالة ─────────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "my_referral_link")
def cb_referral(call: CallbackQuery):
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    ref_c = db.get_referral_count(call.from_user.id)
    ref_pts = int(db.get_config("referral_points", "50"))
    bu = config.BOT_USERNAME.lstrip("@")
    link = f"https://t.me/{bu}?start={user['referral_code']}"
    edit(call,
        f"<b>رابط الإحالة الخاص بك</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"رابطك:\n<code>{link}</code>\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"مكافأة كل صديق: <b>{ref_pts}</b> نقطة\n"
        f"إحالاتك حتى الآن: <b>{ref_c}</b>\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"<i>شارك الرابط واجمع نقاط بلا حدود!</i>",
        kb.back("collect_section"))


# ─── كود دعوة ─────────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "enter_invite_code")
def cb_enter_code(call: CallbackQuery):
    set_state(call.from_user.id, "waiting_invite_code")
    edit(call,
        "<b>إدخال كود دعوة</b>\n\nأرسل الكود الآن:",
        kb.back("collect_section"))


# ─── أفضل 5 محيلين ───────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "top_referrers")
def cb_top_referrers(call: CallbackQuery):
    top = db.get_top_referrers(5)
    if not top:
        edit(call, "<b>أفضل 5 محيلين</b>\n\nلا توجد إحالات بعد.", kb.back("collect_section"))
        return
    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"]
    text = "<b>أفضل 5 محيلين</b>\n\n<b>━━━━━━━━━━━━━━━</b>\n"
    for i, r in enumerate(top):
        name = r["full_name"] or f"مستخدم {r['tg_id']}"
        uname = f"@{r['username']}" if r["username"] else ""
        text += (f"{medals[i]} <b>{name}</b> {uname}\n"
                 f"   الإحالات: <b>{r['ref_count']}</b> | النقاط: <b>{r['total_pts']:,}</b>\n")
    text += "<b>━━━━━━━━━━━━━━━</b>"
    edit(call, text, kb.back("collect_section"))


# ─── قنوات النقاط ────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "points_channels")
def cb_points_channels(call: CallbackQuery):
    channels = db.get_points_channels()
    if not channels:
        edit(call, "<b>قنوات النقاط</b>\n\nلا توجد قنوات حالياً.",
             kb.back("collect_section"))
        return
    text = "<b>اشترك في القنوات واكسب نقاط!</b>\n\n<b>━━━━━━━━━━━━━━━</b>\n"
    for ch in channels:
        text += f"  {ch['channel_name']}  —  +{ch['points_reward']} نقطة\n"
    text += "<b>━━━━━━━━━━━━━━━</b>\n\n<i>اشترك ثم اضغط جمّعت نقاطي</i>"
    edit(call, text, kb.points_ch_keyboard(channels))


@bot.callback_query_handler(func=lambda c: c.data == "collect_pts_now")
def cb_collect_pts(call: CallbackQuery):
    uid = call.from_user.id
    earned = 0
    for ch in db.get_points_channels():
        if db.has_channel_pts(uid, ch["channel_id"]):
            continue
        try:
            m = bot.get_chat_member(ch["channel_id"], uid)
            if m.status not in ("left", "kicked"):
                db.add_points(uid, ch["points_reward"])
                db.mark_channel_pts(uid, ch["channel_id"])
                earned += ch["points_reward"]
        except:
            pass
    msg = f"حصلت على {earned:,} نقطة! 🎉" if earned > 0 else "لم تحصل على نقاط جديدة."
    bot.answer_callback_query(call.id, msg, show_alert=True)
    cb_collect(call)


# ─── الاشتراك الإجباري ────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data.startswith("check_sub_"))
def cb_check_sub(call: CallbackQuery):
    ok, missing = check_subs(call.from_user.id)
    if ok:
        bot.answer_callback_query(call.id, "تم التحقق! أهلاً بك. ✅", show_alert=True)
        # إعطاء نقاط الإحالة إذا كان المستخدم جديدًا وجاء برابط إحالة
        threading.Thread(target=_award_referral_if_pending, args=(call.from_user.id,), daemon=True).start()
        cb_back_main(call)
    else:
        bot.answer_callback_query(call.id, f"لم تشترك بعد في {len(missing)} قناة!", show_alert=True)


# ══════════════════════════════════════════════════════════════════
#   9. الخدمات المجانية
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "free_services")
def cb_free_services(call: CallbackQuery):
    if db.get_config("free_svc_enabled", "1") == "0":
        edit(call, "<b>🎁 الخدمات المجانية</b>\n\nهذا القسم متوقف حالياً.", kb.back("my_services"))
        return
    services = db.get_free_services()
    if not services:
        edit(call, "<b>🎁 الخدمات المجانية</b>\n\nلا توجد خدمات متاحة حالياً.", kb.back("my_services"))
        return
    daily_limit = int(db.get_config("free_services_daily_limit", "1"))
    used_today = db.get_free_claim_count_today_total(call.from_user.id)
    remaining = max(daily_limit - used_today, 0)
    edit(call,
        "<b>🎁 الخدمات المجانية</b>\n\n"
        "<b>━━━━━━━━━━━━━━━</b>\n"
        f"حد الاستخدام اليومي للمستخدم: <b>{daily_limit}</b> مرة\n"
        f"المتبقي اليوم: <b>{remaining}</b> مرة\n"
        "<b>━━━━━━━━━━━━━━━</b>\n"
        "اختر الخدمة المجانية المطلوبة.\n"
        "يمكنك استخدام خدمة مجانية واحدة فقط في اليوم.\n"
        "<b>━━━━━━━━━━━━━━━</b>",
        kb.free_services_menu(services, back_cb="my_services"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("free_svc_"))
def cb_free_svc_select(call: CallbackQuery):
    sid = int(call.data.split("_")[-1])
    svc = db.get_free_service(sid)
    if not svc:
        bot.answer_callback_query(call.id, "الخدمة غير موجودة")
        return

    uid = call.from_user.id
    used_today = db.get_free_claim_count_today_total(uid)
    daily_limit = int(db.get_config("free_services_daily_limit", "1"))
    if used_today >= daily_limit:
        edit(call,
            f"<b>{svc['name']}</b>\n\n"
            f"وصلت حد استخدام الخدمات المجانية اليوم ({daily_limit} مرة).\n"
            f"عد غداً للمحاولة مجدداً.",
            kb.back("free_services"))
        return

    set_state(uid, "free_svc_link", svc_id=sid)
    edit(call,
        f"<b>{svc['name']}</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"الوصف: {svc['description'] or '—'}\n"
        f"الكمية: من {svc['min_qty']:,} إلى {svc['max_qty']:,}\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"<b>الخطوة 1:</b> أرسل الرابط المطلوب:",
        kb.back("free_services"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") == "free_svc_link")
def msg_free_svc_link(msg: Message):
    link = _extract_link(msg)
    if not link:
        send(msg.chat.id, "⚠️ أرسل الرابط!")
        return
    d = get_state(msg.from_user.id)["data"]
    svc = db.get_free_service(d["svc_id"])
    if not svc:
        send(msg.chat.id, "الخدمة غير موجودة!")
        clear_state(msg.from_user.id)
        return
    set_state(msg.from_user.id, "free_svc_qty", svc_id=d["svc_id"], link=link)
    send(msg.chat.id,
        f"الرابط: <code>{link}</code>\n\n"
        f"<b>الخطوة 2:</b> أرسل الكمية (من {svc['min_qty']:,} إلى {svc['max_qty']:,}):",
        kb.back("free_services"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") == "free_svc_qty")
def msg_free_svc_qty(msg: Message):
    try:
        qty = int((msg.text or "").strip().replace(",", ""))
    except:
        send(msg.chat.id, "⚠️ أرسل رقماً صحيحاً!")
        return
    d = get_state(msg.from_user.id)["data"]
    svc = db.get_free_service(d["svc_id"])
    if not svc:
        send(msg.chat.id, "الخدمة غير موجودة!")
        clear_state(msg.from_user.id)
        return
    if qty < svc["min_qty"] or qty > svc["max_qty"]:
        send(msg.chat.id, f"⚠️ الكمية بين {svc['min_qty']:,} و {svc['max_qty']:,}!")
        return

    uid = msg.from_user.id
    used = db.get_free_claim_count_today(uid, svc["id"])
    if used >= svc["daily_limit"]:
        send(msg.chat.id, "وصلت للحد اليومي!", kb.back("free_services"))
        clear_state(uid)
        return

    site_id = svc["site_id"] if "site_id" in svc.keys() else None
    result = smm.create_order(svc["api_service_id"], d["link"], qty, site_id)
    api_id = str(result.get("order", ""))
    err = result.get("error")

    if err:
        db.add_free_claim(uid, svc["id"], qty, d["link"], "", "failed")
        send(msg.chat.id, f"<b>❌ فشل الطلب!</b>\n\n{err}", kb.back("free_services"))
    else:
        db.add_free_claim(uid, svc["id"], qty, d["link"], api_id, "inprogress")
        send(msg.chat.id,
            f"<b>✅ تم إرسال الطلب المجاني!</b>\n\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n"
            f"الخدمة: {svc['name']}\n"
            f"الكمية: {qty:,}\n"
            f"رقم API: <code>{api_id or 'معلق'}</code>\n"
            f"<b>━━━━━━━━━━━━━━━</b>",
            kb.back("free_services"))
        # إرسال لقنوات الطلبات
        user_obj = db.get_user(uid)
        if user_obj:
            notify_order_channels(0, dict(user_obj), svc["name"], "خدمة مجانية", d["link"], qty, 0)
    clear_state(uid)


# ══════════════════════════════════════════════════════════════════
#   10. خدماتي (الأقسام)
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "my_services")
def cb_my_services(call: CallbackQuery):
    apps = db.get_apps()
    free_services_available = (db.get_config("free_svc_enabled", "1") == "1") and bool(db.get_free_services())
    if not apps and not free_services_available:
        edit(call, "<b>خدماتي</b>\n\nلا توجد أقسام متاحة حالياً.", kb.back())
        return
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    if not user:
        db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or "")
        user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    points = user['points'] if user else 0
    edit(call,
        f"<b>خدماتي — اختر القسم</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"رصيدك: <b>{points:,}</b> نقطة\n"
        f"<b>━━━━━━━━━━━━━━━</b>",
        kb.apps_keyboard(apps, include_free=free_services_available))


@bot.callback_query_handler(func=lambda c: c.data == "my_services_free")
def cb_my_services_free(call: CallbackQuery):
    if db.get_config("free_svc_enabled", "1") == "0":
        edit(call, "<b>🎁 الخدمات المجانية</b>\n\nهذا القسم متوقف حالياً.", kb.back("my_services"))
        return
    services = db.get_free_services()
    if not services:
        edit(call, "<b>🎁 الخدمات المجانية</b>\n\nلا توجد خدمات متاحة حالياً.", kb.back("my_services"))
        return
    daily_limit = int(db.get_config("free_services_daily_limit", "1"))
    used_today = db.get_free_claim_count_today_total(call.from_user.id)
    remaining = max(daily_limit - used_today, 0)
    edit(call,
        "<b>🎁 الخدمات المجانية</b>\n\n"
        "<b>━━━━━━━━━━━━━━━</b>\n"
        f"حد الاستخدام اليومي للمستخدم: <b>{daily_limit}</b> مرة\n"
        f"المتبقي اليوم: <b>{remaining}</b> مرة\n"
        "<b>━━━━━━━━━━━━━━━</b>\n"
        "اختر الخدمة المجانية المطلوبة.\n"
        "يمكنك استخدام خدمة مجانية واحدة فقط في اليوم.\n"
        "<b>━━━━━━━━━━━━━━━</b>",
        kb.free_services_menu(services, back_cb="my_services"))


@bot.callback_query_handler(func=lambda c: c.data == "adm_pending_orders_placeholder")
def _placeholder(call):
    pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("app_") and not c.data.startswith("app_s"))
def cb_open_app(call: CallbackQuery):
    try:
        app_id = int(call.data.split("_")[1])
    except:
        return
    app = db.get_app(app_id)
    if not app:
        bot.answer_callback_query(call.id, "القسم غير موجود")
        return
    services = db.get_app_services(app_id)
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    if not services:
        edit(call, f"<b>{app['name']}</b>\n\nلا توجد خدمات في هذا القسم.",
             kb.back("my_services"))
        return
    nm = f"{app['emoji']} {app['name']}" if app.get("emoji") else app['name']
    edit(call,
        f"<b>{nm}</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"رصيدك: <b>{user['points']:,}</b> نقطة\n"
        f"السعر: بالنقاط لكل 1000 وحدة\n"
        f"<b>━━━━━━━━━━━━━━━</b>",
        kb.app_services_keyboard(app_id, services))


@bot.callback_query_handler(func=lambda c: c.data.startswith("svc_"))
def cb_open_service(call: CallbackQuery):
    try:
        sid = int(call.data.split("_")[1])
    except:
        return
    svc = db.get_service(sid)
    if not svc:
        bot.answer_callback_query(call.id, "الخدمة غير موجودة")
        return
    app = db.get_app(svc["app_id"])
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    p1k = svc["points_per_1000"]
    max_can = user["points"] * 1000 // p1k if p1k else 0
    nm = f"{svc['emoji']} {svc['name']}" if svc.get("emoji") else svc['name']
    app_nm = f"{app['emoji']} {app['name']}" if app and app.get("emoji") else (app['name'] if app else "—")

    set_state(call.from_user.id, "svc_link", svc_id=sid, app_id=svc["app_id"])
    edit(call,
        f"<b>{nm}</b>\n"
        f"القسم: {app_nm}\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"السعر: <b>{p1k:,}</b> نقطة / 1000 وحدة\n"
        f"الحد الأدنى: <b>{svc['min_qty']:,}</b>\n"
        f"الحد الأقصى: <b>{svc['max_qty']:,}</b>\n"
        f"رصيدك: <b>{user['points']:,}</b> نقطة\n"
        f"يمكنك طلب: <b>{max_can:,}</b> وحدة\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"<b>الخطوة 1:</b> أرسل الرابط:",
        kb.back(f"app_{svc['app_id']}"))



def _extract_link(msg) -> str:
    """استخرج الرابط من أي نوع رسالة: نص عادي، preview، فوروارد، كابشن"""
    raw = (msg.text or msg.caption or "").strip()

    # 1) استخرج أول رابط من الـ entities
    entities = msg.entities or msg.caption_entities or []
    for e in entities:
        if e.type == "url" and raw:
            return raw[e.offset: e.offset + e.length]
        if e.type == "text_link" and getattr(e, "url", None):
            return e.url

    # 2) لو مفيش entity، شوف لو النص نفسه رابط
    if raw and (raw.startswith("http://") or raw.startswith("https://") or raw.startswith("t.me/")):
        return raw

    # 3) لو مفيش رابط خالص، رجع النص كما هو (للمستخدمين اللي بيبعتوا رابط بدون http)
    if raw:
        return raw

    return ""

@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") == "svc_link")
def msg_svc_link(msg: Message):
    link = _extract_link(msg)
    if not link:
        send(msg.chat.id, "⚠️ أرسل الرابط!")
        return
    d = get_state(msg.from_user.id)["data"]
    svc = db.get_service(d["svc_id"])
    if not svc:
        send(msg.chat.id, "الخدمة غير موجودة!")
        clear_state(msg.from_user.id)
        return
    set_state(msg.from_user.id, "svc_qty", svc_id=d["svc_id"], app_id=d["app_id"], link=link)
    send(msg.chat.id,
        f"الرابط: <code>{link}</code>\n\n"
        f"<b>الخطوة 2:</b> أرسل الكمية (من {svc['min_qty']:,} إلى {svc['max_qty']:,}):",
        kb.back(f"app_{d['app_id']}"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") == "svc_qty")
def msg_svc_qty(msg: Message):
    try:
        qty = int((msg.text or "").strip().replace(",", ""))
    except:
        send(msg.chat.id, "⚠️ أرسل رقماً!")
        return
    d = get_state(msg.from_user.id)["data"]
    svc = db.get_service(d["svc_id"])
    if not svc:
        send(msg.chat.id, "الخدمة غير موجودة!")
        clear_state(msg.from_user.id)
        return
    if qty < svc["min_qty"] or qty > svc["max_qty"]:
        send(msg.chat.id, f"⚠️ الكمية بين {svc['min_qty']:,} و {svc['max_qty']:,}!")
        return
    p1k = svc["points_per_1000"]
    pts_needed = math.ceil(qty * p1k / 1000)
    user = db.get_user(msg.from_user.id)
    enough = user["points"] >= pts_needed
    app = db.get_app(svc["app_id"])
    app_nm = f"{app['emoji']} {app['name']}" if app and app.get("emoji") else (app['name'] if app else "—")
    svc_nm = f"{svc['emoji']} {svc['name']}" if svc.get("emoji") else svc['name']
    warn = "" if enough else f"\n\n<b>⚠️ نقاطك غير كافية!</b> ينقصك <b>{pts_needed - user['points']:,}</b> نقطة."
    # تحذير لو الرصيد هيخلص أو هيبقى قليل بعد الطلب
    remaining_after = user["points"] - pts_needed
    low_threshold = int(db.get_config("low_points_alert", "50"))
    if enough and remaining_after <= low_threshold:
        warn = (f"\n\n<b>⚠️ تنبيه:</b> رصيدك بعد الطلب سيكون <b>{remaining_after:,}</b> نقطة فقط.\n"
                f"يُنصح بشحن رصيدك قريباً!")
    set_state(msg.from_user.id, "svc_confirm",
              svc_id=d["svc_id"], app_id=d["app_id"], link=d["link"], qty=qty, pts_needed=pts_needed)
    send(msg.chat.id,
        f"<b>تأكيد الطلب</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"القسم: {app_nm}\n"
        f"الخدمة: {svc_nm}\n"
        f"الرابط: <code>{d['link']}</code>\n"
        f"الكمية: <b>{qty:,}</b>\n"
        f"التكلفة: <b>{pts_needed:,}</b> نقطة\n"
        f"رصيدك: <b>{user['points']:,}</b>\n"
        f"<b>━━━━━━━━━━━━━━━</b>{warn}",
        kb.confirm_keyboard() if enough else kb.back("my_services"))


@bot.callback_query_handler(func=lambda c: c.data == "order_confirm")
def cb_order_confirm(call: CallbackQuery):
    state = get_state(call.from_user.id)
    s = state.get("state")
    d = state.get("data", {})
    if s == "svc_confirm":
        _do_svc_order(call, d)
    elif s == "fund_confirm":
        _do_fund_order(call, d)
    else:
        bot.answer_callback_query(call.id, "انتهت الجلسة، ابدأ من جديد.")


def _do_svc_order(call, d):
    svc = db.get_service(d["svc_id"])
    if not svc:
        bot.answer_callback_query(call.id, "الخدمة غير متاحة")
        return
    pts = d["pts_needed"]
    qty = d["qty"]
    # ✅ FIX5: تطبيق الكوبون لو موجود
    coupon_state = get_state(call.from_user.id)
    coupon_data  = coupon_state.get("data", {}) if coupon_state.get("state") == "has_coupon" else {}
    if coupon_data:
        discount_pct = int(coupon_data.get("discount", 0))
        pts = max(1, int(pts * (100 - discount_pct) / 100))
        db.mark_coupon_used(call.from_user.id, coupon_data["coupon_id"])
    if not db.deduct_points(call.from_user.id, pts):
        bot.answer_callback_query(call.id, "نقاطك غير كافية!", show_alert=True)
        return
    charge = round((qty / 1000) * float(svc["rate_per_1000"] or 0.5), 5)
    site_id = svc["site_id"] if "site_id" in svc.keys() else None
    app = db.get_app(svc["app_id"])
    app_nm = f"{app['emoji']} {app['name']}" if app and app.get("emoji") else (app['name'] if app else "")
    oid = db.create_order(call.from_user.id, svc["api_service_id"], svc["name"],
                          d["link"], qty, charge, pts, None, app_nm, site_id)
    clear_state(call.from_user.id)
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    notify_order_channels(oid, dict(user), svc["name"], app_nm, d["link"], qty, pts)

    auto = db.get_config("auto_approve_orders", "0") == "1"
    if auto:
        db.approve_order(oid)
        threading.Thread(target=_execute_smm_order_after_approval, args=(oid,), daemon=True).start()
        edit(call,
            f"<b>✅ تم إرسال الطلب وجارٍ التنفيذ!</b>\n\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n"
            f"رقم الطلب: <b>#{oid}</b>\n"
            f"القسم: {app_nm}\n"
            f"الخدمة: {svc['name']}\n"
            f"الكمية: {qty:,}\n"
            f"النقاط: {pts:,}\n"
            f"رصيدك المتبقي: {user['points']:,}\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n\n"
            f"<i>سيصلك إشعار فور اكتمال الطلب</i>",
            kb.back())
    else:
        _notify_admin_approve_order(oid, dict(user), svc["name"], app_nm, d["link"], qty, pts, order_type="smm")
        edit(call,
            f"<b>⏳ تم إرسال طلبك بنجاح!</b>\n\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n"
            f"رقم الطلب: <b>#{oid}</b>\n"
            f"القسم: {app_nm}\n"
            f"الخدمة: {svc['name']}\n"
            f"الكمية: {qty:,}\n"
            f"النقاط: {pts:,}\n"
            f"رصيدك المتبقي: {user['points']:,}\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n\n"
            f"<i>طلبك قيد مراجعة الأدمن، سيصلك إشعار قريباً</i>",
            kb.back())


# ══════════════════════════════════════════════════════════════════
#   11. تمويل قناة / جروب
POINTS_PRICE_TABLE = (
    "💎 <b>جدول أسعار النقاط:</b>\n"
    "━━━━━━━━━━━━━━━\n"
    "- 10,000 نقطة = <b>$1</b>\n"
    "- 20,000 نقطة = <b>$2</b>\n"
    "- 30,000 نقطة = <b>$3</b>\n"
    "- 40,000 نقطة = <b>$4</b>\n"
    "- 50,000 نقطة = <b>$5</b>\n"
    "- 100,000 نقطة = <b>$10</b>\n"
    "- 200,000 نقطة = <b>$20</b>\n"
    "- 500,000 نقطة = <b>$50</b>\n"
    "- 1,500,000 نقطة = <b>$150</b>\n"
    "━━━━━━━━━━━━━━━\n"
    "✅ يمكنك شحن حتى <b>100M نقطة</b>"
)

# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "fund_start")
def cb_fund_start(call: CallbackQuery):
    import urllib.parse
    agent_username = db.get_config("charge_agent_username", "").strip().lstrip("@")
    if not agent_username:
        agent_username = db.get_config("support_username", "").strip().lstrip("@")
    pre_text  = "السلام عليكم ورحمه الله 🩷 حابب اشحن رصيد في بوت 𓆩 𝗣𝗥𝗜𝗠𝗘 𝗦𝗢𝗖𝗜𝗔𝗟 𓆪🚀"
    agent_url = f"https://t.me/{agent_username}?text={urllib.parse.quote(pre_text)}"
    edit(call,
        f"<b>💳 شحن مباشر</b>\n\n"
        f"{POINTS_PRICE_TABLE}\n\n"
        f"اختر طريقة الشحن:",
        mk(
            [_btn("💵 فودافون كاش", "charge_vodafone", color="green")],
            [_btn("💎 USDT (TRC20)", "charge_usdt",    color="blue")],
            [_btn("⭐ نجوم",        "charge_stars",    color="blue")],
            [ColoredButton(text="🤝 شحن عبر الوكيل", url=agent_url, style="success")],
            [_btn("◀️ رجوع",       "back_main",        color="blue")],
        ))

@bot.callback_query_handler(func=lambda c: c.data == "charge_vodafone")
def cb_charge_vodafone(call: CallbackQuery):
    info = db.get_config("charge_vodafone_info", "فودافون كاش: 0123456789")
    set_state(call.from_user.id, "await_vodafone_receipt")
    edit(call,
        f"<b>💵 الشحن بفودافون كاش</b>\n\n"
        f"{POINTS_PRICE_TABLE}\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"1️⃣ حوّل المبلغ على:\n"
        f"<b>{info}</b>\n\n"
        f"2️⃣ بعد التحويل أرسل <b>صورة الإيصال</b> هنا\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"<i>⚠️ الإيصالات الوهمية تؤدي لحظر الحساب</i>",
        kb.back("back_main"))


@bot.callback_query_handler(func=lambda c: c.data == "charge_usdt")
def cb_charge_usdt(call: CallbackQuery):
    address = db.get_config("charge_usdt_address", "أضف عنوان USDT هنا")
    set_state(call.from_user.id, "await_usdt_receipt")
    edit(call,
        f"<b>💎 الشحن بـ USDT (TRC20)</b>\n\n"
        f"{POINTS_PRICE_TABLE}\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"1️⃣ حوّل المبلغ على عنوان USDT التالي:\n"
        f"<code>{address}</code>\n\n"
        f"2️⃣ بعد التحويل أرسل <b>صورة الإيصال</b> هنا\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"<i>⚠️ تأكد من استخدام شبكة TRC20 فقط</i>",
        kb.back("back_main"))


@bot.message_handler(content_types=["photo"],
    func=lambda m: get_state(m.from_user.id).get("state") == "await_usdt_receipt")
def msg_usdt_receipt(msg: Message):
    uid = msg.from_user.id
    photo_id = msg.photo[-1].file_id
    rid = db.create_recharge_request(uid, "usdt", photo_id)
    user = db.get_user(uid)
    clear_state(uid)

    send(msg.chat.id,
        f"<b>✅ تم استلام إيصالك!</b>\n\n"
        f"رقم الطلب: <b>#{rid}</b>\n\n"
        f"<i>سيتم مراجعته وشحن رصيدك قريباً</i>",
        kb.back("back_main"))

    caption = (
        f"<b>💎 طلب شحن USDT جديد #{rid}</b>\n\n"
        f"المستخدم: {user['full_name']} (<code>{uid}</code>)\n"
        f"الطريقة: USDT (TRC20)\n"
        f"التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    markup = mk(
        [_btn("✅ شحن النقاط", f"adm_recharge_approve_{rid}", color="green")],
        [_btn("❌ رفض الطلب",  f"adm_recharge_reject_{rid}",  color="red")],
    )
    all_admins = list(config.ADMIN_IDS) + [a["tg_id"] for a in db.get_extra_admins()]
    for aid in all_admins:
        try:
            bot.send_photo(aid, photo_id, caption=caption,
                           reply_markup=markup, parse_mode="HTML")
        except Exception as e:
            print(f"[usdt_notify] {aid}: {e}")


@bot.message_handler(content_types=["photo"],
    func=lambda m: get_state(m.from_user.id).get("state") == "await_vodafone_receipt")
def msg_vodafone_receipt(msg: Message):
    uid = msg.from_user.id
    photo_id = msg.photo[-1].file_id
    rid = db.create_recharge_request(uid, "vodafone", photo_id)
    user = db.get_user(uid)
    clear_state(uid)

    send(msg.chat.id,
        f"<b>✅ تم استلام إيصالك!</b>\n\n"
        f"رقم الطلب: <b>#{rid}</b>\n\n"
        f"<i>سيتم مراجعته وشحن رصيدك قريباً</i>",
        kb.back("back_main"))

    # إشعار الأدمن
    caption = (
        f"<b>💵 طلب شحن جديد #{rid}</b>\n\n"
        f"المستخدم: {user['full_name']} (<code>{uid}</code>)\n"
        f"الطريقة: فودافون كاش\n"
        f"التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    markup = mk(
        [_btn("✅ شحن النقاط", f"adm_recharge_approve_{rid}", color="green")],
        [_btn("❌ رفض الطلب",  f"adm_recharge_reject_{rid}",  color="red")],
    )
    all_admins = list(config.ADMIN_IDS) + [a["tg_id"] for a in db.get_extra_admins()]
    for aid in all_admins:
        try:
            bot.send_photo(aid, photo_id, caption=caption,
                           reply_markup=markup, parse_mode="HTML")
        except Exception as e:
            print(f"[recharge_notify] {aid}: {e}")


# ── الأدمن يختار عدد النقاط للشحن ──────────────────────────
@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_recharge_approve_"))
def cb_adm_recharge_approve(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    rid = int(call.data.split("_")[-1])
    r = db.get_recharge_request(rid)
    if not r:
        bot.answer_callback_query(call.id, "الطلب غير موجود")
        return
    if r["status"] != "pending":
        bot.answer_callback_query(call.id, "الطلب معالج مسبقاً!", show_alert=True)
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except:
            pass
        return
    set_state(call.from_user.id, "adm_recharge_set_pts", rid=rid)
    user = db.get_user(r["user_id"])
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    except:
        pass
    send(call.message.chat.id,
        f"<b>💵 شحن طلب #{rid}</b>\n\n"
        f"المستخدم: {user['full_name'] if user else r['user_id']}\n"
        f"رصيده الحالي: <b>{user['points']:,}</b> نقطة\n\n"
        f"كم نقطة تريد شحنها؟\n"
        f"<i>(مثال: 100 أو 500 أو 1000)</i>")


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_recharge_reject_"))
def cb_adm_recharge_reject(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    rid = int(call.data.split("_")[-1])
    r = db.get_recharge_request(rid)
    if not r:
        bot.answer_callback_query(call.id, "الطلب غير موجود!", show_alert=True)
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except:
            pass
        return
    if r["status"] != "pending":
        bot.answer_callback_query(call.id, "الطلب معالج مسبقاً!", show_alert=True)
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except:
            pass
        return
    db.reject_recharge(rid)
    bot.answer_callback_query(call.id, "❌ تم رفض الطلب")
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        bot.edit_message_caption(
            call.message.caption + f"\n\n<b>❌ رفضه: {call.from_user.first_name}</b>",
            call.message.chat.id, call.message.message_id, parse_mode="HTML")
    except:
        pass
    try:
        bot.send_message(r["user_id"],
            f"<b>❌ تم رفض طلب الشحن #{rid}</b>\n\n"
            f"<i>تواصل مع الدعم إذا كنت تعتقد أن هذا خطأ.</i>",
            parse_mode="HTML")
    except:
        pass

STARS_PACKAGES = [
    (15,  "باقة صغيرة"),
    (30,  "باقة متوسطة"),
    (75,  "باقة كبيرة"),
    (150, "باقة ممتازة"),
    (300, "باقة VIP"),
]

@bot.callback_query_handler(func=lambda c: c.data == "charge_stars")
def cb_charge_stars(call: CallbackQuery):
    pts_per_star = int(db.get_config("pts_per_star", "100"))
    rows = []
    for stars, label in STARS_PACKAGES:
        pts = stars * pts_per_star
        rows.append([_btn(
            f"⭐ {stars} نجمة  ←  {pts:,} نقطة  |  {label}",
            f"stars_invoice_{stars}", color="blue"
        )])
    rows.append([_btn("◀️ رجوع", "back_main", color="blue")])
    edit(call,
        f"<b>⭐ الشحن التلقائي بالنجوم</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"نسبة التحويل: <b>1 نجمة = {pts_per_star} نقطة</b>\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"اختر الباقة وادفع مباشرة ✅\n"
        f"<i>النقاط تُضاف فوراً بعد الدفع</i>",
        mk(*rows))


@bot.callback_query_handler(func=lambda c: c.data.startswith("stars_invoice_"))
def cb_stars_invoice(call: CallbackQuery):
    try:
        stars = int(call.data.split("_")[-1])
    except:
        return
    pts_per_star = int(db.get_config("pts_per_star", "100"))
    pts = stars * pts_per_star
    label = next((l for s, l in STARS_PACKAGES if s == stars), f"{stars} نجمة")
    try:
        prices = [LabeledPrice(label=f"{pts:,} نقطة", amount=stars)]
        bot.send_invoice(
            chat_id=call.message.chat.id,
            title=f"⭐ {label}",
            description=f"شحن {pts:,} نقطة مقابل {stars} نجمة تيليجرام",
            invoice_payload=f"stars_{stars}_{call.from_user.id}",
            provider_token="",
            currency="XTR",
            prices=prices,
            start_parameter="stars_pay",
        )
        bot.answer_callback_query(call.id)
    except Exception as e:
        bot.answer_callback_query(call.id, f"خطأ: {e}", show_alert=True)


@bot.pre_checkout_query_handler(func=lambda q: True)
def pre_checkout(query):
    bot.answer_pre_checkout_query(query.id, ok=True)


@bot.message_handler(content_types=["successful_payment"])
def successful_stars_payment(msg: Message):
    payment = msg.successful_payment
    payload = payment.invoice_payload
    if not payload.startswith("stars_"):
        return
    try:
        parts = payload.split("_")
        stars = int(parts[1])
        uid   = int(parts[2])
    except:
        return
    pts_per_star = int(db.get_config("pts_per_star", "100"))  # ✅ FIX: كان "10" بدلاً من "100" → يخسر المستخدم نقاط
    pts = stars * pts_per_star
    db.add_points(uid, pts)
    user = db.get_user(uid)
    send(msg.chat.id,
        f"<b>✅ تم الشحن التلقائي!</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"النجوم المدفوعة: <b>⭐ {stars}</b>\n"
        f"النقاط المضافة: <b>+{pts:,} نقطة</b> 🎉\n"
        f"رصيدك الجديد: <b>{user['points']:,}</b> نقطة\n"
        f"<b>━━━━━━━━━━━━━━━</b>",
        kb.back("back_main"))
    all_admins = list(config.ADMIN_IDS) + [a["tg_id"] for a in db.get_extra_admins()]
    for aid in all_admins:
        try:
            bot.send_message(aid,
                f"<b>⭐ شحن نجوم تلقائي</b>\n\n"
                f"المستخدم: {user['full_name']} (<code>{uid}</code>)\n"
                f"النجوم: {stars} ⭐\n"
                f"النقاط: +{pts:,}\n"
                f"التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        except:
            pass


@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") == "fund_link")
def msg_fund_link(msg: Message):
    link = _extract_link(msg)
    if not link:
        send(msg.chat.id, "⚠️ أرسل الرابط!")
        return
    d = get_state(msg.from_user.id)["data"]
    set_state(msg.from_user.id, "fund_qty", **d, link=link)
    send(msg.chat.id,
        f"الرابط: <code>{link}</code>\n\n"
        f"<b>الخطوة 2:</b> أرسل عدد الأعضاء (من {d['svc_min']} إلى {d['svc_max']}):",
        kb.back())


@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") == "fund_qty")
def msg_fund_qty(msg: Message):
    try:
        qty = int((msg.text or "").strip().replace(",", ""))
    except:
        send(msg.chat.id, "⚠️ أرسل رقماً!")
        return
    d = get_state(msg.from_user.id)["data"]
    mn = int(d.get("svc_min", 100))
    mx = int(d.get("svc_max", 100000))
    if qty < mn or qty > mx:
        send(msg.chat.id, f"⚠️ الكمية بين {mn:,} و {mx:,}!")
        return
    p1k = int(d.get("p1k", 10))
    pts = math.ceil(qty * p1k / 1000)
    user = db.get_user(msg.from_user.id)
    enough = user["points"] >= pts
    warn = "" if enough else f"\n\n<b>⚠️ نقاطك غير كافية!</b> ينقصك <b>{pts - user['points']:,}</b> نقطة."
    set_state(msg.from_user.id, "fund_confirm", **d, qty=qty, pts_needed=pts)
    send(msg.chat.id,
        f"<b>تأكيد الطلب</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"الرابط: <code>{d['link']}</code>\n"
        f"الكمية: <b>{qty:,}</b> عضو\n"
        f"التكلفة: <b>{pts:,}</b> نقطة\n"
        f"رصيدك: <b>{user['points']:,}</b>\n"
        f"<b>━━━━━━━━━━━━━━━</b>{warn}",
        kb.confirm_keyboard() if enough else kb.back())


def _do_fund_order(call, d):
    pts = d["pts_needed"]
    qty = d["qty"]
    link = d["link"]
    # ✅ FIX1: الـ service_id الحقيقي من config وليس svc_id الداخلي
    api_svc_id = str(db.get_config("service_id", "")).strip()
    if not api_svc_id or api_svc_id == "0":
        db.add_points(call.from_user.id, pts)
        bot.answer_callback_query(call.id, "⚠️ Service ID غير مضبوط، راجع الأدمن", show_alert=True)
        return
    if not db.deduct_points(call.from_user.id, pts):
        bot.answer_callback_query(call.id, "نقاطك غير كافية!", show_alert=True)
        return
    rate = float(db.get_config("rate_per_1000", "0.5"))
    charge = round((qty / 1000) * rate, 5)
    svc_name = db.get_config("service_name", "تمويل")
    oid = db.create_order(call.from_user.id, api_svc_id, svc_name, link, qty,
                          charge, pts, None, "تمويل قناة")
    clear_state(call.from_user.id)
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    notify_order_channels(oid, dict(user), svc_name, "تمويل قناة", link, qty, pts)

    auto = db.get_config("auto_approve_orders", "0") == "1"
    if auto:
        db.approve_order(oid)
        threading.Thread(target=_execute_smm_order_after_approval, args=(oid,), daemon=True).start()
        edit(call,
            f"<b>✅ تم إرسال الطلب وجارٍ التنفيذ!</b>\n\n"
            f"رقم الطلب: <b>#{oid}</b>\n"
            f"{qty:,} وحدة | {pts:,} نقطة\n"
            f"رصيدك: {user['points']:,}\n\n"
            f"<i>سيصلك إشعار عند الاكتمال</i>",
            kb.back())
    else:
        _notify_admin_approve_order(oid, dict(user), svc_name, "تمويل قناة", link, qty, pts, order_type="fund")
        edit(call,
            f"<b>⏳ تم إرسال طلبك!</b>\n\n"
            f"رقم الطلب: <b>#{oid}</b>\n"
            f"{qty:,} وحدة | {pts:,} نقطة\n"
            f"رصيدك: {user['points']:,}\n\n"
            f"<i>طلبك قيد مراجعة الأدمن، سيصلك إشعار قريباً</i>",
            kb.back())


# ══════════════════════════════════════════════════════════════════
#   12. لوحة الأدمن
# ══════════════════════════════════════════════════════════════════
@bot.message_handler(commands=["id"])
def cmd_id(msg: Message):
    send(msg.chat.id, f"🆔 <code>{msg.from_user.id}</code>")


@bot.message_handler(commands=["retry"])
def cmd_retry(msg: Message):
    """✅ أمر أدمن: يعيد إرسال الطلبات العالقة للموقع فوراً"""
    if not is_admin(msg.from_user.id):
        return
    conn = db.get_conn()
    stuck = conn.execute(
        "SELECT * FROM orders WHERE status='pending' AND pending_approval=0 "
        "AND (api_order_id IS NULL OR api_order_id='' OR api_order_id='None')"
    ).fetchall()
    conn.close()
    if not stuck:
        send(msg.chat.id, "✅ لا توجد طلبات عالقة.")
        return
    send(msg.chat.id, f"🔄 جارٍ إعادة إرسال <b>{len(stuck)}</b> طلب عالق...")
    ok = fail = 0
    for o in stuck:
        try:
            threading.Thread(
                target=_execute_smm_order_after_approval,
                args=(o["id"], True), daemon=True
            ).start()
            ok += 1
        except Exception as e:
            fail += 1
    send(msg.chat.id,
        f"<b>✅ تم إعادة الإرسال</b>\n\n"
        f"طلبات أُعيد إرسالها: <b>{ok}</b>\n"
        f"أخطاء: <b>{fail}</b>\n\n"
        f"<i>راقب الإشعارات خلال دقيقة</i>")


@bot.message_handler(commands=["stuck"])
def cmd_stuck(msg: Message):
    """✅ أمر أدمن: يعرض كل الطلبات العالقة"""
    if not is_admin(msg.from_user.id):
        return
    conn = db.get_conn()
    stuck = conn.execute(
        "SELECT * FROM orders WHERE status='pending' AND pending_approval=0 "
        "AND (api_order_id IS NULL OR api_order_id='' OR api_order_id='None') "
        "ORDER BY created_at DESC LIMIT 20"
    ).fetchall()
    conn.close()
    if not stuck:
        send(msg.chat.id, "✅ لا توجد طلبات عالقة حالياً.")
        return
    text = f"<b>⚠️ طلبات عالقة ({len(stuck)})</b>\n<b>━━━━━━━━━━━━━━━</b>\n"
    for o in stuck:
        u = db.get_user(o["user_id"])
        nm = u["full_name"] if u else str(o["user_id"])
        text += (f"<b>#{o['id']}</b> — {o['service_name']}\n"
                 f"  المستخدم: {nm} | الكمية: {o['quantity']:,}\n"
                 f"  service_id: <code>{o['service_id']}</code>\n"
                 f"  التاريخ: {str(o['created_at'])[:16]}\n\n")
    text += "\nاستخدم /retry لإعادة إرسالها"
    send(msg.chat.id, text)


@bot.message_handler(commands=["admin"])
def cmd_admin(msg: Message):
    if not is_admin(msg.from_user.id):
        send(msg.chat.id, "ليس لديك صلاحية.")
        return
    _show_admin(msg.chat.id)


def _show_admin(cid):
    """واجهة الإدارة الموحّدة — FLEX + v49 في بوت واحد"""
    total_u = db.get_users_count()
    total_o, today_o, rev, trev, tpts = db.get_orders_stats()
    try:
        s = sessions_stats()
        sess_line = f"📱 الجلسات: <b>{s['active']}</b>✨ / {s['total']}\n"
    except Exception:
        sess_line = "📱 الجلسات: <b>غير مفعّلة</b>\n"
    text = (
        f"🎛 <b>لوحة الإدارة الموحّدة</b>\n"
        f"<i>{get_bot_name()}</i>\n"
        f"━━━━━━━━━━━━━━━\n"
        f"👥 المستخدمون: <b>{total_u}</b>\n"
        f"📄 الطلبات: <b>{total_o}</b> (اليوم: {today_o})\n"
        f"⭐ النقاط: <b>{tpts:,}</b>\n"
        f"💰 الأرباح: <b>{rev:.2f}$</b>\n"
        f"{sess_line}"
        f"━━━━━━━━━━━━━━━\n"
        f"<i>اختر لوحة التحكم:</i>"
    )
    mk = InlineKeyboardMarkup(row_width=2)
    mk.add(
        InlineKeyboardButton("🏪 لوحة FLEX (الخدمات)", callback_data="adm_flex_panel"),
        InlineKeyboardButton("📱 لوحة v49 (Sessions)", callback_data="adm_v49_panel"),
    )
    mk.add(
        InlineKeyboardButton("💾 نسخة احتياطية FLEX", callback_data="adm_backup_flex"),
        InlineKeyboardButton("💾 نسخة احتياطية v49", callback_data="adm_backup_v49"),
    )
    mk.add(InlineKeyboardButton("📊 إحصائيات شاملة", callback_data="adm_stats_all"))
    mk.add(InlineKeyboardButton("❌ إغلاق", callback_data="adm_close"))
    bot.send_message(cid, text, parse_mode="HTML", reply_markup=mk)


@bot.callback_query_handler(func=lambda c: c.data == "adm_back")
def cb_adm_back(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    clear_state(call.from_user.id)
    total_u = db.get_users_count()
    total_o, today_o, rev, trev, tpts = db.get_orders_stats()
    edit(call,
        f"<b>لوحة الأدمن</b>\n\n"
        f"المستخدمون: {total_u} | الطلبات: {total_o} (اليوم {today_o})\n"
        f"النقاط: {tpts:,} | الأرباح: {rev:.2f}$",
        kb.admin_main())


@bot.callback_query_handler(func=lambda c: c.data == "adm_close")
def cb_adm_close(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        pass


# ══════════════════════════════════════════════════════════════════
# [v49 merge] لوحتي أدمن منفصلتين + Backups + إدارة Sessions
# ══════════════════════════════════════════════════════════════════

@bot.callback_query_handler(func=lambda c: c.data == "adm_flex_panel")
def cb_adm_flex_panel(call: CallbackQuery):
    """لوحة FLEX الأصلية — الخدمات + SMM + المتجر + العجلة"""
    if not is_admin(call.from_user.id):
        return
    total_u = db.get_users_count()
    total_o, today_o, rev, trev, tpts = db.get_orders_stats()
    txt = (
        "🏪 <b>لوحة FLEX — الخدمات والمتجر</b>\n\n"
        f"👥 المستخدمون: <b>{total_u}</b>\n"
        f"📄 الطلبات: <b>{total_o}</b> (اليوم {today_o})\n"
        f"💰 الأرباح: <b>{rev:.2f}$</b>\n\n"
        "<i>الأقسام: SMM • المتجر • العجلة • القنوات • الأزرار</i>"
    )
    edit(call, txt, kb.admin_main())


@bot.callback_query_handler(func=lambda c: c.data == "adm_v49_panel")
def cb_adm_v49_panel(call: CallbackQuery):
    """لوحة v49 الأصلية بالكامل"""
    if not is_admin(call.from_user.id):
        return
    _show_v49_admin_panel(call.message.chat.id, is_edit=True, mid=call.message.message_id)
    return
    # —— الكود القديم (غير مستخدم بعد التحديث) ——
    """البديل المبسّط"""
    if not is_admin(call.from_user.id):
        return
    try:
        s = sessions_stats()
        sess_info = (
            f"✅ نشطة: <b>{s['active']}</b>\n"
            f"💥 محروقة: <b>{s['broken']}</b>\n"
            f"☠️ ميتة: <b>{s['dead']}</b>\n"
            f"⏸ عقوبة: <b>{s['penalized']}</b>\n"
            f"📊 المجموع: <b>{s['total']}</b>"
        )
    except Exception as e:
        sess_info = f"⚠️ sessions غير متاحة: {e}"
    try:
        conn = db.get_conn()
        lv_rows = conn.execute(
            "SELECT top_level, COUNT(*) FROM users GROUP BY top_level ORDER BY top_level DESC LIMIT 5"
        ).fetchall()
        conn.close()
        lv_text = "\n".join([f"   • رتبة {r[0]}: {r[1]} مستخدم" for r in lv_rows]) or "   (لا توجد بيانات)"
    except Exception:
        lv_text = "   (خطأ في القراءة)"
    text = (
        "📱 <b>لوحة v49 — Sessions + Levels</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"📲 <u>Pyrogram Sessions</u>\n{sess_info}\n\n"
        f"🏅 <u>أعلى 5 رتب</u>\n{lv_text}\n"
        "━━━━━━━━━━━━━━━"
    )
    mk = InlineKeyboardMarkup(row_width=2)
    mk.add(
        InlineKeyboardButton("➕ إضافة جلسة", callback_data="v49_add_sess"),
        InlineKeyboardButton("📤 تصدير الجلسات", callback_data="v49_export_sess"),
    )
    mk.add(
        InlineKeyboardButton("🗑 حذف الميتة", callback_data="v49_purge_dead"),
        InlineKeyboardButton("🔄 إعادة تفعيل", callback_data="v49_revive_all"),
    )
    mk.add(
        InlineKeyboardButton("🏆 صدارة Levels", callback_data="v49_lb"),
        InlineKeyboardButton("🔄 إعادة ضبط Levels", callback_data="v49_lv_reset"),
    )
    mk.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_back"))
    edit(call, text, mk)


@bot.callback_query_handler(func=lambda c: c.data == "adm_backup_flex")
def cb_adm_backup_flex(call: CallbackQuery):
    """نسخة احتياطية كاملة من قاعدة بيانات FLEX"""
    if not is_admin(call.from_user.id):
        return
    try:
        bot.answer_callback_query(call.id, "جاري إعداد النسخة...")
        from datetime import datetime as _dt
        import shutil, os as _os
        ts = _dt.now().strftime("%Y%m%d_%H%M%S")
        bn = f"flex_backup_{ts}.db"
        shutil.copy2(config.DB_PATH, bn)
        size_kb = _os.path.getsize(bn) / 1024
        with open(bn, "rb") as fb:
            bot.send_document(
                call.message.chat.id, fb,
                caption=(
                    f"💾 <b>نسخة احتياطية FLEX</b>\n"
                    f"📆 {ts}\n"
                    f"📊 الحجم: {size_kb:.1f} KB\n"
                    f"📁 <code>{config.DB_PATH}</code>"
                ),
                parse_mode="HTML"
            )
        try: _os.remove(bn)
        except: pass
    except Exception as e:
        bot.send_message(call.message.chat.id, f"❌ فشل النسخ: {e}")


@bot.callback_query_handler(func=lambda c: c.data == "adm_backup_v49")
def cb_adm_backup_v49(call: CallbackQuery):
    """نسخة احتياطية JSON من جدول pyro_accounts فقط"""
    if not is_admin(call.from_user.id):
        return
    try:
        import json as _json, io as _io
        from datetime import datetime as _dt
        conn = db.get_conn()
        cur = conn.execute("SELECT * FROM pyro_accounts")
        cols = [d[0] for d in cur.description]
        data = [dict(zip(cols, list(r))) for r in cur.fetchall()]
        conn.close()
        ts = _dt.now().strftime("%Y%m%d_%H%M%S")
        buf = _io.BytesIO(_json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))
        buf.name = f"v49_sessions_backup_{ts}.json"
        bot.send_document(
            call.message.chat.id, buf,
            caption=(
                f"💾 <b>نسخة احتياطية Sessions (v49)</b>\n"
                f"📆 {ts}\n"
                f"📱 عدد الجلسات: <b>{len(data)}</b>\n"
                f"📦 صيغة: JSON"
            ),
            parse_mode="HTML"
        )
    except Exception as e:
        bot.send_message(call.message.chat.id, f"❌ فشل النسخ: {e}")


@bot.callback_query_handler(func=lambda c: c.data == "adm_stats_all")
def cb_adm_stats_all(call: CallbackQuery):
    """إحصائيات شاملة للبوت كله"""
    if not is_admin(call.from_user.id):
        return
    try:
        total_u = db.get_users_count()
        total_o, today_o, rev, trev, tpts = db.get_orders_stats()
        conn = db.get_conn()
        bal_sum = conn.execute("SELECT COALESCE(SUM(balance),0) FROM users").fetchone()[0]
        pts_sum = conn.execute("SELECT COALESCE(SUM(points),0) FROM users").fetchone()[0]
        banned  = conn.execute("SELECT COUNT(*) FROM users WHERE is_banned=1").fetchone()[0]
        smm_n   = conn.execute("SELECT COUNT(*) FROM smm_sites WHERE is_active=1").fetchone()[0]
        max_lv  = conn.execute("SELECT MAX(top_level) FROM users").fetchone()[0] or 0
        avg_lv  = conn.execute("SELECT AVG(top_level) FROM users").fetchone()[0] or 0
        conn.close()
        try:
            s = sessions_stats()
            sess_t = f"✅ {s['active']} │ 💥 {s['broken']} │ ☠️ {s['dead']} │ ⏸ {s['penalized']}"
        except Exception:
            sess_t = "(غير مفعلة)"
        text = (
            "📊 <b>إحصائيات شاملة</b>\n"
            "━━━━━━━━━━━━━━━\n"
            "🏪 <u>FLEX</u>\n"
            f"   👥 مستخدمون: <b>{total_u}</b> (محظور: {banned})\n"
            f"   📄 طلبات: <b>{total_o}</b> (اليوم: {today_o})\n"
            f"   💵 رصيد إجمالي: <b>{float(bal_sum):.2f}$</b>\n"
            f"   ⭐ نقاط: <b>{int(pts_sum):,}</b>\n"
            f"   💰 أرباح: <b>{rev:.2f}$</b>\n"
            f"   🌐 مواقع SMM: <b>{smm_n}</b>\n\n"
            "📱 <u>v49 Sessions</u>\n"
            f"   {sess_t}\n\n"
            "🏅 <u>Levels</u>\n"
            f"   🔝 أعلى رتبة: <b>{max_lv}</b>\n"
            f"   📈 متوسط: <b>{float(avg_lv):.1f}</b>\n"
            "━━━━━━━━━━━━━━━"
        )
        mk = InlineKeyboardMarkup()
        mk.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_back"))
        edit(call, text, mk)
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ {e}", show_alert=True)


# ── v49 sub-handlers ──
@bot.callback_query_handler(func=lambda c: c.data == "v49_export_sess")
def cb_v49_export_sess(call: CallbackQuery):
    if not is_admin(call.from_user.id): return
    cb_adm_backup_v49(call)


@bot.callback_query_handler(func=lambda c: c.data == "v49_purge_dead")
def cb_v49_purge_dead(call: CallbackQuery):
    if not is_admin(call.from_user.id): return
    try:
        conn = db.get_conn()
        cur = conn.execute("DELETE FROM pyro_accounts WHERE is_dead=1")
        n = cur.rowcount
        conn.commit(); conn.close()
        bot.answer_callback_query(call.id, f"✅ حُذفت {n} جلسة ميتة", show_alert=True)
        cb_adm_v49_panel(call)
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ {e}", show_alert=True)


@bot.callback_query_handler(func=lambda c: c.data == "v49_revive_all")
def cb_v49_revive_all(call: CallbackQuery):
    if not is_admin(call.from_user.id): return
    try:
        conn = db.get_conn()
        cur = conn.execute("UPDATE pyro_accounts SET is_broken=0, is_penalized=0, fail_count=0 WHERE is_dead=0")
        n = cur.rowcount
        conn.commit(); conn.close()
        bot.answer_callback_query(call.id, f"✅ أُعيد تفعيل {n} جلسة", show_alert=True)
        cb_adm_v49_panel(call)
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ {e}", show_alert=True)


@bot.callback_query_handler(func=lambda c: c.data == "v49_add_sess")
def cb_v49_add_sess(call: CallbackQuery):
    if not is_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_session")
    edit(call,
        ("📱 <b>إضافة جلسة Pyrogram</b>\n\n"
         "أرسل بهذه الصيغة:\n"
         "<code>+201xxxxxxxxx|session_string</code>\n\n"
         "أو ابعت ملف <b>JSON</b> فيه قائمة جلسات."),
        kb.back("adm_v49_panel"))


@bot.callback_query_handler(func=lambda c: c.data == "v49_lb")
def cb_v49_lb(call: CallbackQuery):
    if not is_admin(call.from_user.id): return
    try:
        txt = top_level_leaderboard()
    except Exception as e:
        txt = f"❌ خطأ: {e}"
    mk = InlineKeyboardMarkup()
    mk.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_v49_panel"))
    edit(call, txt, mk)


@bot.callback_query_handler(func=lambda c: c.data == "v49_lv_reset")
def cb_v49_lv_reset(call: CallbackQuery):
    if not is_admin(call.from_user.id): return
    try:
        conn = db.get_conn()
        cur = conn.execute("UPDATE users SET top_level=1")
        n = cur.rowcount
        conn.commit(); conn.close()
        bot.answer_callback_query(call.id, f"✅ أُعيد ضبط {n} مستخدم", show_alert=True)
        cb_adm_v49_panel(call)
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ {e}", show_alert=True)


# معالج إضافة الجلسة (نص أو ملف)
@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_session", content_types=["text"])
def on_v49_add_session(m: Message):
    if not is_admin(m.from_user.id): return
    txt = (m.text or "").strip()
    if "|" not in txt:
        bot.reply_to(m, "❌ صيغة خاطئة. الصيغة: <code>+201...|session</code>", parse_mode="HTML")
        return
    phone, sess = txt.split("|", 1)
    phone = phone.strip(); sess = sess.strip()
    try:
        adds_session(sess, phone, owner_id=m.from_user.id)
        clear_state(m.from_user.id)
        bot.reply_to(m, f"✅ تمت إضافة الجلسة: <code>{phone}</code>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ فشلت الإضافة: {e}")


@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_session", content_types=["document"])
def on_v49_add_session_doc(m: Message):
    if not is_admin(m.from_user.id): return
    try:
        import json as _json
        finfo = bot.get_file(m.document.file_id)
        fdata = bot.download_file(finfo.file_path)
        data = _json.loads(fdata.decode("utf-8"))
        if not isinstance(data, list):
            bot.reply_to(m, "❌ يجب أن يكون JSON list من الجلسات")
            return
        ok = fail = 0
        for it in data:
            try:
                phone = it.get("phone") or it.get("number")
                sess  = it.get("session_string") or it.get("session")
                if phone and sess:
                    adds_session(sess, phone, owner_id=m.from_user.id)
                    ok += 1
                else:
                    fail += 1
            except Exception:
                fail += 1
        clear_state(m.from_user.id)
        bot.reply_to(m, f"✅ تمت إضافة: <b>{ok}</b>\n❌ فشل: <b>{fail}</b>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ خطأ في الملف: {e}")



# ═══════════════════════════════════════════════════════════════════
# 📱 [v49 merge] لوحة v49 الأصلية بالكامل + Firebase shim
# ═══════════════════════════════════════════════════════════════════
import json as _v49_json


class _V49KV:
    """Firebase-compatible KV store فوق SQLite (جدول v49_kv)"""
    @staticmethod
    def _init():
        try:
            conn = db.get_conn()
            conn.execute("CREATE TABLE IF NOT EXISTS v49_kv (k TEXT PRIMARY KEY, v TEXT)")
            conn.commit(); conn.close()
        except Exception as e:
            print(f"[v49_kv init] {e}")

    @staticmethod
    def get(key, default=None):
        try:
            conn = db.get_conn()
            r = conn.execute("SELECT v FROM v49_kv WHERE k=?", (key,)).fetchone()
            conn.close()
            if not r:
                # إفتراضيات مهمة
                if key == "admins":
                    return list(config.ADMIN_IDS)
                if key == "maintenance_mode":
                    return False
                return default
            v = r[0]
            try:
                return _v49_json.loads(v)
            except Exception:
                return v
        except Exception:
            return default

    @staticmethod
    def set(key, value):
        try:
            conn = db.get_conn()
            v = _v49_json.dumps(value, ensure_ascii=False)
            conn.execute("INSERT OR REPLACE INTO v49_kv (k,v) VALUES (?,?)", (key, v))
            conn.commit(); conn.close()
            return True
        except Exception:
            return False

    @staticmethod
    def exists(key):
        try:
            conn = db.get_conn()
            r = conn.execute("SELECT 1 FROM v49_kv WHERE k=?", (key,)).fetchone()
            conn.close()
            return bool(r)
        except Exception:
            return False

    @staticmethod
    def incr(key, amount=1):
        cur = _V49KV.get(key, 0)
        try: cur = int(cur)
        except Exception: cur = 0
        _V49KV.set(key, cur + amount)
        return cur + amount

    @staticmethod
    def delete(key):
        try:
            conn = db.get_conn()
            conn.execute("DELETE FROM v49_kv WHERE k=?", (key,))
            conn.commit(); conn.close()
        except Exception:
            pass


# تهيئة
_V49KV._init()
v49db = _V49KV
sudo_v49 = config.ADMIN_IDS[0] if config.ADMIN_IDS else 0


# ── v49 button/markup helpers ──
def _v49adm_btn(text, callback_data, color='blue'):
    """زر v49 بألوان emoji prefix"""
    color_prefix = {
        'red': '🔴 ', 'green': '🟢 ', 'blue': '🔵 ',
        'yellow': '🟡 ', 'orange': '🟠 ', 'purple': '🟣 ',
    }
    pre = color_prefix.get(color, '')
    # تجنّب تكرار emoji لو في بداية النص بالفعل
    color_emojis_only = [e.strip() for e in color_prefix.values()]
    if any(text.startswith(e) for e in color_emojis_only):
        pre = ''
    return InlineKeyboardButton(f"{pre}{text}", callback_data=callback_data)


def _v49adm_mk(row_width=2):
    return InlineKeyboardMarkup(row_width=row_width)


def _v49_get_btn_label(key, default):
    return default


def _v49_get_btn_color(key, default):
    return default


def _is_v49_admin(uid):
    """فحص صلاحيات أدمن v49"""
    try:
        admins = v49db.get("admins", list(config.ADMIN_IDS))
        if not isinstance(admins, list):
            admins = list(config.ADMIN_IDS)
        return uid in admins or uid == sudo_v49 or uid in config.ADMIN_IDS
    except Exception:
        return uid in config.ADMIN_IDS


# ═══════════════════════════════════════════════════════════════════
# لوحة v49 الأصلية — مطابقة تماماً لـ _show_admin_panel في bot_v49.py
# ═══════════════════════════════════════════════════════════════════
def _show_v49_admin_panel(target, is_edit=False, mid=None):
    """لوحة v49 الأصلية — إعادة إنتاج حرفيّ لـ bot_v49._show_admin_panel"""
    if isinstance(target, int):
        cid = target
    elif hasattr(target, 'chat'):
        cid = target.chat.id
    elif hasattr(target, 'message') and target.message is not None:
        cid = target.message.chat.id
    else:
        cid = target.from_user.id

    keys_ = _v49adm_mk()
    btn01 = _v49adm_btn('📊 الاحصائيات', 'v49_stats', 'blue')
    btn02 = _v49adm_btn("📢 اذاعة", 'v49_cast', 'green')
    btn05 = _v49adm_btn('حظر شخص', 'v49_banone', 'red')
    btn06 = _v49adm_btn('فك حظر', 'v49_unbanone', 'green')
    btn09 = _v49adm_btn('عدد الارقام', 'v49_numbers', 'blue')
    btna  = _v49adm_btn('تفعيل ViP', 'v49_addvip', 'green')
    btnl  = _v49adm_btn('الغاء ViP', 'v49_lesvip', 'red')
    leave_b = _v49adm_btn('مغادرة كل الحسابات من قناة', 'v49_leave', 'red')
    lvall_b = _v49adm_btn('مغادرة كل القنوات والمجموعات', 'v49_lvall', 'red')
    keys_.add(btn01, btn02)
    keys_.add(btn05, btn06)
    keys_.add(leave_b)

    btn11 = _v49adm_btn('تعيين قنوات الاشتراك', 'v49_setforce', 'blue')
    les   = _v49adm_btn('خصم نقاط', 'v49_lespoints', 'red')
    btn10 = _v49adm_btn('اضافه نقاط', 'v49_addpoints', 'green')
    btn03 = _v49adm_btn('اضافة ادمن', 'v49_addadmin', 'green')
    btn04 = _v49adm_btn('مسح ادمن', 'v49_deladmin', 'red')
    btn012 = _v49adm_btn('الادمنية', 'v49_admins', 'blue')
    btn013 = _v49adm_btn('سحب اصوات', 'v49_dump_votes', 'red')
    btn105 = _v49adm_btn('سبام رسائل', 'v49_spams', 'red')
    btn_panel = _v49adm_btn('لوحة تخصيص الأزرار', 'v49_adm_btn_panel', 'green')
    btn_svc = _v49adm_btn('إعدادات الخدمات', 'v49_adm_svc_panel', 'green')
    btn_charge = _v49adm_btn('إعدادات الشحن', 'v49_adm_charge_panel', 'blue')
    btn_orders_ch = _v49adm_btn('قناة الطلبات', 'v49_chset_orders_channel', 'green')
    btn_logs_ch   = _v49adm_btn('📋 قناة سجل الأزرار', 'v49_chset_logs_channel', 'blue')
    btn_gift_link = _v49adm_btn('صنع رابط هدية نقاط', 'v49_adm_gift_link', 'green')
    btn_set_support = _v49adm_btn('تعيين نص الدعم الفني', 'v49_adm_set_support', 'blue')
    btn_set_channels = _v49adm_btn('تعيين قنوات البوت', 'v49_adm_set_channels', 'blue')
    btn_vip_thresh = _v49adm_btn('عدد الدعوات للـ VIP', 'v49_adm_vip_thresh', 'green')
    btn_fsub_stats = _v49adm_btn('إحصائيات الاشتراك الإجباري', 'v49_adm_fsub_stats', 'blue')
    btn_rewards    = _v49adm_btn('إعدادات المكافآت', 'v49_adm_rewards_panel', 'green')
    btn_market     = _v49adm_btn('إعدادات المتجر', 'v49_adm_market_settings', 'green')
    btn_tasks      = _v49adm_btn('إدارة المهام', 'v49_adm_tasks_panel', 'blue')
    btn_vis        = _v49adm_btn('إخفاء/إظهار الأزرار', 'v49_adm_visibility', 'red')
    btn_export_db  = _v49adm_btn('💾 تصدير قاعدة البيانات', 'v49_adm_export_db', 'blue')
    btn_import_db  = _v49adm_btn('📥 استيراد قاعدة البيانات', 'v49_adm_import_db', 'green')
    keys_.add(btn03, btn04)
    keys_.add(btn10, btn11)
    keys_.add(btn012, les)
    keys_.add(lvall_b)
    keys_.add(btn09)
    keys_.add(btna, btnl)
    keys_.add(btn013)
    keys_.add(btn105)
    keys_.add(btn_panel)
    keys_.add(btn_svc)
    keys_.add(btn_charge)
    keys_.add(btn_orders_ch)
    keys_.add(btn_logs_ch)
    keys_.add(btn_gift_link)
    keys_.add(btn_set_support, btn_set_channels)
    btn_set_ch_btn = _v49adm_btn('إعداد زر قناة البوت', 'v49_adm_set_channel_btn', 'green')
    btn_set_emojis = _v49adm_btn('إعداد الإيموجي المخصص', 'v49_adm_set_emojis', 'green')
    keys_.add(btn_set_ch_btn)
    keys_.add(btn_set_emojis)
    keys_.add(btn_vip_thresh)
    keys_.add(btn_rewards)
    keys_.add(btn_market)
    keys_.add(btn_tasks)
    keys_.add(btn_vis)
    btn_reset_coins = _v49adm_btn('صفر نقاط الجميع', 'v49_adm_reset_coins', 'red')
    _maint_on = v49db.get('maintenance_mode')
    btn_maintenance = _v49adm_btn(
        '🔴 وضع الصيانة: مفعّل' if _maint_on else '🟢 وضع الصيانة: معطّل',
        'v49_adm_toggle_maintenance',
        'red' if _maint_on else 'green'
    )
    keys_.add(btn_export_db)
    keys_.add(btn_import_db)
    keys_.add(btn_fsub_stats)
    keys_.add(btn_reset_coins)
    keys_.add(btn_maintenance)
    # رجوع للواجهة الموحدة
    keys_.add(_v49adm_btn('⬅ رجوع للواجهة الرئيسية', 'adm_back', 'orange'))

    txt = '**• اهلا بك في لوحه الأدمن الخاصه بالبوت 🤖**\n\n- يمكنك التحكم في البوت الخاص بك من هنا \n\n==================='

    try:
        if is_edit and mid:
            bot.edit_message_text(text=txt, chat_id=cid, message_id=mid, reply_markup=keys_, parse_mode='Markdown')
        else:
            bot.send_message(cid, txt, reply_markup=keys_, parse_mode='Markdown')
    except Exception:
        try:
            bot.send_message(cid, txt, reply_markup=keys_, parse_mode='Markdown')
        except Exception as e2:
            print(f"[_show_v49_admin_panel] {e2}")


# ═══════════════════════════════════════════════════════════════════
# Callback handlers لأزرار v49 الأساسية
# ═══════════════════════════════════════════════════════════════════

# 📊 الإحصائيات
@bot.callback_query_handler(func=lambda c: c.data == "v49_stats")
def cb_v49_stats(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    try:
        total_u = db.get_users_count()
        total_o, today_o, rev, trev, tpts = db.get_orders_stats()
        conn = db.get_conn()
        bal_sum = conn.execute("SELECT COALESCE(SUM(balance),0) FROM users").fetchone()[0]
        pts_sum = conn.execute("SELECT COALESCE(SUM(points),0) FROM users").fetchone()[0]
        banned  = conn.execute("SELECT COUNT(*) FROM users WHERE is_banned=1").fetchone()[0]
        conn.close()
        try:
            s = sessions_stats()
            sess_t = f"{s['active']}✨/{s['total']}"
        except Exception:
            sess_t = "غير مفعّلة"
        text = (
            "📊 <b>إحصائيات البوت (v49)</b>\n"
            "━━━━━━━━━━━━━━━\n"
            f"👥 المستخدمون: <b>{total_u}</b>\n"
            f"🚫 المحظورين: <b>{banned}</b>\n"
            f"📄 الطلبات: <b>{total_o}</b> (اليوم: {today_o})\n"
            f"⭐ إجمالي النقاط: <b>{int(pts_sum):,}</b>\n"
            f"💵 إجمالي الرصيد: <b>{float(bal_sum):.2f}$</b>\n"
            f"💰 الأرباح: <b>{rev:.2f}$</b>\n"
            f"📱 الجلسات: <b>{sess_t}</b>\n"
            "━━━━━━━━━━━━━━━"
        )
        mk = InlineKeyboardMarkup()
        mk.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_v49_panel"))
        edit(call, text, mk)
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ {e}", show_alert=True)


# 👥 عرض الأدمنية
@bot.callback_query_handler(func=lambda c: c.data == "v49_admins")
def cb_v49_admins(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    admins = v49db.get("admins", list(config.ADMIN_IDS))
    if not isinstance(admins, list): admins = list(config.ADMIN_IDS)
    lines = ["👑 <b>قائمة الأدمنية</b>\n"]
    for i, a in enumerate(admins, 1):
        try:
            lines.append(f"{i}. <code>{a}</code>")
        except Exception:
            continue
    mk = InlineKeyboardMarkup()
    mk.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_v49_panel"))
    edit(call, "\n".join(lines), mk)


# ➕ إضافة أدمن
@bot.callback_query_handler(func=lambda c: c.data == "v49_addadmin")
def cb_v49_addadmin(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_addadmin")
    edit(call, "➕ <b>إضافة أدمن</b>\n\nأرسل أيدي المستخدم (رقم).", kb.back("adm_v49_panel"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_addadmin", content_types=["text"])
def on_v49_addadmin(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        uid = int((m.text or "").strip())
        admins = v49db.get("admins", list(config.ADMIN_IDS))
        if not isinstance(admins, list): admins = list(config.ADMIN_IDS)
        if uid not in admins:
            admins.append(uid)
            v49db.set("admins", admins)
            bot.reply_to(m, f"✅ تمت إضافة الأدمن: <code>{uid}</code>", parse_mode="HTML")
        else:
            bot.reply_to(m, "⚠️ المستخدم أدمن بالفعل.")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)


# ❌ مسح أدمن
@bot.callback_query_handler(func=lambda c: c.data == "v49_deladmin")
def cb_v49_deladmin(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_deladmin")
    edit(call, "❌ <b>مسح أدمن</b>\n\nأرسل أيدي المستخدم المراد حذفه.", kb.back("adm_v49_panel"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_deladmin", content_types=["text"])
def on_v49_deladmin(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        uid = int((m.text or "").strip())
        admins = v49db.get("admins", list(config.ADMIN_IDS))
        if not isinstance(admins, list): admins = list(config.ADMIN_IDS)
        if uid in admins:
            admins.remove(uid)
            v49db.set("admins", admins)
            bot.reply_to(m, f"✅ تم حذف الأدمن: <code>{uid}</code>", parse_mode="HTML")
        else:
            bot.reply_to(m, "⚠️ المستخدم ليس أدمن.")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)


# ➕ إضافة نقاط
@bot.callback_query_handler(func=lambda c: c.data == "v49_addpoints")
def cb_v49_addpoints(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_addpoints")
    edit(call, "⭐ <b>إضافة نقاط</b>\n\nأرسل بالصيغة:\n<code>الأيدي|عدد النقاط</code>", kb.back("adm_v49_panel"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_addpoints", content_types=["text"])
def on_v49_addpoints(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        parts = (m.text or "").strip().split("|")
        if len(parts) != 2:
            bot.reply_to(m, "❌ الصيغة: <code>id|points</code>", parse_mode="HTML")
            return
        uid = int(parts[0].strip()); pts = int(parts[1].strip())
        db.add_points(uid, pts)
        bot.reply_to(m, f"✅ تمت إضافة <b>{pts:,}</b> نقطة لـ <code>{uid}</code>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)


# ➖ خصم نقاط
@bot.callback_query_handler(func=lambda c: c.data == "v49_lespoints")
def cb_v49_lespoints(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_lespoints")
    edit(call, "➖ <b>خصم نقاط</b>\n\nأرسل بالصيغة:\n<code>الأيدي|عدد النقاط</code>", kb.back("adm_v49_panel"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_lespoints", content_types=["text"])
def on_v49_lespoints(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        parts = (m.text or "").strip().split("|")
        if len(parts) != 2:
            bot.reply_to(m, "❌ الصيغة: <code>id|points</code>", parse_mode="HTML")
            return
        uid = int(parts[0].strip()); pts = int(parts[1].strip())
        db.add_points(uid, -abs(pts))
        bot.reply_to(m, f"✅ تم خصم <b>{pts:,}</b> نقطة من <code>{uid}</code>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)


# 🚫 حظر
@bot.callback_query_handler(func=lambda c: c.data == "v49_banone")
def cb_v49_banone(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_ban")
    edit(call, "🚫 <b>حظر مستخدم</b>\n\nأرسل أيدي المستخدم.", kb.back("adm_v49_panel"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_ban", content_types=["text"])
def on_v49_ban(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        uid = int((m.text or "").strip())
        db.update_user(uid, is_banned=1)
        bot.reply_to(m, f"✅ تم حظر <code>{uid}</code>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)


# ✅ فك حظر
@bot.callback_query_handler(func=lambda c: c.data == "v49_unbanone")
def cb_v49_unbanone(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_unban")
    edit(call, "✅ <b>فك حظر</b>\n\nأرسل أيدي المستخدم.", kb.back("adm_v49_panel"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_unban", content_types=["text"])
def on_v49_unban(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        uid = int((m.text or "").strip())
        db.update_user(uid, is_banned=0)
        bot.reply_to(m, f"✅ تم فك حظر <code>{uid}</code>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)


# 📞 عدد الأرقام
@bot.callback_query_handler(func=lambda c: c.data == "v49_numbers")
def cb_v49_numbers(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    try:
        s = sessions_stats()
        text = (
            "📞 <b>عدد الأرقام (الجلسات)</b>\n"
            "━━━━━━━━━━━━━━━\n"
            f"📊 الإجمالي: <b>{s['total']}</b>\n"
            f"✅ نشطة: <b>{s['active']}</b>\n"
            f"💥 محروقة: <b>{s['broken']}</b>\n"
            f"☠️ ميتة: <b>{s['dead']}</b>\n"
            f"⏸ عقوبة: <b>{s['penalized']}</b>"
        )
    except Exception as e:
        text = f"❌ {e}"
    mk = InlineKeyboardMarkup()
    mk.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_v49_panel"))
    edit(call, text, mk)


# 💾 تصدير قاعدة البيانات
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_export_db")
def cb_v49_export_db(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    cb_adm_backup_flex(call)


# 📥 استيراد قاعدة البيانات
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_import_db")
def cb_v49_import_db(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_dbfile")
    edit(call, "📥 <b>استيراد قاعدة البيانات</b>\n\nابعت ملف <code>.db</code> للاستبدال.\n\n⚠️ <b>تحذير:</b> العملية تستبدل كل البيانات الحالية.", kb.back("adm_v49_panel"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_dbfile", content_types=["document"])
def on_v49_import_db(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        finfo = bot.get_file(m.document.file_id)
        fdata = bot.download_file(finfo.file_path)
        import shutil as _sh, os as _os
        from datetime import datetime as _dt
        ts = _dt.now().strftime("%Y%m%d_%H%M%S")
        _sh.copy2(config.DB_PATH, f"{config.DB_PATH}.bak_{ts}")  # backup before replace
        with open(config.DB_PATH, "wb") as fb: fb.write(fdata)
        clear_state(m.from_user.id)
        bot.reply_to(m, f"✅ تم الاستيراد.\n💾 نسخة احتياطية أُنشئت: <code>{config.DB_PATH}.bak_{ts}</code>\n\n⚠️ يجب إعادة تشغيل البوت.", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ فشل الاستيراد: {e}")
        clear_state(m.from_user.id)


# 🔄 صفر النقاط للجميع
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_reset_coins")
def cb_v49_reset_coins(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    try:
        conn = db.get_conn()
        cur = conn.execute("UPDATE users SET points=0")
        n = cur.rowcount
        conn.commit(); conn.close()
        bot.answer_callback_query(call.id, f"✅ صفّرت نقاط {n} مستخدم", show_alert=True)
        _show_v49_admin_panel(call.message.chat.id, is_edit=True, mid=call.message.message_id)
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ {e}", show_alert=True)


# 🔴 وضع الصيانة
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_toggle_maintenance")
def cb_v49_toggle_maint(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    cur = v49db.get("maintenance_mode", False)
    v49db.set("maintenance_mode", not cur)
    bot.answer_callback_query(call.id, f"✅ وضع الصيانة: {'مفعّل' if not cur else 'معطّل'}")
    _show_v49_admin_panel(call.message.chat.id, is_edit=True, mid=call.message.message_id)


# 📢 إذاعة
@bot.callback_query_handler(func=lambda c: c.data == "v49_cast")
def cb_v49_cast(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_cast")
    edit(call, "📢 <b>إذاعة رسالة</b>\n\nأرسل الرسالة اللي عاوز تبعتها لكل المستخدمين.", kb.back("adm_v49_panel"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_cast", content_types=["text"])
def on_v49_cast(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    txt = m.text or ""
    clear_state(m.from_user.id)
    try:
        conn = db.get_conn()
        rows = conn.execute("SELECT tg_id FROM users WHERE is_banned=0").fetchall()
        conn.close()
        ok = fail = 0
        for r in rows:
            try:
                bot.send_message(r[0], txt)
                ok += 1
            except Exception:
                fail += 1
        bot.reply_to(m, f"✅ تمت الإذاعة\n✅ نجح: <b>{ok}</b>\n❌ فشل: <b>{fail}</b>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")


# ═══════════════════════════════════════════════════════════════════
# Generic stub handler — لأي زر v49 لسه مااتربطش
# ═══════════════════════════════════════════════════════════════════
# (تم استبدال stubs بـ Phase 3c handlers أدناه)


# ─── مواقع SMM ────────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_smm_sites")
def cb_adm_smm_sites(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    sites = db.get_smm_sites()
    edit(call,
        f"<b>🌐 مواقع SMM المتعددة</b>\n\n"
        f"عدد المواقع: <b>{len(sites)}</b>\n\n"
        f"<i>يمكنك إضافة مواقع SMM مختلفة واستخدامها في الخدمات</i>",
        kb.admin_smm_sites(sites))


@bot.callback_query_handler(func=lambda c: c.data == "adm_add_smm_site")
def cb_adm_add_smm_site(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_add_smm_site")
    edit(call,
        "<b>إضافة موقع SMM</b>\n\n"
        "أرسل بهذا الشكل:\n"
        "<code>الاسم|API_URL|API_KEY</code>\n\n"
        "أمثلة:\n"
        "<code>SMMParty|https://smmparty.com/api/v2|YOUR_KEY</code>\n"
        "<code>SMMKings|https://smmkings.com/api/v2|YOUR_KEY</code>\n"
        "<code>JustAnotherPanel|https://justanotherpanel.com/api/v2|YOUR_KEY</code>",
        kb.back("adm_smm_sites"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_smm_site_"))
def cb_adm_view_smm_site(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    site_id = int(call.data.split("_")[-1])
    site = db.get_smm_site(site_id)
    if not site:
        bot.answer_callback_query(call.id, "الموقع غير موجود")
        return
    # اختبار الرصيد
    bal = smm.get_balance(site_id)
    masked_key = site["api_key"][:6] + "****" + site["api_key"][-4:] if len(site["api_key"]) > 10 else "—"
    st = "✅ نشط" if site["is_active"] else "❌ معطّل"
    edit(call,
        f"<b>🌐 {site['name']}</b>\n\n"
        f"<b>الحالة:</b> {st}\n"
        f"<b>API URL:</b> <code>{site['api_url']}</code>\n"
        f"<b>API Key:</b> <code>{masked_key}</code>\n"
        f"<b>الرصيد:</b> <b>{bal:.2f}$</b>",
        mk(
            [_btn("✅/❌ تفعيل/تعطيل", f"adm_tog_smm_{site_id}", color="green")],
            [_btn("🗑️ حذف الموقع", f"adm_del_smm_{site_id}", color="red")],
            [_btn(" رجوع", "adm_smm_sites", color="blue")],
        ))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_tog_smm_"))
def cb_adm_tog_smm(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    site_id = int(call.data.split("_")[-1])
    db.toggle_smm_site(site_id)
    bot.answer_callback_query(call.id, "تم التبديل")
    call.data = f"adm_smm_site_{site_id}"
    cb_adm_view_smm_site(call)


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_del_smm_"))
def cb_adm_del_smm(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    site_id = int(call.data.split("_")[-1])
    db.delete_smm_site(site_id)
    bot.answer_callback_query(call.id, "تم الحذف")
    cb_adm_smm_sites(call)


# ─── قنوات الطلبات ────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_order_channels")
def cb_adm_order_channels(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    channels = db.get_order_channels()
    edit(call,
        f"<b>📣 قنوات الطلبات</b>\n\n"
        f"عدد: <b>{len(channels)}</b>\n\n"
        f"<i>عند تنفيذ أي طلب، تُرسل تفاصيله لهذه القنوات</i>",
        kb.admin_order_channels(channels))


@bot.callback_query_handler(func=lambda c: c.data == "adm_add_orch")
def cb_adm_add_orch(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_add_orch")
    edit(call,
        "<b>إضافة قناة طلبات</b>\n\n"
        "أرسل بهذا الشكل:\n"
        "<code>channel_id|الاسم</code>\n\n"
        "مثال: <code>-1001234567890|قناة طلبات MCV</code>\n"
        "أو: <code>@mychannel|قناة الطلبات</code>\n\n"
        "<i>يجب أن يكون البوت أدمن في القناة وله صلاحية نشر الرسائل</i>",
        kb.back("adm_order_channels"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_del_orch_"))
def cb_adm_del_orch(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    ch_id = call.data.replace("adm_del_orch_", "")
    db.remove_order_channel(ch_id)
    bot.answer_callback_query(call.id, "تم الحذف")
    cb_adm_order_channels(call)


# ── قناة سجل المستخدمين ──────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_users_log_channels")
def cb_adm_users_log_channels(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    channels = db.get_users_log_channels()
    edit(call,
        f"<b>👥 قناة سجل المستخدمين</b>\n\n"
        f"عدد: <b>{len(channels)}</b>\n\n"
        f"<i>تستقبل: مستخدم جديد | حظر/فتح البوت | ضغطات الأزرار | دخول برابط إحالة</i>",
        kb.admin_users_log_channels(channels))


@bot.callback_query_handler(func=lambda c: c.data == "adm_add_ulch")
def cb_adm_add_ulch(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_add_ulch")
    edit(call,
        "<b>إضافة قناة سجل مستخدمين</b>\n\n"
        "أرسل بهذا الشكل:\n"
        "<code>channel_id|الاسم</code>\n\n"
        "مثال: <code>-1001234567890|قناة السجل</code>\n"
        "أو: <code>@mychannel|سجل المستخدمين</code>\n\n"
        "<i>يجب أن يكون البوت أدمن في القناة وله صلاحية نشر الرسائل</i>",
        kb.back("adm_users_log_channels"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_del_ulch_"))
def cb_adm_del_ulch(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    ch_id = call.data.replace("adm_del_ulch_", "")
    db.remove_users_log_channel(ch_id)
    bot.answer_callback_query(call.id, "تم الحذف")
    cb_adm_users_log_channels(call)


# ─── إيموجي مميزة للأزرار (Premium Custom Emoji) ────────────
def _label_for_cb(cb):
    """إرجاع وصف بشري للزر إذا كان معروفاً في السجل، وإلا fallback ذكي."""
    for _grp, items in STATIC_BUTTON_REGISTRY:
        for k, lbl in items:
            if k == cb:
                return lbl
    # Dynamic keys
    if cb.startswith("svc_"):
        try:
            sid = int(cb.split("_", 1)[1])
            s = db.get_service(sid)
            if s:
                nm = f"{s['emoji']} {s['name']}" if s.get("emoji") else s['name']
                return f"خدمة: {nm}"
        except Exception:
            pass
    if cb.startswith("free_svc_"):
        try:
            sid = int(cb.rsplit("_", 1)[-1])
            s = db.get_free_service(sid)
            if s:
                return f"خدمة مجانية: {s['name']}"
        except Exception:
            pass
    if cb.startswith("app_"):
        try:
            aid = int(cb.split("_", 1)[1])
            a = db.get_app(aid)
            if a:
                nm = f"{a['emoji']} {a['name']}" if a.get("emoji") else a['name']
                return f"قسم: {nm}"
        except Exception:
            pass
    if cb.startswith("store_product_"):
        try:
            pid = int(cb.rsplit("_", 1)[-1])
            p = db.get_store_product(pid)
            if p:
                nm = f"{p['emoji']} {p['name']}" if p.get("emoji") else p['name']
                return f"منتج: {nm}"
        except Exception:
            pass
    if cb.startswith("mall_app_"):
        try:
            aid = int(cb.split("_")[-1])
            a = db.get_mall_app(aid)
            if a:
                nm = f"{a['emoji']} {a['name']}" if a.get("emoji") else a['name']
                return f"خدمات VIP — قسم: {nm}"
        except Exception:
            pass
    if cb.startswith("mall_svc_"):
        try:
            sid = int(cb.split("_")[-1])
            s = db.get_mall_service(sid)
            if s:
                return f"خدمات VIP — خدمة: {s['name']}"
        except Exception:
            pass
    if cb.startswith("mand_ch_"):
        return f"قناة إجبارية: {cb[len('mand_ch_'):]}"
    if cb.startswith("pts_ch_"):
        return f"قناة نقاط: {cb[len('pts_ch_'):]}"
    return cb


@bot.callback_query_handler(func=lambda c: c.data == "adm_btn_emojis")
def cb_adm_btn_emojis(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    total = len(db.list_btn_emojis())
    edit(call,
        "<b>🎨 رموز تعبيرية مميزة للأزرار</b>\n\n"
        "تقدر تحط <b>Custom Emoji ID</b> لأي زر في البوت.\n"
        "الـ ID لازم يكون من إيموجي مميز خاص بـ Telegram Premium، "
        "والميزة بتشتغل لما يكون لمالك البوت اشتراك بريميوم أو "
        "البوت متفعل عليه يوزر مدفوع من Fragment.\n\n"
        f"عدد الأزرار المضبوط لها رموز حالياً: <b>{total}</b>",
        kb.admin_btn_emojis_main(total))


@bot.callback_query_handler(func=lambda c: c.data == "adm_btn_emo_groups")
def cb_adm_btn_emo_groups(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    edit(call,
         "<b>🎨 اختر القسم</b>\n\nاختر مجموعة الأزرار اللي عاوز تظبط رموزها:",
         kb.admin_btn_emojis_groups())


@bot.callback_query_handler(func=lambda c: c.data == "adm_btn_emo_mall")
def cb_adm_btn_emo_mall(call: CallbackQuery):
    """إيموجي أزرار خدمات VIP — ديناميكي"""
    if not is_admin(call.from_user.id):
        return
    emojis_set = db.list_btn_emojis()
    rows = []
    # زر خدمات VIP الرئيسي
    cb_main = "mall_services"
    mark = "✅" if emojis_set.get(cb_main) else "▫️"
    rows.append([_btn(f"{mark}  خدمات VIP (الزر الرئيسي)", f"adm_btn_emo_e:{cb_main}",
                      color="green" if emojis_set.get(cb_main) else "blue")])
    # أقسام خدمات VIP
    apps = db.get_mall_apps(only_active=False)
    for a in apps:
        cb = f"mall_app_{a['id']}"
        nm = f"{a['emoji']} {a['name']}" if a.get("emoji") else a['name']
        mark = "✅" if emojis_set.get(cb) else "▫️"
        rows.append([_btn(f"{mark} قسم: {nm}", f"adm_btn_emo_e:{cb}",
                          color="green" if emojis_set.get(cb) else "blue")])
        # خدمات كل قسم
        svcs = db.get_mall_services(a['id'], only_active=False)
        for s in svcs:
            cs = f"mall_svc_{s['id']}"
            snm = f"{s['emoji']} {s['name']}" if s.get("emoji") else s['name']
            mark2 = "✅" if emojis_set.get(cs) else "▫️"
            rows.append([_btn(f"  {mark2} ↳ {snm}", f"adm_btn_emo_e:{cs}",
                              color="green" if emojis_set.get(cs) else "blue")])
    if not apps:
        rows.append([_btn("لا توجد أقسام في خدمات VIP بعد", "adm_btn_emo_groups", color="blue")])
    rows.append([_btn(" رجوع للأقسام", "adm_btn_emo_groups", color="blue")])
    edit(call, "<b>🏪 إيموجي أزرار خدمات VIP</b>\n\nاختر الزر لتعديل إيموجيه:", mk(*rows))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_btn_emo_g_"))
def cb_adm_btn_emo_group(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        rest = call.data[len("adm_btn_emo_g_"):]
        gidx_s, page_s = rest.split("_", 1)
        gidx = int(gidx_s)
        page = int(page_s)
    except Exception:
        bot.answer_callback_query(call.id, "خطأ")
        return
    if gidx < 0 or gidx >= len(STATIC_BUTTON_REGISTRY):
        bot.answer_callback_query(call.id, "غير موجود")
        return
    name, items = STATIC_BUTTON_REGISTRY[gidx]
    emojis_set = db.list_btn_emojis()
    set_count = sum(1 for k, _ in items if emojis_set.get(k))
    edit(call,
         f"<b>🎨 {name}</b>\n\n"
         f"إجمالي: <b>{len(items)}</b> زر | مضبوط: <b>{set_count}</b>\n\n"
         f"اضغط على أي زر لتعديل/حذف رمزه التعبيري:",
         kb.admin_btn_emojis_group(gidx, page))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_btn_emo_e:"))
def cb_adm_btn_emo_edit(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cb = call.data[len("adm_btn_emo_e:"):]
    if not cb:
        bot.answer_callback_query(call.id, "خطأ")
        return
    label = _label_for_cb(cb)
    cur = db.get_btn_emoji(cb)
    cur_txt = f"<code>{cur}</code>" if cur else "<i>غير مضبوط</i>"
    # تحديد الزر اللي نرجع له
    if cb.startswith("svc_"):
        try:
            sid = int(cb.split("_", 1)[1])
            back_cb = f"adm_svc_{sid}"
        except Exception:
            back_cb = "adm_btn_emo_groups"
    elif cb.startswith("free_svc_"):
        back_cb = f"adm_free_svc_{cb[len('free_svc_'):]}"
    elif cb.startswith("app_"):
        back_cb = f"adm_app_{cb[len('app_'):]}"
    elif cb.startswith("store_product_"):
        back_cb = f"adm_store_product_{cb[len('store_product_'):]}"
    elif cb.startswith("mall_app_") or cb.startswith("mall_svc_") or cb == "mall_services":
        back_cb = "adm_btn_emo_mall"
    elif cb.startswith("mand_ch_"):
        back_cb = "adm_mandatory"
    elif cb.startswith("pts_ch_"):
        back_cb = "adm_points_ch"
    else:
        back_cb = "adm_btn_emo_groups"
    edit(call,
         f"<b>🎨 إيموجي زر: {label}</b>\n\n"
         f"المعرّف الداخلي: <code>{cb}</code>\n"
         f"الرمز الحالي: {cur_txt}\n\n"
         f"اختر إجراء من الأزرار في الأسفل.",
         kb.admin_btn_emoji_edit(cb, back_cb=back_cb))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_btn_emo_set:"))
def cb_adm_btn_emo_set(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cb = call.data[len("adm_btn_emo_set:"):]
    if not cb:
        bot.answer_callback_query(call.id, "خطأ")
        return
    set_state(call.from_user.id, "adm_btn_emo_input", target_cb=cb)
    label = _label_for_cb(cb)
    edit(call,
         f"<b>🎨 ضبط إيموجي للزر: {label}</b>\n\n"
         f"أرسل <b>Custom Emoji ID</b> الآن (أرقام فقط).\n"
         f"<i>للحصول على الـ ID:</i> ابعت الإيموجي المميز لأي بوت يستخرج "
         f"الـ ID زي <code>@idstickerbot</code> أو افحص رسالة فيها الإيموجي "
         f"عبر API.\n\n"
         f"مثال: <code>5355216849606838154</code>\n\n"
         f"أرسل <code>cancel</code> أو <code>إلغاء</code> للإلغاء.",
         kb.back(f"adm_btn_emo_e:{cb}"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_btn_emo_clr:"))
def cb_adm_btn_emo_clr(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cb = call.data[len("adm_btn_emo_clr:"):]
    if not cb:
        bot.answer_callback_query(call.id, "خطأ")
        return
    db.set_btn_emoji(cb, "")
    _invalidate_btn_emoji_cache()
    bot.answer_callback_query(call.id, "تم حذف الرمز")
    # Re-render the editor view
    call.data = f"adm_btn_emo_e:{cb}"
    cb_adm_btn_emo_edit(call)


@bot.callback_query_handler(func=lambda c: c.data == "adm_btn_emo_clear_all")
def cb_adm_btn_emo_clear_all(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    db.clear_all_btn_emojis()
    _invalidate_btn_emoji_cache()
    bot.answer_callback_query(call.id, "تم مسح كل الرموز")
    cb_adm_btn_emojis(call)


@bot.callback_query_handler(func=lambda c: c.data == "adm_btn_emo_help")
def cb_adm_btn_emo_help(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    edit(call,
         "<b>ℹ️ مساعدة — الإيموجي المميز</b>\n\n"
         "الـ <b>Custom Emoji ID</b> هو رقم طويل خاص بكل إيموجي بريميوم.\n\n"
         "<b>طريقة الحصول عليه:</b>\n"
         "1️⃣ ابعت الإيموجي المميز لبوت زي <code>@idstickerbot</code>.\n"
         "2️⃣ هتلاقي الرد فيه رقم طويل — ده الـ ID.\n\n"
         "<b>متطلبات تظهر الإيموجي على الزر:</b>\n"
         "• البوت يكون مالكه عنده <b>Telegram Premium</b>، أو\n"
         "• البوت متربط بيوزر مدفوع من Fragment.\n\n"
         "لو متوفر، الإيموجي هيظهر قبل نص الزر تلقائياً 🎉",
         kb.back("adm_btn_emojis"))


# ─── قاعدة البيانات ──────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_database")
def cb_adm_database(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    conn = db.get_conn()
    users_c = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    orders_c = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    apps_c = conn.execute("SELECT COUNT(*) FROM apps").fetchone()[0]
    svcs_c = conn.execute("SELECT COUNT(*) FROM app_services").fetchone()[0]
    sites_c = conn.execute("SELECT COUNT(*) FROM smm_sites").fetchone()[0]
    conn.close()
    edit(call,
        f"<b>🗄️ قاعدة البيانات</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"المستخدمون: <b>{users_c}</b>\n"
        f"الطلبات: <b>{orders_c}</b>\n"
        f"الأقسام: <b>{apps_c}</b>\n"
        f"الخدمات: <b>{svcs_c}</b>\n"
        f"مواقع SMM: <b>{sites_c}</b>\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"<i>يمكنك تصدير الإعدادات واستيرادها</i>",
        kb.admin_database())


@bot.callback_query_handler(func=lambda c: c.data == "adm_db_export")
def cb_adm_db_export(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        json_data = db.export_db_json()
        # إرسال كملف
        import io
        f = io.BytesIO(json_data.encode("utf-8"))
        f.name = f"mcv_db_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        bot.answer_callback_query(call.id, "جارٍ التصدير...")
        bot.send_document(call.message.chat.id, f,
            caption=f"<b>✅ نسخة احتياطية من قاعدة البيانات</b>\n"
                    f"التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    except Exception as e:
        bot.answer_callback_query(call.id, f"خطأ: {e}", show_alert=True)


@bot.callback_query_handler(func=lambda c: c.data == "adm_db_import")
def cb_adm_db_import(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_db_import")
    edit(call,
        "<b>📥 استيراد قاعدة البيانات</b>\n\n"
        "أرسل ملف JSON الذي صدّرته سابقاً.\n\n"
        "<b>⚠️ تحذير:</b> سيتم استبدال بعض البيانات الحالية بالبيانات الجديدة.",
        kb.back("adm_database"))


@bot.callback_query_handler(func=lambda c: c.data == "adm_db_info")
def cb_adm_db_info(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cfg = db.get_all_config()
    text = "<b>إعدادات البوت الحالية:</b>\n\n"
    for row in cfg:
        k = row["key"]
        v = row["value"]
        if "key" in k.lower() and len(str(v)) > 8:
            v = str(v)[:6] + "****"
        text += f"<code>{k}</code>: {v}\n"
    # تقسيم النص إذا كان طويلاً
    if len(text) > 3500:
        text = text[:3500] + "\n..."
    edit(call, text, kb.back("adm_database"))


# ─── إدارة الأقسام والخدمات ──────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_apps")
def cb_adm_apps(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    apps = db.get_apps(only_active=False)
    edit(call,
        f"<b>إدارة الأقسام والخدمات</b>\n\nعدد الأقسام: <b>{len(apps)}</b>",
        kb.admin_apps_keyboard(apps))


@bot.callback_query_handler(func=lambda c: c.data == "adm_add_app")
def cb_adm_add_app(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_add_app")
    edit(call,
        "<b>إضافة قسم جديد</b>\n\n"
        "أرسل: <code>الاسم|الإيموجي</code>\n\n"
        "مثال: <code>تيك توك|📱</code>\n"
        "أو: <code>انستجرام|📸</code>",
        kb.back("adm_apps"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_app_") and not c.data.startswith("adm_app_s") and not c.data.startswith("adm_app_mall"))
def cb_adm_view_app(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        app_id = int(call.data.split("_")[-1])
    except:
        return
    app = db.get_app(app_id)
    if not app:
        bot.answer_callback_query(call.id, "القسم غير موجود")
        return
    services = db.get_app_services(app_id, only_active=False)
    nm = f"{app['emoji']} {app['name']}" if app.get("emoji") else app['name']
    edit(call,
        f"<b>{nm}</b>\n\nعدد الخدمات: <b>{len(services)}</b>",
        kb.admin_app_view(app_id, services))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_del_app_"))
def cb_adm_del_app(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        db.delete_app(int(call.data.split("_")[-1]))
        bot.answer_callback_query(call.id, "تم الحذف")
        cb_adm_apps(call)
    except Exception as e:
        bot.answer_callback_query(call.id, f"خطأ: {e}")


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_add_svc_"))
def cb_adm_add_svc(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        app_id = int(call.data.split("_")[-1])
    except:
        return
    default_site = smm._get_default_site()
    default_name = default_site["name"] if default_site else "لا يوجد"
    set_state(call.from_user.id, "adm_add_svc", app_id=app_id)
    edit(call,
        "<b>إضافة خدمة جديدة</b>\n\n"
        f"الموقع النشط حالياً: <b>{default_name}</b>\n\n"
        "أرسل: <code>SERVICE_ID|نقاط_لكل_1000</code>\n\n"
        "مثال: <code>1234|50</code>\n"
        "أو مع اسم مخصص: <code>1234|50|اسم_مخصص</code>\n\n"
        "<i>سيستخدم الموقع النشط تلقائياً ويجلب البيانات منه</i>",
        kb.back(f"adm_app_{app_id}"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_svc_"))
def cb_adm_view_svc(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        sid = int(call.data.split("_")[-1])
    except:
        return
    svc = db.get_service(sid)
    if not svc:
        bot.answer_callback_query(call.id, "غير موجودة")
        return
    nm = f"{svc['emoji']} {svc['name']}" if svc.get("emoji") else svc['name']
    site_id = svc["site_id"] if "site_id" in svc.keys() else None
    site_name = "—"
    if site_id:
        site = db.get_smm_site(site_id)
        if site:
            site_name = site["name"]
    edit(call,
        f"<b>{nm}</b>\n\n"
        f"API ID: <code>{svc['api_service_id']}</code>\n"
        f"الموقع: {site_name}\n"
        f"السعر لكل 1000: <b>{svc['points_per_1000']:,}</b> نقطة\n"
        f"الحدود: {svc['min_qty']:,} — {svc['max_qty']:,}\n"
        f"سعر الموقع: {svc['rate_per_1000']}$/1000",
        kb.admin_svc_view(sid, svc["app_id"]))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_edit_app_"))
def cb_adm_edit_app(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        app_id = int(call.data.split("_")[-1])
    except:
        return
    set_state(call.from_user.id, "adm_edit_app", app_id=app_id)
    edit(call,
         "<b>تعديل اسم القسم</b>\n\nأرسل الاسم الجديد للقسم:",
         kb.back(f"adm_app_{app_id}"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_edit_svc_"))
def cb_adm_edit_svc(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        sid = int(call.data.split("_")[-1])
    except:
        return
    svc = db.get_service(sid)
    if not svc:
        bot.answer_callback_query(call.id, "الخدمة غير موجودة")
        return
    set_state(call.from_user.id, "adm_edit_svc", svc_id=sid, app_id=svc["app_id"])
    edit(call,
         "<b>تعديل اسم الخدمة</b>\n\nأرسل الاسم الجديد للخدمة:",
         kb.back(f"adm_svc_{sid}"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_del_svc_"))
def cb_adm_del_svc(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        sid = int(call.data.split("_")[-1])
    except:
        return
    svc = db.get_service(sid)
    app_id = svc["app_id"] if svc else None
    db.delete_service(sid)
    bot.answer_callback_query(call.id, "تم الحذف")
    if app_id:
        call.data = f"adm_app_{app_id}"
        cb_adm_view_app(call)
    else:
        cb_adm_apps(call)


# ─── الإحصائيات ──────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_stats")
def cb_adm_stats(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    total_u = db.get_users_count()
    total_o, today_o, rev, trev, tpts = db.get_orders_stats()
    ref_c = db.get_referral_log_count()
    sites = db.get_smm_sites(only_active=True)
    balances_txt = ""
    for s in sites:
        bal = smm.get_balance(s["id"])
        balances_txt += f"\n  {s['name']}: <b>{bal:.2f}$</b>"
    edit(call,
        f"<b>الإحصائيات</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"المستخدمون: <b>{total_u}</b>\n"
        f"الطلبات: <b>{total_o}</b>  (اليوم: {today_o})\n"
        f"نقاط مستخدمة: <b>{tpts:,}</b>\n"
        f"الأرباح: <b>{rev:.2f}$</b>  (اليوم: {trev:.2f}$)\n"
        f"الإحالات: <b>{ref_c}</b>\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"أرصدة المواقع:{balances_txt if balances_txt else ' لا توجد مواقع'}\n"
        f"<b>━━━━━━━━━━━━━━━</b>",
        kb.back("adm_back"))


# ─── المستخدمون ──────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_users")
def cb_adm_users(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    edit(call, f"<b>إدارة المستخدمين</b>\n\nالإجمالي: <b>{db.get_users_count()}</b>",
         kb.admin_users_kb())


@bot.callback_query_handler(func=lambda c: c.data == "adm_search_user")
def cb_adm_search(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_search_user")
    edit(call, "أرسل ID المستخدم:", kb.back("adm_users"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_ban_") or c.data.startswith("adm_unban_"))
def cb_adm_ban(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    parts = call.data.split("_")
    action = parts[1]
    uid = int(parts[2])
    db.update_user(uid, is_banned=1 if action == "ban" else 0)
    action_ar = "تم الحظر" if action == "ban" else "تم فك الحظر"
    bot.answer_callback_query(call.id, action_ar)
    # اشعار الأدمنية عند الحظر
    if action == "ban":
        u = db.get_user(uid)
        if u:
            threading.Thread(
                target=_notify_admin_ban,
                args=(uid, u["full_name"], u.get("username",""), call.from_user.id),
                daemon=True
            ).start()
        # اشعار المستخدم نفسه
        try:
            bot.send_message(uid, "<b>تم حظرك من استخدام البوت.</b>\n\nللتواصل: " + db.get_config("support_username", "@support"), parse_mode="HTML")
        except:
            pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_add_pts_") or c.data.startswith("adm_sub_pts_"))
def cb_adm_pts_action(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    parts = call.data.split("_")
    action = parts[1]  # add or sub
    uid = int(parts[3])
    set_state(call.from_user.id, f"adm_{action}_points", target_id=uid)
    edit(call, f"أرسل عدد النقاط ({'إضافة' if action == 'add' else 'خصم'}) للمستخدم <code>{uid}</code>:",
         kb.back("adm_back"))


# ─── إذاعة ───────────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_broadcast")
def cb_adm_broadcast(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    total = db.get_users_count()
    edit(call,
        f"<b>📣 إذاعة جماعية</b>\n\n"
        f"إجمالي المستخدمين: <b>{total:,}</b>\n\n"
        f"اختر الفئة المستهدفة:",
        mk(
            [_btn("👥 الكل", "adm_bc_target_all", color="green")],
            [_btn("😴 اللي ما طلبوش من 7 أيام", "adm_bc_target_inactive", color="blue")],
            [_btn("💸 رصيدهم أقل من 50 نقطة", "adm_bc_target_low", color="blue")],
            [_btn(" رجوع", "adm_back", color="blue")],
        ))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_bc_target_"))
def cb_adm_bc_target(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    target_type = call.data.replace("adm_bc_target_", "")
    labels = {
        "all":      "الكل",
        "inactive": "اللي ما طلبوش من 7 أيام",
        "low":      "رصيدهم أقل من 50 نقطة",
    }
    set_state(call.from_user.id, "adm_broadcast", bc_target=target_type)
    edit(call,
        f"<b>📣 إذاعة — {labels.get(target_type, target_type)}</b>\n\n"
        f"أرسل الرسالة الآن (نص / صورة / فيديو):",
        mk([_btn(" رجوع", "adm_broadcast", color="blue")]))


# ─── شحن نقاط ────────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_topup")
def cb_adm_topup(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_topup_id")
    edit(call, "أرسل ID المستخدم:", kb.back("adm_back"))


# ─── قنوات إجبارية ───────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_mandatory")
def cb_adm_mandatory(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    channels = db.get_mandatory_channels()
    txt = f"<b>قنوات الاشتراك الإجباري</b>\n\nعدد: <b>{len(channels)}</b>\n"
    rows = []
    for ch in channels:
        t = ch.get("target_members", 0)
        cm = ch.get("current_members", 0)
        lbl = ch['channel_name']
        if t > 0:
            lbl += f"  ({cm}/{t})"
        emo_set = "✅" if db.get_btn_emoji(f"mand_ch_{ch['channel_id']}") else "▫️"
        rows.append([
            _btn(f"🗑️ حذف  {lbl}", f"adm_del_mand_{ch['channel_id']}", color="red"),
            _btn(f"🎨{emo_set}", f"adm_btn_emo_e:mand_ch_{ch['channel_id']}", color="green"),
        ])
    rows.append([_btn("➕ إضافة قناة", "adm_add_mand", color="green")])
    rows.append([_btn(" رجوع", "adm_back")])
    edit(call, txt, mk(*rows))


@bot.callback_query_handler(func=lambda c: c.data == "adm_add_mand")
def cb_adm_add_mand(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_mand_step1")
    edit(call,
        "<b>إضافة قناة إجبارية — الخطوة 1/4</b>\n\n"
        "أرسل معرف القناة:\n"
        "مثال: <code>@mychannel</code> أو <code>-1001234567890</code>\n\n"
        "<i>يجب أن يكون البوت أدمن في القناة</i>",
        kb.back("adm_mandatory"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_del_mand_"))
def cb_adm_del_mand(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    ch_id = call.data.replace("adm_del_mand_", "")
    db.remove_mandatory_channel(ch_id)
    bot.answer_callback_query(call.id, "تم الحذف")
    cb_adm_mandatory(call)


# ─── قنوات النقاط ────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_points_ch")
def cb_adm_pts_ch(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    channels = db.get_points_channels()
    rows = []
    for ch in channels:
        emo_set = "✅" if db.get_btn_emoji(f"pts_ch_{ch['channel_id']}") else "▫️"
        rows.append([
            _btn(f"🗑️ حذف  {ch['channel_name']} (+{ch['points_reward']})",
                 f"adm_del_ptch_{ch['channel_id']}"),
            _btn(f"🎨{emo_set}", f"adm_btn_emo_e:pts_ch_{ch['channel_id']}", color="green"),
        ])
    rows.append([_btn("➕ إضافة قناة نقاط", "adm_add_ptch", color="green")])
    rows.append([_btn(" رجوع", "adm_back")])
    edit(call, f"<b>قنوات النقاط</b>\n\nعدد: <b>{len(channels)}</b>", mk(*rows))


@bot.callback_query_handler(func=lambda c: c.data == "adm_add_ptch")
def cb_adm_add_ptch(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_add_ptch")
    edit(call,
        "<b>إضافة قناة نقاط</b>\n\n"
        "<code>channel_id|الاسم|https://t.me/channel|النقاط</code>\n\n"
        "مثال: <code>@mychannel|قناتي|https://t.me/mychannel|50</code>",
        kb.back("adm_points_ch"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_del_ptch_"))
def cb_adm_del_ptch(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    ch_id = call.data.replace("adm_del_ptch_", "")
    db.remove_points_channel(ch_id)
    bot.answer_callback_query(call.id, "تم الحذف")
    cb_adm_pts_ch(call)


# ─── إعدادات الخدمة ──────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_service_cfg")
def cb_adm_service_cfg(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    rows = [
        [_btn("🔧 تغيير Service ID", "adm_set_svc_id")],
        [_btn("💎 السعر لكل 1000 (نقاط)", "adm_set_p1k")],
        [_btn("📉 الحد الأدنى للكمية", "adm_set_svc_min")],
        [_btn("📈 الحد الأقصى للكمية", "adm_set_svc_max")],
        [_btn(" رجوع", "adm_back")],
    ]
    edit(call,
        f"<b>إعدادات خدمة التمويل</b>\n\n"
        f"Service ID: <code>{db.get_config('service_id', '—')}</code>\n"
        f"السعر/1000: <b>{db.get_config('points_per_1000', '10')}</b> نقطة\n"
        f"الحد الأدنى: {db.get_config('service_min', '100')}\n"
        f"الحد الأقصى: {db.get_config('service_max', '100000')}",
        mk(*rows))


@bot.callback_query_handler(func=lambda c: c.data == "adm_menu_labels")
def cb_adm_menu_labels(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    rows = [
        [_btn("🎯 الخدمات", "adm_set_menu_services")],
        [_btn("💳 شحن مباشر", "adm_set_menu_fund")],
        [_btn("🎁 تجميع نقاط", "adm_set_menu_collect")],
        [_btn("📊 اداره الحساب", "adm_set_menu_account")],
        [_btn("🔑 استخدام كود", "adm_set_menu_use_code")],
        [_btn("🌐 تحويل نقاط", "adm_set_menu_transfer")],
        [_btn("🔎 متابعه طلب", "adm_set_menu_track_order")],
        [_btn("📦 جميع طلباتي", "adm_set_menu_my_orders")],
        [_btn("🤖 قنوات البوت", "adm_set_menu_channels")],
        [_btn("الدعم الفني", "adm_set_menu_updates")],
        [_btn("🛍️ متجر البوت", "adm_set_menu_store")],
        [_btn("📜 الشروط", "adm_set_menu_terms")],
        [_btn(" رجوع", "adm_bot_settings", color="blue")],
    ]
    edit(call,
        "<b>تعديل عناوين القائمة الرئيسية</b>\n\n" \
        "اضغط على الزر لتغيير النص.",
        mk(*rows))


# ─── إعدادات النقاط ──────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_pts_settings")
def cb_adm_pts_settings(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    rows = [
        [_btn("🌅 نقاط الهدية اليومية", "adm_set_daily_pts")],
        [_btn("🗓️ نقاط الهدية الأسبوعية", "adm_set_weekly_pts")],
        [_btn("🔗 نقاط الإحالة", "adm_set_ref_pts")],
        [_btn("👋 نقاط الترحيب", "adm_set_welcome_pts")],
        [_btn("⏱️ ساعات الانتظار للعجلة", "adm_set_wheel_hrs")],
        [_btn("🔒 حد الخدمات المجانية يومياً", "adm_set_free_limit")],
        [_btn("💳 معلومات شحن النقاط", "adm_set_points_charge_info")],
        [_btn("🤝 معلومات شحن الوكيل", "adm_set_charge_agent")],
        [_btn("👤 يوزر الوكيل", "adm_set_charge_agent_username")],
        [_btn("◀️ رجوع", "adm_back")],
    ]
    edit(call,
        f"<b>إعدادات النقاط</b>\n\n"
        f"الهدية اليومية: <b>{db.get_config('daily_gift_points', '5')}</b>\n"
        f"الهدية الأسبوعية: <b>{db.get_config('weekly_gift_points', '50')}</b>\n"
        f"نقاط الإحالة: <b>{db.get_config('referral_points', '50')}</b>\n"
        f"نقاط الترحيب: <b>{db.get_config('welcome_points', '10')}</b>\n"
        f"انتظار العجلة: <b>{db.get_config('wheel_cooldown_hrs', '6')}</b> ساعة\n"
        f"حد الخدمات المجانية يومياً: <b>{db.get_config('free_services_daily_limit', '1')}</b> مرة\n"
        f"معلومات شحن النقاط: {db.get_config('points_charge_info', 'لشحن النقاط تواصل مع الدعم')}",
        mk(*rows))


# ─── إعدادات البوت ───────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_bot_settings")
def cb_adm_bot_settings(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    rows = [
        [_btn("✏️ تغيير اسم البوت", "adm_set_bot_name", color="green")],
        [_btn("📡 قناة التحديثات", "adm_set_updates_ch"),
         _btn("🛟 يوزر الدعم", "adm_set_support")],
        [_btn("⚡ إيقاف/تشغيل البوت", "adm_toggle_bot")],
        [_btn("📱 بيانات فودافون كاش", "adm_set_charge_vodafone"),
         _btn("⭐ نقاط لكل نجمة",     "adm_set_pts_per_star")],
        [_btn("💎 عنوان USDT", "adm_set_charge_usdt", color="blue")],
        [_btn("✏️ تعديل أسماء القائمة", "adm_menu_labels", color="blue")],
        [_btn("📜 تعديل الشروط", "adm_set_terms", color="blue")],
        [_btn(
            f"🤖 التنفيذ: {'تلقائي ✅' if db.get_config('auto_approve_orders','0')=='1' else 'يدوي ⏳'}",
            "adm_toggle_auto_approve",
            color="green" if db.get_config("auto_approve_orders","0")=="1" else "red"
        )],
        [_btn(" رجوع", "adm_back")],
    ]
    edit(call,
        f"<b>إعدادات البوت</b>\n\n"
        f"اسم البوت: <b>{get_bot_name()}</b>\n"
        f"الحالة: {'✅ فعّال' if db.get_config('bot_active', '1') == '1' else '❌ متوقف'}\n"
        f"فودافون كاش: {db.get_config('charge_vodafone_info', 'فودافون كاش: 0123456789')}\n"
        f"نجوم: {db.get_config('charge_stars_info', 'نجوم: تواصل مع @support')}\n"
        f"USDT: {db.get_config('charge_usdt_address', 'غير محدد')}\n",
        mk(*rows))


@bot.callback_query_handler(func=lambda c: c.data == "adm_toggle_bot")
def cb_toggle_bot(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cur = db.get_config("bot_active", "1")
    db.set_config("bot_active", "0" if cur == "1" else "1")
    bot.answer_callback_query(call.id, f"البوت {'متوقف' if cur == '1' else 'فعّال'} الآن")
    cb_adm_bot_settings(call)


@bot.callback_query_handler(func=lambda c: c.data == "adm_set_bot_name")
def cb_adm_set_bot_name(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_set_bot_name")
    edit(call,
        f"<b>✏️ تغيير اسم البوت</b>\n\n"
        f"الاسم الحالي: <b>{get_bot_name()}</b>\n\n"
        f"أرسل الاسم الجديد:",
        kb.back("adm_bot_settings"))


@bot.callback_query_handler(func=lambda c: c.data == "adm_toggle_auto_approve")
def cb_toggle_auto_approve(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cur = db.get_config("auto_approve_orders", "0")
    new = "1" if cur == "0" else "0"
    db.set_config("auto_approve_orders", new)
    status = "تلقائي ✅" if new == "1" else "يدوي ⏳"
    bot.answer_callback_query(call.id, f"وضع التنفيذ: {status}", show_alert=True)
    cb_adm_bot_settings(call)


@bot.callback_query_handler(func=lambda c: c.data == "adm_set_terms")
def cb_adm_set_terms(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_set_terms")
    edit(call,
        "<b>📜 تعديل الشروط والأحكام</b>\n\n"
        "أرسل نص الشروط الجديد (يدعم HTML):",
        kb.back("adm_bot_settings"))


# ─── عجلة الحظ (أدمن) ────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_wheel")
def cb_adm_wheel(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    prizes = db.get_wheel_prizes(only_active=False)
    total_w = sum(float(p["weight"]) for p in prizes if p["is_active"])
    txt = (f"<b>إدارة عجلة الحظ</b>\n\n"
           f"عدد الجوائز: <b>{len(prizes)}</b>  |  "
           f"مجموع الأوزان: <b>{total_w:g}</b>\n\n"
           f"<b>━━━━━━━━━━━━━━━</b>\n")
    for p in prizes:
        st = "✅" if p["is_active"] else "❌"
        ch = (float(p["weight"]) / total_w * 100) if (p["is_active"] and total_w) else 0
        lbl = p.get("label") or ""
        em = p.get("emoji") or ""
        txt += f"  {st} {em} {p['points']} نقطة {lbl}  —  {ch:.1f}%\n"
    edit(call, txt, kb.admin_wheel(prizes))


@bot.callback_query_handler(func=lambda c: c.data == "adm_wheel_add")
def cb_adm_wheel_add(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_wheel_add")
    edit(call,
        "<b>إضافة جائزة للعجلة</b>\n\n"
        "<code>النقاط|الوزن|الإيموجي|التسمية</code>\n\n"
        "مثال: <code>100|5|🔵|جائزة رائعة</code>\n\n"
        "<i>الوزن = الاحتمالية. جوائز أكبر = وزن أقل.</i>",
        kb.back("adm_wheel"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_wheel_tog_"))
def cb_wheel_toggle(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    db.toggle_wheel_prize(int(call.data.split("_")[-1]))
    bot.answer_callback_query(call.id, "تم التبديل")
    cb_adm_wheel(call)


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_wheel_del_"))
def cb_wheel_del(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    db.delete_wheel_prize(int(call.data.split("_")[-1]))
    bot.answer_callback_query(call.id, "تم الحذف")
    cb_adm_wheel(call)


# ─── الخدمات المجانية (أدمن) ─────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_free_svcs")
def cb_adm_free_svcs(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    svcs = db.get_free_services(only_active=False)
    edit(call, f"<b>الخدمات المجانية</b>\n\nعدد: <b>{len(svcs)}</b>", kb.admin_free_svcs(svcs))


@bot.callback_query_handler(func=lambda c: c.data == "adm_add_free_svc")
def cb_adm_add_free_svc(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    sites = db.get_smm_sites(only_active=True)
    sites_txt = "\n".join(f"  • ID={s['id']}: {s['name']}" for s in sites) or "  لا توجد مواقع"
    set_state(call.from_user.id, "adm_add_free_svc")
    edit(call,
        "<b>إضافة خدمة مجانية</b>\n\n"
        "المواقع:\n" + sites_txt + "\n\n"
        "أرسل:\n<code>الاسم|SERVICE_ID|حد_يومي|حد_أدنى|حد_أقصى|SITE_ID|الوصف</code>\n\n"
        "مثال: <code>متابعين مجانية|1234|3|100|500|1|خدمة مجانية</code>",
        kb.back("adm_free_svcs"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_free_svc_"))
def cb_adm_view_free(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        sid = int(call.data.split("_")[-1])
    except:
        return
    svc = db.get_free_service(sid)
    if not svc:
        bot.answer_callback_query(call.id, "غير موجودة")
        return
    edit(call,
        f"<b>{svc['name']}</b>\n\n"
        f"API ID: <code>{svc['api_service_id']}</code>\n"
        f"الحد اليومي: <b>{svc['daily_limit']}</b> استخدام\n"
        f"الحدود: {svc['min_qty']:,} — {svc['max_qty']:,}\n"
        f"الوصف: {svc['description'] or '—'}",
        kb.admin_free_svc_view(sid))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_del_free_"))
def cb_adm_del_free(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    db.delete_free_service(int(call.data.split("_")[-1]))
    bot.answer_callback_query(call.id, "تم الحذف")
    cb_adm_free_svcs(call)


# ─── أكواد الدعوة ────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_invite_links")
def cb_adm_invites(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    links = db.get_invites()
    edit(call, f"<b>أكواد الدعوة</b>\n\nعدد: <b>{len(links)}</b>", kb.admin_invite_links(links))


@bot.callback_query_handler(func=lambda c: c.data == "adm_create_invite")
def cb_adm_create_invite(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_create_invite")
    edit(call,
        "<b>إنشاء كود دعوة</b>\n\n"
        "<code>الكود|النقاط|الحد_الأقصى</code>\n\n"
        "مثال: <code>SPECIAL2024|100|50</code>\n"
        "<i>الحد = 0 يعني بلا حد</i>",
        kb.back("adm_invite_links"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_del_invite_"))
def cb_adm_del_invite(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    code = call.data.replace("adm_del_invite_", "")
    db.delete_invite(code)
    bot.answer_callback_query(call.id, "تم الحذف")
    cb_adm_invites(call)


# ─── إدارة الأدمنية ──────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_admins")
def cb_adm_admins(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    admins = db.get_extra_admins()
    main_ids = ", ".join(str(i) for i in config.ADMIN_IDS)
    edit(call,
        f"<b>إدارة الأدمنية</b>\n\n"
        f"الأدمن الرئيسيون: <code>{main_ids}</code>\n"
        f"أدمنية إضافية: <b>{len(admins)}</b>",
        kb.admin_admins_kb(admins))


@bot.callback_query_handler(func=lambda c: c.data == "adm_add_admin")
def cb_adm_add_admin(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_add_admin")
    edit(call, "أرسل ID المستخدم المراد رفعه أدمن:", kb.back("adm_admins"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_rem_admin_"))
def cb_rem_admin(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    uid = int(call.data.split("_")[-1])
    if uid in config.ADMIN_IDS:
        bot.answer_callback_query(call.id, "لا يمكن إزالة الأدمن الرئيسي!", show_alert=True)
        return
    db.remove_extra_admin(uid)
    bot.answer_callback_query(call.id, "تم الإزالة")
    cb_adm_admins(call)


# ── مُعالجات الإعدادات بالزر ──────────────────────────────────
_cfg_btn_map = {
    "adm_set_updates_ch":  ("updates_channel",      "adm_bot_settings"),
    "adm_set_support":     ("support_username",     "adm_bot_settings"),
    "adm_set_points_charge_info": ("points_charge_info", "adm_pts_settings"),
    "adm_set_charge_vodafone":    ("charge_vodafone_info", "adm_pts_settings"),
    "adm_set_charge_usdt":        ("charge_usdt_address",  "adm_pts_settings"),
    "adm_set_charge_usdt":        ("charge_usdt_address",  "adm_pts_settings"),
    "adm_set_charge_agent":          ("charge_agent_info",     "adm_pts_settings"),
    "adm_set_charge_agent_username": ("charge_agent_username", "adm_pts_settings"),
    "adm_set_pts_per_star":       ("pts_per_star",         "adm_pts_settings"),
    "adm_set_daily_pts":   ("daily_gift_points",    "adm_pts_settings"),
    "adm_set_weekly_pts":  ("weekly_gift_points",   "adm_pts_settings"),
    "adm_set_ref_pts":     ("referral_points",      "adm_pts_settings"),
    "adm_set_welcome_pts": ("welcome_points",       "adm_pts_settings"),
    "adm_set_wheel_hrs":   ("wheel_cooldown_hrs",   "adm_pts_settings"),
    "adm_set_free_limit":  ("free_services_daily_limit", "adm_pts_settings"),
    "adm_set_svc_id":      ("service_id",           "adm_service_cfg"),
    "adm_set_p1k":         ("points_per_1000",      "adm_service_cfg"),
    "adm_set_svc_min":     ("service_min",          "adm_service_cfg"),
    "adm_set_svc_max":     ("service_max",          "adm_service_cfg"),
    "adm_set_menu_services": ("menu_services_label", "adm_menu_labels"),
    "adm_set_menu_fund":     ("menu_fund_label", "adm_menu_labels"),
    "adm_set_menu_collect":  ("menu_collect_points_label", "adm_menu_labels"),
    "adm_set_menu_account":  ("menu_account_label", "adm_menu_labels"),
    "adm_set_menu_use_code": ("menu_use_code_label", "adm_menu_labels"),
    "adm_set_menu_transfer": ("menu_transfer_label", "adm_menu_labels"),
    "adm_set_menu_track_order": ("menu_track_order_label", "adm_menu_labels"),
    "adm_set_menu_my_orders": ("menu_my_orders_label", "adm_menu_labels"),
    "adm_set_menu_channels": ("menu_channels_label", "adm_menu_labels"),
    "adm_set_menu_updates":  ("menu_updates_label", "adm_menu_labels"),
    "adm_set_menu_store":    ("menu_store_label", "adm_menu_labels"),
    "adm_set_menu_terms":    ("menu_terms_label", "adm_menu_labels"),
}
_cfg_labels = {
    "adm_set_updates_ch":  "رابط قناة التحديثات",
    "adm_set_support":     "يوزر الدعم",
    "adm_set_points_charge_info": "معلومات شحن النقاط",
    "adm_set_charge_vodafone": "بيانات فودافون كاش",
    "adm_set_charge_agent":            "معلومات شحن الوكيل",
    "adm_set_charge_agent_username":   "يوزر الوكيل",
    "adm_set_charge_stars":    "بيانات النجوم",
    "adm_set_daily_pts":   "نقاط الهدية اليومية",
    "adm_set_weekly_pts":  "نقاط الهدية الأسبوعية",
    "adm_set_ref_pts":     "نقاط الإحالة",
    "adm_set_welcome_pts": "نقاط الترحيب",
    "adm_set_wheel_hrs":   "ساعات انتظار العجلة",
    "adm_set_free_limit":  "حد الخدمات المجانية يومياً",
    "adm_set_svc_id":      "Service ID",
    "adm_set_p1k":         "السعر لكل 1000 (نقاط)",
    "adm_set_svc_min":     "الحد الأدنى للكمية",
    "adm_set_svc_max":     "الحد الأقصى للكمية",
    "adm_set_menu_services": "عنوان زر الخدمات",
    "adm_set_menu_fund":     "عنوان زر شحن مباشر",
    "adm_set_menu_collect":  "عنوان زر تجميع نقاط",
    "adm_set_menu_account":  "عنوان زر اداره الحساب",
    "adm_set_menu_use_code": "عنوان زر استخدام كود",
    "adm_set_menu_transfer": "عنوان زر تحويل نقاط",
    "adm_set_menu_track_order": "عنوان زر متابعة طلب",
    "adm_set_menu_my_orders": "عنوان زر جميع طلباتي",
    "adm_set_menu_channels": "عنوان زر قنوات البوت",
    "adm_set_menu_updates":  "عنوان زر قناه الاثبتات",
    "adm_set_menu_store":    "عنوان زر متجر البوت",
    "adm_set_menu_terms":    "عنوان زر الشروط",
}


def _make_cfg_handler(ev):
    @bot.callback_query_handler(func=lambda c, e=ev: c.data == e)
    def _h(call: CallbackQuery, _ev=ev):
        if not is_admin(call.from_user.id):
            return
        set_state(call.from_user.id, _ev)
        lbl = _cfg_labels.get(_ev, "الإعداد")
        edit(call, f"أرسل القيمة الجديدة لـ <b>{lbl}</b>:", kb.back("adm_back"))


for _ev in _cfg_btn_map:
    _make_cfg_handler(_ev)


# ══════════════════════════════════════════════════════════════════
#   13. معالج الرسائل النصية (Router)
# ══════════════════════════════════════════════════════════════════
MALL_STATES = {"mall_svc_link", "mall_svc_qty"}

@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") not in MALL_STATES, content_types=["text", "photo", "video", "document"])
def msg_router(msg: Message):
    uid = msg.from_user.id
    state = get_state(uid)
    s = state.get("state")
    d = state.get("data", {})



    # ─── المستخدم: كود دعوة ──────────────────────────────────
    if s == "waiting_invite_code":
        code = (msg.text or "").strip().upper()
        ok, pts, err = db.claim_invite(uid, code)
        if ok:
            send(msg.chat.id, f"<b>✅ تم تفعيل الكود!</b>\n\nحصلت على <b>{pts}</b> نقطة!", kb.back())
            # ── إشعار الأدمن ──
            try:
                uname = f"@{msg.from_user.username}" if msg.from_user.username else "—"
                notif_text = (
                    f"<b>🎁 مستخدم استخدم كود هدية!</b>\n\n"
                    f"<b>الكود:</b> <code>{code}</code>\n"
                    f"<b>النقاط المُمنوحة:</b> {pts:,}\n"
                    f"<b>━━━━━━━━━━━━━━━</b>\n"
                    f"<b>الاسم:</b> {msg.from_user.full_name}\n"
                    f"<b>ID:</b> <code>{uid}</code>\n"
                    f"<b>اليوزر:</b> {uname}\n"
                    f"<b>الوقت:</b> {datetime.now().strftime('%d-%m-%Y %H:%M')}"
                )
                all_admins = list(config.ADMIN_IDS) + [a["tg_id"] for a in db.get_extra_admins()]
                for aid in all_admins:
                    try:
                        bot.send_message(aid, notif_text, parse_mode="HTML")
                    except:
                        pass
            except:
                pass
        else:
            send(msg.chat.id, f"<b>❌ خطأ:</b> {err}", kb.back())
        clear_state(uid)
        return

    if not is_admin(uid):
        return

    # ═══════════════ الأدمن ══════════════════════════════════

    if s == "adm_btn_emo_input":
        target_cb = d.get("target_cb")
        raw = (msg.text or "").strip()
        if raw.lower() in ("cancel", "إلغاء", "الغاء", "/cancel"):
            clear_state(uid)
            send(msg.chat.id, "✅ تم الإلغاء.", kb.back("adm_btn_emojis"))
            return
        if not target_cb:
            clear_state(uid)
            send(msg.chat.id, "❌ خطأ داخلي.", kb.back("adm_btn_emojis"))
            return
        # Strip non-digits (allow paste of "5355216849606838154")
        digits = "".join(ch for ch in raw if ch.isdigit())
        if not digits:
            send(msg.chat.id,
                 "❌ ID غير صحيح. لازم يكون أرقام فقط.\n"
                 "أرسل الـ ID مرة تانية، أو <code>إلغاء</code> للخروج.")
            return
        db.set_btn_emoji(target_cb, digits)
        _invalidate_btn_emoji_cache()
        clear_state(uid)
        label = _label_for_cb(target_cb)
        send(msg.chat.id,
             f"✅ تم ضبط الإيموجي للزر <b>{label}</b>\n"
             f"ID: <code>{digits}</code>",
             kb.admin_btn_emoji_edit(target_cb,
                                     back_cb="adm_btn_emo_groups"))
        return

    if s == "adm_edit_app":
        try:
            app_id = d.get("app_id")
            new_name = (msg.text or "").strip()
            if not new_name:
                raise ValueError("الاسم فارغ")
            db.update_app(app_id, name=new_name)
            app = db.get_app(app_id)
            send(msg.chat.id,
                 f"✅ تم تحديث اسم القسم إلى: {new_name}",
                 kb.admin_app_view(app_id, db.get_app_services(app_id, only_active=False)))
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}")
        clear_state(uid)
        return

    if s == "adm_edit_svc":
        try:
            sid = d.get("svc_id")
            new_name = (msg.text or "").strip()
            if not new_name:
                raise ValueError("الاسم فارغ")
            db.update_service(sid, name=new_name)
            svc = db.get_service(sid)
            send(msg.chat.id,
                 f"✅ تم تحديث اسم الخدمة إلى: {new_name}",
                 kb.admin_svc_view(sid, svc["app_id"]))
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}")
        clear_state(uid)
        return

    if s == "adm_mall_add_app":
        try:
            parts = (msg.text or "").strip().split("|")
            name = parts[0].strip()
            emoji = parts[1].strip() if len(parts) > 1 else "🏪"
            if not name:
                raise ValueError("الاسم فارغ")
            db.add_mall_app(name, emoji)
            send(msg.chat.id, f"✅ تم إضافة قسم VIP: {emoji} {name}",
                 kb.admin_mall_apps_keyboard(db.get_mall_apps(only_active=False)))
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}\nالشكل: <code>الاسم|الإيموجي</code>")
        clear_state(uid)
        return

    if s == "adm_mall_add_svc":
        try:
            parts = [p.strip() for p in (msg.text or "").strip().split("|")]
            if len(parts) < 2:
                raise ValueError("لازم: SERVICE_ID|نقاط_لكل_1000")
            api_id = str(parts[0]).strip()
            pts_1k = int(parts[1])
            # ✅ تحقق من الـ api_id
            if not api_id.strip().lstrip("-").isdigit():
                send(msg.chat.id,
                    f"❌ <b>Service ID غير صحيح:</b> <code>{api_id}</code>\n"
                    f"لازم يكون رقم فقط.")
                clear_state(uid)
                return
            custom_name = parts[2] if len(parts) > 2 else None
            # استخدم الموقع المختار من الأدمن، لو مش موجود خد الافتراضي
            site_id = d.get("site_id")
            if site_id:
                site = db.get_smm_site(site_id)
                site_name = site["name"] if site else "—"
            else:
                default_site = smm._get_default_site()
                site_id = default_site["id"] if default_site else None
                site_name = default_site["name"] if default_site else "—"
            send(msg.chat.id, f"⏳ جارٍ جلب بيانات الخدمة من {site_name}...")
            info = smm.get_service_info(api_id, site_id)
            if not info:
                name = custom_name or f"خدمة {api_id}"
                mn, mx, rate = 100, 100000, 0.5
            else:
                name = custom_name or info.get("name", f"خدمة {api_id}")
                try:
                    mn = int(info.get("min", 100))
                except:
                    mn = 100
                try:
                    mx = int(info.get("max", 100000))
                except:
                    mx = 100000
                try:
                    rate = float(info.get("rate", 0.5))
                except:
                    rate = 0.5
            app_id = d["app_id"]
            db.add_mall_service(app_id, name, "", api_id, pts_1k, mn, mx, rate, site_id)
            send(msg.chat.id,
                f"<b>✅ تمت إضافة الخدمة لخدمات VIP!</b>\n\n"
                f"<b>{name}</b>\n"
                f"API: <code>{api_id}</code>\n"
                f"الموقع: 🌐 {site_name}\n"
                f"السعر: <b>{pts_1k:,}</b> نقطة / 1000\n"
                f"الحدود: {mn:,} — {mx:,}",
                kb.admin_mall_app_view(app_id, db.get_mall_services(app_id, only_active=False)))
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}\n\n<code>SERVICE_ID|نقاط_لكل_1000</code>")
        clear_state(uid)
        return

    if s == "adm_add_app":
        try:
            parts = (msg.text or "").strip().split("|")
            name = parts[0].strip()
            emoji = parts[1].strip() if len(parts) > 1 else "📱"
            if not name:
                raise ValueError("الاسم فارغ")
            db.add_app(name, emoji)
            send(msg.chat.id, f"✅ تم إضافة القسم: {emoji} {name}",
                 kb.admin_apps_keyboard(db.get_apps(only_active=False)))
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}\nالشكل: <code>الاسم|الإيموجي</code>")
        clear_state(uid)
        return

    if s == "adm_add_svc":
        try:
            parts = [p.strip() for p in (msg.text or "").strip().split("|")]
            if len(parts) < 2:
                raise ValueError("لازم: SERVICE_ID|نقاط_لكل_1000")
            api_id = str(parts[0]).strip()
            pts_1k = int(parts[1])
            # ✅ تحقق من صحة الـ api_service_id
            if not api_id or not api_id.strip().lstrip("-").isdigit():
                send(msg.chat.id,
                    f"❌ <b>Service ID غير صحيح!</b>\n\n"
                    f"المُدخل: <code>{api_id}</code>\n"
                    f"الـ Service ID لازم يكون رقم فقط (مثلاً: <code>1234</code>)\n\n"
                    f"شوف الأرقام الصحيحة من موقع SMM في قسم Services.")
                clear_state(uid)
                return
            custom_name = parts[2] if len(parts) > 2 else None
            # جلب الموقع النشط تلقائياً
            default_site = smm._get_default_site()
            site_id = default_site["id"] if default_site else None
            site_name = default_site["name"] if default_site else "—"
            send(msg.chat.id, f"⏳ جارٍ جلب بيانات الخدمة من {site_name} (ID: {api_id})...")
            info = smm.get_service_info(api_id, site_id)
            if not info:
                name = custom_name or f"خدمة {api_id}"
                mn, mx, rate = 100, 100000, 0.5
            else:
                name = custom_name or info.get("name", f"خدمة {api_id}")
                try:
                    mn = int(info.get("min", 100))
                except:
                    mn = 100
                try:
                    mx = int(info.get("max", 100000))
                except:
                    mx = 100000
                try:
                    rate = float(info.get("rate", 0.5))
                except:
                    rate = 0.5
            app_id = d["app_id"]
            db.add_service(app_id, name, "", api_id, pts_1k, mn, mx, rate, site_id)
            send(msg.chat.id,
                f"<b>✅ تمت إضافة الخدمة!</b>\n\n"
                f"<b>{name}</b>\n"
                f"API: <code>{api_id}</code>\n"
                f"الموقع: {site_name}\n"
                f"السعر: <b>{pts_1k:,}</b> نقطة / 1000\n"
                f"الحدود: {mn:,} — {mx:,}",
                kb.admin_app_view(app_id, db.get_app_services(app_id, only_active=False)))
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}\n\n<code>SERVICE_ID|نقاط_لكل_1000</code>")
        clear_state(uid)
        return

    if s == "adm_add_smm_site":
        try:
            parts = [p.strip() for p in (msg.text or "").strip().split("|")]
            if len(parts) < 3:
                raise ValueError("لازم: الاسم|API_URL|API_KEY")
            name = parts[0]
            api_url = parts[1]
            api_key = parts[2]
            if not api_url.startswith("http"):
                raise ValueError("الـ URL يجب أن يبدأ بـ http")
            sid = db.add_smm_site(name, api_url, api_key)
            # اختبار الاتصال
            bal = smm.get_balance(sid)
            send(msg.chat.id,
                f"<b>✅ تمت إضافة الموقع!</b>\n\n"
                f"الاسم: {name}\n"
                f"URL: {api_url}\n"
                f"الرصيد الحالي: <b>{bal:.2f}$</b>",
                kb.back("adm_smm_sites"))
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}\n<code>الاسم|API_URL|API_KEY</code>")
        clear_state(uid)
        return

    if s == "adm_add_orch":
        try:
            parts = [p.strip() for p in (msg.text or "").strip().split("|")]
            if len(parts) < 2:
                raise ValueError("لازم: channel_id|الاسم")
            ch_id = parts[0]
            name = parts[1]
            ok = db.add_order_channel(ch_id, name)
            if ok:
                # اختبار الإرسال
                try:
                    bot.send_message(ch_id, f"<b>✅ تم ربط قناة الطلبات بالبوت!</b>\n\nستظهر تفاصيل الطلبات هنا.", parse_mode="HTML")
                except Exception as test_e:
                    send(msg.chat.id, f"<b>⚠️ تمت الإضافة لكن فشل اختبار الإرسال!</b>\n\nتأكد أن البوت أدمن في القناة.\n\nخطأ: {test_e}")
                    clear_state(uid)
                    return
                send(msg.chat.id, f"<b>✅ تمت إضافة القناة!</b>\n{name}", kb.back("adm_order_channels"))
            else:
                send(msg.chat.id, "القناة موجودة مسبقاً!", kb.back("adm_order_channels"))
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}\n<code>channel_id|الاسم</code>")
        clear_state(uid)
        return

    if s == "adm_add_ulch":
        try:
            parts = [p.strip() for p in (msg.text or "").strip().split("|")]
            if len(parts) < 2:
                raise ValueError("لازم: channel_id|الاسم")
            ch_id = parts[0]
            name = parts[1]
            ok = db.add_users_log_channel(ch_id, name)
            if ok:
                try:
                    bot.send_message(ch_id,
                        "<b>✅ تم ربط قناة سجل المستخدمين بالبوت!</b>\n\n"
                        "ستظهر هنا: مستخدم جديد | حظر/فتح البوت | ضغطات الأزرار | دخول برابط إحالة",
                        parse_mode="HTML")
                except Exception as test_e:
                    send(msg.chat.id, f"<b>⚠️ تمت الإضافة لكن فشل اختبار الإرسال!</b>\n\nتأكد أن البوت أدمن في القناة.\n\nخطأ: {test_e}")
                    clear_state(uid)
                    return
                send(msg.chat.id, f"<b>✅ تمت إضافة القناة!</b>\n{name}", kb.back("adm_users_log_channels"))
            else:
                send(msg.chat.id, "القناة موجودة مسبقاً!", kb.back("adm_users_log_channels"))
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}\n<code>channel_id|الاسم</code>")
        clear_state(uid)
        return

    if s == "adm_db_import":
        # استيراد من ملف JSON
        if msg.document:
            try:
                file_info = bot.get_file(msg.document.file_id)
                downloaded = bot.download_file(file_info.file_path)
                json_str = downloaded.decode("utf-8")
                ok, result_msg = db.import_db_json(json_str)
                if ok:
                    _invalidate_btn_emoji_cache()  # تحديث cache الإيموجي فوراً
                send(msg.chat.id,
                    f"{'✅' if ok else '❌'} {result_msg}",
                    kb.back("adm_database"))
            except Exception as e:
                send(msg.chat.id, f"❌ خطأ في قراءة الملف: {e}", kb.back("adm_database"))
        elif msg.text:
            try:
                ok, result_msg = db.import_db_json(msg.text.strip())
                if ok:
                    _invalidate_btn_emoji_cache()  # تحديث cache الإيموجي فوراً
                send(msg.chat.id,
                    f"{'✅' if ok else '❌'} {result_msg}",
                    kb.back("adm_database"))
            except Exception as e:
                send(msg.chat.id, f"❌ خطأ: {e}", kb.back("adm_database"))
        else:
            send(msg.chat.id, "أرسل ملف JSON أو انسخ محتواه.", kb.back("adm_database"))
        clear_state(uid)
        return

    if s == "adm_wheel_add":
        try:
            parts = [p.strip() for p in (msg.text or "").strip().split("|")]
            if len(parts) < 2:
                raise ValueError("لازم: النقاط|الوزن")
            pts = int(parts[0])
            weight = float(parts[1])
            emoji = parts[2] if len(parts) > 2 else ""
            label = parts[3] if len(parts) > 3 else ""
            if pts <= 0 or weight <= 0:
                raise ValueError("القيم لازم أكبر من صفر")
            db.add_wheel_prize(pts, weight, emoji, label)
            send(msg.chat.id,
                f"✅ تمت الإضافة: <b>{pts:,}</b> نقطة | وزن {weight:g} {emoji} {label}",
                kb.back("adm_wheel"))
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}\n<code>النقاط|الوزن|الإيموجي|التسمية</code>")
        clear_state(uid)
        return

    if s == "adm_add_free_svc":
        try:
            parts = [p.strip() for p in (msg.text or "").strip().split("|")]
            if len(parts) < 5:
                raise ValueError("لازم 5 حقول على الأقل")
            name = parts[0]
            api_id = parts[1]
            daily = int(parts[2])
            mn = int(parts[3])
            mx = int(parts[4])
            site_id = int(parts[5]) if len(parts) > 5 else None
            desc = parts[6] if len(parts) > 6 else ""
            db.add_free_service(name, desc, api_id, daily, mn, mx, site_id)
            send(msg.chat.id, f"✅ تمت إضافة الخدمة المجانية: {name}",
                 kb.admin_free_svcs(db.get_free_services(only_active=False)))
        except Exception as e:
            send(msg.chat.id,
                 f"❌ خطأ: {e}\n<code>الاسم|API_ID|حد_يومي|حد_أدنى|حد_أقصى|SITE_ID|الوصف</code>")
        clear_state(uid)
        return

    if s == "adm_mand_step1":
        set_state(uid, "adm_mand_step2", channel_id=(msg.text or "").strip())
        send(msg.chat.id,
             f"المعرف: <code>{(msg.text or '').strip()}</code>\n\n<b>الخطوة 2:</b> أرسل اسم القناة:",
             kb.back("adm_mandatory"))
        return

    if s == "adm_mand_step2":
        set_state(uid, "adm_mand_step3", channel_id=d["channel_id"], name=(msg.text or "").strip())
        send(msg.chat.id,
            f"الاسم: {(msg.text or '').strip()}\n\n<b>الخطوة 3:</b> أرسل رابط القناة (https://t.me/...):",
            kb.back("adm_mandatory"))
        return

    if s == "adm_mand_step3":
        set_state(uid, "adm_mand_step4", channel_id=d["channel_id"],
                  name=d["name"], url=(msg.text or "").strip())
        send(msg.chat.id,
            f"<b>الخطوة 4:</b> أرسل عدد الأعضاء المطلوب\n"
            f"<i>(0 = بدون حد)</i>",
            kb.back("adm_mandatory"))
        return

    if s == "adm_mand_step4":
        try:
            target = int((msg.text or "").strip())
            ok = db.add_mandatory_channel(d["channel_id"], d["name"], d["url"], target)
            if ok:
                send(msg.chat.id,
                    f"<b>✅ تمت الإضافة!</b>\n{d['name']}\n"
                    f"الهدف: {'بدون حد' if target == 0 else f'{target:,} عضو'}",
                    kb.admin_main())
            else:
                send(msg.chat.id, "القناة موجودة مسبقاً!", kb.admin_main())
        except ValueError:
            send(msg.chat.id, "أرسل رقماً!")
            return
        clear_state(uid)
        return

    if s == "adm_add_ptch":
        try:
            parts = (msg.text or "").strip().split("|")
            if len(parts) < 4:
                raise ValueError("لازم 4 حقول")
            ok = db.add_points_channel(parts[0].strip(), parts[1].strip(),
                                       parts[2].strip(), int(parts[3].strip()))
            send(msg.chat.id, "✅ تمت الإضافة!" if ok else "موجودة مسبقاً!", kb.admin_main())
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}\n<code>channel_id|الاسم|https://t.me/ch|النقاط</code>")
        clear_state(uid)
        return

    if s == "adm_broadcast":
        bc_target = d.get("bc_target", "all")
        all_users = db.get_all_users()

        if bc_target == "inactive":
            # اللي ما عملوش طلب من 7 أيام
            from datetime import timedelta
            cutoff = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
            conn = db.get_conn()
            inactive_ids = set(
                r["user_id"] for r in conn.execute(
                    "SELECT DISTINCT user_id FROM orders WHERE created_at >= ?", (cutoff,)
                ).fetchall()
            )
            conn.close()
            users = [u for u in all_users if u["tg_id"] not in inactive_ids]
        elif bc_target == "low":
            low_thresh = int(db.get_config("low_points_alert", "50"))
            users = [u for u in all_users if u["points"] <= low_thresh]
        else:
            users = all_users

        ok_u = 0
        for u in users:
            try:
                bot.copy_message(u["tg_id"], msg.chat.id, msg.message_id)
                ok_u += 1
                time.sleep(0.04)
            except:
                pass

        channel_ids = set()
        for ch in db.get_order_channels():
            channel_ids.add(ch["channel_id"])
        for ch in db.get_points_channels():
            channel_ids.add(ch["channel_id"])
        for ch in db.get_mandatory_channels():
            channel_ids.add(ch["channel_id"])

        ok_ch = 0
        for ch_id in channel_ids:
            try:
                bot.copy_message(ch_id, msg.chat.id, msg.message_id)
                ok_ch += 1
                time.sleep(0.04)
            except:
                pass

        target_labels = {"all": "الكل", "inactive": "غير النشطين", "low": "رصيد منخفض"}
        send(msg.chat.id,
            f"<b>✅ تمت الإذاعة</b>\n\n"
            f"الفئة المستهدفة: <b>{target_labels.get(bc_target, bc_target)}</b>\n"
            f"تم الإرسال: <b>{ok_u}/{len(users)}</b> مستخدم\n"
            f"القنوات: <b>{ok_ch}/{len(channel_ids)}</b>",
            kb.admin_main())
        clear_state(uid)
        return

    if s == "adm_set_base_orders":
        try:
            num = int((msg.text or "").strip().replace(",", ""))
            if num < 0:
                raise ValueError
            db.set_config("base_orders_count", str(num))
            send(msg.chat.id,
                f"✅ تم تحديث الرقم الأساسي إلى <b>{num:,}</b>",
                kb.admin_main())
        except:
            send(msg.chat.id, "❌ أرسل رقم صحيح")
        clear_state(uid)
        return

    if s == "adm_topup_id":
        try:
            target = int((msg.text or "").strip())
            if not db.get_user(target):
                send(msg.chat.id, "❌ المستخدم غير موجود!")
                clear_state(uid)
                return
            set_state(uid, "adm_topup_amt", target_id=target)
            send(msg.chat.id, f"أرسل عدد النقاط لـ <code>{target}</code>:")
        except ValueError:
            send(msg.chat.id, "❌ ID غير صحيح")
            clear_state(uid)
        return

    if s == "adm_topup_amt":
        try:
            amt = int((msg.text or "").strip())
            target = d.get("target_id")
            db.add_points(target, amt)
            send(msg.chat.id, f"✅ تم شحن <b>{amt:,}</b> نقطة", kb.admin_main())
            try:
                bot.send_message(target, f"<b>🎁 تم شحن نقاطك!</b>\n\n+ <b>{amt:,}</b> نقطة", parse_mode="HTML")
            except:
                pass
        except ValueError:
            send(msg.chat.id, "❌ رقم غير صحيح")
        clear_state(uid)
        return

    if s == "adm_search_user":
        try:
            target = int((msg.text or "").strip())
            u = db.get_user(target)
            if not u:
                send(msg.chat.id, "❌ غير موجود!")
                clear_state(uid)
                return
            rc = db.get_referral_count(target)
            oc = db.get_user_orders_count(target)
            send(msg.chat.id,
                f"<b>بيانات المستخدم</b>\n\n"
                f"<b>المعرف:</b> <code>{target}</code>\n"
                f"<b>الاسم:</b> {u['full_name']}\n"
                f"<b>اليوزر:</b> @{u['username'] or '—'}\n"
                f"<b>النقاط:</b> {u['points']:,}\n"
                f"<b>الإحالات:</b> {rc}\n"
                f"<b>الطلبات:</b> {oc}\n"
                f"<b>محظور:</b> {'نعم' if u['is_banned'] else 'لا'}\n"
                f"<b>انضم:</b> {str(u['join_date'])[:10]}",
                kb.admin_user_view(target, bool(u["is_banned"])))
        except ValueError:
            send(msg.chat.id, "❌ ID غير صحيح")
        clear_state(uid)
        return

    if s in ("adm_add_points", "adm_sub_points"):
        try:
            amt = int((msg.text or "").strip())
            target = d.get("target_id")
            if s == "adm_add_points":
                db.add_points(target, amt)
                send(msg.chat.id, f"✅ تمت إضافة {amt:,} نقطة", kb.admin_main())
                try:
                    bot.send_message(target, f"<b>🎁 تمت إضافة {amt:,} نقطة لحسابك!</b>", parse_mode="HTML")
                except:
                    pass
            else:
                if db.deduct_points(target, amt):
                    send(msg.chat.id, f"✅ تم خصم {amt:,} نقطة", kb.admin_main())
                else:
                    send(msg.chat.id, "❌ نقاط غير كافية", kb.admin_main())
        except ValueError:
            send(msg.chat.id, "❌ رقم غير صحيح")
        clear_state(uid)
        return

    if s == "adm_set_terms":
        val = (msg.text or "").strip()
        db.set_config("terms_text", val)
        send(msg.chat.id, "✅ تم تحديث الشروط والأحكام!", kb.back("adm_bot_settings"))
        clear_state(uid)
        return

    if s == "adm_add_coupon":
        try:
            parts = [p.strip() for p in (msg.text or "").strip().split("|")]
            code     = parts[0].upper()
            discount = int(parts[1])
            max_uses = int(parts[2]) if len(parts) > 2 else -1
            if not code or discount <= 0 or discount > 100:
                raise ValueError("خصم بين 1-100")
            ok = db.add_coupon(code, discount, max_uses)
            if ok:
                send(msg.chat.id,
                    f"<b>✅ تم إضافة الكوبون!</b>\n\n"
                    f"الكود: <code>{code}</code>\n"
                    f"الخصم: {discount}%\n"
                    f"الاستخدامات: {'غير محدود' if max_uses==-1 else max_uses}",
                    kb.back("adm_coupons"))
            else:
                send(msg.chat.id, "❌ الكود موجود مسبقاً، اختر كوداً آخر")
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}\n<code>الكود|الخصم%|عدد الاستخدامات</code>")
        clear_state(uid)
        return

    if s == "adm_gift_link_create":
        try:
            parts = (msg.text or "").strip().split("|")
            pts = int(parts[0].strip())
            mx = int(parts[1].strip()) if len(parts) > 1 else 0
            if pts <= 0:
                raise ValueError
            # توليد كود UUID قصير
            import uuid
            code = uuid.uuid4().hex[:12]
            ok = db.create_invite(code, pts, mx)
            if ok:
                bu = config.BOT_USERNAME.lstrip("@")
                url = f"https://t.me/{bu}?start=points_{code}"
                send(msg.chat.id,
                    f"<b>🎁 تم إنشاء رابط الهدية!</b>\n\n"
                    f"<b>الكود:</b> <code>{code}</code>\n"
                    f"<b>النقاط:</b> {pts:,}\n"
                    f"<b>الحد الأقصى:</b> {'∞ بلا حد' if mx == 0 else mx}\n\n"
                    f"<b>الرابط:</b>\n<code>{url}</code>\n\n"
                    f"<i>سيصلك إشعار كلما استخدم أحد هذا الرابط</i>",
                    kb.back("adm_invite_links"))
            else:
                send(msg.chat.id, "❌ حدث خطأ، حاول مرة أخرى", kb.back("adm_gift_link"))
        except (ValueError, IndexError):
            send(msg.chat.id, "❌ صيغة خاطئة!\n\nأرسل: <code>النقاط|الحد</code>\nمثال: <code>100|50</code>")
        clear_state(uid)
        return

    if s == "adm_bulk_deduct":
        try:
            amt = int((msg.text or "").strip())
            if amt <= 0:
                raise ValueError
            cur_symbol = get_currency()["symbol"]
            users = db.get_all_users()
            ok_count = 0
            skip_count = 0
            for u in users:
                if u["points"] >= amt:
                    db.deduct_points(u["tg_id"], amt)
                    ok_count += 1
                else:
                    skip_count += 1
            send(msg.chat.id,
                f"<b>✅ تم الخصم من الجميع!</b>\n\n"
                f"تم خصم <b>{amt:,} {cur_symbol}</b>\n"
                f"خُصم من: <b>{ok_count:,}</b> مستخدم\n"
                f"تم تجاهل (رصيد ناقص): <b>{skip_count:,}</b> مستخدم",
                kb.admin_main())
        except ValueError:
            send(msg.chat.id, "❌ أرسل رقم صحيح أكبر من صفر")
        clear_state(uid)
        return

    if s == "adm_set_low_alert":
        try:
            val = int((msg.text or "").strip())
            if val < 0:
                raise ValueError
            db.set_config("low_points_alert", str(val))
            send(msg.chat.id,
                f"✅ تم التحديث!\nإشعار الرصيد المنخفض: <b>{val}</b> نقطة" +
                (" (معطّل)" if val == 0 else ""),
                kb.back("adm_alerts_settings"))
        except:
            send(msg.chat.id, "❌ أرسل رقم صحيح (0 للتعطيل)")
        clear_state(uid)
        return

    if s == "adm_edit_welcome_msg":
        txt = (msg.text or "").strip()
        if not txt:
            send(msg.chat.id, "❌ الرسالة فارغة!")
            return
        db.set_config("custom_welcome_msg", txt)
        send(msg.chat.id, "✅ تم حفظ رسالة الترحيب الجديدة!\n\n"
             "<b>معاينة:</b>\n" + txt.replace("{bot_name}", get_bot_name()).replace("{name}", "المستخدم")[:500],
             kb.back("adm_welcome_settings"))
        clear_state(uid)
        return

    if s == "adm_edit_inactive_msg":
        txt = (msg.text or "").strip()
        if not txt:
            send(msg.chat.id, "❌ الرسالة فارغة!")
            return
        db.set_config("inactive_reminder_msg", txt)
        send(msg.chat.id, "✅ تم حفظ رسالة التذكير الجديدة!\n\n"
             "<b>معاينة:</b>\n" + txt.replace("{bot_name}", get_bot_name()).replace("{name}", "المستخدم")[:500],
             kb.back("adm_welcome_settings"))
        clear_state(uid)
        return

    if s == "adm_set_inactive_days":
        try:
            days = int((msg.text or "").strip())
            if days < 1:
                raise ValueError
            db.set_config("inactive_reminder_days", str(days))
            send(msg.chat.id, f"✅ تم التحديث! التذكير بعد غياب <b>{days}</b> يوم.",
                 kb.back("adm_welcome_settings"))
        except:
            send(msg.chat.id, "❌ أرسل رقم صحيح (مثال: 7)")
        clear_state(uid)
        return

    if s == "adm_recharge_set_pts":
        try:
            pts = int((msg.text or "").strip())
            if pts <= 0:
                raise ValueError
        except:
            send(msg.chat.id, "❌ أرسل رقم صحيح أكبر من صفر")
            return
        rid = get_state(uid)["data"]["rid"]
        r = db.approve_recharge(rid, pts)
        clear_state(uid)
        if not r or r["status"] != "approved":
            send(msg.chat.id, "❌ الطلب غير موجود أو معالج مسبقاً")
            return
        # نجيب بيانات المستخدم بعد التحديث
        user = db.get_user(r["user_id"])
        new_pts = user["points"] if user else "—"
        send(msg.chat.id,
            f"<b>✅ تم شحن {pts:,} نقطة للمستخدم</b>\n\n"
            f"المستخدم: {user['full_name'] if user else r['user_id']}\n"
            f"رصيده الجديد: <b>{new_pts:,}</b> نقطة",
            kb.admin_main())
        try:
            bot.send_message(r["user_id"],
                f"<b>✅ تم شحن رصيدك!</b>\n\n"
                f"<b>+ {pts:,} نقطة</b> 🎉\n\n"
                f"رصيدك الحالي: <b>{new_pts:,}</b> نقطة")
        except:
            pass
        return

    if s == "adm_add_store_product":
        try:
            parts = [p.strip() for p in (msg.text or "").strip().split("|")]
            if len(parts) < 2:
                raise ValueError("لازم: الاسم|السعر")
            name  = parts[0]
            price = int(parts[1])
            emoji = parts[2] if len(parts) > 2 else "🛍️"
            desc  = parts[3] if len(parts) > 3 else ""
            stock = int(parts[4]) if len(parts) > 4 else -1
            if price <= 0:
                raise ValueError("السعر لازم أكبر من صفر")
            pid = db.add_store_product(name, desc, emoji, price, stock)
            send(msg.chat.id,
                f"<b>✅ تمت إضافة المنتج!</b>\n\n"
                f"{emoji} <b>{name}</b>\n"
                f"السعر: <b>{price:,}</b> نقطة\n"
                f"المخزون: {'غير محدود' if stock == -1 else stock}",
                kb.back("adm_store"))
        except Exception as e:
            send(msg.chat.id,
                f"❌ خطأ: {e}\n<code>الاسم|السعر|الإيموجي|الوصف|المخزون</code>")
        clear_state(uid)
        return

    if s == "adm_create_invite":
        try:
            parts = (msg.text or "").strip().split("|")
            if len(parts) < 3:
                raise ValueError("لازم 3 حقول")
            code = parts[0].strip().upper()
            pts = int(parts[1])
            mx = int(parts[2])
            ok = db.create_invite(code, pts, mx)
            if ok:
                bu = config.BOT_USERNAME.lstrip("@")
                url = f"https://t.me/{bu}?start=points_{code}"
                send(msg.chat.id,
                    f"<b>✅ تم الإنشاء!</b>\n\n"
                    f"الكود: <code>{code}</code>\n"
                    f"النقاط: {pts:,}\n"
                    f"الحد: {'∞' if mx == 0 else mx}\n\n"
                    f"الرابط:\n<code>{url}</code>",
                    kb.back("adm_invite_links"))
            else:
                send(msg.chat.id, "❌ الكود موجود مسبقاً!", kb.back("adm_invite_links"))
        except Exception as e:
            send(msg.chat.id, f"❌ خطأ: {e}\n<code>الكود|النقاط|الحد</code>")
        clear_state(uid)
        return

    if s == "adm_add_admin":
        try:
            target = int((msg.text or "").strip())
            u = db.get_user(target)
            name = u["full_name"] if u else str(target)
            if db.add_extra_admin(target, name):
                send(msg.chat.id, f"✅ تمت إضافة الأدمن: {name} ({target})", kb.admin_main())
                try:
                    bot.send_message(target, "<b>🎉 تمت ترقيتك إلى أدمن في البوت!</b>", parse_mode="HTML")
                except:
                    pass
            else:
                send(msg.chat.id, "المستخدم أدمن مسبقاً!")
        except ValueError:
            send(msg.chat.id, "❌ ID غير صحيح")
        clear_state(uid)
        return

    # ─── تغيير الإعدادات ───────────────────────────────────
    cfg_map = {
        "adm_set_bot_name":    ("bot_name",             "adm_bot_settings"),
        "adm_set_updates_ch":  ("updates_channel",      "adm_bot_settings"),
        "adm_set_support":     ("support_username",     "adm_bot_settings"),
        "adm_set_points_charge_info": ("points_charge_info", "adm_pts_settings"),
        "adm_set_charge_vodafone":    ("charge_vodafone_info", "adm_pts_settings"),
    "adm_set_charge_usdt":        ("charge_usdt_address",  "adm_pts_settings"),
    "adm_set_charge_usdt":        ("charge_usdt_address",  "adm_pts_settings"),
        "adm_set_pts_per_star":       ("pts_per_star",         "adm_pts_settings"),
        "adm_set_daily_pts":   ("daily_gift_points",    "adm_pts_settings"),
        "adm_set_weekly_pts":  ("weekly_gift_points",   "adm_pts_settings"),
        "adm_set_ref_pts":     ("referral_points",      "adm_pts_settings"),
        "adm_set_welcome_pts": ("welcome_points",       "adm_pts_settings"),
        "adm_set_wheel_hrs":   ("wheel_cooldown_hrs",   "adm_pts_settings"),
        "adm_set_free_limit":  ("free_services_daily_limit", "adm_pts_settings"),
        "adm_set_svc_id":      ("service_id",           "adm_service_cfg"),
        "adm_set_p1k":         ("points_per_1000",      "adm_service_cfg"),
        "adm_set_svc_min":     ("service_min",          "adm_service_cfg"),
        "adm_set_svc_max":     ("service_max",          "adm_service_cfg"),
        "adm_set_menu_services": ("menu_services_label", "adm_menu_labels"),
        "adm_set_menu_fund":     ("menu_fund_label", "adm_menu_labels"),
        "adm_set_menu_collect":  ("menu_collect_points_label", "adm_menu_labels"),
        "adm_set_menu_account":  ("menu_account_label", "adm_menu_labels"),
        "adm_set_menu_use_code": ("menu_use_code_label", "adm_menu_labels"),
        "adm_set_menu_transfer": ("menu_transfer_label", "adm_menu_labels"),
        "adm_set_menu_track_order": ("menu_track_order_label", "adm_menu_labels"),
        "adm_set_menu_my_orders": ("menu_my_orders_label", "adm_menu_labels"),
        "adm_set_menu_channels": ("menu_channels_label", "adm_menu_labels"),
        "adm_set_menu_updates":  ("menu_updates_label", "adm_menu_labels"),
        "adm_set_menu_store":    ("menu_store_label", "adm_menu_labels"),
        "adm_set_menu_terms":    ("menu_terms_label", "adm_menu_labels"),
    }
    if s in cfg_map:
        key, back_cb = cfg_map[s]
        val = (msg.text or "").strip()
        # ✅ FIX4: تحقق من service_id
        if key == "service_id":
            clean = val.strip().lstrip("-")
            if not clean.isdigit():
                send(msg.chat.id,
                    f"❌ <b>Service ID غير صحيح!</b>\n\n"
                    f"أدخلت: <code>{val}</code>\n"
                    f"لازم يكون رقم فقط (مثال: <code>1234</code>)\n\n"
                    f"انسخ الرقم من موقع SMM في قسم Services.")
                return
        db.set_config(key, val)
        send(msg.chat.id, f"✅ تم التحديث: <b>{val}</b>", kb.back(back_cb))
        clear_state(uid)
        return

    # ─── خدمات VIP: رابط ──────────────────────────────────────
    if s == "mall_svc_link":
        link = _extract_link(msg)
        if not link:
            send(msg.chat.id, "⚠️ أرسل الرابط!")
            return
        svc = db.get_mall_service(d.get("svc_id"))
        if not svc:
            send(msg.chat.id, "الخدمة غير موجودة!")
            clear_state(uid)
            return
        set_state(uid, "mall_svc_qty", svc_id=d["svc_id"], app_id=d["app_id"], link=link)
        send(msg.chat.id,
            f"الرابط: <code>{link}</code>\n\n"
            f"<b>الخطوة 2:</b> أرسل الكمية (من {svc['min_qty']:,} إلى {svc['max_qty']:,}):",
            kb.back(f"mall_app_{d['app_id']}"))
        return

    # ─── خدمات VIP: كمية ──────────────────────────────────────
    if s == "mall_svc_qty":
        try:
            qty = int((msg.text or "").strip().replace(",", ""))
        except:
            send(msg.chat.id, "⚠️ أرسل رقماً صحيحاً!")
            return
        svc = db.get_mall_service(d.get("svc_id"))
        if not svc:
            send(msg.chat.id, "الخدمة غير موجودة!")
            clear_state(uid)
            return
        if qty < svc["min_qty"] or qty > svc["max_qty"]:
            send(msg.chat.id, f"⚠️ الكمية يجب أن تكون بين {svc['min_qty']:,} و {svc['max_qty']:,}!")
            return
        p1k = svc["points_per_1000"]
        pts_needed = math.ceil(qty * p1k / 1000)
        user = db.get_user(uid)
        enough = user["points"] >= pts_needed
        set_state(uid, "mall_svc_confirm",
                  svc_id=d["svc_id"], app_id=d["app_id"], link=d["link"], qty=qty, pts_needed=pts_needed)
        warn = "" if enough else f"\n\n<b>⚠️ نقاطك غير كافية!</b> ينقصك <b>{pts_needed - user['points']:,}</b> نقطة."
        from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
        confirm_kb = InlineKeyboardMarkup()
        if enough:
            confirm_kb.add(InlineKeyboardButton(" تأكيد وإرسال الطلب", callback_data="mall_order_confirm"))
        confirm_kb.add(InlineKeyboardButton(" إلغاء", callback_data="back_main"))
        send(msg.chat.id,
            f"<b>📋 تأكيد الطلب</b>\n\n"
            f"<b>━━━━━━━━━━━━━━━</b>\n"
            f"الخدمة: <b>{svc['name']}</b>\n"
            f"الرابط: <code>{d['link']}</code>\n"
            f"الكمية: <b>{qty:,}</b>\n"
            f"التكلفة: <b>{pts_needed:,}</b> نقطة\n"
            f"رصيدك: <b>{user['points']:,}</b>\n"
            f"<b>━━━━━━━━━━━━━━━</b>{warn}",
            confirm_kb)
        return


# ══════════════════════════════════════════════════════════════════
#   الموافقة على الطلبات — أدمن
# ══════════════════════════════════════════════════════════════════

def _execute_smm_order_after_approval(oid, manual=False):
    """تنفيذ طلب SMM بعد موافقة الأدمن"""
    o = db.get_order(oid)
    if not o:
        return
    site_id = o["site_id"] if "site_id" in o.keys() else None
    api_svc_id = str(o["service_id"]).strip()
    # ✅ تحقق من الـ service_id قبل الإرسال
    if not api_svc_id or api_svc_id in ("None", "", "0"):
        db.add_points(o["user_id"], o["points_used"])
        db.update_order(oid, "canceled")
        try:
            bot.send_message(o["user_id"],
                f"<b>❌ فشل تنفيذ طلبك #{oid}</b>\n\nالـ Service ID غير مضبوط، راجع الأدمن.\n\n<i>تم استرداد نقاطك.</i>")
        except: pass
        # إشعار الأدمن بالمشكلة
        for adm_id in config.ADMIN_IDS if hasattr(config, 'ADMIN_IDS') else []:
            try:
                bot.send_message(adm_id,
                    f"⚠️ <b>طلب #{oid} فشل — Service ID فارغ!</b>\n"
                    f"service_id في الـ DB: <code>{api_svc_id}</code>\n"
                    f"الحل: اضبط الـ Service ID الصحيح من الموقع")
            except: pass
        return
    # ✅ FIX: retry تلقائي 3 مرات مع تسجيل الخطأ
    result = {}
    last_err = ""
    for _attempt in range(3):
        result = smm.create_order(api_svc_id, o["link"], o["quantity"], site_id)
        raw_id = result.get("order")
        api_id = str(raw_id) if raw_id not in (None, "", "None") else ""
        last_err = result.get("error") or ("" if api_id else f"لم يُرجع الموقع رقم الطلب. الرد: {result}")
        if api_id:
            break
        if last_err and "timeout" not in last_err.lower() and "connection" not in last_err.lower():
            break  # خطأ من الموقع نفسه (مش network) → لا تعيد المحاولة
        if _attempt < 2:
            time.sleep(1)  # انتظر 1 ثانية بين المحاولات

    err = last_err
    if err:
        db.add_points(o["user_id"], o["points_used"])
        db.update_order(oid, "canceled")
        try:
            bot.send_message(o["user_id"],
                f"<b>❌ فشل تنفيذ طلبك #{oid}</b>\n\n{err}\n\n<i>تم استرداد نقاطك.</i>")
        except:
            pass
        # ✅ FIX: إشعار الأدمن بالخطأ + رابط الطلب
        all_adms = list(config.ADMIN_IDS) + [a["tg_id"] for a in db.get_extra_admins()]
        for adm_id in all_adms:
            try:
                bot.send_message(adm_id,
                    f"⚠️ <b>طلب #{oid} فشل إرساله للموقع</b>\n\n"
                    f"المستخدم: <code>{o['user_id']}</code>\n"
                    f"الخدمة: {o['service_name']}\n"
                    f"الكمية: {o['quantity']:,}\n"
                    f"الخطأ: <code>{err}</code>\n\n"
                    f"<i>تم استرداد نقاط المستخدم تلقائياً</i>",
                    parse_mode="HTML")
            except: pass
    else:
        db.update_order(oid, "inprogress", api_id)
        if manual:
            try:
                bot.send_message(o["user_id"],
                    f"<b>✅ تمت الموافقة على طلبك #{oid}!</b>\n\n"
                    f"الخدمة: {o['service_name']}\n"
                    f"الكمية: {o['quantity']:,}\n"
                    f"رقم API: <code>{api_id}</code>\n\n"
                    f"<i>سيصلك إشعار عند الاكتمال</i>")
            except:
                pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_approve_smm_") or c.data.startswith("adm_approve_fund_"))
def cb_adm_approve_smm(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    parts = call.data.split("_")
    oid = int(parts[-1])
    o = db.get_order(oid)
    if not o or o["pending_approval"] == 0:
        bot.answer_callback_query(call.id, "الطلب معالج مسبقاً!", show_alert=True)
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except:
            pass
        return
    db.approve_order(oid)
    bot.answer_callback_query(call.id, f"✅ تمت الموافقة، جارٍ التنفيذ...")
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        bot.edit_message_text(
            call.message.text + f"\n\n<b>✅ وافق عليه: {call.from_user.first_name}</b>",
            call.message.chat.id, call.message.message_id, parse_mode="HTML")
    except:
        pass
    threading.Thread(target=_execute_smm_order_after_approval, args=(oid, True), daemon=True).start()


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_reject_smm_") or c.data.startswith("adm_reject_fund_"))
def cb_adm_reject_smm(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    parts = call.data.split("_")
    oid = int(parts[-1])
    o = db.reject_order(oid)
    if not o or o["pending_approval"] == 0:
        bot.answer_callback_query(call.id, "الطلب معالج مسبقاً!", show_alert=True)
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except:
            pass
        return
    bot.answer_callback_query(call.id, "❌ تم الرفض واسترداد النقاط")
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        bot.edit_message_text(
            call.message.text + f"\n\n<b>❌ رفضه: {call.from_user.first_name}</b>",
            call.message.chat.id, call.message.message_id, parse_mode="HTML")
    except:
        pass
    try:
        bot.send_message(o["user_id"],
            f"<b>❌ تم رفض طلبك #{oid}</b>\n\n"
            f"الخدمة: {o['service_name']}\n"
            f"<i>تم استرداد {o['points_used']:,} نقطة لحسابك.</i>")
    except:
        pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_approve_store_"))
def cb_adm_approve_store(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    oid = int(call.data.split("_")[-1])
    o = db.get_store_order(oid)
    if not o or o["pending_approval"] == 0:
        bot.answer_callback_query(call.id, "الطلب معالج مسبقاً!", show_alert=True)
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except:
            pass
        return
    db.approve_store_order(oid)
    bot.answer_callback_query(call.id, "✅ تمت الموافقة! تواصل مع المستخدم لتسليم المنتج")
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        bot.edit_message_text(
            call.message.text + f"\n\n<b>✅ وافق عليه: {call.from_user.first_name}</b>",
            call.message.chat.id, call.message.message_id, parse_mode="HTML")
    except:
        pass
    try:
        bot.send_message(o["user_id"],
            f"<b>✅ تمت الموافقة على طلب المتجر #{oid}!</b>\n\n"
            f"المنتج: {o['product_name']}\n\n"
            f"<i>سيتواصل معك الأدمن قريباً لتسليمك المنتج.</i>")
    except:
        pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_reject_store_"))
def cb_adm_reject_store(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    oid = int(call.data.split("_")[-1])
    o = db.reject_store_order(oid)
    if not o or o["pending_approval"] == 0:
        bot.answer_callback_query(call.id, "الطلب معالج مسبقاً!", show_alert=True)
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except:
            pass
        return
    bot.answer_callback_query(call.id, "❌ تم الرفض واسترداد النقاط")
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        bot.edit_message_text(
            call.message.text + f"\n\n<b>❌ رفضه: {call.from_user.first_name}</b>",
            call.message.chat.id, call.message.message_id, parse_mode="HTML")
    except:
        pass
    try:
        bot.send_message(o["user_id"],
            f"<b>❌ تم رفض طلب المتجر #{oid}</b>\n\n"
            f"المنتج: {o['product_name']}\n"
            f"<i>تم استرداد {o['points_used']:,} نقطة لحسابك.</i>")
    except:
        pass


# ─── قائمة الطلبات المعلقة (للأدمن) ──────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_pending_orders")
def cb_adm_pending_orders(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    smm_pending = db.get_pending_orders()
    store_pending = db.get_pending_store_orders()
    total = len(smm_pending) + len(store_pending)
    if total == 0:
        edit(call, "<b>📋 الطلبات المعلقة</b>\n\nلا توجد طلبات معلقة حالياً.", kb.back("adm_back"))
        return
    text = f"<b>📋 الطلبات المعلقة ({total})</b>\n\n<b>━━━━━━━━━━━━━━━</b>\n"
    if smm_pending:
        text += f"<b>طلبات الخدمات ({len(smm_pending)}):</b>\n"
        for o in smm_pending[:5]:
            text += f"  #{o['id']} — {o['service_name']} | {o['quantity']:,} وحدة\n"
    if store_pending:
        text += f"\n<b>طلبات المتجر ({len(store_pending)}):</b>\n"
        for o in store_pending[:5]:
            text += f"  #{o['id']} — {o['product_name']}\n"
    edit(call, text, kb.back("adm_back"))


# ══════════════════════════════════════════════════════════════════
#   المتجر المستقل — للمستخدم
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "store")
def cb_store(call: CallbackQuery):
    products = db.get_store_products()
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    if not products:
        edit(call,
            "<b>🛍️ متجر البوت</b>\n\n"
            "لا توجد منتجات متاحة في المتجر حالياً.",
            kb.back())
        return
    edit(call,
        f"<b>🛍️ متجر البوت</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"رصيدك: <b>{user['points']:,}</b> نقطة\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"اختر المنتج الذي تريد شراءه:",
        kb.store_products_keyboard(products))


@bot.callback_query_handler(func=lambda c: c.data.startswith("store_product_"))
def cb_store_product(call: CallbackQuery):
    try:
        pid = int(call.data.split("_")[-1])
    except:
        return
    product = db.get_store_product(pid)
    if not product:
        bot.answer_callback_query(call.id, "المنتج غير موجود")
        return
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    enough = user["points"] >= product["price"]
    nm = f"{product['emoji']} {product['name']}"
    stock_txt = "∞ متاح" if product["stock"] == -1 else f"{product['stock']:,} متبقي"
    warn = "" if enough else f"\n\n<b>⚠️ نقاطك غير كافية!</b> ينقصك <b>{product['price'] - user['points']:,}</b> نقطة."
    edit(call,
        f"<b>{nm}</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"الوصف: {product['description'] or '—'}\n"
        f"السعر: <b>{product['price']:,}</b> نقطة\n"
        f"المخزون: {stock_txt}\n"
        f"رصيدك: <b>{user['points']:,}</b> نقطة\n"
        f"<b>━━━━━━━━━━━━━━━</b>{warn}",
        mk(
            [_btn("🛒 شراء الآن", f"store_buy_{pid}", color="green")] if enough else [],
            [_btn(" رجوع للمتجر", "store", color="blue")],
        ) if enough else mk([_btn(" رجوع للمتجر", "store", color="blue")]))


@bot.callback_query_handler(func=lambda c: c.data.startswith("store_buy_"))
def cb_store_buy(call: CallbackQuery):
    try:
        pid = int(call.data.split("_")[-1])
    except:
        return
    product = db.get_store_product(pid)
    if not product:
        bot.answer_callback_query(call.id, "المنتج غير موجود")
        return
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    if user["points"] < product["price"]:
        bot.answer_callback_query(call.id, "نقاطك غير كافية!", show_alert=True)
        return
    if not db.deduct_points(call.from_user.id, product["price"]):
        bot.answer_callback_query(call.id, "نقاطك غير كافية!", show_alert=True)
        return
    nm = f"{product['emoji']} {product['name']}"
    oid = db.create_store_order(call.from_user.id, pid, nm, product["price"])
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')

    # إشعار الأدمن
    _notify_admin_approve_store_order(oid, dict(user), nm, product["price"])

    edit(call,
        f"<b>⏳ تم إرسال طلب الشراء!</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"رقم الطلب: <b>#{oid}</b>\n"
        f"المنتج: {nm}\n"
        f"النقاط المدفوعة: {product['price']:,}\n"
        f"رصيدك المتبقي: {user['points']:,}\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"<i>سيتواصل معك الأدمن قريباً لتسليمك المنتج</i>",
        kb.back())


@bot.callback_query_handler(func=lambda c: c.data == "my_store_orders")
def cb_my_store_orders(call: CallbackQuery):
    orders = db.get_user_store_orders(call.from_user.id, limit=8)
    if not orders:
        edit(call, "<b>طلبات المتجر</b>\n\nلا توجد طلبات بعد.", kb.back())
        return
    icons = {"pending_approval": "⏳", "approved": "✅", "rejected": "❌"}
    text = "<b>طلبات المتجر</b>\n\n"
    for o in orders:
        ic = icons.get(o["status"], "•")
        text += f"{ic} <b>طلب #{o['id']}</b> — {o['product_name']}\n"
        text += f"    النقاط: {o['points_used']:,} | {str(o['created_at'])[:10]}\n\n"
    edit(call, text, kb.back())


# ══════════════════════════════════════════════════════════════════
#   إدارة المتجر — أدمن
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "adm_store")
def cb_adm_store(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    products = db.get_store_products(only_active=False)
    pending = db.get_pending_store_orders()
    edit(call,
        f"<b>🛍️ إدارة المتجر</b>\n\n"
        f"المنتجات: <b>{len(products)}</b>\n"
        f"طلبات معلقة: <b>{len(pending)}</b>",
        kb.admin_store_keyboard(products))


@bot.callback_query_handler(func=lambda c: c.data == "adm_add_store_product")
def cb_adm_add_store_product(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_add_store_product")
    edit(call,
        "<b>➕ إضافة منتج للمتجر</b>\n\n"
        "أرسل بهذا الشكل:\n"
        "<code>الاسم|السعر بالنقاط|الإيموجي|الوصف|المخزون</code>\n\n"
        "أمثلة:\n"
        "<code>حساب نتفليكس|500|🎬|اشتراك شهري|10</code>\n"
        "<code>كارت شحن|1000|💳|كارت 10 جنيه|-1</code>\n\n"
        "<i>المخزون -1 = غير محدود</i>",
        kb.back("adm_store"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_store_product_"))
def cb_adm_store_product_view(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    pid = int(call.data.split("_")[-1])
    p = db.get_store_product(pid)
    if not p:
        bot.answer_callback_query(call.id, "المنتج غير موجود")
        return
    st = "✅ نشط" if p["is_active"] else "❌ متوقف"
    stock_txt = "∞ غير محدود" if p["stock"] == -1 else str(p["stock"])
    edit(call,
        f"<b>{p['emoji']} {p['name']}</b>\n\n"
        f"الحالة: {st}\n"
        f"السعر: <b>{p['price']:,}</b> نقطة\n"
        f"المخزون: {stock_txt}\n"
        f"الوصف: {p['description'] or '—'}",
        mk(
            [_btn("✅/❌ تفعيل/تعطيل", f"adm_tog_store_{pid}", color="green")],
            [_btn("🎨 ضبط الإيموجي المميز", f"adm_btn_emo_e:store_product_{pid}", color="green")],
            [_btn("🗑️ حذف المنتج", f"adm_del_store_{pid}", color="red")],
            [_btn(" رجوع للمتجر", "adm_store", color="blue")],
        ))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_tog_store_"))
def cb_adm_tog_store(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    pid = int(call.data.split("_")[-1])
    db.toggle_store_product(pid)
    bot.answer_callback_query(call.id, "تم التبديل")
    call.data = f"adm_store_product_{pid}"
    cb_adm_store_product_view(call)


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_del_store_"))
def cb_adm_del_store(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    pid = int(call.data.split("_")[-1])
    db.delete_store_product(pid)
    bot.answer_callback_query(call.id, "تم الحذف")
    cb_adm_store(call)


@bot.callback_query_handler(func=lambda c: c.data == "adm_pending_recharges")
def cb_adm_pending_recharges(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    reqs = db.get_pending_recharges()
    if not reqs:
        edit(call, "<b>💵 طلبات الشحن المعلقة</b>\n\nلا توجد طلبات معلقة.", kb.back("adm_back"))
        return
    text = f"<b>💵 طلبات الشحن المعلقة ({len(reqs)})</b>\n\n<b>━━━━━━━━━━━━━━━</b>\n"
    for r in reqs[:8]:
        user = db.get_user(r["user_id"])
        nm = user["full_name"] if user else str(r["user_id"])
        text += f"  #{r['id']} — {nm} | {r['method']} | {str(r['created_at'])[:10]}\n"
    text += f"\n<i>ستوصلك صور الإيصالات مباشرة في المحادثة</i>"
    edit(call, text, kb.back("adm_back"))


# ══════════════════════════════════════════════════════════════════
#   كوبونات الخصم — مستخدم
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "use_coupon")
def cb_use_coupon(call: CallbackQuery):
    set_state(call.from_user.id, "enter_coupon")
    edit(call,
        "<b>🎟️ كوبون الخصم</b>\n\n"
        "أرسل كود الكوبون:",
        kb.back())


@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") == "enter_coupon")
def msg_enter_coupon(msg: Message):
    uid = msg.from_user.id
    code = (msg.text or "").strip().upper()
    coupon = db.get_coupon(code)
    if not coupon:
        send(msg.chat.id, "❌ الكوبون غير موجود أو منتهي الصلاحية!")
        return
    if db.user_used_coupon(uid, coupon["id"]):
        send(msg.chat.id, "❌ لقد استخدمت هذا الكوبون من قبل!")
        return
    if coupon["max_uses"] != -1 and coupon["used_count"] >= coupon["max_uses"]:
        send(msg.chat.id, "❌ انتهت الاستخدامات المتاحة لهذا الكوبون!")
        return
    # احفظ الكوبون في الـ state
    clear_state(uid)
    send(msg.chat.id,
        f"<b>✅ تم تفعيل الكوبون!</b>\n\n"
        f"الكود: <code>{code}</code>\n"
        f"الخصم: <b>{coupon['discount']}%</b>\n\n"
        f"<i>الخصم سيطبق على طلبك القادم تلقائياً</i>",
        kb.back())
    # خزّن في session
    # ✅ FIX2: kwargs بدل dict
    set_state(uid, "has_coupon", coupon_id=coupon["id"], code=code, discount=coupon["discount"])


# ══════════════════════════════════════════════════════════════════
#   ليدربورد
# ══════════════════════════════════════════════════════════════════
#   خدمات VIP — للمستخدم
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "mall_services")
def cb_mall_services(call: CallbackQuery):
    apps = db.get_mall_apps()
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    if not apps:
        edit(call, "<b>خدمات VIP</b>\n\nلا توجد أقسام متاحة حالياً.", kb.back())
        return
    edit(call,
        f"<b> خدمات VIP</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"رصيدك: <b>{user['points']:,}</b> نقطة\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"اختر القسم:",
        kb.mall_apps_keyboard(apps))


@bot.callback_query_handler(func=lambda c: c.data.startswith("mall_app_"))
def cb_mall_open_app(call: CallbackQuery):
    try:
        app_id = int(call.data.split("_")[-1])
    except:
        return
    app = db.get_mall_app(app_id)
    if not app:
        bot.answer_callback_query(call.id, "القسم غير موجود")
        return
    services = db.get_mall_services(app_id)
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    if not services:
        edit(call, f"<b>{app['name']}</b>\n\nلا توجد خدمات في هذا القسم.", kb.back("mall_services"))
        return
    nm = f"{app['emoji']} {app['name']}" if app.get("emoji") else app['name']
    edit(call,
        f"<b>{nm}</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"رصيدك: <b>{user['points']:,}</b> نقطة\n"
        f"<b>━━━━━━━━━━━━━━━</b>",
        kb.mall_services_keyboard(app_id, services))


@bot.callback_query_handler(func=lambda c: c.data.startswith("mall_svc_"))
def cb_mall_open_svc(call: CallbackQuery):
    try:
        sid = int(call.data.split("_")[-1])
    except:
        return
    svc = db.get_mall_service(sid)
    if not svc:
        bot.answer_callback_query(call.id, "الخدمة غير موجودة")
        return
    app = db.get_mall_app(svc["mall_app_id"])
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    p1k = svc["points_per_1000"]
    max_can = user["points"] * 1000 // p1k if p1k else 0
    nm = f"{svc['emoji']} {svc['name']}" if svc.get("emoji") else svc['name']
    app_nm = f"{app['emoji']} {app['name']}" if app and app.get("emoji") else (app['name'] if app else "—")
    set_state(call.from_user.id, "mall_svc_link", svc_id=sid, app_id=svc["mall_app_id"])
    edit(call,
        f"<b>{nm}</b>\n"
        f"القسم: {app_nm}\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"السعر: <b>{p1k:,}</b> نقطة / 1000 وحدة\n"
        f"الحد الأدنى: <b>{svc['min_qty']:,}</b>\n"
        f"الحد الأقصى: <b>{svc['max_qty']:,}</b>\n"
        f"رصيدك: <b>{user['points']:,}</b> نقطة\n"
        f"يمكنك طلب: <b>{max_can:,}</b> وحدة\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n\n"
        f"<b>الخطوة 1:</b> أرسل الرابط:",
        kb.back(f"mall_app_{svc['mall_app_id']}"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") == "mall_svc_link")
def msg_mall_svc_link(msg: Message):
    link = _extract_link(msg)
    if not link:
        send(msg.chat.id, "⚠️ أرسل الرابط!")
        return
    d = get_state(msg.from_user.id)["data"]
    svc = db.get_mall_service(d["svc_id"])
    if not svc:
        send(msg.chat.id, "الخدمة غير موجودة!")
        clear_state(msg.from_user.id)
        return
    set_state(msg.from_user.id, "mall_svc_qty", svc_id=d["svc_id"], app_id=d["app_id"], link=link)
    send(msg.chat.id,
        f"الرابط: <code>{link}</code>\n\n"
        f"<b>الخطوة 2:</b> أرسل الكمية (من {svc['min_qty']:,} إلى {svc['max_qty']:,}):",
        kb.back(f"mall_app_{d['app_id']}"))


@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") == "mall_svc_qty")
def msg_mall_svc_qty(msg: Message):
    try:
        qty = int((msg.text or "").strip().replace(",", ""))
    except:
        send(msg.chat.id, "⚠️ أرسل رقماً!")
        return
    d = get_state(msg.from_user.id)["data"]
    svc = db.get_mall_service(d["svc_id"])
    if not svc:
        send(msg.chat.id, "الخدمة غير موجودة!")
        clear_state(msg.from_user.id)
        return
    if qty < svc["min_qty"] or qty > svc["max_qty"]:
        send(msg.chat.id, f"⚠️ الكمية بين {svc['min_qty']:,} و {svc['max_qty']:,}!")
        return
    p1k = svc["points_per_1000"]
    pts_needed = math.ceil(qty * p1k / 1000)
    user = db.get_user(msg.from_user.id)
    enough = user["points"] >= pts_needed
    app = db.get_mall_app(svc["mall_app_id"])
    app_nm = f"{app['emoji']} {app['name']}" if app and app.get("emoji") else (app['name'] if app else "—")
    svc_nm = f"{svc['emoji']} {svc['name']}" if svc.get("emoji") else svc['name']
    warn = "" if enough else f"\n\n<b>⚠️ نقاطك غير كافية!</b> ينقصك <b>{pts_needed - user['points']:,}</b> نقطة."
    set_state(msg.from_user.id, "mall_svc_confirm",
              svc_id=d["svc_id"], app_id=d["app_id"], link=d["link"], qty=qty, pts_needed=pts_needed)
    send(msg.chat.id,
        f"<b>تأكيد الطلب</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"القسم: {app_nm}\n"
        f"الخدمة: {svc_nm}\n"
        f"الرابط: <code>{d['link']}</code>\n"
        f"الكمية: <b>{qty:,}</b>\n"
        f"التكلفة: <b>{pts_needed:,}</b> نقطة\n"
        f"رصيدك: <b>{user['points']:,}</b>\n"
        f"<b>━━━━━━━━━━━━━━━</b>{warn}",
        mk(
            [_btn(" تأكيد وإرسال الطلب", "mall_order_confirm", color="green"),
             _btn(" إلغاء", "back_main", color="red")],
        ) if enough else kb.back("mall_services"))


@bot.callback_query_handler(func=lambda c: c.data == "mall_order_confirm")
def cb_mall_order_confirm(call: CallbackQuery):
    state = get_state(call.from_user.id)
    if state.get("state") != "mall_svc_confirm":
        bot.answer_callback_query(call.id, "انتهت الجلسة، ابدأ من جديد.")
        return
    d = state["data"]
    svc = db.get_mall_service(d["svc_id"])
    if not svc:
        bot.answer_callback_query(call.id, "الخدمة غير متاحة")
        return
    pts = d["pts_needed"]
    qty = d["qty"]
    if not db.deduct_points(call.from_user.id, pts):
        bot.answer_callback_query(call.id, "نقاطك غير كافية!", show_alert=True)
        return
    charge = round((qty / 1000) * float(svc["rate_per_1000"] or 0.5), 5)
    site_id = svc["site_id"] if "site_id" in svc.keys() else None
    app = db.get_mall_app(svc["mall_app_id"])
    app_nm = f"{app['emoji']} {app['name']}" if app and app.get("emoji") else (app['name'] if app else "خدمات VIP")
    oid = db.create_order(call.from_user.id, svc["api_service_id"], svc["name"],
                          d["link"], qty, charge, pts, None, app_nm, site_id)
    clear_state(call.from_user.id)
    user = db.ensure_user(call.from_user.id, call.from_user.full_name, call.from_user.username or '')
    notify_order_channels(oid, dict(user), svc["name"], app_nm, d["link"], qty, pts)
    auto = db.get_config("auto_approve_orders", "0") == "1"
    if auto:
        db.approve_order(oid)
        threading.Thread(target=_execute_smm_order_after_approval, args=(oid,), daemon=True).start()
        edit(call,
            f"<b>✅ تم إرسال الطلب وجارٍ التنفيذ!</b>\n\n"
            f"رقم الطلب: <b>#{oid}</b>\n"
            f"الخدمة: {svc['name']}\n"
            f"الكمية: {qty:,}\n"
            f"النقاط: {pts:,}\n"
            f"رصيدك المتبقي: {user['points']:,}\n\n"
            f"<i>سيصلك إشعار فور اكتمال الطلب</i>",
            kb.back())
    else:
        _notify_admin_approve_order(oid, dict(user), svc["name"], app_nm, d["link"], qty, pts, order_type="smm")
        edit(call,
            f"<b>⏳ تم إرسال طلبك بنجاح!</b>\n\n"
            f"رقم الطلب: <b>#{oid}</b>\n"
            f"الخدمة: {svc['name']}\n"
            f"الكمية: {qty:,}\n"
            f"النقاط: {pts:,}\n"
            f"رصيدك المتبقي: {user['points']:,}\n\n"
            f"<i>طلبك قيد مراجعة الأدمن</i>",
            kb.back())


# ══════════════════════════════════════════════════════════════════
#   خدمات VIP — للأدمن
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "adm_mall_apps")
def cb_adm_mall_apps(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    apps = db.get_mall_apps(only_active=False)
    edit(call,
        f"<b> إدارة خدمات VIP</b>\n\nعدد الأقسام: <b>{len(apps)}</b>",
        kb.admin_mall_apps_keyboard(apps))


@bot.callback_query_handler(func=lambda c: c.data == "adm_mall_add_app")
def cb_adm_mall_add_app(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_mall_add_app")
    edit(call,
        "<b>إضافة قسم لخدمات VIP</b>\n\n"
        "أرسل: <code>الاسم|الإيموجي</code>\n\n"
        "مثال: <code>تيليجرام|📢</code>",
        kb.back("adm_mall_apps"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_mall_app_"))
def cb_adm_mall_view_app(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        app_id = int(call.data.split("_")[-1])
    except:
        return
    app = db.get_mall_app(app_id)
    if not app:
        bot.answer_callback_query(call.id, "القسم غير موجود")
        return
    services = db.get_mall_services(app_id, only_active=False)
    nm = f"{app['emoji']} {app['name']}" if app.get("emoji") else app['name']
    edit(call,
        f"<b>{nm}</b>\n\nعدد الخدمات: <b>{len(services)}</b>",
        kb.admin_mall_app_view(app_id, services))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_mall_del_app_"))
def cb_adm_mall_del_app(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    app_id = int(call.data.split("_")[-1])
    db.delete_mall_app(app_id)
    bot.answer_callback_query(call.id, "تم الحذف")
    cb_adm_mall_apps(call)


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_mall_add_svc_"))
def cb_adm_mall_add_svc(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        app_id = int(call.data.split("_")[-1])
    except:
        return
    sites = db.get_smm_sites(only_active=True)
    if not sites:
        bot.answer_callback_query(call.id, "⚠️ لا يوجد مواقع API نشطة، أضف موقع أولاً", show_alert=True)
        return
    # لو موقع واحد بس، روح على طول لإدخال البيانات
    if len(sites) == 1:
        set_state(call.from_user.id, "adm_mall_add_svc", app_id=app_id, site_id=sites[0]["id"])
        site_name = sites[0]["name"]
        edit(call,
            "<b>➕ إضافة خدمة لخدمات VIP</b>\n\n"
            f"الموقع: <b>{site_name}</b>\n\n"
            "أرسل: <code>SERVICE_ID|نقاط_لكل_1000</code>\n\n"
            "مثال: <code>1234|50</code>\n"
            "أو مع اسم مخصص: <code>1234|50|اسم_مخصص</code>",
            kb.back(f"adm_mall_app_{app_id}"))
        return
    # أكتر من موقع → اختار الموقع أولاً
    rows = []
    for s in sites:
        rows.append([_btn(f"🌐 {s['name']}", f"adm_mall_pick_site_{app_id}_{s['id']}", color="green")])
    rows.append([_btn("◀️ رجوع", f"adm_mall_app_{app_id}", color="blue")])
    edit(call,
        "<b>➕ إضافة خدمة لخدمات VIP</b>\n\n"
        "اختار الموقع اللي هتجيب منه الخدمة دي:",
        mk(*rows))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_mall_pick_site_"))
def cb_adm_mall_pick_site(call: CallbackQuery):
    """اختيار موقع API لخدمة VIP"""
    if not is_admin(call.from_user.id):
        return
    try:
        parts = call.data.replace("adm_mall_pick_site_", "").split("_")
        app_id = int(parts[0])
        site_id = int(parts[1])
    except:
        return
    site = db.get_smm_site(site_id)
    site_name = site["name"] if site else "—"
    set_state(call.from_user.id, "adm_mall_add_svc", app_id=app_id, site_id=site_id)
    edit(call,
        "<b>➕ إضافة خدمة لخدمات VIP</b>\n\n"
        f"الموقع المختار: <b>🌐 {site_name}</b>\n\n"
        "أرسل: <code>SERVICE_ID|نقاط_لكل_1000</code>\n\n"
        "مثال: <code>1234|50</code>\n"
        "أو مع اسم مخصص: <code>1234|50|اسم_مخصص</code>",
        kb.back(f"adm_mall_app_{app_id}"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_mall_svc_"))
def cb_adm_mall_view_svc(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    try:
        sid = int(call.data.split("_")[-1])
    except:
        return
    svc = db.get_mall_service(sid)
    if not svc:
        bot.answer_callback_query(call.id, "غير موجودة")
        return
    nm = f"{svc['emoji']} {svc['name']}" if svc.get("emoji") else svc['name']
    # جلب اسم الموقع
    site_id = svc["site_id"] if "site_id" in svc.keys() else None
    if site_id:
        site = db.get_smm_site(site_id)
        site_name = f"🌐 {site['name']}" if site else f"#{site_id}"
    else:
        default = smm._get_default_site()
        site_name = f"🌐 {default['name']} (افتراضي)" if default else "—"
    edit(call,
        f"<b>{nm}</b>\n\n"
        f"API ID: <code>{svc['api_service_id']}</code>\n"
        f"الموقع: {site_name}\n"
        f"السعر لكل 1000: <b>{svc['points_per_1000']:,}</b> نقطة\n"
        f"الحدود: {svc['min_qty']:,} — {svc['max_qty']:,}",
        mk(
            [_btn("🗑️ حذف الخدمة", f"adm_mall_del_svc_{sid}", color="red")],
            [_btn(" رجوع", f"adm_mall_app_{svc['mall_app_id']}", color="blue")],
        ))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_mall_del_svc_"))
def cb_adm_mall_del_svc(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    sid = int(call.data.split("_")[-1])
    svc = db.get_mall_service(sid)
    app_id = svc["mall_app_id"] if svc else None
    db.delete_mall_service(sid)
    bot.answer_callback_query(call.id, "تم الحذف")
    if app_id:
        call.data = f"adm_mall_app_{app_id}"
        cb_adm_mall_view_app(call)
    else:
        cb_adm_mall_apps(call)


# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "leaderboard")
def cb_leaderboard(call: CallbackQuery):
    top_pts   = db.get_leaderboard_points(10)
    top_orders = db.get_leaderboard_orders(10)
    medals = ["🥇", "🥈", "🥉"] + ["🔹"] * 7

    text = "<b>🏆 لوحة الصدارة</b>\n\n"
    text += "<b>💎 أكثر رصيداً:</b>\n"
    for i, u in enumerate(top_pts):
        nm = u["full_name"] or u["username"] or str(u["tg_id"])
        text += f"{medals[i]} {nm} — <b>{u['points']:,}</b> نقطة\n"

    text += "\n<b>📦 أكثر طلبات:</b>\n"
    for i, o in enumerate(top_orders):
        user = db.get_user(o["user_id"])
        nm = user["full_name"] if user else str(o["user_id"])
        text += f"{medals[i]} {nm} — <b>{o['cnt']:,}</b> طلب\n"

    edit(call, text, kb.back())


# ══════════════════════════════════════════════════════════════════
#   تتبع الطلب
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "track_order")
def cb_track_order(call: CallbackQuery):
    set_state(call.from_user.id, "track_order")
    # آخر 3 طلبات للمستخدم كاختصار
    recent = db.get_user_orders(call.from_user.id, limit=3)
    rows = []
    status_icons = {"pending": "⏳", "inprogress": "🔄", "completed": "✅",
                    "canceled": "❌", "partial": "⚠️"}
    for o in recent:
        ic = status_icons.get(o["status"].lower(), "•")
        rows.append([_btn(f"{ic} طلب #{o['id']} — {o['service_name'][:20]}",
                          f"track_quick_{o['id']}", color="blue")])
    rows.append([_btn(" رجوع", "back_main", color="blue")])
    edit(call,
        "<b>🔍 تتبع الطلب</b>\n\n"
        "أرسل رقم الطلب مباشرة،\n"
        "أو اختر من آخر طلباتك:",
        mk(*rows))


@bot.callback_query_handler(func=lambda c: c.data.startswith("track_quick_"))
def cb_track_quick(call: CallbackQuery):
    oid = int(call.data.split("_")[-1])
    _show_track_result(call.from_user.id, oid, call=call)


def _show_track_result(uid, oid, call=None, chat_id=None):
    o = db.get_order(oid)
    if not o or o["user_id"] != uid:
        txt = "❌ لم يتم العثور على الطلب!"
        if call:
            bot.answer_callback_query(call.id, txt, show_alert=True)
        else:
            send(chat_id, txt)
        return
    status_map = {
        "pending":    "⏳ في الانتظار",
        "inprogress": "🔄 جارٍ التنفيذ",
        "completed":  "✅ مكتمل",
        "canceled":   "❌ ملغي",
        "partial":    "⚠️ مكتمل جزئي",
    }
    # جلب حالة حية من API لو الطلب لسه شغال
    live_note = ""
    if o["api_order_id"] and o["status"] in ("pending", "inprogress"):
        try:
            site_id = o["site_id"] if "site_id" in o.keys() else None
            r = smm.get_status(o["api_order_id"], site_id)
            api_status = r.get("status", "")
            remains    = r.get("remains", "")
            start_count = r.get("start_count", "")
            if api_status:
                live_note = (f"\n<b>━━━━━━━━━━━━━━━</b>\n"
                             f"📡 <b>حالة API الآن:</b> {smm.arabic_status(api_status)}\n")
                if start_count:
                    live_note += f"🚀 البداية: {start_count}\n"
                if remains:
                    live_note += f"🔄 المتبقي: {remains}\n"
        except:
            pass
    approval = "⏳ ينتظر موافقة الأدمن" if o["pending_approval"] == 1 else "✅ موافق عليه"
    st = status_map.get(o["status"], o["status"])
    text = (
        f"<b>🔍 طلب #{oid}</b>\n\n"
        f"<b>━━━━━━━━━━━━━━━</b>\n"
        f"الخدمة: {o['service_name']}\n"
        f"القسم: {o['app_name'] or '—'}\n"
        f"الرابط: <code>{o['link']}</code>\n"
        f"الكمية: {o['quantity']:,}\n"
        f"النقاط: {o['points_used']:,}\n"
        f"الحالة: {st}\n"
        f"الموافقة: {approval}\n"
        f"التاريخ: {str(o['created_at'])[:16]}"
        f"{live_note}\n"
        f"<b>━━━━━━━━━━━━━━━</b>"
    )
    markup = mk(
        [_btn("🔄 تحديث الحالة", f"track_refresh_{oid}", color="green")],
        [_btn(" رجوع", "track_order", color="blue")],
    )
    if call:
        edit(call, text, markup)
    else:
        send(chat_id, text, markup)


@bot.callback_query_handler(func=lambda c: c.data.startswith("track_refresh_"))
def cb_track_refresh(call: CallbackQuery):
    oid = int(call.data.split("_")[-1])
    bot.answer_callback_query(call.id, "جارٍ التحديث...")
    _show_track_result(call.from_user.id, oid, call=call)


@bot.message_handler(func=lambda m: get_state(m.from_user.id).get("state") == "track_order")
def msg_track_order(msg: Message):
    uid = msg.from_user.id
    try:
        oid = int((msg.text or "").strip().lstrip("#"))
    except:
        send(msg.chat.id, "❌ رقم الطلب غير صحيح!")
        return
    clear_state(uid)
    _show_track_result(uid, oid, chat_id=msg.chat.id)


# ══════════════════════════════════════════════════════════════════
#   إدارة الكوبونات — أدمن
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "adm_coupons")
def cb_adm_coupons(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    coupons = db.get_all_coupons()
    text = f"<b>🎟️ الكوبونات ({len(coupons)})</b>\n\n"
    rows = []
    for c in coupons:
        st = "✅" if c["is_active"] else "❌"
        uses = "∞" if c["max_uses"] == -1 else f"{c['used_count']}/{c['max_uses']}"
        rows.append([_btn(f"{st} {c['code']}  —  {c['discount']}%  ({uses})",
                          f"adm_coupon_{c['id']}", color="blue" if c["is_active"] else "red")])
    rows.append([_btn("➕ إضافة كوبون", "adm_add_coupon", color="green")])
    rows.append([_btn(" رجوع", "adm_back", color="blue")])
    edit(call, text or "<b>🎟️ لا توجد كوبونات</b>", mk(*rows))


@bot.callback_query_handler(func=lambda c: c.data == "adm_add_coupon")
def cb_adm_add_coupon(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_add_coupon")
    edit(call,
        "<b>➕ إضافة كوبون جديد</b>\n\n"
        "أرسل بهذا الشكل:\n"
        "<code>الكود|نسبة الخصم%|عدد الاستخدامات</code>\n\n"
        "أمثلة:\n"
        "<code>SUMMER|20|100</code>  — خصم 20% لـ 100 شخص\n"
        "<code>VIP50|50|-1</code>  — خصم 50% غير محدود",
        kb.back("adm_coupons"))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_coupon_"))
def cb_adm_coupon_view(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cid = int(call.data.split("_")[-1])
    c = db.get_coupon_by_id(cid)
    if not c:
        bot.answer_callback_query(call.id, "الكوبون غير موجود")
        return
    st = "✅ نشط" if c["is_active"] else "❌ متوقف"
    uses = "غير محدود" if c["max_uses"] == -1 else f"{c['used_count']}/{c['max_uses']}"
    edit(call,
        f"<b>🎟️ {c['code']}</b>\n\n"
        f"الخصم: <b>{c['discount']}%</b>\n"
        f"الحالة: {st}\n"
        f"الاستخدامات: {uses}",
        mk(
            [_btn("✅/❌ تفعيل/إيقاف", f"adm_tog_coupon_{cid}", color="green")],
            [_btn("🗑️ حذف",            f"adm_del_coupon_{cid}", color="red")],
            [_btn(" رجوع",           "adm_coupons",           color="blue")],
        ))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_tog_coupon_"))
def cb_adm_tog_coupon(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cid = int(call.data.split("_")[-1])
    db.toggle_coupon(cid)
    bot.answer_callback_query(call.id, "تم التبديل")
    call.data = f"adm_coupon_{cid}"
    cb_adm_coupon_view(call)


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_del_coupon_"))
def cb_adm_del_coupon(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cid = int(call.data.split("_")[-1])
    db.delete_coupon(cid)
    bot.answer_callback_query(call.id, "تم الحذف")
    cb_adm_coupons(call)


# ── أدمن: إعدادات التقرير والتنبيهات ───────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_alerts_settings")
def cb_adm_alerts_settings(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    low = db.get_config("low_points_alert", "50")
    report = db.get_config("daily_report_enabled", "1")
    edit(call,
        f"<b>🔔 إعدادات التنبيهات والتقارير</b>\n\n"
        f"حد إشعار الرصيد المنخفض: <b>{low}</b> نقطة\n"
        f"التقرير اليومي: <b>{'✅ مفعّل' if report=='1' else '❌ متوقف'}</b>",
        mk(
            [_btn("✏️ تغيير حد الإشعار", "adm_set_low_alert",        color="blue")],
            [_btn(f"{'🔕 إيقاف' if report=='1' else '🔔 تفعيل'} التقرير اليومي",
                  "adm_toggle_daily_report", color="green" if report=="0" else "red")],
            [_btn("📊 إرسال تقرير الآن", "adm_send_report_now",       color="green")],
            [_btn(" رجوع",             "adm_back",                  color="blue")],
        ))


@bot.callback_query_handler(func=lambda c: c.data == "adm_toggle_daily_report")
def cb_adm_toggle_daily_report(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cur = db.get_config("daily_report_enabled", "1")
    db.set_config("daily_report_enabled", "0" if cur == "1" else "1")
    bot.answer_callback_query(call.id, "تم التبديل")
    cb_adm_alerts_settings(call)


@bot.callback_query_handler(func=lambda c: c.data == "adm_send_report_now")
def cb_adm_send_report_now(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    bot.answer_callback_query(call.id, "جارٍ الإرسال...")
    threading.Thread(target=send_daily_report, daemon=True).start()


@bot.callback_query_handler(func=lambda c: c.data == "adm_set_low_alert")
def cb_adm_set_low_alert(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    set_state(call.from_user.id, "adm_set_low_alert")
    edit(call,
        "<b>✏️ حد إشعار الرصيد المنخفض</b>\n\n"
        "أرسل الرقم (نقاط)، أو 0 لتعطيل الإشعار:",
        kb.back("adm_alerts_settings"))


# ══════════════════════════════════════════════════════════════════
#   نظام تقييم الخدمة ⭐
# ══════════════════════════════════════════════════════════════════



def auto_update_orders():
    while True:
        # ── متابعة طلبات SMM العادية ──────────────────────────────
        try:
            conn = db.get_conn()
            orders = conn.execute(
                "SELECT * FROM orders WHERE status IN ('pending','inprogress','in progress') "
                "AND pending_approval=0 AND api_order_id IS NOT NULL "
                "AND api_order_id != '' AND api_order_id != 'None'"
            ).fetchall()
            # ✅ FIX: طلبات وافق عليها الأدمن لكن فشل التنفيذ ولا يوجد api_order_id → يعاد المحاولة
            stuck_orders = conn.execute(
                "SELECT * FROM orders WHERE status='pending' AND pending_approval=0 "
                "AND (api_order_id IS NULL OR api_order_id='' OR api_order_id='None') "
                "AND datetime(updated_at) < datetime('now', '-3 minutes')"
            ).fetchall()
            conn.close()
            for o in stuck_orders:
                try:
                    site_id_val = o["site_id"] if "site_id" in o.keys() else None
                    api_svc = str(o["service_id"]).strip()
                    if not api_svc or api_svc in ("None", "", "0"):
                        db.add_points(o["user_id"], o["points_used"])
                        db.update_order(o["id"], "canceled")
                        try:
                            bot.send_message(o["user_id"],
                                f"<b>❌ فشل طلبك #{o['id']}</b>\n\nService ID غير مضبوط.\n<i>تم استرداد نقاطك.</i>",
                                parse_mode="HTML")
                        except: pass
                        continue
                    result = smm.create_order(api_svc, o["link"], o["quantity"], site_id_val)
                    raw_id = result.get("order")
                    api_id = str(raw_id) if raw_id not in (None, "", "None") else ""
                    err = result.get("error") or ("" if api_id else f"لم يُرجع الموقع رقم الطلب")
                    if err:
                        db.add_points(o["user_id"], o["points_used"])
                        db.update_order(o["id"], "canceled")
                        try:
                            bot.send_message(o["user_id"],
                                f"<b>❌ فشل تنفيذ طلبك #{o['id']}</b>\n\n{err}\n\n<i>تم استرداد نقاطك.</i>",
                                parse_mode="HTML")
                        except: pass
                    else:
                        db.update_order(o["id"], "inprogress", api_id)
                except Exception as stuck_e:
                    print(f"[stuck_order retry] {stuck_e}")
            # ✅ تنفيذ متوازي لتسريع متابعة الطلبات
            if orders:
                with ThreadPoolExecutor(max_workers=min(10, len(orders))) as executor:
                    def _check_order(o):
                        try:
                            site_id_val = o["site_id"] if "site_id" in o.keys() else None
                            r = smm.get_status(o["api_order_id"], site_id_val)
                            new_s = r.get("status", "").lower().replace(" ", "")
                            if not new_s or new_s == o["status"].lower().replace(" ", ""):
                                return
                            db.update_order(o["id"], new_s)
                            if new_s in ("completed", "partial", "canceled"):
                                fresh_order = db.get_order(o["id"])
                                if fresh_order and fresh_order.get("notified_done"):
                                    return
                                try:
                                    if new_s == "completed":
                                        txt = (f"<b>🎉 طلبك اكتمل بنجاح!</b>\n\n"
                                               f"<b>━━━━━━━━━━━━━━━</b>\n"
                                               f"📦 رقم الطلب: <b>#{o['id']}</b>\n"
                                               f"⚡ الخدمة: <b>{o['service_name']}</b>\n"
                                               f"🔢 الكمية: <b>{o['quantity']:,}</b>\n"
                                               f"<b>━━━━━━━━━━━━━━━</b>\n\n"
                                               f"✨ تم تنفيذ طلبك بالكامل، شكراً لثقتك بنا!\n"
                                               f"<i>💎 {get_bot_name()}</i>")
                                    elif new_s == "partial":
                                        txt = (f"<b>⚠️ طلبك مكتمل جزئياً</b>\n\n"
                                               f"طلب #{o['id']} — {o['service_name']}")
                                    else:
                                        txt = (f"<b>❌ تم إلغاء طلبك</b>\n\n"
                                               f"طلب #{o['id']}\n<i>تواصل مع الدعم.</i>")
                                    bot.send_message(o["user_id"], txt, parse_mode="HTML")
                                    db.mark_notified(o["id"])
                                    try:
                                        user_obj = db.get_user(o["user_id"])
                                        user_dict = dict(user_obj) if user_obj else {"full_name": "—", "tg_id": o["user_id"], "username": ""}
                                        channels = db.get_order_channels()
                                        if channels:
                                            status_ar = {"completed": "✅ مكتمل", "partial": "⚠️ مكتمل جزئياً", "canceled": "❌ ملغي"}.get(new_s, new_s)
                                            order_ref = f"F-{o['id']:07d}"
                                            uname_txt = f"(@{user_dict.get('username')})" if user_dict.get("username") else ""
                                            bot_link = f"https://t.me/{config.BOT_USERNAME.lstrip('@')}"
                                            ch_text = (
                                                f"<b>📦 تحديث طلب {get_bot_name()} #{order_ref}</b>\n\n"
                                                f"<b>الحالة:</b> {status_ar}\n"
                                                f"<b>━━━━━━━━━━━━━━━</b>\n"
                                                f"<b>المستخدم:</b> {user_dict.get('full_name','—')} {uname_txt} (<code>{user_dict.get('tg_id','—')}</code>)\n"
                                                f"<b>القسم:</b> {o.get('app_name') or '—'}\n"
                                                f"<b>الخدمة:</b> {o.get('service_name','—')}\n"
                                                f"<b>الكمية:</b> {o['quantity']:,}\n"
                                                f"<b>النقاط:</b> {o.get('points_used',0):,}\n"
                                                f"<b>التاريخ:</b> {datetime.now().strftime('%d-%m-%Y %H:%M')}\n"
                                                f"<b>━━━━━━━━━━━━━━━</b>"
                                            )
                                            markup = mk([ColoredButton(text="🤖 دخول البوت", url=bot_link, style="success")])
                                            for ch in channels:
                                                try:
                                                    bot.send_message(ch["channel_id"], ch_text, reply_markup=markup, parse_mode="HTML")
                                                except Exception as ch_e:
                                                    print(f"[channel notify error] {ch['channel_id']}: {ch_e}")
                                    except Exception as ch_err:
                                        print(f"[channel notify outer error] {ch_err}")
                                except Exception as notify_e:
                                    print(f"[notify error] {notify_e}")
                        except Exception as order_e:
                            print(f"[auto_update order error] {order_e}")
                    list(executor.map(_check_order, orders))
        except Exception as e:
            print(f"[auto_update error] {e}")

        # ── متابعة الخدمات المجانية وإشعار اكتمالها ──────────────
        try:
            conn3 = db.get_conn()
            free_orders = conn3.execute(
                "SELECT * FROM user_free_claims WHERE status IN ('pending','inprogress') "
                "AND api_order_id IS NOT NULL AND api_order_id != '' AND api_order_id != 'None'"
            ).fetchall()
            conn3.close()
            for fo in free_orders:
                try:
                    svc = db.get_free_service(fo["service_id"])
                    site_id_val = svc["site_id"] if svc and "site_id" in svc.keys() else None
                    r = smm.get_status(fo["api_order_id"], site_id_val)
                    new_s = r.get("status", "").lower().replace(" ", "")
                    if not new_s or new_s == fo["status"].lower().replace(" ", ""):  # ✅ FIX: أضفنا .lower()
                        continue
                    conn4 = db.get_conn()
                    conn4.execute("UPDATE user_free_claims SET status=? WHERE id=?", (new_s, fo["id"]))
                    conn4.commit()
                    conn4.close()
                    if new_s in ("completed", "partial", "canceled"):
                        svc_name = svc["name"] if svc else "خدمة مجانية"
                        if new_s == "completed":
                            txt = (
                                f"<b>🎉 طلبك المجاني اكتمل بنجاح!</b>\n\n"
                                f"<b>━━━━━━━━━━━━━━━</b>\n"
                                f"🎁 الخدمة: <b>{svc_name}</b>\n"
                                f"🔢 الكمية: <b>{fo['quantity']:,}</b>\n"
                                f"🔗 الرابط: <code>{fo['link']}</code>\n"
                                f"<b>━━━━━━━━━━━━━━━</b>\n\n"
                                f"✨ تم تنفيذ طلبك المجاني بالكامل!\n"
                                f"<i>💎 {get_bot_name()}</i>"
                            )
                        elif new_s == "partial":
                            txt = (
                                f"<b>⚠️ طلبك المجاني مكتمل جزئياً</b>\n\n"
                                f"الخدمة: {svc_name}\n"
                                f"الكمية: {fo['quantity']:,}"
                            )
                        else:
                            txt = (
                                f"<b>❌ تم إلغاء طلبك المجاني</b>\n\n"
                                f"الخدمة: {svc_name}\n"
                                f"<i>تواصل مع الدعم إذا كان هناك مشكلة.</i>"
                            )
                        try:
                            bot.send_message(fo["user_id"], txt, parse_mode="HTML")
                        except Exception as fn_e:
                            print(f"[free notify error] {fn_e}")
                except Exception as fe:
                    print(f"[free_update error] {fe}")
        except Exception as fe2:
            print(f"[free_update outer error] {fe2}")

        time.sleep(30)  # ✅ كل 30 ثانية لأسرع تنفيذ


# ══════════════════════════════════════════════════════════════════
#   رسالة ترحيب مخصصة للمستخدمين الجدد
# ══════════════════════════════════════════════════════════════════
DEFAULT_CUSTOM_WELCOME = (
    "👑 <b>أهلاً بك في PRIME SOCIAL</b>\n\n"
    "━━━━━━━━━━━━━━━━━━\n"
    "🚀 بوت رشق خدمات السوشيال ميديا\n"
    "━━━━━━━━━━━━━━━━━━\n\n"
    "✅ جودة مضمونة\n"
    "⚡ سرعة في التنفيذ\n"
    "🛡 أمان وموثوقية\n\n"
    "━━━━━━━━━━━━━━━━━━\n"
    "💰 رصيدك: <b>{points}</b> {cur_sym}\n"
    "━━━━━━━━━━━━━━━━━━\n\n"
)
DEFAULT_INACTIVE_MSG = (
    "👋 <b>اشتقنا إليك!</b>\n\n"
    "لم نرك منذ فترة في <b>{bot_name}</b> 😔\n\n"
    "━━━━━━━━━━━━━━━\n"
    "🎁 <b>ماذا ينتظرك؟</b>\n"
    "• هدايا يومية وأسبوعية مجانية\n"
    "• خدمات جديدة أُضيفت مؤخراً\n"
    "• عجلة الحظ — قد تربح 1000 نقطة!\n"
    "━━━━━━━━━━━━━━━\n\n"
    "عُد الآن واستفد من نقاطك 🔥"
)


def _send_custom_welcome(user_id, full_name):
    """يبعت رسالة ترحيب مخصصة للمستخدم الجديد"""
    try:
        template = db.get_config("custom_welcome_msg", "").strip() or DEFAULT_CUSTOM_WELCOME
        user = db.get_user(user_id)
        pts = user["points"] if user else 0
        cur = get_currency()
        text = (template
                .replace("{bot_name}", get_bot_name())
                .replace("{name}", full_name)
                .replace("{points}", f"{pts:,}")
                .replace("{cur_sym}", cur["symbol"]))
        bot_link = f"https://t.me/{config.BOT_USERNAME.lstrip('@')}?start=recharge"
        markup = mk([_btn("💳 ابدأ الآن — اشحن رصيدك", url=bot_link, color="green")])
        bot.send_message(user_id, text, reply_markup=markup, parse_mode="HTML")
    except:
        pass


def inactive_reminder_loop():
    """يبعت تذكير للمستخدمين النايمين كل 24 ساعة"""
    import time as _time
    while True:
        _time.sleep(86400)  # كل يوم
        try:
            if db.get_config("inactive_reminder_enabled", "0") != "1":
                continue
            days = int(db.get_config("inactive_reminder_days", "7"))
            from datetime import timedelta
            cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
            conn = db.get_conn()
            # ✅ FIX: نجيب المستخدمين اللي ما عملوش أي طلب من كذا يوم — بدل join_date (يكون عضو قديم لكن نشيط)
            users = conn.execute(
                "SELECT * FROM users WHERE is_banned=0 AND join_date < ? "
                "AND tg_id NOT IN ("
                "  SELECT DISTINCT user_id FROM orders WHERE created_at > ?"
                ")", (cutoff, cutoff)
            ).fetchall()
            conn.close()
            template = db.get_config("inactive_reminder_msg", "").strip() or DEFAULT_INACTIVE_MSG
            bot_link = f"https://t.me/{config.BOT_USERNAME.lstrip('@')}"
            markup = mk([_btn("🔥 عُد الآن", url=bot_link, color="green")])
            sent = 0
            for u in users:
                try:
                    text = template.replace("{bot_name}", get_bot_name()).replace("{name}", u["full_name"])
                    bot.send_message(u["tg_id"], text, reply_markup=markup, parse_mode="HTML")
                    sent += 1
                    _time.sleep(0.05)
                except:
                    pass
            print(f"[inactive_reminder] تم إرسال تذكير لـ {sent} مستخدم")
        except Exception as e:
            print(f"[inactive_reminder error] {e}")


# ── إعدادات الترحيب والتذكير في لوحة الأدمن ────────────────
@bot.callback_query_handler(func=lambda c: c.data == "adm_welcome_settings")
def cb_adm_welcome_settings(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    reminder = db.get_config("inactive_reminder_enabled", "0")
    days     = db.get_config("inactive_reminder_days", "7")
    edit(call,
        f"<b>⚙️ إعدادات الترحيب والتذكير</b>\n\n"
        f"📩 <b>رسالة الترحيب:</b> مخصصة\n"
        f"😴 <b>تذكير النايمين:</b> {'✅ مفعّل' if reminder=='1' else '❌ متوقف'}\n"
        f"⏰ <b>مدة الغياب للتذكير:</b> {days} يوم\n",
        mk(
            [_btn("✏️ تعديل رسالة الترحيب",  "adm_edit_welcome_msg",   color="blue")],
            [_btn("✏️ تعديل رسالة التذكير",   "adm_edit_inactive_msg",  color="blue")],
            [_btn("⏰ مدة الغياب (أيام)",      "adm_set_inactive_days",  color="blue")],
            [_btn(f"{'🔕 إيقاف' if reminder=='1' else '🔔 تفعيل'} التذكير التلقائي",
                  "adm_toggle_inactive",  color="red" if reminder=="1" else "green")],
            [_btn(" رجوع", "adm_back", color="blue")],
        ))


@bot.callback_query_handler(func=lambda c: c.data == "adm_toggle_inactive")
def cb_adm_toggle_inactive(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cur = db.get_config("inactive_reminder_enabled", "0")
    db.set_config("inactive_reminder_enabled", "0" if cur == "1" else "1")
    bot.answer_callback_query(call.id, "تم التبديل ✅")
    cb_adm_welcome_settings(call)


@bot.callback_query_handler(func=lambda c: c.data in ("adm_edit_welcome_msg", "adm_edit_inactive_msg", "adm_set_inactive_days"))
def cb_adm_edit_msgs(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    action = call.data
    if action == "adm_edit_welcome_msg":
        set_state(call.from_user.id, "adm_edit_welcome_msg")
        cur = db.get_config("custom_welcome_msg", "").strip() or DEFAULT_CUSTOM_WELCOME
        edit(call,
            f"<b>✏️ رسالة الترحيب الحالية:</b>\n\n{cur[:300]}...\n\n"
            f"<i>يمكنك استخدام {{name}} لاسم المستخدم و{{bot_name}} لاسم البوت</i>\n\n"
            f"أرسل النص الجديد:",
            mk([_btn(" رجوع", "adm_welcome_settings", color="blue")]))
    elif action == "adm_edit_inactive_msg":
        set_state(call.from_user.id, "adm_edit_inactive_msg")
        cur = db.get_config("inactive_reminder_msg", "").strip() or DEFAULT_INACTIVE_MSG
        edit(call,
            f"<b>✏️ رسالة التذكير الحالية:</b>\n\n{cur[:300]}...\n\n"
            f"<i>يمكنك استخدام {{name}} و{{bot_name}}</i>\n\n"
            f"أرسل النص الجديد:",
            mk([_btn(" رجوع", "adm_welcome_settings", color="blue")]))
    elif action == "adm_set_inactive_days":
        set_state(call.from_user.id, "adm_set_inactive_days")
        edit(call,
            "<b>⏰ مدة الغياب للتذكير</b>\n\nأرسل عدد الأيام (مثال: 7):",
            mk([_btn(" رجوع", "adm_welcome_settings", color="blue")]))


# ══════════════════════════════════════════════════════════════════
#   15. تشغيل
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "adm_set_base_orders")
def cb_adm_set_base_orders(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    current = db.get_config("base_orders_count", "0")
    edit(call,
        f"<b>🔢 الرقم الأساسي للطلبات</b>\n\n"
        f"الرقم الحالي: <b>{int(current):,}</b>\n\n"
        f"أرسل الرقم الجديد:\n"
        f"<i>(سيُضاف للطلبات الحقيقية في العداد)</i>",
        mk([_btn("◀️ رجوع", "adm_back", color="blue")]))
    set_state(call.from_user.id, "adm_set_base_orders")


# ── شحن سريع من إشعار النجوم ──
@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_quick_topup_"))
def cb_adm_quick_topup(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    parts = call.data.replace("adm_quick_topup_", "").split("_")
    uid = int(parts[0])
    pts = int(parts[1])
    conn = db.get_conn()
    conn.execute("UPDATE users SET points=points+? WHERE tg_id=?", (pts, uid))
    conn.commit()
    conn.close()
    user = db.get_user(uid)
    new_pts = user["points"] if user else pts
    bot.answer_callback_query(call.id, f"✅ تم شحن {pts:,} نقطة", show_alert=True)
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    except:
        pass
    try:
        bot.send_message(uid,
            f"<b>✅ تم شحن رصيدك!</b>\n\n"
            f"<b>+{pts:,} نقطة</b> 🎉\n\n"
            f"رصيدك الحالي: <b>{new_pts:,}</b> نقطة")
    except:
        pass


# ══════════════════════════════════════════════════════════════════
#   رابط هدية سريع — أدمن
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "adm_gift_link")
def cb_adm_gift_link(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    edit(call,
        "<b>🎁 إنشاء رابط هدية سريع</b>\n\n"
        "أرسل عدد النقاط والحد الأقصى للاستخدام:\n\n"
        "<code>النقاط|الحد_الأقصى</code>\n\n"
        "مثال: <code>100|50</code>\n"
        "أو: <code>200|0</code> (بلا حد)\n\n"
        "<i>سيتم توليد كود عشوائي تلقائياً</i>",
        mk([_btn(" رجوع", "adm_back", color="blue")]))
    set_state(call.from_user.id, "adm_gift_link_create")


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_gift_toggle_"))
def cb_adm_gift_toggle(call: CallbackQuery):
    """تفعيل/إيقاف رابط هدية"""
    if not is_admin(call.from_user.id):
        return
    code = call.data.replace("adm_gift_toggle_", "")
    conn = db.get_conn()
    lnk = conn.execute("SELECT * FROM invite_links WHERE code=?", (code,)).fetchone()
    if lnk:
        new_val = 0 if lnk["is_active"] else 1
        conn.execute("UPDATE invite_links SET is_active=? WHERE code=?", (new_val, code))
        conn.commit()
        bot.answer_callback_query(call.id, "✅ تم التبديل")
    conn.close()
    cb_adm_invites(call)


# ══════════════════════════════════════════════════════════════════
#   16. خصم نقاط من الجميع — أدمن
# ══════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data == "adm_bulk_deduct")
def cb_adm_bulk_deduct(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cur_symbol = get_currency()["symbol"]
    total_users = db.get_users_count()
    edit(call,
        f"<b>💸 خصم من الجميع</b>\n\n"
        f"<b>عدد المستخدمين:</b> {total_users:,}\n\n"
        f"<b>تحذير:</b> سيتم خصم المبلغ من كل المستخدمين الذين لديهم رصيد كافٍ.\n"
        f"المستخدمون الذين ليس لديهم رصيد كافٍ لن يُخصم منهم شيء.\n\n"
        f"أرسل عدد {cur_symbol} للخصم من الجميع:",
        mk(
            [_btn(" رجوع", "adm_back", color="blue")],
        ))
    set_state(call.from_user.id, "adm_bulk_deduct")


@bot.callback_query_handler(func=lambda c: c.data == "adm_currency")
def cb_adm_currency(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    cur = db.get_config("currency_type", "points")
    rows = []
    for key, info in CURRENCY_OPTIONS.items():
        mark = "✅" if key == cur else ""
        rows.append([_btn(f"{mark} {info['name']} ({info['symbol']})", f"adm_set_currency_{key}",
                          color="green" if key == cur else "blue")])
    rows.append([_btn(" رجوع", "adm_back", color="blue")])
    edit(call,
        f"<b>💱 نوع العملة</b>\n\n"
        f"العملة الحالية: <b>{CURRENCY_OPTIONS.get(cur, CURRENCY_OPTIONS['points'])['name']}</b>\n\n"
        f"اختر العملة الجديدة:",
        mk(*rows))


@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_set_currency_"))
def cb_adm_set_currency(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    key = call.data.replace("adm_set_currency_", "")
    if key not in CURRENCY_OPTIONS:
        bot.answer_callback_query(call.id, "عملة غير معروفة")
        return
    db.set_config("currency_type", key)
    info = CURRENCY_OPTIONS[key]
    bot.answer_callback_query(call.id, f"تم التحويل إلى {info['name']}", show_alert=True)
    cb_adm_currency(call)


# ══════════════════════════════════════════════════════════════════
#   اشعار لما مستخدم يحظر البوت
# ══════════════════════════════════════════════════════════════════
@bot.my_chat_member_handler()
def handle_chat_member(update):
    try:
        new_status = update.new_chat_member.status
        old_status = update.old_chat_member.status
        user = update.from_user

        # لما يحظر البوت
        if new_status == "kicked" and old_status != "kicked":
            u = db.get_user(user.id)
            pts = u["points"] if u else 0
            uname = f"@{user.username}" if user.username else "—"
            text = (
                f"<b>🚫 مستخدم حظر البوت</b>\n\n"
                f"<b>الاسم:</b> {user.full_name}\n"
                f"<b>المعرف:</b> <code>{user.id}</code>\n"
                f"<b>اليوزر:</b> {uname}\n"
                f"<b>رصيده:</b> {pts:,} نقطة\n"
                f"<b>الوقت:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            )
            # ── إرسال لقناة سجل المستخدمين ──
            send_to_users_log_channels(text)

        # لما يرجع ويفتح البوت تاني
        elif new_status == "member" and old_status == "kicked":
            uname = f"@{user.username}" if user.username else "—"
            text = (
                f"<b>✅ مستخدم رجع فتح البوت</b>\n\n"
                f"<b>الاسم:</b> {user.full_name}\n"
                f"<b>المعرف:</b> <code>{user.id}</code>\n"
                f"<b>اليوزر:</b> {uname}"
            )
            # ── إرسال لقناة سجل المستخدمين ──
            send_to_users_log_channels(text)
    except:
        pass


# ══════════════════════════════════════════════════════════════════
#   15. تشغيل
# ══════════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════════
# Phase 3c — ربط الأزرار الـ 22 الباقية بوظائف فعلية
# ═══════════════════════════════════════════════════════════════════

import secrets as _v49_secrets


def _v49_back_kb():
    """زر رجوع للوحة v49"""
    m = InlineKeyboardMarkup()
    m.add(InlineKeyboardButton("⬅ رجوع للوحة v49", callback_data="adm_v49_panel"))
    return m


# ────────── 👑 VIP ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_addvip")
def cb_v49_addvip(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_addvip")
    edit(call, "⭐ <b>تفعيل VIP</b>\n\nأرسل أيدي المستخدم.", _v49_back_kb())

@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_addvip", content_types=["text"])
def on_v49_addvip(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        uid = int((m.text or "").strip())
        vips = v49db.get("vips", []) or []
        if uid not in vips:
            vips.append(uid); v49db.set("vips", vips)
        bot.reply_to(m, f"✅ تم تفعيل VIP لـ <code>{uid}</code>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)

@bot.callback_query_handler(func=lambda c: c.data == "v49_lesvip")
def cb_v49_lesvip(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_lesvip")
    edit(call, "➖ <b>إلغاء VIP</b>\n\nأرسل أيدي المستخدم.", _v49_back_kb())

@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_lesvip", content_types=["text"])
def on_v49_lesvip(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        uid = int((m.text or "").strip())
        vips = v49db.get("vips", []) or []
        if uid in vips:
            vips.remove(uid); v49db.set("vips", vips)
        bot.reply_to(m, f"✅ تم إلغاء VIP لـ <code>{uid}</code>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)


# ────────── عدد الدعوات للـ VIP ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_vip_thresh")
def cb_v49_vip_thresh(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    cur = v49db.get("vip_threshold", 50)
    set_state(call.from_user.id, "v49_awaiting_vip_thresh")
    edit(call, f"🎯 <b>عدد الدعوات للـ VIP</b>\n\nالحالي: <b>{cur}</b>\n\nأرسل العدد الجديد.", _v49_back_kb())

@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_vip_thresh", content_types=["text"])
def on_v49_vip_thresh(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        n = int((m.text or "").strip())
        v49db.set("vip_threshold", n)
        bot.reply_to(m, f"✅ تم تعيين حد VIP إلى <b>{n}</b>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)


# ────────── 📦 رابط هدية نقاط ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_gift_link")
def cb_v49_gift_link(call: CallbackQuery):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_gift_pts")
    edit(call, "🎁 <b>صنع رابط هدية نقاط</b>\n\nأرسل عدد النقاط التي تمنحها لكل من يفتح الرابط.", _v49_back_kb())

@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_gift_pts", content_types=["text"])
def on_v49_gift_pts(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        pts = int((m.text or "").strip())
        code = _v49_secrets.token_urlsafe(6)
        gifts = v49db.get("gift_links", {}) or {}
        gifts[code] = {"points": pts, "created_by": m.from_user.id, "claimed": []}
        v49db.set("gift_links", gifts)
        try:
            uname = (bot.get_me().username or "").lstrip("@")
        except Exception:
            uname = config.BOT_USERNAME or "bot"
        link = f"https://t.me/{uname}?start=gift_{code}"
        bot.reply_to(m, f"✅ <b>رابط الهدية:</b>\n<code>{link}</code>\n\n💰 <b>النقاط:</b> {pts:,}", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)


# ────────── إعداد قنوات ──────────
def _v49_setch_handler(call, kind, key, title):
    set_state(call.from_user.id, f"v49_awaiting_ch_{kind}")
    cur = v49db.get(key, "غير محدد")
    edit(call, f"📢 <b>{title}</b>\n\nالحالي: <code>{cur}</code>\n\nأرسل @يوزرنيم القناة أو الآيدي.", _v49_back_kb())

@bot.callback_query_handler(func=lambda c: c.data == "v49_chset_orders_channel")
def cb_v49_orders_ch(call):
    if not _is_v49_admin(call.from_user.id): return
    _v49_setch_handler(call, "orders", "orders_channel", "قناة الطلبات")

@bot.callback_query_handler(func=lambda c: c.data == "v49_chset_logs_channel")
def cb_v49_logs_ch(call):
    if not _is_v49_admin(call.from_user.id): return
    _v49_setch_handler(call, "logs", "logs_channel", "قناة سجل الأزرار")

@bot.message_handler(
    func=lambda m: get_state(m.from_user.id) in ("v49_awaiting_ch_orders", "v49_awaiting_ch_logs"),
    content_types=["text"]
)
def on_v49_set_ch(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    st = get_state(m.from_user.id)
    key = "orders_channel" if st.endswith("_orders") else "logs_channel"
    v49db.set(key, (m.text or "").strip())
    bot.reply_to(m, f"✅ تم الحفظ: <code>{m.text}</code>", parse_mode="HTML")
    clear_state(m.from_user.id)


# ────────── الدعم الفني ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_set_support")
def cb_v49_set_support(call):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_support")
    cur = v49db.get("support_text", "غير محدد")
    edit(call, f"🆘 <b>نص الدعم الفني</b>\n\nالحالي:\n{cur}\n\nأرسل النص الجديد.", _v49_back_kb())

@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_support", content_types=["text"])
def on_v49_set_support(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    v49db.set("support_text", m.text or "")
    bot.reply_to(m, "✅ تم الحفظ")
    clear_state(m.from_user.id)


# ────────── قنوات البوت ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_set_channels")
def cb_v49_set_channels(call):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_channels")
    cur = v49db.get("bot_channels", []) or []
    cur_t = "\n".join(f"• {c}" for c in cur) if cur else "لا توجد"
    edit(call, f"📡 <b>قنوات البوت</b>\n\nالحالية:\n{cur_t}\n\nأرسل القنوات مفصولة بفاصلة أو سطر.", _v49_back_kb())

@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_channels", content_types=["text"])
def on_v49_set_channels(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    raw = (m.text or "").replace(",", "\n")
    chans = [x.strip() for x in raw.split("\n") if x.strip()]
    v49db.set("bot_channels", chans)
    bot.reply_to(m, f"✅ تم حفظ {len(chans)} قناة")
    clear_state(m.from_user.id)


# ────────── زر القناة / الإيموجي ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_set_channel_btn")
def cb_v49_set_channel_btn(call):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_chbtn")
    cur = v49db.get("channel_btn", {"text": "قناة البوت", "url": ""})
    edit(call, f"🔗 <b>إعداد زر قناة البوت</b>\n\nالحالي: {cur.get('text')} → {cur.get('url') or 'بدون'}\n\nأرسل بالصيغة:\n<code>نص الزر|الرابط</code>", _v49_back_kb())

@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_chbtn", content_types=["text"])
def on_v49_set_chbtn(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    parts = (m.text or "").split("|", 1)
    if len(parts) != 2:
        bot.reply_to(m, "❌ الصيغة: <code>نص|رابط</code>", parse_mode="HTML"); return
    v49db.set("channel_btn", {"text": parts[0].strip(), "url": parts[1].strip()})
    bot.reply_to(m, "✅ تم الحفظ")
    clear_state(m.from_user.id)

@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_set_emojis")
def cb_v49_set_emojis(call):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_emojis")
    cur = v49db.get("custom_emojis", "⚡🔥🌟")
    edit(call, f"😀 <b>إعداد الإيموجي المخصص</b>\n\nالحالي: {cur}\n\nأرسل سلسلة إيموجي (بدون فواصل).", _v49_back_kb())

@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_emojis", content_types=["text"])
def on_v49_set_emojis(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    v49db.set("custom_emojis", (m.text or "").strip())
    bot.reply_to(m, "✅ تم الحفظ")
    clear_state(m.from_user.id)


# ────────── الاشتراك الإجباري ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_setforce")
def cb_v49_setforce(call):
    if not _is_v49_admin(call.from_user.id): return
    fsub = v49db.get("fsub_channels", []) or []
    cur_t = "\n".join(f"• {c}" for c in fsub) if fsub else "لا توجد"
    kb_ = InlineKeyboardMarkup()
    kb_.add(InlineKeyboardButton("➕ إضافة قناة", callback_data="v49_fsub_add"))
    kb_.add(InlineKeyboardButton("🗑 مسح الكل", callback_data="v49_fsub_clear"))
    kb_.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_v49_panel"))
    edit(call, f"🔒 <b>قنوات الاشتراك الإجباري</b>\n\n{cur_t}", kb_)

@bot.callback_query_handler(func=lambda c: c.data == "v49_fsub_add")
def cb_v49_fsub_add(call):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_fsub")
    edit(call, "➕ أرسل @يوزرنيم القناة (واحدة).", _v49_back_kb())

@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_fsub", content_types=["text"])
def on_v49_fsub_add(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    ch = (m.text or "").strip()
    if ch:
        fsub = v49db.get("fsub_channels", []) or []
        if ch not in fsub: fsub.append(ch)
        v49db.set("fsub_channels", fsub)
        bot.reply_to(m, f"✅ تمت الإضافة: {ch}")
    clear_state(m.from_user.id)

@bot.callback_query_handler(func=lambda c: c.data == "v49_fsub_clear")
def cb_v49_fsub_clear(call):
    if not _is_v49_admin(call.from_user.id): return
    v49db.set("fsub_channels", [])
    bot.answer_callback_query(call.id, "✅ تم المسح", show_alert=True)
    cb_v49_setforce(call)

@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_fsub_stats")
def cb_v49_fsub_stats(call):
    if not _is_v49_admin(call.from_user.id): return
    fsub = v49db.get("fsub_channels", []) or []
    txt = (
        "📊 <b>إحصائيات الاشتراك الإجباري</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"📡 قنوات مفعّلة: <b>{len(fsub)}</b>\n"
    )
    for c in fsub: txt += f"• {c}\n"
    edit(call, txt, _v49_back_kb())


# ────────── إعدادات الشحن ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_charge_panel")
def cb_v49_charge_panel(call):
    if not _is_v49_admin(call.from_user.id): return
    stars = v49db.get("charge_stars_rate", 600)
    cash  = v49db.get("charge_cash_rate", 150000)
    usdt  = v49db.get("charge_usdt_rate", 150000)
    wallet= v49db.get("charge_usdt_wallet", "غير محدد")
    cash_n= v49db.get("charge_cash_contact", "غير محدد")
    txt = (
        "💳 <b>إعدادات الشحن</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"⭐ 1 نجمة = {stars} نقطة\n"
        f"💵 1$ = {cash} نقطة\n"
        f"💰 1 USDT = {usdt} نقطة\n"
        f"💳 فودافون: {cash_n}\n"
        f"🔗 USDT: {wallet}"
    )
    kb_ = InlineKeyboardMarkup(row_width=1)
    kb_.add(InlineKeyboardButton("⭐ سعر النجوم", callback_data="v49_chset_stars"))
    kb_.add(InlineKeyboardButton("💵 سعر الكاش", callback_data="v49_chset_cash"))
    kb_.add(InlineKeyboardButton("💰 سعر USDT", callback_data="v49_chset_usdt"))
    kb_.add(InlineKeyboardButton("💳 رقم فودافون", callback_data="v49_chset_cashn"))
    kb_.add(InlineKeyboardButton("🔗 محفظة USDT", callback_data="v49_chset_wallet"))
    kb_.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_v49_panel"))
    edit(call, txt, kb_)

_V49_CHARGE_MAP = {
    "v49_chset_stars":  ("charge_stars_rate",  "سعر النجوم (نجمة = كم نقطة)", int),
    "v49_chset_cash":   ("charge_cash_rate",   "سعر الكاش ($ = كم نقطة)",    int),
    "v49_chset_usdt":   ("charge_usdt_rate",   "سعر USDT (USDT = كم نقطة)",   int),
    "v49_chset_cashn":  ("charge_cash_contact","رقم فودافون كاش",                str),
    "v49_chset_wallet":("charge_usdt_wallet", "محفظة USDT",                       str),
}

@bot.callback_query_handler(func=lambda c: c.data in _V49_CHARGE_MAP)
def cb_v49_chset(call):
    if not _is_v49_admin(call.from_user.id): return
    key, title, _ = _V49_CHARGE_MAP[call.data]
    set_state(call.from_user.id, f"v49_awaiting_charge:{call.data}")
    cur = v49db.get(key, "-")
    edit(call, f"✏️ <b>{title}</b>\n\nالحالي: <code>{cur}</code>\n\nأرسل القيمة الجديدة.", _v49_back_kb())

@bot.message_handler(
    func=lambda m: (get_state(m.from_user.id) or "").startswith("v49_awaiting_charge:"),
    content_types=["text"]
)
def on_v49_chset(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    st = get_state(m.from_user.id) or ""
    cb_key = st.split(":", 1)[-1]
    if cb_key not in _V49_CHARGE_MAP:
        clear_state(m.from_user.id); return
    key, title, tcast = _V49_CHARGE_MAP[cb_key]
    try:
        val = tcast((m.text or "").strip())
        v49db.set(key, val)
        bot.reply_to(m, f"✅ تم حفظ {title}: <code>{val}</code>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)


# ────────── إعدادات الخدمات (sub-menu) ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_svc_panel")
def cb_v49_svc_panel(call):
    if not _is_v49_admin(call.from_user.id): return
    try:
        conn = db.get_conn()
        n_sites = conn.execute("SELECT COUNT(*) FROM smm_sites").fetchone()[0]
        n_svcs  = conn.execute("SELECT COUNT(*) FROM smm_services").fetchone()[0]
        conn.close()
    except Exception:
        n_sites = n_svcs = 0
    txt = (
        "🛠 <b>إعدادات الخدمات</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"🌐 مواقع SMM: <b>{n_sites}</b>\n"
        f"📦 الخدمات: <b>{n_svcs}</b>\n\n"
        "تتم إدارة الخدمات بالتفصيل من لوحة FLEX الرئيسية."
    )
    kb_ = InlineKeyboardMarkup(row_width=1)
    kb_.add(InlineKeyboardButton("🏪 فتح لوحة FLEX", callback_data="adm_flex_panel"))
    kb_.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_v49_panel"))
    edit(call, txt, kb_)


# ────────── إعدادات المتجر (Market) ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_market_settings")
def cb_v49_market_settings(call):
    if not _is_v49_admin(call.from_user.id): return
    enabled = v49db.get("market_enabled", True)
    fee = v49db.get("market_fee", 5)
    min_p = v49db.get("market_min_price", 100)
    txt = (
        "🏪 <b>إعدادات المتجر P2P</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"⚡ الحالة: {'✅ مفعّل' if enabled else '❌ معطّل'}\n"
        f"💰 عمولة البيع: <b>{fee}%</b>\n"
        f"📉 الحد الأدنى للسعر: <b>{min_p}</b> نقطة"
    )
    kb_ = InlineKeyboardMarkup(row_width=1)
    kb_.add(InlineKeyboardButton(
        "❌ تعطيل المتجر" if enabled else "✅ تفعيل المتجر",
        callback_data="v49_market_toggle"
    ))
    kb_.add(InlineKeyboardButton("💰 تعديل العمولة", callback_data="v49_market_fee"))
    kb_.add(InlineKeyboardButton("📉 الحد الأدنى للسعر", callback_data="v49_market_min"))
    kb_.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_v49_panel"))
    edit(call, txt, kb_)

@bot.callback_query_handler(func=lambda c: c.data == "v49_market_toggle")
def cb_v49_market_toggle(call):
    if not _is_v49_admin(call.from_user.id): return
    cur = v49db.get("market_enabled", True)
    v49db.set("market_enabled", not cur)
    bot.answer_callback_query(call.id, f"✅ المتجر: {'مفعّل' if not cur else 'معطّل'}")
    cb_v49_market_settings(call)

@bot.callback_query_handler(func=lambda c: c.data == "v49_market_fee")
def cb_v49_market_fee(call):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_market_fee")
    edit(call, "💰 أرسل عمولة البيع (%) — رقم فقط.", _v49_back_kb())

@bot.callback_query_handler(func=lambda c: c.data == "v49_market_min")
def cb_v49_market_min(call):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_market_min")
    edit(call, "📉 أرسل الحد الأدنى للسعر (بالنقاط).", _v49_back_kb())

@bot.message_handler(
    func=lambda m: get_state(m.from_user.id) in ("v49_awaiting_market_fee", "v49_awaiting_market_min"),
    content_types=["text"]
)
def on_v49_market_num(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    st = get_state(m.from_user.id)
    key = "market_fee" if st.endswith("fee") else "market_min_price"
    try:
        v = int((m.text or "").strip())
        v49db.set(key, v)
        bot.reply_to(m, f"✅ تم حفظ: <code>{v}</code>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)


# ────────── إعدادات المكافآت ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_rewards_panel")
def cb_v49_rewards(call):
    if not _is_v49_admin(call.from_user.id): return
    daily = v49db.get("reward_daily", 100)
    ref   = v49db.get("reward_referral", 50)
    welc  = v49db.get("reward_welcome", 200)
    txt = (
        "🎁 <b>إعدادات المكافآت</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"🌟 مكافأة الترحيب: <b>{welc:,}</b> نقطة\n"
        f"📅 المكافأة اليومية: <b>{daily:,}</b> نقطة\n"
        f"👥 مكافأة الدعوة: <b>{ref:,}</b> نقطة"
    )
    kb_ = InlineKeyboardMarkup(row_width=1)
    kb_.add(InlineKeyboardButton("🌟 تعديل الترحيب", callback_data="v49_rw_welcome"))
    kb_.add(InlineKeyboardButton("📅 تعديل اليومية", callback_data="v49_rw_daily"))
    kb_.add(InlineKeyboardButton("👥 تعديل الدعوة", callback_data="v49_rw_ref"))
    kb_.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_v49_panel"))
    edit(call, txt, kb_)

_V49_RW_MAP = {
    "v49_rw_welcome": ("reward_welcome", "مكافأة الترحيب"),
    "v49_rw_daily":   ("reward_daily",   "المكافأة اليومية"),
    "v49_rw_ref":     ("reward_referral","مكافأة الدعوة"),
}

@bot.callback_query_handler(func=lambda c: c.data in _V49_RW_MAP)
def cb_v49_rw(call):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, f"v49_awaiting_rw:{call.data}")
    key, title = _V49_RW_MAP[call.data]
    cur = v49db.get(key, "-")
    edit(call, f"✏️ <b>{title}</b>\n\nالحالي: <code>{cur}</code>\n\nأرسل العدد الجديد.", _v49_back_kb())

@bot.message_handler(
    func=lambda m: (get_state(m.from_user.id) or "").startswith("v49_awaiting_rw:"),
    content_types=["text"]
)
def on_v49_rw(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    st = get_state(m.from_user.id) or ""
    cb_k = st.split(":", 1)[-1]
    if cb_k not in _V49_RW_MAP:
        clear_state(m.from_user.id); return
    key, title = _V49_RW_MAP[cb_k]
    try:
        v = int((m.text or "").strip())
        v49db.set(key, v)
        bot.reply_to(m, f"✅ تم حفظ {title}: <b>{v:,}</b>", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)


# ────────── إدارة المهام ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_tasks_panel")
def cb_v49_tasks_panel(call):
    if not _is_v49_admin(call.from_user.id): return
    tasks = v49db.get("tasks", []) or []
    txt = (
        "📋 <b>إدارة المهام</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"📝 عدد المهام: <b>{len(tasks)}</b>\n\n"
    )
    for i, t in enumerate(tasks[:10], 1):
        try:
            txt += f"{i}. {t.get('title','-')} — {t.get('reward',0)} نقطة\n"
        except Exception:
            pass
    kb_ = InlineKeyboardMarkup(row_width=1)
    kb_.add(InlineKeyboardButton("➕ إضافة مهمة", callback_data="v49_task_add"))
    kb_.add(InlineKeyboardButton("🗑 مسح كل المهام", callback_data="v49_task_clear"))
    kb_.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_v49_panel"))
    edit(call, txt, kb_)

@bot.callback_query_handler(func=lambda c: c.data == "v49_task_add")
def cb_v49_task_add(call):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_task")
    edit(call, "➕ أرسل بالصيغة:\n<code>العنوان|الرابط|المكافأة</code>", _v49_back_kb())

@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_task", content_types=["text"])
def on_v49_task_add(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        parts = (m.text or "").split("|")
        if len(parts) < 3:
            bot.reply_to(m, "❌ الصيغة: <code>عنوان|رابط|مكافأة</code>", parse_mode="HTML"); return
        title = parts[0].strip(); url = parts[1].strip(); rew = int(parts[2].strip())
        tasks = v49db.get("tasks", []) or []
        tid = _v49_secrets.token_hex(4)
        tasks.append({"id": tid, "title": title, "url": url, "reward": rew})
        v49db.set("tasks", tasks)
        bot.reply_to(m, f"✅ تمت الإضافة (ID: <code>{tid}</code>)", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)

@bot.callback_query_handler(func=lambda c: c.data == "v49_task_clear")
def cb_v49_task_clear(call):
    if not _is_v49_admin(call.from_user.id): return
    v49db.set("tasks", [])
    bot.answer_callback_query(call.id, "✅ تم المسح", show_alert=True)
    cb_v49_tasks_panel(call)


# ────────── إخفاء/إظهار الأزرار ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_visibility")
def cb_v49_vis(call):
    if not _is_v49_admin(call.from_user.id): return
    vis = v49db.get("button_visibility", {}) or {}
    sections = [
        ("smm",    "🌐 SMM"),
        ("market", "🏪 المتجر"),
        ("tasks",  "📋 المهام"),
        ("sessions","📱 الجلسات"),
        ("rewards","🎁 المكافآت"),
        ("charge", "💳 الشحن"),
    ]
    txt = "👁 <b>إخفاء/إظهار الأزرار</b>\n\nاضغط على القسم لإبدال حالته:"
    kb_ = InlineKeyboardMarkup(row_width=1)
    for k, label in sections:
        on = vis.get(k, True)
        kb_.add(InlineKeyboardButton(
            f"{'✅' if on else '❌'} {label}",
            callback_data=f"v49_vis_{k}"
        ))
    kb_.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_v49_panel"))
    edit(call, txt, kb_)

@bot.callback_query_handler(func=lambda c: c.data.startswith("v49_vis_"))
def cb_v49_vis_toggle(call):
    if not _is_v49_admin(call.from_user.id): return
    k = call.data.replace("v49_vis_", "")
    vis = v49db.get("button_visibility", {}) or {}
    vis[k] = not vis.get(k, True)
    v49db.set("button_visibility", vis)
    cb_v49_vis(call)


# ────────── لوحة تخصيص الأزرار ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_adm_btn_panel")
def cb_v49_btn_panel(call):
    if not _is_v49_admin(call.from_user.id): return
    keys_data = v49db.get("btn_keys", {}) or {}
    txt = (
        "🎨 <b>لوحة تخصيص الأزرار</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"🔨 أزرار معدّلة: <b>{len(keys_data)}</b>\n\n"
        "تعديل عنوان أو لون أي زر داخل البوت.\n"
        "أرسل بالصيغة لتعديل زر:\n"
        "<code>callback_data|النص الجديد|اللون</code>\n\n"
        "مثال: <code>v49_stats|إحصائيات|green</code>"
    )
    kb_ = InlineKeyboardMarkup(row_width=1)
    kb_.add(InlineKeyboardButton("✏️ تعديل زر", callback_data="v49_btn_edit"))
    kb_.add(InlineKeyboardButton("🔄 إعادة تعيين الكل", callback_data="v49_btn_reset"))
    kb_.add(InlineKeyboardButton("⬅ رجوع", callback_data="adm_v49_panel"))
    edit(call, txt, kb_)

@bot.callback_query_handler(func=lambda c: c.data == "v49_btn_edit")
def cb_v49_btn_edit(call):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_btn_edit")
    edit(call, "✏️ أرسل بالصيغة:\n<code>callback_data|النص|اللون</code>", _v49_back_kb())

@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_btn_edit", content_types=["text"])
def on_v49_btn_edit(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    try:
        parts = (m.text or "").split("|")
        if len(parts) < 3:
            bot.reply_to(m, "❌ الصيغة: <code>cb|نص|لون</code>", parse_mode="HTML"); return
        cb_k = parts[0].strip(); label = parts[1].strip(); color = parts[2].strip()
        keys_data = v49db.get("btn_keys", {}) or {}
        keys_data[cb_k] = {"label": label, "color": color}
        v49db.set("btn_keys", keys_data)
        bot.reply_to(m, f"✅ تم تعديل الزر {cb_k}")
    except Exception as e:
        bot.reply_to(m, f"❌ {e}")
    finally:
        clear_state(m.from_user.id)

@bot.callback_query_handler(func=lambda c: c.data == "v49_btn_reset")
def cb_v49_btn_reset(call):
    if not _is_v49_admin(call.from_user.id): return
    v49db.set("btn_keys", {})
    bot.answer_callback_query(call.id, "✅ تمت إعادة التعيين", show_alert=True)
    cb_v49_btn_panel(call)


# ────────── مغادرة السيشنات ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_leave")
def cb_v49_leave(call):
    if not _is_v49_admin(call.from_user.id): return
    set_state(call.from_user.id, "v49_awaiting_leave_ch")
    edit(call, "🚪 <b>مغادرة الجلسات من قناة</b>\n\nأرسل @يوزرنيم أو الرابط.", _v49_back_kb())

@bot.message_handler(func=lambda m: get_state(m.from_user.id) == "v49_awaiting_leave_ch", content_types=["text"])
def on_v49_leave(m: Message):
    if not _is_v49_admin(m.from_user.id): return
    ch = (m.text or "").strip()
    clear_state(m.from_user.id)
    try:
        async def _do_leave(_app, _ch):
            try: await _app.leave_chat(_ch); return True
            except Exception: return False
        ok = fail = 0
        for app in list(_active_sessions()):
            try:
                if run_async(_do_leave(app, ch), timeout=20): ok += 1
                else: fail += 1
            except Exception:
                fail += 1
        bot.reply_to(m, f"✅ تمت المغادرة\n✅ نجح: {ok} | ❌ فشل: {fail}")
    except Exception as e:
        bot.reply_to(m, f"⚠️ {e}\n\nالوظيفة تتطلب جلسات نشطة.")

@bot.callback_query_handler(func=lambda c: c.data == "v49_lvall")
def cb_v49_lvall(call):
    if not _is_v49_admin(call.from_user.id): return
    try:
        async def _do_leave_all(_app):
            try:
                cnt = 0
                async for d in _app.get_dialogs():
                    try:
                        await _app.leave_chat(d.chat.id); cnt += 1
                    except Exception:
                        pass
                return cnt
            except Exception:
                return 0
        total = 0
        for app in list(_active_sessions()):
            try:
                total += run_async(_do_leave_all(app), timeout=60) or 0
            except Exception:
                pass
        bot.answer_callback_query(call.id, f"✅ تمت مغادرة {total} محادثة", show_alert=True)
    except Exception as e:
        bot.answer_callback_query(call.id, f"⚠️ {e}\nتتطلب جلسات نشطة", show_alert=True)


def _active_sessions():
    """أداة مساعدة: ترجع الجلسات النشطة، أو قائمة فارغة لو لسّة مفيش sessions module محمل"""
    try:
        return [a for a in (globals().get('_pyro_clients') or {}).values() if a]
    except Exception:
        return []


# ────────── سحب الأصوات وسبام رسائل ──────────
@bot.callback_query_handler(func=lambda c: c.data == "v49_dump_votes")
def cb_v49_dump_votes(call):
    if not _is_v49_admin(call.from_user.id): return
    bot.answer_callback_query(
        call.id,
        "🗳 سحب الأصوات — تتطلب رابط تصويت. ابدأ عبر أمر الرشق الخاص بالسيشنات.",
        show_alert=True
    )

@bot.callback_query_handler(func=lambda c: c.data == "v49_spams")
def cb_v49_spams(call):
    if not _is_v49_admin(call.from_user.id): return
    bot.answer_callback_query(
        call.id,
        "💬 سبام رسائل — يتم عبر أمر send_message على السيشنات النشطة.",
        show_alert=True
    )



# ══════════════════════════════════════════════════════════════════
#   🔑 gen_bot — بوت تسجيل الأرقام (مدمج)
# ══════════════════════════════════════════════════════════════════

GEN_BOT_TOKEN = _env_os.getenv("GEN_BOT_TOKEN", "8961757018:AAGb34ZVniY3rPUEeYeKes8ZK85gNuMq1zs")
GEN_DB_PATH = _env_os.getenv("MAIN_DB_PATH", config.DB_PATH)
log = __import__('logging').getLogger('gen_bot')

# ============== قاعدة البيانات ==============
def db_init():
    """يضمن وجود جدول pyro_accounts بنفس البنية اللي في merged_bot.py"""
    conn = sqlite3.connect(GEN_DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS pyro_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT UNIQUE,
            session_string TEXT,
            user_id INTEGER,
            first_name TEXT,
            username TEXT,
            added_at TEXT,
            is_active INTEGER DEFAULT 1,
            notes TEXT
        )
    """)
    conn.commit()
    conn.close()

def db_save_account(phone, session_str, owner_uid, first_name='', username=''):
    conn = sqlite3.connect(GEN_DB_PATH)
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    try:
        cur.execute("""
            INSERT INTO pyro_accounts (phone, session_string, user_id, first_name, username, added_at, is_active)
            VALUES (?, ?, ?, ?, ?, ?, 1)
            ON CONFLICT(phone) DO UPDATE SET
                session_string=excluded.session_string,
                first_name=excluded.first_name,
                username=excluded.username,
                added_at=excluded.added_at,
                is_active=1
        """, (phone, session_str, owner_uid, first_name, username, now))
        conn.commit()
        return True
    except Exception as e:
        log.error(f'db_save_account error: {e}')
        return False
    finally:
        conn.close()

def db_count_accounts():
    conn = sqlite3.connect(GEN_DB_PATH)
    cur = conn.cursor()
    cur.execute('SELECT COUNT(*) FROM pyro_accounts WHERE is_active=1')
    n = cur.fetchone()[0]
    conn.close()
    return n

def db_list_accounts_for(uid, limit=20):
    conn = sqlite3.connect(GEN_DB_PATH)
    cur = conn.cursor()
    cur.execute('''SELECT phone, first_name, username, added_at, is_active
                   FROM pyro_accounts WHERE user_id=? ORDER BY id DESC LIMIT ?''',
                (uid, limit))
    rows = cur.fetchall()
    conn.close()
    return rows

def db_delete_account(phone, uid):
    conn = sqlite3.connect(GEN_DB_PATH)
    cur = conn.cursor()
    if uid in ADMIN_IDS:
        cur.execute('DELETE FROM pyro_accounts WHERE phone=?', (phone,))
    else:
        cur.execute('DELETE FROM pyro_accounts WHERE phone=? AND user_id=?', (phone, uid))
    n = cur.rowcount
    conn.commit()
    conn.close()
    return n > 0

# ============== Pyrogram Helper ==============
try:
    from pyrogram import Client
    from pyrogram.errors import (
        SessionPasswordNeeded, PhoneCodeInvalid, PhoneCodeExpired,
        PhoneNumberInvalid, FloodWait, PasswordHashInvalid
    )
    PYROGRAM_OK = True
except ImportError:
    PYROGRAM_OK = False
    log.error('❌ pyrogram غير مثبت! نفّذ: pip install pyrogram tgcrypto')

# حلقة async في thread منفصل عشان telebot polling
_async_loop = asyncio.new_event_loop()

def _loop_runner():
    asyncio.set_event_loop(_async_loop)
    _async_loop.run_forever()

threading.Thread(target=_loop_runner, daemon=True).start()

def run_async(coro, timeout=180):
    fut = asyncio.run_coroutine_threadsafe(coro, _async_loop)
    return fut.result(timeout=timeout)

# تخزين حالة كل مستخدم
USER_STATE = {}  # uid -> {'step': 'phone'|'code'|'2fa', 'client': Client, 'phone': str, 'phone_code_hash': str}
USER_STATE_LOCK = threading.Lock()

def set_state(uid, **kwargs):
    with USER_STATE_LOCK:
        if uid not in USER_STATE:
            USER_STATE[uid] = {}
        USER_STATE[uid].update(kwargs)

def get_state(uid):
    with USER_STATE_LOCK:
        return USER_STATE.get(uid, {}).copy()

def clear_state(uid):
    with USER_STATE_LOCK:
        st = USER_STATE.pop(uid, None)
    # إغلاق client لو مفتوح
    if st and st.get('client'):
        try:
            run_async(st['client'].disconnect(), timeout=10)
        except Exception:
            pass

async def _start_client(phone):
    """يفتح Pyrogram client ويبعت code"""
    session_name = f':memory:'
    client = Client(
        name=f'gen_{int(time.time())}_{phone[-4:]}',
        api_id=API_ID,
        api_hash=API_HASH,
        in_memory=True
    )
    await client.connect()
    sent = await client.send_code(phone)
    return client, sent.phone_code_hash

async def _verify_code(client, phone, code, phone_code_hash):
    """يفعل الكود ويرجع (signed_in_user, needs_2fa)"""
    try:
        signed_in = await client.sign_in(phone, phone_code_hash, code)
        return signed_in, False
    except SessionPasswordNeeded:
        return None, True

async def _verify_2fa(client, password):
    user = await client.check_password(password)
    return user

async def _export_and_close(client):
    s = await client.export_session_string()
    me = await client.get_me()
    try:
        await client.disconnect()
    except Exception:
        pass
    return s, me

# ============== البوت ==============
try:
    import telebot
    from telebot import types
except ImportError:
    log.error('❌ pyTelegramBotAPI غير مثبت! نفّذ: pip install pyTelegramBotAPI')
    sys.exit(1)

gen_bot_obj = telebot.TeleBot(GEN_BOT_TOKEN, parse_mode='HTML')

def main_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row('➕ تسجيل رقم جديد')
    kb.row('📁 حساباتي', '📊 إحصائيات')
    kb.row('❌ إلغاء', 'ℹ️ مساعدة')
    return kb

def cancel_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add('❌ إلغاء')
    return kb

@gen_bot_obj.message_handler(commands=['start'])
def cmd_start(m):
    clear_state(m.from_user.id)
    gen_bot_obj.send_message(
        m.chat.id,
        f'👋 أهلاً <b>{m.from_user.first_name}</b>!\n\n'
        'أنا بوت تسجيل أرقام تيليجرام.\n'
        'أسجل الحسابات وأحفظها ليستخدمها البوت الرئيسي في:\n'
        '• رشق الريأكشن 👍\n'
        '• رشق الفيوز 👁\n'
        '• التصويت 📊\n'
        '• الإبلاغ / الإعجابات... إلخ\n\n'
        'اختر عملية:',
        reply_markup=main_kb()
    )

@gen_bot_obj.message_handler(commands=['cancel'])
def cmd_cancel(m):
    clear_state(m.from_user.id)
    gen_bot_obj.reply_to(m, '✅ تم الإلغاء.', reply_markup=main_kb())

@gen_bot_obj.message_handler(func=lambda m: m.text == '❌ إلغاء')
def on_cancel(m):
    cmd_cancel(m)

@gen_bot_obj.message_handler(func=lambda m: m.text == 'ℹ️ مساعدة')
def on_help(m):
    gen_bot_obj.reply_to(m,
        '<b>📖 طريقة التسجيل:</b>\n\n'
        '1️⃣ اضغط على أ و أرسل /reg للتسجيل.\n'
        '2️⃣ أدخل رقمك بصيغة دولية (مثلاً +201xxxxxxxxx).\n'
        '3️⃣ ستصلك رسالة بكود على تيليجرام.\n'
        '4️⃣ أدخل الكود بصيغة <code>a-b-c-d-e</code> (مثلاً الكود 12345 تدخله 1-2-3-4-5).\n'
        '5️⃣ لو الحساب فيه حماية بكلمة سر (2FA)، سيطلب منك إدخالها.\n\n'
        '✅ بعد التسجيل يصبح الحساب متاحاً للبوت الرئيسي.\n\n'
        '⚠️ <b>لا تسجل حسابات لا تملكها!</b>'
    )

@gen_bot_obj.message_handler(commands=['reg', 'register'])
@gen_bot_obj.message_handler(func=lambda m: m.text == '➕ تسجيل رقم جديد')
def on_register(m):
    if not PYROGRAM_OK:
        gen_bot_obj.reply_to(m, '❌ Pyrogram غير مثبت على الخادم.')
        return
    set_state(m.from_user.id, step='phone')
    gen_bot_obj.send_message(
        m.chat.id,
        '📱 أدخل الرقم بصيغة دولية:\n'
        '<code>+201xxxxxxxxx</code>\n\n'
        'أو اضغط ❌ إلغاء للإلغاء.',
        reply_markup=cancel_kb()
    )

@gen_bot_obj.message_handler(func=lambda m: m.text == '📊 إحصائيات')
def on_stats(m):
    total = db_count_accounts()
    mine = len(db_list_accounts_for(m.from_user.id, limit=10000))
    gen_bot_obj.reply_to(m,
        f'<b>📊 إحصائيات:</b>\n\n'
        f'🔢 إجمالي الحسابات المسجلة: <b>{total}</b>\n'
        f'👤 حساباتك: <b>{mine}</b>'
    )

@gen_bot_obj.message_handler(func=lambda m: m.text == '📁 حساباتي')
def on_my_accounts(m):
    rows = db_list_accounts_for(m.from_user.id, limit=30)
    if not rows:
        gen_bot_obj.reply_to(m, '📝 لست مسجلاً أي حسابات بعد.')
        return
    txt = '<b>📁 حساباتك المسجلة:</b>\n\n'
    kb = types.InlineKeyboardMarkup()
    for ph, fn, un, dt, act in rows:
        status = '✅' if act else '⛔'
        name = fn or 'غير معروف'
        if un:
            name += f' (@{un})'
        txt += f'{status} <code>{ph}</code> — {name}\n'
        kb.add(types.InlineKeyboardButton(
            f'🗑 حذف {ph}', callback_data=f'del:{ph}'
        ))
    gen_bot_obj.send_message(m.chat.id, txt, reply_markup=kb)

@gen_bot_obj.callback_query_handler(func=lambda c: c.data and c.data.startswith('del:'))
def on_delete(c):
    phone = c.data.split(':', 1)[1]
    if db_delete_account(phone, c.from_user.id):
        gen_bot_obj.answer_callback_query(c.id, '✅ تم الحذف', show_alert=True)
        try:
            gen_bot_obj.edit_message_text(
                f'✅ تم حذف <code>{phone}</code>',
                c.message.chat.id, c.message.message_id
            )
        except Exception:
            pass
    else:
        gen_bot_obj.answer_callback_query(c.id, '❌ فشل الحذف', show_alert=True)

# ============== التدفق الرئيسي (state machine) ==============
@gen_bot_obj.message_handler(func=lambda m: get_state(m.from_user.id).get('step') == 'phone')
def on_phone(m):
    uid = m.from_user.id
    phone = (m.text or '').strip().replace(' ', '').replace('-', '')
    if not phone.startswith('+'):
        phone = '+' + phone
    if len(phone) < 8 or not phone[1:].isdigit():
        gen_bot_obj.reply_to(m, '❌ صيغة الرقم غير صحيحة. جرّب +201xxxxxxxxx')
        return
    
    gen_bot_obj.send_chat_action(m.chat.id, 'typing')
    gen_bot_obj.reply_to(m, '⏳ جارٍ إرسال الكود إلى حسابك...')
    try:
        client, pch = run_async(_start_client(phone), timeout=60)
        set_state(uid, step='code', client=client, phone=phone, phone_code_hash=pch)
        gen_bot_obj.send_message(
            m.chat.id,
            '✅ تم إرسال الكود على حسابك في تيليجرام.\n\n'
            '🔢 أدخل الكود بصيغة <code>1-2-3-4-5</code>\n'
            '(أرقام مفصولة بشرطات)\n\n'
            '⏱ الكود صالح لدقائق معدودة.',
            reply_markup=cancel_kb()
        )
    except PhoneNumberInvalid:
        gen_bot_obj.reply_to(m, '❌ الرقم غير صالح في تيليجرام.')
        clear_state(uid)
    except FloodWait as fw:
        gen_bot_obj.reply_to(m, f'⏳ تم تجاوز الحد. حاول بعد {fw.value} ثانية.')
        clear_state(uid)
    except Exception as e:
        log.error(f'phone error: {e}')
        gen_bot_obj.reply_to(m, f'❌ خطأ: <code>{type(e).__name__}: {e}</code>')
        clear_state(uid)

@gen_bot_obj.message_handler(func=lambda m: get_state(m.from_user.id).get('step') == 'code')
def on_code(m):
    uid = m.from_user.id
    st = get_state(uid)
    raw = (m.text or '').strip()
    code = ''.join(ch for ch in raw if ch.isdigit())
    if len(code) < 4:
        gen_bot_obj.reply_to(m, '❌ صيغة الكود غير صحيحة. أعد الإدخال بصيغة 1-2-3-4-5')
        return
    
    gen_bot_obj.send_chat_action(m.chat.id, 'typing')
    gen_bot_obj.reply_to(m, '⏳ جارٍ التحقق...')
    try:
        signed_in, needs_2fa = run_async(
            _verify_code(st['client'], st['phone'], code, st['phone_code_hash']),
            timeout=60
        )
        if needs_2fa:
            set_state(uid, step='2fa')
            gen_bot_obj.send_message(
                m.chat.id,
                '🔐 الحساب محمي بكلمة سر (2FA).\n'
                'أدخل كلمة السر:',
                reply_markup=cancel_kb()
            )
            return
        # نجح بدون 2FA
        _finalize(m, uid, st['client'], st['phone'], signed_in)
    except PhoneCodeInvalid:
        gen_bot_obj.reply_to(m, '❌ الكود غير صحيح. حاول مرة أخرى:')
    except PhoneCodeExpired:
        gen_bot_obj.reply_to(m, '❌ الكود انتهت صلاحيته. ابدأ من جديد بـ /reg')
        clear_state(uid)
    except Exception as e:
        log.error(f'code error: {e}')
        gen_bot_obj.reply_to(m, f'❌ خطأ: <code>{type(e).__name__}: {e}</code>')
        clear_state(uid)

@gen_bot_obj.message_handler(func=lambda m: get_state(m.from_user.id).get('step') == '2fa')
def on_2fa(m):
    uid = m.from_user.id
    st = get_state(uid)
    password = (m.text or '').strip()
    if not password:
        gen_bot_obj.reply_to(m, '❌ أدخل كلمة السر.')
        return
    gen_bot_obj.send_chat_action(m.chat.id, 'typing')
    try:
        signed_in = run_async(_verify_2fa(st['client'], password), timeout=60)
        _finalize(m, uid, st['client'], st['phone'], signed_in)
    except PasswordHashInvalid:
        gen_bot_obj.reply_to(m, '❌ كلمة السر خاطئة. حاول مرة أخرى:')
    except Exception as e:
        log.error(f'2fa error: {e}')
        gen_bot_obj.reply_to(m, f'❌ خطأ: <code>{type(e).__name__}: {e}</code>')
        clear_state(uid)

def _finalize(m, uid, client, phone, signed_in_user):
    """تصدير session string + حفظ + تأكيد"""
    try:
        session_str, me = run_async(_export_and_close(client), timeout=30)
        first_name = (me.first_name or '') if me else ''
        username = (me.username or '') if me else ''
        ok = db_save_account(phone, session_str, uid, first_name, username)
        clear_state(uid)
        if ok:
            gen_bot_obj.send_message(
                m.chat.id,
                f'✅ <b>تم تسجيل الحساب بنجاح!</b>\n\n'
                f'📱 الرقم: <code>{phone}</code>\n'
                f'👤 الاسم: {first_name}\n'
                + (f'🆔 اليوزرنيم: @{username}\n' if username else '')
                + f'\n🎉 الحساب متاح الآن للبوت الرئيسي.',
                reply_markup=main_kb()
            )
            # إشعار الأدمن
            for admin_id in ADMIN_IDS:
                try:
                    gen_bot_obj.send_message(
                        admin_id,
                        f'🔔 <b>تسجيل جديد</b>\n\n'
                        f'📱 {phone}\n👤 {first_name}\n'
                        f'🆔 by uid: <code>{uid}</code>'
                    )
                except Exception:
                    pass
        else:
            gen_bot_obj.send_message(m.chat.id, '❌ فشل حفظ الجلسة في قاعدة البيانات.')
    except Exception as e:
        log.error(f'finalize error: {e}')
        gen_bot_obj.reply_to(m, f'❌ خطأ في التصدير: <code>{e}</code>')
        clear_state(uid)

@gen_bot_obj.message_handler(commands=['admin'])
def cmd_admin(m):
    if m.from_user.id not in ADMIN_IDS:
        return
    total = db_count_accounts()
    conn = sqlite3.connect(GEN_DB_PATH)
    cur = conn.cursor()
    cur.execute('''SELECT phone, first_name, username, user_id, added_at
                   FROM pyro_accounts WHERE is_active=1 ORDER BY id DESC LIMIT 30''')
    rows = cur.fetchall()
    conn.close()
    txt = f'<b>👑 لوحة الأدمن</b>\n\nالإجمالي: <b>{total}</b>\n\n'
    for ph, fn, un, oid, dt in rows:
        txt += f'• <code>{ph}</code> — {fn or "?"}'
        if un:
            txt += f' (@{un})'
        txt += f' — owner: <code>{oid}</code>\n'
    gen_bot_obj.reply_to(m, txt[:4000])

# ============== Catch-all ==============
@gen_bot_obj.message_handler(func=lambda m: True)
def on_any(m):
    if get_state(m.from_user.id):
        return  # لسّة في state machine
    gen_bot_obj.reply_to(m, 'استخدم /start للبدء أو /reg للتسجيل.')

# ============== التشغيل ==============
# gen_bot يشتغل في thread منفصل — يتم تشغيله في __main__ أسفل الملف



if __name__ == "__main__":
    print(f"🔥 {get_bot_name()} V6 يعمل الآن...")
    print("✨ ميزات: متجر مستقل | موافقة أدمن | كوبونات | ليدربورد | تقرير يومي | تنبيه رصيد | تقييمات | ترحيب مخصص")
    print("📌 يتطلب: pyTelegramBotAPI >= 4.32")
    threading.Thread(target=auto_update_orders,    daemon=True).start()
    threading.Thread(target=daily_report_loop,     daemon=True).start()
    threading.Thread(target=inactive_reminder_loop, daemon=True).start()

    # ── تشغيل gen_bot في thread منفصل ──
    if GEN_BOT_TOKEN:
        import logging as _gen_log
        _gen_log.getLogger('gen_bot').info('🚀 gen_bot بدأ التشغيل...')
        db_init()
        _gen_bot_thread = threading.Thread(
            target=lambda: gen_bot_obj.infinity_polling(timeout=30, long_polling_timeout=20, skip_pending=True),
            daemon=True,
            name="gen-bot-thread"
        )
        _gen_bot_thread.start()
        print("✅ gen_bot يعمل في الخلفية")
    else:
        print("⚠️ GEN_BOT_TOKEN فارغ — gen_bot لن يشتغل")

    bot.infinity_polling(timeout=60, long_polling_timeout=30, allowed_updates=["message", "callback_query", "my_chat_member"])