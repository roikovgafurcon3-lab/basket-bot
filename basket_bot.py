# -*- coding: utf-8 -*-
"""
Telegram bot for tracking the Basketball mode in Null's Brawl.
Version with subscribers, notification settings and English/Russian UI.

Anchor point — 20:00 Europe/Moscow (Soul Eaters).
Cycle: 270 min (9 modes x 30 min). Basketball is shifted by 240 min:
00:00, 04:30, 09:00, 13:30, 18:00, 22:30 and so on.

Reminders are sent to ALL subscribers, not to a single CHAT_ID.
Each user can turn them on/off via /settings or the button.
The first time a user enters, the bot asks to choose English or Russian.
"""

import base64
import json
import os
import threading
import time
import urllib.request
from datetime import datetime, timedelta

import pytz
import schedule
import telebot
from telebot import types

# ======================= SETTINGS =======================

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
CHAT_ID = int(os.getenv("CHAT_ID", "0") or 0)
PORT = int(os.getenv("PORT", "8080"))

# Persist subscribers in the repository so they survive worker restarts.
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "") or os.getenv("GH_TOKEN", "")
GH_REPO = os.getenv("GH_REPO", "") or os.getenv("GITHUB_REPOSITORY", "")

SUBSCRIBERS_FILE = "subscribers.json"

MOSCOW = pytz.timezone("Europe/Moscow")
ANCHOR_HOUR = 20
SLOT_MIN = 30
BASKET_INDEX = 8

DEFAULT_LANG = "en"
LANGS = ("en", "ru")

MODE_NAMES = {
    "en": [
        "Soul Eaters",
        "Wipeout",
        "Present Plunder",
        "Paintball",
        "Aeroball",
        "Hockey",
        "Bouncer",
        "Volleyball",
        "Basketball",
    ],
    "ru": [
        "Пожиратели душ",
        "Зачистка",
        "Кради подарок",
        "Пейнтбол",
        "Аэрбой",
        "Хоккей",
        "Вышибала",
        "Волейбол",
        "Баскет",
    ],
}

LANGUAGE_NAMES = {
    "en": "English",
    "ru": "Русский",
}

