"""
Telegram-бот марафону «Контроль» — Назар Жданюк (@zhdaniuk)

Автоматична воронка:
  /start → Привітання + День 1 (одразу)
  → через 24 год → День 2
  → через 48 год → День 3
  → через 72 год → Оффер CTRL
  → через 96 год → Follow-up

Встанови змінні середовища:
  BOT_TOKEN = токен від @BotFather
  CHANNEL_USERNAME = username каналу (без @)
"""

import os
import logging
from datetime import timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# ─── Конфігурація ───────────────────────────────────────────

BOT_TOKEN = os.environ.get("BOT_TOKEN", "ВСТАВ_СВІЙ_ТОКЕН")
CHANNEL_USERNAME = os.environ.get("CHANNEL_USERNAME", "zhdaniuk")

# Посилання на відео марафону (заміни на свої)
VIDEO_DAY_1 = os.environ.get("VIDEO_DAY_1", "https://youtube.com/watch?v=ДЕНЬ1")
VIDEO_DAY_2 = os.environ.get("VIDEO_DAY_2", "https://youtube.com/watch?v=ДЕНЬ2")
VIDEO_DAY_3 = os.environ.get("VIDEO_DAY_3", "https://youtube.com/watch?v=ДЕНЬ3")

# Посилання на курс і коучинг
CTRL_LINK = os.environ.get("CTRL_LINK", "https://zhdaniuk.com/ctrl")
COACHING_LINK = os.environ.get("COACHING_LINK", "https://forms.google.com/ТВОЯ_ФОРМА")

# Затримки між повідомленнями (в секундах)
DELAY_DAY_2 = 24 * 60 * 60      # 24 години
DELAY_DAY_3 = 48 * 60 * 60      # 48 годин
DELAY_OFFER = 72 * 60 * 60      # 72 години
DELAY_FOLLOWUP = 96 * 60 * 60   # 96 годин

# ─── Логування ──────────────────────────────────────────────

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ─── Тексти повідомлень ─────────────────────────────────────

WELCOME_TEXT = """Привіт, {name}! 👋

Я Назар Жданюк — психолог і єдиний RMT-сертифікований коуч в Україні.

Ти на марафоні «Контроль» — за 3 дні ти дізнаєшся, як автоматичні програми керують твоїм життям і як забрати контроль назад.

Ось як це працює:
📅 День 1 — сьогодні (нижче 👇)
📅 День 2 — завтра в цей час
📅 День 3 — післязавтра

Кожне відео — 10-15 хвилин. Подивись, виконай вправу, і чекай наступне.

Починаємо! ⬇️"""

DAY_1_TEXT = """🎬 ДЕНЬ 1: Чому ти живеш на автопілоті

Ти думаєш, що приймаєш рішення сам. Це ілюзія.

У цьому відео я покажу, які програми насправді керують твоїм днем — і чому ти цього не помічаєш.

▶️ Дивитись відео: {video_link}

Після перегляду виконай вправу:
📝 Запиши 3 рішення, які ти прийняв сьогодні. Чесно подумай — ти їх обрав свідомо, чи вони «сталися самі»?

Завтра отримаєш День 2. Там розберемо конкретні програми, які тебе контролюють."""

DAY_2_TEXT = """🎬 ДЕНЬ 2: 3 автоматичні програми, які зламують твоє життя

Привіт! Час для другого відео 🔥

Страх відмови, потреба у схваленні, уникнення конфлікту — це не характер. Це програми, які хтось колись записав у твою голову.

Сьогодні розберемо, як саме вони працюють.

▶️ Дивитись відео: {video_link}

Вправа після перегляду:
📝 Згадай 3 ситуації за останній тиждень, коли ти реагував автоматично. Яка програма спрацювала в кожній?

Завтра — фінальне відео. Дам конкретну техніку переключення."""

DAY_3_TEXT = """🎬 ДЕНЬ 3: Як переключити контроль на себе

Фінальне відео марафону! 🎯

Знати про програму — мало. Треба вміти її переключити в моменті.

Сьогодні даю конкретну техніку, яку використовую з клієнтами на коучингу.

▶️ Дивитись відео: {video_link}

Вправа:
📝 Обери одну програму з Дня 2 і застосуй техніку переключення з цього відео. Запиши, що змінилося.

Дякую, що пройшов марафон до кінця! 🙏
Завтра напишу тобі з важливою пропозицією."""

