"""
Telegram-бот курсу «Контроль» — Назар Жданюк (@zhdaniuk)

Автоматична воронка:
  /start → Привітання + День 1 (одразу)
  → через 24 год → День 2
  → через 48 год → День 3
  → через 72 год → Оффер CTRL
  → через 96 год → Follow-up

Адмін-команда:
  Відправ відео боту → бот покаже file_id
  /setvideo 1 FILE_ID — встановити відео для Дня 1 (аналогічно 2, 3)

Встанови змінні середовища:
  BOT_TOKEN = токен від @BotFather
  CHANNEL_USERNAME = username каналу (без @)
  ADMIN_ID = твій Telegram user ID (для адмін-команд)
  VIDEO_FILE_ID_1 = file_id відео Дня 1 (після завантаження)
  VIDEO_FILE_ID_2 = file_id відео Дня 2
  VIDEO_FILE_ID_3 = file_id відео Дня 3
"""

import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# ─── Конфігурація ───────────────────────────────────────────

BOT_TOKEN = os.environ.get("BOT_TOKEN", "ВСТАВ_СВІЙ_ТОКЕН")
CHANNEL_USERNAME = os.environ.get("CHANNEL_USERNAME", "nazarzhdaniuk")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))

# file_id відео (встановлюються через /setvideo або змінні середовища)
video_file_ids = {
    1: os.environ.get("VIDEO_FILE_ID_1", ""),
    2: os.environ.get("VIDEO_FILE_ID_2", ""),
    3: os.environ.get("VIDEO_FILE_ID_3", ""),
}

# Посилання на курс і коучинг
CTRL_LINK = os.environ.get("CTRL_LINK", "https://nazarzhdaniuk.space/ctrl")
COACHING_LINK = os.environ.get("COACHING_LINK", "https://nazarzhdaniuk.space/coaching")

# Затримки між повідомленнями (в секундах)
DELAY_DAY_2 = 24 * 60 * 60      # 24 години
DELAY_DAY_3 = 48 * 60 * 60      # 48 годин
DELAY_OFFER = 49 * 60 * 60      # 49 годин (1 год після Дня 3)
DELAY_FOLLOWUP_1 = 73 * 60 * 60 # 73 години (24 год після офера)
DELAY_FOLLOWUP_2 = 97 * 60 * 60 # 97 годин (48 год після офера)

# ─── Логування ──────────────────────────────────────────────

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ─── Тексти повідомлень ─────────────────────────────────────

WELCOME_TEXT = """Привіт, {name}! 👋

Я Назар Жданюк — психолог і єдиний RMT-сертифікований коуч в Україні.

Ти на курсі «Контроль» — за 3 дні ти дізнаєшся, як автоматичні програми керують твоїм життям і як забрати контроль назад.

Ось як це працює:
📅 День 1 — сьогодні (нижче 👇)
📅 День 2 — завтра в цей час
📅 День 3 — післязавтра

Кожне відео — 10-15 хвилин. Подивись, виконай вправу, і чекай наступне.

Починаємо! ⬇️"""

DAY_1_CAPTION = """🎬 ДЕНЬ 1: Чому ти живеш на автопілоті

Ти думаєш, що приймаєш рішення сам. Це ілюзія.

У цьому відео я покажу, які програми насправді керують твоїм днем — і чому ти цього не помічаєш.

Після перегляду виконай вправи:
📝 1. Визнач свій емоційний дім. Випиши емоції, які ти відчував щодня протягом останнього тижня, і підкресли ті, що повторюються. Це і є твій емоційний дім.

📝 2. Прийми рішення, яку нову емоцію ти хочеш закласти у фундамент свого нового емоційного дому, і почни практикувати її.

📝 3. Запиши 3 рішення, які ти прийняв протягом останнього тижня. Чесно подумай — ти їх обрав свідомо, чи вони «сталися самі»?

Завтра отримаєш День 2. Там розберемо конкретні програми, які тебе контролюють."""

DAY_2_CAPTION = """🎬 ДЕНЬ 2: 3 автоматичні програми, які зламують твоє життя

Привіт! Час для другого відео 🔥

Страх відмови, потреба у схваленні, уникнення конфлікту — це не характер. Це програми, які хтось колись записав у твою голову.

Сьогодні розберемо, як саме вони працюють.

Вправи після перегляду:
📝 1. Запиши, які 2 з 6 потреб (Комфорт, Різноманітність, Важливість, Зв'язок, Розвиток, Вклад) для тебе найважливіші — не які ти хотів би, а які фактично керують твоїм життям на практиці.

📝 2. Випиши позитивні та негативні способи, якими ти задовольняєш ці потреби у своєму житті.

📝 3. Визнач, яка потреба стоїть за твоїм емоційним домом.

Завтра — фінальне відео. Дам конкретну техніку переключення."""