STRING_TABLE = {
    "en": {
        "language_picker": "🌐 Choose your language:",
        "choose_language": "🌐 Language\n\nChoose your language:",
        "language_changed": "✅ Language set to English.",
        "btn_lang_en": "🇬🇧 English",
        "btn_lang_ru": "🇷🇺 Русский",
        "btn_current_mode": "🏀 What mode is on now?",
        "btn_settings": "⚙️ Settings",
        "btn_back": "⬅️ Back",
        "btn_basket_on": "🏀 Basketball: ON ✅",
        "btn_basket_off": "🏀 Basketball: OFF 🔕",
        "btn_language": "🌐 Language: {language}",
        "settings_text": "⚙️ Settings\n\n🏀 Basketball: {status}\n🌐 Language: {language}\n\nTap a button to turn notifications on/off or change the language.",
        "status_on": "ON ✅",
        "status_off": "OFF 🔕",
        "status_word_on": "on",
        "status_word_off": "off",
        "status_short_on": "ON",
        "status_short_off": "OFF",
        "in_basket": "Basketball is live now! Time left: {minutes} min",
        "to_basket": "Time until Basketball: {minutes} min",
        "start_welcome": "Hi! I track the «Basketball» mode in Null's Brawl.\n\nNow playing: {mode}. {to_basket}\n\nBasketball notifications for you: {status}.\nUse «Settings» or send /settings to turn them on/off.",
        "help": "Bot commands:\n/start — enable/refresh subscription and show the current mode\n/settings — notification settings (toggle with a button)\n/enable — enable basketball reminders\n/disable — disable basketball reminders\n/status — current mode and subscription status\n/test — test message to you only\n/help — this menu\n/ban — ban forever (admin only)\n\nBasketball starts every 4.5 hours: 00:00, 04:30, 09:00, 13:30, 18:00, 22:30.",
        "enabled_ok": "✅ Basketball notifications enabled. I will remind you 5 minutes before and at the start.",
        "disabled_ok": "🔕 Basketball notifications disabled. Turn them on with /enable or /settings.",
        "status_text": "Now playing: {mode}. {to_basket}\n\nYour notifications: {status}\nTotal subscribers: {total} (enabled: {enabled})",
        "test_ok": "✅ Test: the bot can reach you.\nNow: {mode}. {to_basket}",
        "now_playing": "Now playing: {mode}. {to_basket}",
        "now_basket": "Now playing: Basketball! You have {minutes} min",
        "basket_on_alert": "Basketball enabled",
        "basket_off_alert": "Basketball disabled",
        "notify_warn_basket": "⏰ Basketball starts in 5 minutes!",
        "notify_start_basket": "🏀 Basketball has started! You have 30 minutes",
        "admin_denied": "⛔ Access denied. Owner only.",
        "admin_denied_short": "⛔ Access denied.",
        "admin_owner_only": "⛔ Owner only",
        "admin_no_access": "⛔ No access",
        "admin_chat_only": "⛔ No access. Admin panel is for the owner only.",
        "admin_menu": "👑 Admin panel\n\nChoose an action:\n\n🚫 Ban forever: /ban @username or /ban ID\n(the user will see your ban text right away and basketball reminders will stop)",
        "admin_menu_short": "🛠 Admin panel\n\nChoose an action:\n\n🚫 Ban forever: /ban @username or /ban ID",
        "btn_broadcast_all": "📢 Broadcast to all",
        "btn_broadcast": "📢 Broadcast",
        "btn_send_one": "✉️ Send to one",
        "btn_multi": "👥 Select multiple",
        "btn_stats": "📊 Statistics",
        "btn_subs": "👥 Subscribers",
        "subs_header": "👥 Subscribers ({count}):",
        "subs_empty": "no one yet",
        "no_nickname": "no nickname",
        "status_ban": "🚫 BAN",
        "stats_text": "📊 Statistics\n\nNow: {mode}\n{to_basket}\n\nTotal subscribers: {total}\nWith notifications enabled: {enabled}",
        "broadcast_usage": "📢 Usage: /broadcast <text>\n\nExample: /broadcast Hello everyone!",
        "broadcast_from_admin": "📢 Broadcast from admin:\n\n",
        "broadcast_sent": "✅ Broadcast sent: {ok}/{total} (errors: {fail})",
        "broadcast_help": "📢 Broadcast\n\nSend the command: /broadcast <text>\n\nExample: /broadcast Basketball in 30 minutes!",
        "broadcast_prompt": "📢 Send the broadcast text in your next message.\nIt will be delivered to all subscribers with notifications enabled. To cancel — /cancel",
        "broadcast_done": "✅ Broadcast sent.\nSent: {sent}\nFailed: {failed}",
        "cancel_done": "Cancelled.",
        "empty_text_cancel": "Empty text, cancelled.",
        "send_usage": "Format: /send <@username or user_id> <text>\nExample: /send @klesheryy Hi!\nOr tap «Send to one» in /admin",
        "empty_text": "❌ Empty text.",
        "user_not_found": "❌ Subscriber not found: {target}",
        "sent_to_user": "✅ Sent to user {user}",
        "failed_send_user": "❌ Failed to send (did they block the bot?)",
        "failed_send_user_id": "❌ Failed to send to user {user}",
        "ban_usage": "🚫 Usage: /ban @username or /ban ID\nExample: /ban 123456789",
        "cannot_ban_self": "❌ You can't ban yourself.",
        "ban_delivered": "✅ Message sent to user.",
        "ban_not_delivered": "⚠️ Could not send the message (maybe they blocked the bot).",
        "ban_done": "🚫 Banned forever: {target} ({cid})\nBasketball reminders are disabled.\n{delivery}",
        "choose_recipient": "👤 Who should receive it? Tap a subscriber:",
        "send_one_prompt": "✉️ Write the message for user {target} in your next message.\nTo cancel — /cancel",
        "multi_choose": "👥 Mark the people to include with buttons, then tap «Send to selected»:",
        "multi_selected": "👥 Selected: {count}. Tap more or send:",
        "multi_cleared": "👥 Selection cleared:",
        "nobody_selected": "Nobody selected",
        "multi_prompt": "✉️ Write the message for {count} selected users in your next message.\nTo cancel — /cancel",
        "multi_cancelled": "Cancelled: empty text or nobody selected.",
        "multi_sent": "✅ Sent to selected.\nSent: {sent}\nFailed: {failed}",
        "btn_send_selected": "▶️ Send to selected",
        "btn_clear_selection": "❌ Clear selection",
        "btn_no_subscribers": "No subscribers yet",
        "ban_message": "Fuck off, you don't deserve basketball! You are banned forever!",
    },
    "ru": {
        "language_picker": "🌐 Выбери язык:",
        "choose_language": "🌐 Язык\n\nВыбери язык:",
        "language_changed": "✅ Язык изменён на русский.",
        "btn_lang_en": "🇬🇧 English",
        "btn_lang_ru": "🇷🇺 Русский",
        "btn_current_mode": "🏀 Какой режим сейчас?",
        "btn_settings": "⚙️ Настройки",
        "btn_back": "⬅️ Назад",
        "btn_basket_on": "🏀 Баскет: ВКЛ ✅",
        "btn_basket_off": "🏀 Баскет: ВЫКЛ 🔕",
        "btn_language": "🌐 Язык: {language}",
        "settings_text": "⚙️ Настройки\n\n🏀 Баскет: {status}\n🌐 Язык: {language}\n\nНажми на кнопку, чтобы включить или выключить уведомления или сменить язык.",
        "status_on": "ВКЛ ✅",
        "status_off": "ВЫКЛ 🔕",
        "status_word_on": "включены",
        "status_word_off": "выключены",
        "status_short_on": "ВКЛ",
        "status_short_off": "ВЫКЛ",
        "in_basket": "Баскет уже идёт! До конца: {minutes} мин",
        "to_basket": "До баскета: {minutes} мин",
        "start_welcome": "Привет! Я слежу за режимом «Баскет» в Null's Brawl.\n\nСейчас идёт: {mode}. {to_basket}\n\nУведомления о баскете для тебя: {status}.\nЧтобы включить/выключить — жми «Настройки» или напиши /settings.",
        "help": "Команды бота:\n/start — включить/обновить подписку и показать режим\n/settings — настройки уведомлений (вкл/выкл кнопкой)\n/enable — включить напоминания о баскете\n/disable — выключить напоминания о баскете\n/status — текущий режим и статус подписки\n/test — тестовое сообщение только тебе\n/help — это меню\n/ban — заблокировать навсегда (только админ)\n\nБаскет начинается каждые 4,5 часа: 00:00, 04:30, 09:00, 13:30, 18:00, 22:30.",
        "enabled_ok": "✅ Уведомления о баскете включены. Буду напоминать за 5 минут и о старте.",
        "disabled_ok": "🔕 Уведомления о баскете выключены. Включить — /enable или /settings.",
        "status_text": "Сейчас идёт: {mode}. {to_basket}\n\nТвои уведомления: {status}\nПодписчиков всего: {total} (с включёнными: {enabled})",
        "test_ok": "✅ Тест: бот до тебя доходит.\nСейчас: {mode}. {to_basket}",
        "now_playing": "Сейчас идёт: {mode}. {to_basket}",
        "now_basket": "Сейчас идёт: Баскет! У тебя {minutes} мин",
        "basket_on_alert": "Баскет включён",
        "basket_off_alert": "Баскет выключен",
        "notify_warn_basket": "⏰ Через 5 минут начнётся баскет!",
        "notify_start_basket": "🏀 Баскет начался! У тебя 30 минут",
        "admin_denied": "⛔ Доступ запрещён. Только владелец.",
        "admin_denied_short": "⛔ Доступ запрещён.",
        "admin_owner_only": "⛔ Только владелец",
        "admin_no_access": "⛔ Нет доступа",
        "admin_chat_only": "⛔ Нет доступа. Админка только для владельца.",
        "admin_menu": "👑 Админка\n\nВыбери действие:\n\n🚫 Забанить навсегда: /ban @username или /ban ID\n(он сразу увидит твой текст, напоминания о баскете приходить не будут)",
        "admin_menu_short": "🛠 Админка\n\nВыбери действие:\n\n🚫 Забанить навсегда: /ban @username или /ban ID",
        "btn_broadcast_all": "📢 Рассылка всем",
        "btn_broadcast": "📢 Рассылка",
        "btn_send_one": "✉️ Отправить одному",
        "btn_multi": "👥 Выбрать нескольких",
        "btn_stats": "📊 Статистика",
        "btn_subs": "👥 Подписчики",
        "subs_header": "👥 Подписчики ({count}):",
        "subs_empty": "никого нет",
        "no_nickname": "без ника",
        "status_ban": "🚫 БАН",
        "stats_text": "📊 Статистика\n\nСейчас: {mode}\n{to_basket}\n\nПодписчиков всего: {total}\nС включёнными уведомлениями: {enabled}",
        "broadcast_usage": "📢 Использование: /broadcast <текст>\n\nПример: /broadcast Всем привет!",
        "broadcast_from_admin": "📢 Рассылка от админа:\n\n",
        "broadcast_sent": "✅ Рассылка отправлена: {ok}/{total} (ошибок: {fail})",
        "broadcast_help": "📢 Рассылка\n\nНапиши команду: /broadcast <текст>\n\nПример: /broadcast Баскет через 30 минут!",
        "broadcast_prompt": "📢 Введи текст рассылки следующим сообщением.\nПридёт всем включённым подписчикам. Для отмены — /cancel",
        "broadcast_done": "✅ Рассылка отправлена.\nУспешно: {sent}\nНе удалось: {failed}",
        "cancel_done": "Отменено.",
        "empty_text_cancel": "Пустой текст, отмена.",
        "send_usage": "Формат: /send <@username или user_id> <текст>\nПример: /send @klesheryy Привет!\nИли жми «Отправить одному» в /admin",
        "empty_text": "❌ Пустой текст.",
        "user_not_found": "❌ Не нашёл подписчика: {target}",
        "sent_to_user": "✅ Отправлено пользователю {user}",
        "failed_send_user": "❌ Не удалось отправить (он заблокировал бота?)",
        "failed_send_user_id": "❌ Не удалось отправить пользователю {user}",
        "ban_usage": "🚫 Использование: /ban @username или /ban ID\nПример: /ban 123456789",
        "cannot_ban_self": "❌ Нельзя забанить себя.",
        "ban_delivered": "✅ Текст ему отправлен.",
        "ban_not_delivered": "⚠️ Не удалось отправить текст (возможно, он заблокировал бота).",
        "ban_done": "🚫 Забанен навсегда: {target} ({cid})\nНапоминания о баскете выключены.\n{delivery}",
        "choose_recipient": "👤 Кому отправить? Нажми на подписчика:",
        "send_one_prompt": "✉️ Напиши текст для пользователя {target} следующим сообщением.\nДля отмены — /cancel",
        "multi_choose": "👥 Отмечай кого включить кнопками, потом жми «Отправить выбранным»:",
        "multi_selected": "👥 Выбрано: {count} чел. Отмечай ещё или жми отправку:",
        "multi_cleared": "👥 Выбор сброшен:",
        "nobody_selected": "Никого не выбрано",
        "multi_prompt": "✉️ Напиши текст для {count} выбранных следующим сообщением.\nДля отмены — /cancel",
        "multi_cancelled": "Отмена: пустой текст или никто не выбран.",
        "multi_sent": "✅ Отправлено выбранным.\nУспешно: {sent}\nНе удалось: {failed}",
        "btn_send_selected": "▶️ Отправить выбранным",
        "btn_clear_selection": "❌ Сброс выбора",
        "btn_no_subscribers": "Пока нет подписчиков",
        "ban_message": "пошел нахуй ты не достоин баскета Абриган ебаный ты заблокирован на всегда!",
    },
}