OFFER_TEXT = """🔥 Вітаю — ти пройшов марафон «Контроль»!

За 3 дні ти побачив, як автоматичні програми керують рішеннями. Але марафон — це 5% того, що ми проходимо на курсі.

CTRL — 12-місячна програма трансформації:

✅ Щотижневі відео-модулі з практикою
✅ Система переключення для кожного типу програм
✅ Закрита спільнота однодумців
✅ Доступ до всіх оновлень

Це не мотиваційний курс. Це інструмент для тих, хто втомився від автопілоту.

Для учасників марафону — спеціальна ціна."""

FOLLOWUP_TEXT = """Привіт! 👋

Вчора я розповів про CTRL — програму для тих, хто хоче системно переписати автоматичні програми.

Якщо маєш запитання — пиши мені напряму: @nazar_tg

Також підписуйся на канал, де я щодня публікую психологічні розбори, техніки і інсайти з практики:

👉 https://t.me/{channel}

До зустрічі! 🤝"""

# ─── Хендлери ───────────────────────────────────────────────


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обробка команди /start — запуск марафону."""
    user = update.effective_user
    chat_id = update.effective_chat.id
    name = user.first_name or "друже"

    # Перевірка: чи вже запущений марафон для цього користувача
    if context.user_data.get("marathon_started"):
        await update.message.reply_text(
            "Ти вже на марафоні! 🎬\n\n"
            "Якщо хочеш почати спочатку — натисни /restart"
        )
        return

    context.user_data["marathon_started"] = True

    # Привітання
    await update.message.reply_text(WELCOME_TEXT.format(name=name))

    # День 1 — одразу (через 3 секунди, щоб встигли прочитати привітання)
    context.job_queue.run_once(
        send_day_1, when=3, chat_id=chat_id, name=f"day1_{chat_id}"
    )

    # День 2 — через 24 години
    context.job_queue.run_once(
        send_day_2, when=DELAY_DAY_2, chat_id=chat_id, name=f"day2_{chat_id}"
    )

    # День 3 — через 48 годин
    context.job_queue.run_once(
        send_day_3, when=DELAY_DAY_3, chat_id=chat_id, name=f"day3_{chat_id}"
    )

    # Оффер — через 72 години
    context.job_queue.run_once(
        send_offer, when=DELAY_OFFER, chat_id=chat_id, name=f"offer_{chat_id}"
    )

    # Follow-up — через 96 годин
    context.job_queue.run_once(
        send_followup, when=DELAY_FOLLOWUP, chat_id=chat_id, name=f"followup_{chat_id}"
    )

    logger.info(f"Marathon started for user {user.id} ({name})")


async def restart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Перезапуск марафону."""
    chat_id = update.effective_chat.id

    # Скасувати всі заплановані повідомлення
    current_jobs = context.job_queue.get_jobs_by_name(f"day1_{chat_id}")
    current_jobs += context.job_queue.get_jobs_by_name(f"day2_{chat_id}")
    current_jobs += context.job_queue.get_jobs_by_name(f"day3_{chat_id}")
    current_jobs += context.job_queue.get_jobs_by_name(f"offer_{chat_id}")
    current_jobs += context.job_queue.get_jobs_by_name(f"followup_{chat_id}")
    for job in current_jobs:
        job.schedule_removal()

    context.user_data["marathon_started"] = False
    await update.message.reply_text("Марафон скинуто. Натисни /start щоб почати знову! 🔄")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /help."""
    await update.message.reply_text(
        "🤖 Команди бота:\n\n"
        "/start — почати марафон «Контроль»\n"
        "/restart — почати марафон спочатку\n"
        "/day1 — отримати відео Дня 1\n"
        "/day2 — отримати відео Дня 2\n"
        "/day3 — отримати відео Дня 3\n"
        "/course — дізнатись про курс CTRL\n"
        "/coaching — залишити заявку на коучинг\n"
        "/help — ця довідка\n\n"
        f"Канал: @{CHANNEL_USERNAME}\n"
        "Питання: @nazar_tg"
    )


# ─── Відправка днів марафону (scheduled jobs) ───────────────


async def send_day_1(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Відправити День 1."""
    chat_id = context.job.chat_id
    keyboard = [[InlineKeyboardButton("▶️ Дивитись відео", url=VIDEO_DAY_1)]]
    await context.bot.send_message(
        chat_id=chat_id,
        text=DAY_1_TEXT.format(video_link=VIDEO_DAY_1),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def send_day_2(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Відправити День 2."""
    chat_id = context.job.chat_id
    keyboard = [[InlineKeyboardButton("▶️ Дивитись відео", url=VIDEO_DAY_2)]]
    await context.bot.send_message(
        chat_id=chat_id,
        text=DAY_2_TEXT.format(video_link=VIDEO_DAY_2),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def send_day_3(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Відправити День 3."""
    chat_id = context.job.chat_id
    keyboard = [[InlineKeyboardButton("▶️ Дивитись відео", url=VIDEO_DAY_3)]]
    await context.bot.send_message(
        chat_id=chat_id,
        text=DAY_3_TEXT.format(video_link=VIDEO_DAY_3),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def send_offer(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Відправити оффер CTRL."""
    chat_id = context.job.chat_id
    keyboard = [
        [InlineKeyboardButton("🔥 Дізнатись про CTRL", url=CTRL_LINK)],
        [InlineKeyboardButton("🤝 Особистий коучинг", url=COACHING_LINK)],
    ]
    await context.bot.send_message(
        chat_id=chat_id,
        text=OFFER_TEXT,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def send_followup(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Відправити follow-up."""
    chat_id = context.job.chat_id
    keyboard = [
        [InlineKeyboardButton(f"📢 Канал @{CHANNEL_USERNAME}", url=f"https://t.me/{CHANNEL_USERNAME}")],
        [InlineKeyboardButton("🔥 Курс CTRL", url=CTRL_LINK)],
    ]
    await context.bot.send_message(
        chat_id=chat_id,
        text=FOLLOWUP_TEXT.format(channel=CHANNEL_USERNAME),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ─── Команди для прямого доступу до відео ───────────────────


async def cmd_day1(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    keyboard = [[InlineKeyboardButton("▶️ Дивитись", url=VIDEO_DAY_1)]]
    await update.message.reply_text(
        DAY_1_TEXT.format(video_link=VIDEO_DAY_1),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def cmd_day2(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    keyboard = [[InlineKeyboardButton("▶️ Дивитись", url=VIDEO_DAY_2)]]
    await update.message.reply_text(
        DAY_2_TEXT.format(video_link=VIDEO_DAY_2),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def cmd_day3(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    keyboard = [[InlineKeyboardButton("▶️ Дивитись", url=VIDEO_DAY_3)]]
    await update.message.reply_text(
        DAY_3_TEXT.format(video_link=VIDEO_DAY_3),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def cmd_course(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    keyboard = [
        [InlineKeyboardButton("🔥 Дізнатись про CTRL", url=CTRL_LINK)],
    ]
    await update.message.reply_text(
        OFFER_TEXT,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def cmd_coaching(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    keyboard = [
        [InlineKeyboardButton("📝 Залишити заявку", url=COACHING_LINK)],
    ]
    await update.message.reply_text(
        "Особистий коучинг з Назаром Жданюком.\n\n"
        "Індивідуальна робота для тих, хто хоче швидких і глибоких змін. "
        "Залиш заявку — я зв'яжуся з тобою протягом 24 годин.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ─── Запуск бота ────────────────────────────────────────────


def main() -> None:
    """Запуск бота."""
    app = Application.builder().token(BOT_TOKEN).build()

    # Команди
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("restart", restart))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("day1", cmd_day1))
    app.add_handler(CommandHandler("day2", cmd_day2))
    app.add_handler(CommandHandler("day3", cmd_day3))
    app.add_handler(CommandHandler("course", cmd_course))
    app.add_handler(CommandHandler("coaching", cmd_coaching))

    # Запуск
    logger.info("Bot started!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