DAY_3_CAPTION = """🎬 ДЕНЬ 3: Як переключити контроль на себе

Фінальне відео курсу! 🎯

Знати про програму — мало. Треба вміти її переключити в моменті.

Сьогодні даю конкретну техніку, яку використовую з клієнтами на коучингу.

Вправа:
📝 Обери одну програму з Дня 1-2 і застосуй техніку переключення з цього відео. Запиши, що змінилося.

Дякую, що пройшов курс до кінця! 🙏
Завтра напишу тобі з важливою пропозицією."""

OFFER_TEXT = """🔥 Вітаю — ти пройшов курс «Контроль»!

За 3 дні ти побачив, як автоматичні програми керують рішеннями. Але курс — це 5% того, що ми проходимо на CTRL.

CTRL — 12-місячна програма трансформації:

✅ Щотижневі відео-модулі з практикою
✅ Система переключення для кожного типу програм
✅ Закрита спільнота однодумців
✅ Доступ до всіх оновлень

Це не мотиваційний курс. Це інструмент для тих, хто втомився від автопілоту.

Для учасників курсу — спеціальна ціна."""

FOLLOWUP_1_TEXT = """Привіт! 👋

Вчора я розповів тобі про CTRL — 12-місячну програму трансформації.

Можливо, ти ще думаєш. Це нормально — рішення, яке змінює життя, не приймається за секунду.

Але ось що важливо зрозуміти: різниця між тими, хто змінюється, і тими, хто ні — не в знаннях. А в моменті, коли ти вирішуєш діяти.

Ти вже зробив перший крок — пройшов курс «Контроль». Тепер є два варіанти: повернутися до автопілоту або піти далі.

👉 Прочитай, що входить у програму — і прийми рішення."""

FOLLOWUP_2_TEXT = """Останнє повідомлення від мене по курсу «Контроль» 🤝

Якщо CTRL — не для тебе зараз, це ок. Залишайся на каналі — я публікую розбори, техніки і інсайти з практики:

👉 https://t.me/{channel}

Якщо маєш питання — пиши напряму: @nazar_tg

А якщо відчуваєш, що готовий до системних змін — посилання на CTRL нижче. Доступ відкритий.

Дякую, що пройшов курс. Це вже більше, ніж робить 95% людей. 🙏"""

# ─── Допоміжні функції ─────────────────────────────────────


async def send_video_day(context: ContextTypes.DEFAULT_TYPE, chat_id: int, day: int, caption: str) -> None:
    """Відправити відео або текст-заглушку якщо відео не завантажене."""
    file_id = video_file_ids.get(day, "")
    if file_id:
        await context.bot.send_video(
            chat_id=chat_id,
            video=file_id,
            caption=caption,
            supports_streaming=True,
        )
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=caption + "\n\n⚠️ Відео ще не завантажене. Скоро буде!",
        )


# ─── Хендлери ───────────────────────────────────────────────


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обробка команди /start — запуск курсу."""
    user = update.effective_user
    chat_id = update.effective_chat.id
    name = user.first_name or "друже"

    # Перевірка: чи вже запущений курс для цього користувача
    if context.user_data.get("marathon_started"):
        await update.message.reply_text(
            "Ти вже на курсі! 🎬\n\n"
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

    # Оффер CTRL — через 1 годину після Дня 3
    context.job_queue.run_once(
        send_offer, when=DELAY_OFFER, chat_id=chat_id, name=f"offer_{chat_id}"
    )

    # Follow-up 1 — через 24 години після офера
    context.job_queue.run_once(
        send_followup_1, when=DELAY_FOLLOWUP_1, chat_id=chat_id, name=f"followup1_{chat_id}"
    )

    # Follow-up 2 — через 48 годин після офера
    context.job_queue.run_once(
        send_followup_2, when=DELAY_FOLLOWUP_2, chat_id=chat_id, name=f"followup2_{chat_id}"
    )

    logger.info(f"Course started for user {user.id} ({name})")


async def restart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Перезапуск курсу."""
    chat_id = update.effective_chat.id

    # Скасувати всі заплановані повідомлення
    for prefix in ["day1", "day2", "day3", "offer", "followup1", "followup2"]:
        for job in context.job_queue.get_jobs_by_name(f"{prefix}_{chat_id}"):
            job.schedule_removal()

    context.user_data["marathon_started"] = False
    await update.message.reply_text("Курс скинуто. Натисни /start щоб почати знову! 🔄")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /help."""
    await update.message.reply_text(
        "🤖 Команди бота:\n\n"
        "/start — почати курс «Контроль»\n"
        "/restart — почати курс спочатку\n"
        "/day1 — отримати відео Дня 1\n"
        "/day2 — отримати відео Дня 2\n"
        "/day3 — отримати відео Дня 3\n"
        "/course — дізнатись про курс CTRL\n"
        "/coaching — залишити заявку на коучинг\n"
        "/help — ця довідка\n\n"
        f"Канал: @{CHANNEL_USERNAME}\n"
        "Питання: @nazar_tg"
    )


# ─── Адмін: завантаження відео ─────────────────────────────


async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Коли адмін надсилає відео — показати file_id."""
    user = update.effective_user
    if user.id != ADMIN_ID:
        return

    video = update.message.video or update.message.document
    if not video:
        return

    file_id = video.file_id
    await update.message.reply_text(
        f"✅ Отримав відео!\n\n"
        f"<code>{file_id}</code>\n\n"
        f"Щоб встановити як відео дня, використай:\n"
        f"/setvideo 1 {file_id}\n"
        f"/setvideo 2 {file_id}\n"
        f"/setvideo 3 {file_id}\n\n"
        f"Або додай в Railway як змінну:\n"
        f"VIDEO_FILE_ID_1, VIDEO_FILE_ID_2, або VIDEO_FILE_ID_3",
        parse_mode="HTML",
    )