# ======================= I18N HELPERS =======================


def normalize_lang(lang):
    return lang if lang in LANGS else DEFAULT_LANG


def t(lang, key, **kwargs):
    lang = normalize_lang(lang)
    text = STRING_TABLE[lang].get(key)
    if text is None:
        text = STRING_TABLE[DEFAULT_LANG].get(key, key)
    if kwargs:
        return text.format(**kwargs)
    return text


def get_lang(chat_id):
    info = subscribers.get(str(chat_id))
    if isinstance(info, dict) and info.get("lang") in LANGS:
        return info["lang"]
    return DEFAULT_LANG


def has_lang(chat_id):
    info = subscribers.get(str(chat_id))
    return bool(isinstance(info, dict) and info.get("lang") in LANGS)


def set_lang(chat_id, lang):
    info = subscribers.get(str(chat_id))
    if info is None:
        return
    info["lang"] = normalize_lang(lang)
    save_subscribers()


def mode_name(state, lang):
    names = MODE_NAMES.get(normalize_lang(lang), MODE_NAMES[DEFAULT_LANG])
    return names[state["slot"]]


def minutes_to_basket_text(state, lang=DEFAULT_LANG):
    if state["in_basket"]:
        return t(lang, "in_basket", minutes=state["minutes_left"])
    return t(lang, "to_basket", minutes=state["to_basket_sec"] // 60)


def status_label(lang, enabled, short=False):
    if short:
        return t(lang, "status_short_on" if enabled else "status_short_off")
    return t(lang, "status_on" if enabled else "status_off")


def ban_message_for(chat_id):
    return t(get_lang(chat_id), "ban_message")


# ======================= SUBSCRIBERS =======================

subscribers = {}


def load_subscribers():
    global subscribers
    subscribers = {}
    # 1) Try to load from the repository file.
    try:
        with open(SUBSCRIBERS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                subscribers = data
    except Exception:
        subscribers = {}
    # 2) If the file is missing/empty — the starting subscriber is the owner.
    if CHAT_ID and str(CHAT_ID) not in subscribers:
        subscribers[str(CHAT_ID)] = {
            "enabled": True,
            "bouncer": True,
            "username": "",
            "first_name": "",
        }
    # Migrate old records. "lang" is intentionally left unset:
    # the user will be asked to choose English or Russian on next entry.
    for cid, info in subscribers.items():
        if not isinstance(info, dict):
            continue
        if "enabled" not in info:
            info["enabled"] = True
        if "bouncer" not in info:
            info["bouncer"] = (str(cid) == str(CHAT_ID))
        if "banned" not in info:
            info["banned"] = False


def save_subscribers_local():
    try:
        with open(SUBSCRIBERS_FILE, "w", encoding="utf-8") as f:
            json.dump(subscribers, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("Could not save subscribers locally: %s" % e)


def push_subscribers_to_github():
    if not GITHUB_TOKEN or not GH_REPO:
        return
    try:
        content = json.dumps(subscribers, ensure_ascii=False, indent=2).encode("utf-8")
        b64 = base64.b64encode(content).decode("ascii")
        url = "https://api.github.com/repos/%s/contents/%s" % (GH_REPO, SUBSCRIBERS_FILE)

        # Find the current sha if the file already exists (otherwise 404 — create without sha).
        sha = None
        try:
            req = urllib.request.Request(url, headers={
                "Authorization": "token " + GITHUB_TOKEN,
                "Accept": "application/vnd.github+json",
                "User-Agent": "basket-bot",
            })
            with urllib.request.urlopen(req, timeout=15) as resp:
                info = json.loads(resp.read().decode("utf-8"))
                sha = info.get("sha")
        except Exception:
            sha = None

        payload = {
            "message": "Update subscribers",
            "content": b64,
        }
        if sha:
            payload["sha"] = sha

        req2 = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": "token " + GITHUB_TOKEN,
                "Accept": "application/vnd.github+json",
                "User-Agent": "basket-bot",
                "Content-Type": "application/json",
            },
            method="PUT",
        )
        with urllib.request.urlopen(req2, timeout=15) as resp:
            print("Subscribers saved to GitHub: %s" % resp.status)
    except Exception as e:
        print("Could not save subscribers to GitHub: %s" % e)


def save_subscribers():
    save_subscribers_local()
    threading.Thread(target=push_subscribers_to_github, daemon=True).start()


def ensure_subscriber(chat):
    cid = str(chat.id)
    if cid not in subscribers:
        subscribers[cid] = {
            "enabled": True,
            "bouncer": (cid == str(CHAT_ID)),
            "username": (chat.username or ""),
            "first_name": (chat.first_name or ""),
        }
        save_subscribers()
    else:
        # Update username/name without changing enabled.
        try:
            if chat.username:
                subscribers[cid]["username"] = chat.username
            if chat.first_name:
                subscribers[cid]["first_name"] = chat.first_name
        except Exception:
            pass
    if "bouncer" not in subscribers[cid]:
        subscribers[cid]["bouncer"] = (cid == str(CHAT_ID))
    return subscribers[cid]


def is_enabled(chat_id):
    info = subscribers.get(str(chat_id))
    if info is None:
        return str(chat_id) == str(CHAT_ID)
    return bool(info.get("enabled", True))


def is_banned(chat_id):
    info = subscribers.get(str(chat_id))
    return bool(info and info.get("banned"))


def _ids_where(field, default_admin):
    ids = []
    for cid, info in subscribers.items():
        try:
            if info.get("banned"):
                continue
            default = default_admin and str(cid) == str(CHAT_ID)
            if bool(info.get(field, default)):
                ids.append(int(cid))
        except Exception:
            continue
    return ids


def get_basket_ids():
    return _ids_where("enabled", True)


def get_enabled_ids():
    return sorted(get_basket_ids())


load_subscribers()

ADMIN_ID = CHAT_ID
awaiting_broadcast = {}
awaiting_send_one = {}
awaiting_send_multi = {}
multi_selected = {}


def is_admin(chat_id):
    return str(chat_id) == str(ADMIN_ID)


# ======================= MODE CALCULATION =======================

CYCLE_SEC = SLOT_MIN * 60 * len(MODE_NAMES[DEFAULT_LANG])
BASKET_OFFSET_SEC = BASKET_INDEX * SLOT_MIN * 60

EPOCH = MOSCOW.localize(datetime(2026, 11, 5, ANCHOR_HOUR, 0, 0))


def get_anchor(now):
    return EPOCH


def get_state(now=None):
    if now is None:
        now = datetime.now(MOSCOW)
    elapsed = (now - EPOCH).total_seconds()
    pos_sec = int(elapsed) % CYCLE_SEC
    slot = pos_sec // (SLOT_MIN * 60)
    in_basket = (slot == BASKET_INDEX)
    if in_basket:
        to_basket_sec = 0
    else:
        to_basket_sec = (BASKET_OFFSET_SEC - pos_sec) % CYCLE_SEC
    slot_left_sec = SLOT_MIN * 60 - (pos_sec % (SLOT_MIN * 60))
    return {
        "slot": slot,
        "pos_sec": pos_sec,
        "in_basket": in_basket,
        "minutes_left": slot_left_sec // 60,
        "to_basket_sec": to_basket_sec,
        "now": now,
    }


# ======================= TELEGRAM BOT =======================

bot = telebot.TeleBot(BOT_TOKEN)


def send_language_picker(chat_id, with_back=False):
    if has_lang(chat_id):
        lang = get_lang(chat_id)
        text = t(lang, "choose_language")
    else:
        text = "🌐 Choose your language / Выбери язык:"
        lang = DEFAULT_LANG
    kb = types.InlineKeyboardMarkup()
    mark_en = "✅ " if has_lang(chat_id) and lang == "en" else ""
    mark_ru = "✅ " if has_lang(chat_id) and lang == "ru" else ""
    kb.add(types.InlineKeyboardButton(mark_en + t(lang, "btn_lang_en"), callback_data="set_lang:en"))
    kb.add(types.InlineKeyboardButton(mark_ru + t(lang, "btn_lang_ru"), callback_data="set_lang:ru"))
    if with_back:
        kb.add(types.InlineKeyboardButton(t(lang, "btn_back"), callback_data="settings"))
    bot.send_message(chat_id, text, reply_markup=kb)


def require_lang_message(message):
    ensure_subscriber(message.chat)
    if has_lang(message.chat.id):
        return True
    send_language_picker(message.chat.id)
    return False


def require_lang_call(call):
    chat_id = call.message.chat.id
    ensure_subscriber(call.message.chat)
    if has_lang(chat_id):
        return True
    bot.answer_callback_query(call.id)
    send_language_picker(chat_id)
    return False


# Banned users are intercepted by the very first handlers:
# any message or button press gets only the ban message.
@bot.message_handler(func=lambda m: is_banned(m.chat.id))
def banned_user_message(message):
    try:
        bot.send_message(message.chat.id, ban_message_for(message.chat.id))
    except Exception:
        pass


@bot.callback_query_handler(func=lambda call: is_banned(call.from_user.id) or is_banned(call.message.chat.id))
def banned_user_callback(call):
    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass
    try:
        bot.send_message(call.message.chat.id, ban_message_for(call.message.chat.id))
    except Exception:
        pass


def main_keyboard(chat_id):
    lang = get_lang(chat_id)
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(
        t(lang, "btn_current_mode"), callback_data="current_mode"
    ))
    kb.add(types.InlineKeyboardButton(
        t(lang, "btn_settings"), callback_data="settings"
    ))
    return kb


def settings_text(chat_id):
    lang = get_lang(chat_id)
    return t(
        lang,
        "settings_text",
        status=status_label(lang, is_enabled(chat_id)),
        language=LANGUAGE_NAMES[lang],
    )


def settings_keyboard(chat_id):
    lang = get_lang(chat_id)
    kb = types.InlineKeyboardMarkup()
    basket_on = is_enabled(chat_id)
    kb.add(types.InlineKeyboardButton(
        t(lang, "btn_basket_on" if basket_on else "btn_basket_off"),
        callback_data="toggle_basket"
    ))
    kb.add(types.InlineKeyboardButton(
        t(lang, "btn_language", language=LANGUAGE_NAMES[lang]),
        callback_data="lang_menu"
    ))
    kb.add(types.InlineKeyboardButton(
        t(lang, "btn_current_mode"), callback_data="current_mode"
    ))
    kb.add(types.InlineKeyboardButton(
        t(lang, "btn_back"), callback_data="back_main"
    ))
    return kb


def admin_keyboard(chat_id):
    lang = get_lang(chat_id)
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(
        t(lang, "btn_broadcast"), callback_data="admin_broadcast_help"
    ))
    kb.add(types.InlineKeyboardButton(
        t(lang, "btn_subs"), callback_data="admin_subs"
    ))
    kb.add(types.InlineKeyboardButton(
        t(lang, "btn_stats"), callback_data="admin_stats"
    ))
    return kb


def broadcast_to_all(text):
    ids = get_enabled_ids()
    sent = 0
    failed = 0
    for cid in ids:
        try:
            bot.send_message(cid, text)
            sent += 1
        except Exception as e:
            failed += 1
            print("broadcast to %s failed: %s" % (cid, e))
            try:
                if "blocked" in str(e).lower():
                    if str(cid) in subscribers:
                        subscribers[str(cid)]["enabled"] = False
                        save_subscribers()
            except Exception:
                pass
    return sent, failed