async def set_video(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /setvideo DAY FILE_ID — встановити відео для дня."""
    user = update.effective_user
    if user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Тільки для адміна.")
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "Використання: /setvideo 1 FILE_ID\n"
            "Де 1 — номер дня (1, 2 або 3)"
        )
        return

    try:
        day = int(context.args[0])
        if day not in (1, 2, 3):
            raise ValueError
    except ValueError:
        await update.message.reply_text("❌ Номер дня має бути 1, 2 або 3")
        return

    file_id = context.args[1]
    video_file_ids[day] = file_id

    await update.message.reply_text(
        f"✅ Відео для Дня {day} встановлено!\n\n"
        f"⚠️ Це тимчасово — при перезапуску бота скинеться.\n"
        f"Для постійного збереження додай в Railway:\n"
        f"<code>VIDEO_FILE_ID_{day}</code> = <code>{file_id}</code>",
        parse_mode="HTML",
    )
    logger.info(f"Admin set video for day {day}: {file_id[:20]}...")


# ─── Відправка днів курсу (scheduled jobs) ─────────────────


async def send_day_1(context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = context.job.chat_id
    await send_video_day(context, chat_id, 1, DAY_1_CAPTION)


async def send_day_2(context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = context.job.chat_id
    await send_video_day(context, chat_id, 2, DAY_2_CAPTION)


async def send_day_3(context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = context.job.chat_id
    await send_video_day(context, chat_id, 3, DAY_3_CAPTION)


async def send_offer(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Відправити оффер CTRL — через 1 год після Дня 3."""
    chat_id = context.job.chat_id
    keyboard = [
        [InlineKeyboardButton("🔥 Дізнатись про CTRL", url=https://nazarzhdaniuk.space/ctrl)],
        [InlineKeyboardButton("🤝 Особистий коучинг", url=https://nazarzhdaniuk.space/coaching)],
    ]
    await context.bot.send_message(
        chat_id=chat_id,
        text=OFFER_TEXT,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def send_followup_1(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Follow-up 1 — через 24 год після офера."""
    chat_id = context.job.chat_id
    keyboard = [
        [InlineKeyboardButton("📖 Детально про CTRL", url=CTRL_LINK)],
    ]
    await context.bot.send_message(
        chat_id=chat_id,
        text=FOLLOWUP_1_TEXT,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def send_followup_2(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Follow-up 2 — через 48 год після офера."""
    chat_id = context.job.chat_id
    keyboard = [
        [InlineKeyboardButton(f"📢 Канал @{CHANNEL_USERNAME}", url=f"https://t.me/{CHANNEL_USERNAME}")],
        [InlineKeyboardButton("🔥 Курс CTRL", url=CTRL_LINK)],
    ]
    await context.bot.send_message(
        chat_id=chat_id,
        text=FOLLOWUP_2_TEXT.format(channel=CHANNEL_USERNAME),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ─── Команди для прямого доступу до відео ───────────────────


async def cmd_day1(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await send_video_day(context, update.effective_chat.id, 1, DAY_1_CAPTION)


async def cmd_day2(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await send_video_day(context, update.effective_chat.id, 2, DAY_2_CAPTION)


async def cmd_day3(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await send_video_day(context, update.effective_chat.id, 3, DAY_3_CAPTION)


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
        "Залиш заявку — я звʼяжуся з тобою протягом 24 годин.",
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
    app.add_handler(CommandHandler("setvideo", set_video))

    # Відео від адміна
    app.add_handler(MessageHandler(filters.VIDEO | filters.Document.VIDEO, handle_video))

    # Запуск
    logger.info("Bot started!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