def format_stats(chat_id):
    lang = get_lang(chat_id)
    state = get_state()
    return t(
        lang,
        "stats_text",
        mode=mode_name(state, lang),
        to_basket=minutes_to_basket_text(state, lang),
        total=len(subscribers),
        enabled=len(get_enabled_ids()),
    )


def format_subscribers(chat_id):
    lang = get_lang(chat_id)
    lines = [t(lang, "subs_header", count=len(subscribers))]
    for cid, info in subscribers.items():
        name = "@" + info.get("username", "") if info.get("username") else info.get("first_name", "")
        if info.get("banned"):
            status = t(lang, "status_ban")
        elif info.get("enabled"):
            status = t(lang, "status_short_on")
        else:
            status = t(lang, "status_short_off")
        lines.append("- {} ({}): {}".format(name or t(lang, "no_nickname"), cid, status))
    if len(lines) == 1:
        lines.append("- " + t(lang, "subs_empty"))
    return "\n".join(lines)


def format_subs_short(chat_id):
    lang = get_lang(chat_id)
    lines = []
    for cid, info in subscribers.items():
        uname = "@" + info.get("username", "") if info.get("username") else t(lang, "no_nickname")
        if info.get("banned"):
            status = "🚫"
        elif info.get("enabled"):
            status = "✅"
        else:
            status = "🔕"
        lines.append(status + " " + str(cid) + " (" + uname + ")")
    body = "\n".join(lines) if lines else t(lang, "subs_empty")
    return t(lang, "subs_header", count=len(subscribers)) + "\n" + body


def resolve_target(token):
    token = (token or "").strip()
    if not token:
        return None
    if token.startswith("@"):
        token = token[1:]
    # by id
    if token.lstrip("-").isdigit():
        return int(token)
    # by username
    token_lower = token.lower()
    for cid, info in subscribers.items():
        if (info.get("username") or "").lower() == token_lower:
            return int(cid)
    return None


def send_to_user(cid, text):
    if is_banned(cid):
        return False
    try:
        bot.send_message(cid, text)
        return True
    except Exception as e:
        print("send to %s failed: %s" % (cid, e))
        try:
            if "blocked" in str(e).lower():
                if str(cid) in subscribers:
                    subscribers[str(cid)]["enabled"] = False
                    save_subscribers()
        except Exception:
            pass
        return False


def broadcast_to_ids(ids, text):
    sent = 0
    failed = 0
    for cid in ids:
        if send_to_user(cid, text):
            sent += 1
        else:
            failed += 1
    return sent, failed


def subscribers_list_keyboard(chat_id):
    lang = get_lang(chat_id)
    kb = types.InlineKeyboardMarkup()
    for cid_str, info in list(subscribers.items()):
        if str(cid_str) == str(ADMIN_ID):
            continue
        name = ("@" + info.get("username", "")) if info.get("username") else (info.get("first_name", "") or cid_str)
        kb.add(types.InlineKeyboardButton(name, callback_data="send_to:" + str(cid_str)))
    kb.add(types.InlineKeyboardButton(
        t(lang, "btn_back"), callback_data="back_main"
    ))
    return kb


def multi_keyboard(admin_id):
    lang = get_lang(admin_id)
    kb = types.InlineKeyboardMarkup()
    selected = multi_selected.get(str(admin_id), set())
    has_any = False
    for cid_str, info in list(subscribers.items()):
        if str(cid_str) == str(ADMIN_ID):
            continue
        has_any = True
        name = ("@" + info.get("username", "")) if info.get("username") else (info.get("first_name", "") or cid_str)
        mark = "✅ " if cid_str in selected else "⬜ "
        kb.add(types.InlineKeyboardButton(mark + name, callback_data="multi_toggle:" + str(cid_str)))
    if not has_any:
        kb.add(types.InlineKeyboardButton(t(lang, "btn_no_subscribers"), callback_data="noop"))
    kb.add(types.InlineKeyboardButton(t(lang, "btn_send_selected"), callback_data="multi_send"))
    kb.add(types.InlineKeyboardButton(t(lang, "btn_clear_selection"), callback_data="multi_clear"))
    kb.add(types.InlineKeyboardButton(t(lang, "btn_back"), callback_data="back_main"))
    return kb


def send_to_ids(ids, text):
    if not ids:
        print("No subscribers with notifications enabled")
        return
    for cid in ids:
        if is_banned(cid):
            continue
        try:
            bot.send_message(cid, text)
        except Exception as e:
            print("send to %s failed: %s" % (cid, e))
            try:
                if "blocked" in str(e).lower():
                    if str(cid) in subscribers:
                        subscribers[str(cid)]["enabled"] = False
                        subscribers[str(cid)]["bouncer"] = False
                        save_subscribers()
            except Exception:
                pass


def send_localized_to_ids(ids, key):
    if not ids:
        print("No subscribers with notifications enabled")
        return
    for cid in ids:
        if is_banned(cid):
            continue
        try:
            bot.send_message(cid, t(get_lang(cid), key))
        except Exception as e:
            print("send to %s failed: %s" % (cid, e))
            try:
                if "blocked" in str(e).lower():
                    if str(cid) in subscribers:
                        subscribers[str(cid)]["enabled"] = False
                        subscribers[str(cid)]["bouncer"] = False
                        save_subscribers()
            except Exception:
                pass


# ======================= PUBLIC COMMANDS =======================


def send_start_message(chat_id):
    lang = get_lang(chat_id)
    state = get_state()
    info = subscribers.get(str(chat_id), {})
    status = t(lang, "status_word_on" if info.get("enabled") else "status_word_off")
    bot.send_message(
        chat_id,
        t(
            lang,
            "start_welcome",
            mode=mode_name(state, lang),
            to_basket=minutes_to_basket_text(state, lang),
            status=status,
        ),
        reply_markup=main_keyboard(chat_id),
    )


@bot.message_handler(commands=["start"])
def cmd_start(message):
    ensure_subscriber(message.chat)
    if not has_lang(message.chat.id):
        send_language_picker(message.chat.id)
        return
    send_start_message(message.chat.id)


@bot.message_handler(commands=["help"])
def cmd_help(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    bot.send_message(
        message.chat.id,
        t(lang, "help"),
        reply_markup=main_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["settings"])
def cmd_settings(message):
    if not require_lang_message(message):
        return
    bot.send_message(
        message.chat.id,
        settings_text(message.chat.id),
        reply_markup=settings_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["enable"])
def cmd_enable(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    info = ensure_subscriber(message.chat)
    info["enabled"] = True
    save_subscribers()
    bot.send_message(
        message.chat.id,
        t(lang, "enabled_ok"),
        reply_markup=main_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["disable"])
def cmd_disable(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    info = ensure_subscriber(message.chat)
    info["enabled"] = False
    save_subscribers()
    bot.send_message(
        message.chat.id,
        t(lang, "disabled_ok"),
        reply_markup=main_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["status"])
def cmd_status(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    info = ensure_subscriber(message.chat)
    state = get_state()
    bot.send_message(
        message.chat.id,
        t(
            lang,
            "status_text",
            mode=mode_name(state, lang),
            to_basket=minutes_to_basket_text(state, lang),
            status=status_label(lang, info.get("enabled"), short=True),
            total=len(subscribers),
            enabled=len(get_enabled_ids()),
        ),
        reply_markup=main_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["test"])
def cmd_test(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    ensure_subscriber(message.chat)
    state = get_state()
    bot.send_message(
        message.chat.id,
        t(
            lang,
            "test_ok",
            mode=mode_name(state, lang),
            to_basket=minutes_to_basket_text(state, lang),
        ),
        reply_markup=main_keyboard(message.chat.id),
    )


# ======================= ADMIN PANEL (OWNER ONLY) =======================


@bot.message_handler(commands=["admin"])
def cmd_admin(message):
    if not require_lang_message(message):
        return
    if not is_admin(message.chat.id):
        lang = get_lang(message.chat.id)
        bot.send_message(message.chat.id, t(lang, "admin_denied"))
        return
    lang = get_lang(message.chat.id)
    bot.send_message(
        message.chat.id,
        t(lang, "admin_menu"),
        reply_markup=admin_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["subs"])
def cmd_subs(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    if not is_admin(message.chat.id):
        bot.send_message(message.chat.id, t(lang, "admin_denied_short"))
        return
    bot.send_message(
        message.chat.id,
        format_subs_short(message.chat.id),
        reply_markup=admin_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["stats"])
def cmd_stats(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    if not is_admin(message.chat.id):
        bot.send_message(message.chat.id, t(lang, "admin_denied_short"))
        return
    bot.send_message(
        message.chat.id,
        format_stats(message.chat.id),
        reply_markup=admin_keyboard(message.chat.id),
    )


@bot.message_handler(func=lambda m: m.text and m.text.startswith("/broadcast"))
def cmd_broadcast(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    if not is_admin(message.chat.id):
        bot.send_message(message.chat.id, t(lang, "admin_denied_short"))
        return
    text = message.text[len("/broadcast"):].strip()
    if not text:
        bot.send_message(
            message.chat.id,
            t(lang, "broadcast_usage"),
            reply_markup=admin_keyboard(message.chat.id),
        )
        return
    ids = get_enabled_ids()
    ok = 0
    fail = 0
    for cid in ids:
        try:
            bot.send_message(cid, t(get_lang(cid), "broadcast_from_admin") + text)
            ok += 1
        except Exception as e:
            fail += 1
            print("broadcast to %s failed: %s" % (cid, e))
    bot.send_message(
        message.chat.id,
        t(lang, "broadcast_sent", ok=ok, total=len(ids), fail=fail),
        reply_markup=admin_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["admin"])
def cmd_admin_short(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    if not is_admin(message.chat.id):
        bot.send_message(message.chat.id, t(lang, "admin_chat_only"))
        return
    bot.send_message(
        message.chat.id,
        t(lang, "admin_menu_short"),
        reply_markup=admin_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["broadcast"])
def cmd_broadcast_command(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    if not is_admin(message.chat.id):
        bot.send_message(message.chat.id, t(lang, "admin_no_access"))
        return
    parts = (message.text or "").split(" ", 1)
    if len(parts) < 2 or not parts[1].strip():
        awaiting_broadcast[str(message.chat.id)] = True
        bot.send_message(
            message.chat.id,
            t(lang, "broadcast_prompt"),
        )
        return
    text = parts[1].strip()
    sent, failed = broadcast_to_all(text)
    bot.send_message(
        message.chat.id,
        t(lang, "broadcast_done", sent=sent, failed=failed),
        reply_markup=admin_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["cancel"])
def cmd_cancel(message):
    if not require_lang_message(message):
        return
    awaiting_broadcast.pop(str(message.chat.id), None)
    awaiting_send_one.pop(str(message.chat.id), None)
    awaiting_send_multi.pop(str(message.chat.id), None)
    multi_selected.pop(str(message.chat.id), None)
    lang = get_lang(message.chat.id)
    bot.send_message(
        message.chat.id,
        t(lang, "cancel_done"),
        reply_markup=main_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["subscribers"])
def cmd_subs_list(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    if not is_admin(message.chat.id):
        bot.send_message(message.chat.id, t(lang, "admin_no_access"))
        return
    bot.send_message(
        message.chat.id,
        format_subscribers(message.chat.id),
        reply_markup=admin_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["send"])
def cmd_send(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    if not is_admin(message.chat.id):
        bot.send_message(message.chat.id, t(lang, "admin_no_access"))
        return
    parts = (message.text or "").split(" ", 2)
    if len(parts) < 3:
        bot.send_message(
            message.chat.id,
            t(lang, "send_usage"),
        )
        return
    target = resolve_target(parts[1])
    text = parts[2].strip()
    if target is None:
        bot.send_message(
            message.chat.id,
            t(lang, "user_not_found", target=parts[1]),
        )
        return
    if not text:
        bot.send_message(message.chat.id, t(lang, "empty_text"))
        return
    ok = send_to_user(target, text)
    bot.send_message(
        message.chat.id,
        t(lang, "sent_to_user", user=target) if ok else t(lang, "failed_send_user"),
        reply_markup=admin_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["ban"])
def cmd_ban(message):
    if not require_lang_message(message):
        return
    lang = get_lang(message.chat.id)
    if not is_admin(message.chat.id):
        bot.send_message(message.chat.id, t(lang, "admin_denied"))
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        bot.send_message(
            message.chat.id,
            t(lang, "ban_usage"),
            reply_markup=admin_keyboard(message.chat.id),
        )
        return
    target = parts[1].strip()
    cid = resolve_target(target)
    if cid is None:
        bot.send_message(
            message.chat.id,
            t(lang, "user_not_found", target=target),
            reply_markup=admin_keyboard(message.chat.id),
        )
        return
    if str(cid) == str(ADMIN_ID):
        bot.send_message(
            message.chat.id,
            t(lang, "cannot_ban_self"),
            reply_markup=admin_keyboard(message.chat.id),
        )
        return
    info = subscribers.get(str(cid))
    if info is None:
        info = {
            "enabled": False,
            "bouncer": False,
            "username": target.lstrip("@"),
            "first_name": "",
        }
        subscribers[str(cid)] = info
    info["banned"] = True
    info["enabled"] = False
    info["bouncer"] = False
    info["banned_at"] = datetime.now(MOSCOW).isoformat()
    save_subscribers()
    # At the moment of ban the user gets the ban message right away.
    try:
        bot.send_message(cid, ban_message_for(cid))
        delivery = t(lang, "ban_delivered")
    except Exception as e:
        print("ban notice to %s failed: %s" % (cid, e))
        delivery = t(lang, "ban_not_delivered")
    bot.send_message(
        message.chat.id,
        t(lang, "ban_done", target=target, cid=cid, delivery=delivery),
        reply_markup=admin_keyboard(message.chat.id),
    )


@bot.message_handler(commands=["basket"])
def cmd_basket(message):
    if not require_lang_message(message):
        return
    info = ensure_subscriber(message.chat)
    info["enabled"] = not info.get("enabled", True)
    save_subscribers()
    bot.send_message(
        message.chat.id,
        settings_text(message.chat.id),
        reply_markup=settings_keyboard(message.chat.id),
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("set_lang:"))
def cb_set_lang(call):
    value = call.data.split(":", 1)[1]
    if value not in LANGS:
        bot.answer_callback_query(call.id)
        return
    chat_id = call.message.chat.id
    ensure_subscriber(call.message.chat)
    had_lang = has_lang(chat_id)
    set_lang(chat_id, value)
    bot.answer_callback_query(call.id, text=t(value, "language_changed"))
    if had_lang:
        bot.send_message(
            chat_id,
            settings_text(chat_id),
            reply_markup=settings_keyboard(chat_id),
        )
    else:
        send_start_message(chat_id)


@bot.callback_query_handler(func=lambda call: call.data == "lang_menu")
def cb_lang_menu(call):
    if not require_lang_call(call):
        return
    bot.answer_callback_query(call.id)
    send_language_picker(call.message.chat.id, with_back=True)


@bot.message_handler(func=lambda m: True)
def any_message(message):
    chat_id = message.chat.id
    if str(chat_id) not in subscribers:
        ensure_subscriber(message.chat)
    if not has_lang(chat_id):
        send_language_picker(chat_id)
        return
    lang = get_lang(chat_id)

    # If the admin is waiting for broadcast text, treat the next message as a broadcast.
    if is_admin(chat_id) and awaiting_broadcast.get(str(chat_id)):
        awaiting_broadcast.pop(str(chat_id), None)
        text = (message.text or "").strip()
        if not text:
            bot.send_message(
                chat_id,
                t(lang, "empty_text_cancel"),
                reply_markup=admin_keyboard(chat_id),
            )
            return
        sent, failed = broadcast_to_all(text)
        bot.send_message(
            chat_id,
            t(lang, "broadcast_done", sent=sent, failed=failed),
            reply_markup=admin_keyboard(chat_id),
        )
        return

    # Direct send from admin to one user.
    if is_admin(chat_id) and str(chat_id) in awaiting_send_one:
        target = awaiting_send_one.pop(str(chat_id), None)
        text = (message.text or "").strip()
        if not text:
            bot.send_message(
                chat_id,
                t(lang, "empty_text_cancel"),
                reply_markup=admin_keyboard(chat_id),
            )
            return
        ok = send_to_user(target, text)
        bot.send_message(
            chat_id,
            t(lang, "sent_to_user", user=target) if ok else t(lang, "failed_send_user_id", user=target),
            reply_markup=admin_keyboard(chat_id),
        )
        return

    # Direct send from admin to several users.
    if is_admin(chat_id) and awaiting_send_multi.get(str(chat_id)):
        awaiting_send_multi.pop(str(chat_id), None)
        ids = list(multi_selected.get(str(chat_id), set()))
        multi_selected.pop(str(chat_id), None)
        text = (message.text or "").strip()
        if not text or not ids:
            bot.send_message(
                chat_id,
                t(lang, "multi_cancelled"),
                reply_markup=admin_keyboard(chat_id),
            )
            return
        sent, failed = broadcast_to_ids([int(x) for x in ids], text)
        bot.send_message(
            chat_id,
            t(lang, "multi_sent", sent=sent, failed=failed),
            reply_markup=admin_keyboard(chat_id),
        )
        return

    state = get_state()
    bot.send_message(
        chat_id,
        t(
            lang,
            "now_playing",
            mode=mode_name(state, lang),
            to_basket=minutes_to_basket_text(state, lang),
        ),
        reply_markup=main_keyboard(chat_id),
    )


@bot.callback_query_handler(func=lambda call: call.data == "current_mode")
def cb_current_mode(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    state = get_state()
    if state["in_basket"]:
        text = t(lang, "now_basket", minutes=state["minutes_left"])
    else:
        text = t(
            lang,
            "now_playing",
            mode=mode_name(state, lang),
            to_basket=minutes_to_basket_text(state, lang),
        )
    bot.answer_callback_query(call.id)
    bot.send_message(chat_id, text, reply_markup=main_keyboard(chat_id))


@bot.callback_query_handler(func=lambda call: call.data == "settings")
def cb_settings(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    bot.answer_callback_query(call.id)
    bot.send_message(
        chat_id,
        settings_text(chat_id),
        reply_markup=settings_keyboard(chat_id),
    )


@bot.callback_query_handler(func=lambda call: call.data in ("toggle_basket", "toggle_notify"))
def cb_toggle_basket(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    info = ensure_subscriber(call.message.chat)
    info["enabled"] = not info.get("enabled", True)
    save_subscribers()
    bot.answer_callback_query(
        call.id,
        text=t(lang, "basket_on_alert" if info["enabled"] else "basket_off_alert"),
        show_alert=False,
    )
    bot.send_message(
        chat_id,
        settings_text(chat_id),
        reply_markup=settings_keyboard(chat_id),
    )


@bot.callback_query_handler(func=lambda call: call.data == "admin_broadcast_help")
def cb_admin_broadcast_help(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    if not is_admin(chat_id):
        bot.answer_callback_query(call.id, text=t(lang, "admin_owner_only"), show_alert=True)
        return
    bot.answer_callback_query(call.id)
    bot.send_message(chat_id, t(lang, "broadcast_help"))


@bot.callback_query_handler(func=lambda call: call.data == "admin_subs")
def cb_admin_subs(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    if not is_admin(chat_id):
        bot.answer_callback_query(call.id, text=t(lang, "admin_owner_only"), show_alert=True)
        return
    bot.answer_callback_query(call.id)
    bot.send_message(
        chat_id,
        format_subs_short(chat_id),
        reply_markup=admin_keyboard(chat_id),
    )


@bot.callback_query_handler(func=lambda call: call.data == "admin_stats")
def cb_admin_stats(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    if not is_admin(chat_id):
        bot.answer_callback_query(call.id, text=t(lang, "admin_owner_only"), show_alert=True)
        return
    bot.answer_callback_query(call.id)
    bot.send_message(
        chat_id,
        format_stats(chat_id),
        reply_markup=admin_keyboard(chat_id),
    )


@bot.callback_query_handler(func=lambda call: call.data == "admin_broadcast")
def cb_admin_broadcast(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    if not is_admin(chat_id):
        bot.answer_callback_query(call.id, text=t(lang, "admin_no_access"), show_alert=True)
        return
    awaiting_broadcast[str(chat_id)] = True
    bot.answer_callback_query(call.id)
    bot.send_message(chat_id, t(lang, "broadcast_prompt"))


@bot.callback_query_handler(func=lambda call: call.data == "admin_send_one")
def cb_admin_send_one(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    if not is_admin(chat_id):
        bot.answer_callback_query(call.id, text=t(lang, "admin_no_access"), show_alert=True)
        return
    bot.answer_callback_query(call.id)
    bot.send_message(
        chat_id,
        t(lang, "choose_recipient"),
        reply_markup=subscribers_list_keyboard(chat_id),
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("send_to:"))
def cb_send_to(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    if not is_admin(chat_id):
        bot.answer_callback_query(call.id, text=t(lang, "admin_no_access"), show_alert=True)
        return
    target = call.data.split(":", 1)[1]
    bot.answer_callback_query(call.id)
    awaiting_send_one[str(chat_id)] = int(target)
    bot.send_message(
        chat_id,
        t(lang, "send_one_prompt", target=target),
    )


@bot.callback_query_handler(func=lambda call: call.data == "admin_multi")
def cb_admin_multi(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    if not is_admin(chat_id):
        bot.answer_callback_query(call.id, text=t(lang, "admin_no_access"), show_alert=True)
        return
    bot.answer_callback_query(call.id)
    multi_selected[str(chat_id)] = set()
    bot.send_message(
        chat_id,
        t(lang, "multi_choose"),
        reply_markup=multi_keyboard(chat_id),
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("multi_toggle:"))
def cb_multi_toggle(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    if not is_admin(chat_id):
        bot.answer_callback_query(call.id, text=t(lang, "admin_no_access"), show_alert=True)
        return
    cid = call.data.split(":", 1)[1]
    selected = multi_selected.setdefault(str(chat_id), set())
    if cid in selected:
        selected.remove(cid)
    else:
        selected.add(cid)
    bot.answer_callback_query(call.id)
    bot.send_message(
        chat_id,
        t(lang, "multi_selected", count=len(selected)),
        reply_markup=multi_keyboard(chat_id),
    )


@bot.callback_query_handler(func=lambda call: call.data == "multi_clear")
def cb_multi_clear(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    if not is_admin(chat_id):
        bot.answer_callback_query(call.id, text=t(lang, "admin_no_access"), show_alert=True)
        return
    bot.answer_callback_query(call.id)
    multi_selected[str(chat_id)] = set()
    bot.send_message(
        chat_id,
        t(lang, "multi_cleared"),
        reply_markup=multi_keyboard(chat_id),
    )


@bot.callback_query_handler(func=lambda call: call.data == "multi_send")
def cb_multi_send(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    if not is_admin(chat_id):
        bot.answer_callback_query(call.id, text=t(lang, "admin_no_access"), show_alert=True)
        return
    selected = multi_selected.get(str(chat_id), set())
    if not selected:
        bot.answer_callback_query(call.id, text=t(lang, "nobody_selected"), show_alert=True)
        return
    bot.answer_callback_query(call.id)
    awaiting_send_multi[str(chat_id)] = True
    bot.send_message(
        chat_id,
        t(lang, "multi_prompt", count=len(selected)),
    )


@bot.callback_query_handler(func=lambda call: call.data == "noop")
def cb_noop(call):
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data == "back_main")
def cb_back(call):
    if not require_lang_call(call):
        return
    chat_id = call.message.chat.id
    lang = get_lang(chat_id)
    bot.answer_callback_query(call.id)
    state = get_state()
    bot.send_message(
        chat_id,
        t(
            lang,
            "now_playing",
            mode=mode_name(state, lang),
            to_basket=minutes_to_basket_text(state, lang),
        ),
        reply_markup=main_keyboard(chat_id),
    )


# ======================= REMINDERS (ALL SUBSCRIBERS) =======================

last_start_key = None
last_warn_key = None


last_b_start_key = None
last_b_warn_key = None


def _mode_start_key(state, index):
    sec_ago = (state["pos_sec"] - index * SLOT_MIN * 60) % CYCLE_SEC
    start_dt = state["now"] - timedelta(seconds=sec_ago)
    return start_dt.replace(
        minute=(start_dt.minute // SLOT_MIN) * SLOT_MIN,
        second=0,
        microsecond=0,
    ).isoformat()


def _alert_mode(state, index, kind, ids_func, warn_key, start_key):
    global last_start_key, last_warn_key, last_b_start_key, last_b_warn_key
    slot_sec = index * SLOT_MIN * 60
    sec_to = (slot_sec - state["pos_sec"]) % CYCLE_SEC
    in_mode = (state["slot"] == index)
    alert_key = _mode_start_key(state, index)

    if kind == "basket":
        warn_seen, start_seen = last_warn_key, last_start_key
    else:
        warn_seen, start_seen = last_b_warn_key, last_b_start_key

    if (not in_mode) and 0 < sec_to <= 5 * 60 and warn_seen != alert_key:
        send_localized_to_ids(ids_func(), warn_key)
        if kind == "basket":
            last_warn_key = alert_key
        else:
            last_b_warn_key = alert_key
        warn_seen = alert_key

    minutes_in = ((state["pos_sec"] - slot_sec) % CYCLE_SEC) // 60
    if in_mode and minutes_in <= 2 and start_seen != alert_key:
        send_localized_to_ids(ids_func(), start_key)
        if kind == "basket":
            last_start_key = alert_key
        else:
            last_b_start_key = alert_key


def notification_job():
    state = get_state()
    _alert_mode(
        state, BASKET_INDEX, "basket", get_basket_ids,
        "notify_warn_basket",
        "notify_start_basket",
    )
    # Bouncer notifications are disabled.


# ======================= WEB SERVER (PING) =======================

import http.server


def run_health_server():
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            state = get_state()
            body = (
                "Null's Brawl Basket Bot is running.<br>"
                "Now (Moscow): {}<br>Mode: {}<br>{}<br>"
                "Subscribers: {} (enabled: {})".format(
                    state["now"].strftime("%d.%m %H:%M"),
                    mode_name(state, "en"),
                    minutes_to_basket_text(state, "en"),
                    len(subscribers),
                    len(get_enabled_ids()),
                )
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            pass

    httpd = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    httpd.serve_forever()


# ======================= STARTUP 24/7 =======================

def scheduler_loop():
    while True:
        schedule.run_pending()
        time.sleep(1)


schedule.every(1).minutes.do(notification_job)

if __name__ == "__main__":
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN environment variable is not set!")
    threading.Thread(target=run_health_server, daemon=True).start()
    threading.Thread(target=scheduler_loop, daemon=True).start()
    print("Bot started. Polling 24/7... subscribers: %d (enabled: %d)" % (
        len(subscribers), len(get_enabled_ids())))
    bot.infinity_polling(timeout=30, long_polling_timeout=30)
