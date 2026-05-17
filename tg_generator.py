# tg_generator.py
import secrets
import string
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.request import HTTPXRequest
from supabase import create_client, Client

# === ТВОИ НАСТРОЙКИ ===
TELEGRAM_BOT_TOKEN = "8898319412:AAHvS3gH-Et-JhG0FTiahyMs4xVZrku-nG4"
YOUR_TELEGRAM_ID = 0  # <- Бот сам подскажет твой ID в консоли при нажатии /start!

SUPABASE_URL = "https://bgsbwffjjgbyldaypczw.supabase.co"
SUPABASE_KEY = "sb_publishable_I6coSHu4AOYQyOCh15RTRw_t7M1FVHJ"

# Инициализация базы данных
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


def get_admin_keyboard():
    return ReplyKeyboardMarkup([["7 Дней", "30 Дней"], ["Навсегда"]], resize_keyboard=True)


def get_user_keyboard():
    return ReplyKeyboardMarkup([["🔗 Моя ссылка", "👥 Сколько друзей привёл"]], resize_keyboard=True)


def create_key_in_db(days: float) -> str:
    alphabet = string.ascii_uppercase + string.digits
    random_part = "".join(secrets.choice(alphabet) for _ in range(14))
    full_key = f"SHAUNER-{random_part}-IN"

    supabase.table("license_keys").insert(
        {"key_code": full_key, "duration_days": float(days), "is_used": False}
    ).execute()

    return full_key


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    username = update.effective_user.username

    # Выводим ID в консоль VS Code
    print(f"[👉 LOG] Юзер @{username} нажал /start. Его числовой ID: {user_id}")

    if user_id == YOUR_TELEGRAM_ID:
        await update.message.reply_text(
            "Добро пожаловать, Создатель! Твоя панель готова.",
            reply_markup=get_admin_keyboard(),
        )
        return

    args = context.args
    if args:
        try:
            referrer_id = int(args[0])
            if referrer_id != user_id:
                supabase.table("referrals").insert(
                    {"user_id": user_id, "referrer_id": referrer_id}
                ).execute()

                await context.bot.send_message(
                    chat_id=referrer_id,
                    text="🎉 По твоей ссылке перешёл новый друг! Проверь свой баланс рефералов.",
                )
        except Exception:
            pass

    await update.message.reply_text(
        "👋 Привет! У нас проходит сочная АКЦИЯ!\n\n"
        "👥 Приведи **5 друзей** в этого бота, и ты получишь приватного бота SHAUNER PRIVATE на **12 часов абсолютно бесплатно**!\n\n"
        "Жми на кнопки ниже, чтобы забрать свою личную ссылку!",
        reply_markup=get_user_keyboard(),
        parse_mode="Markdown",
    )


async def handle_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text
    bot_username = context.bot.username

    if user_id == YOUR_TELEGRAM_ID:
        days = None
        if text == "7 Дней":
            days = 7
        elif text == "30 Дней":
            days = 30
        elif text == "Навсегда":
            days = 9999

        if days:
            try:
                await update.message.reply_text("Создаю ключ...")
                new_key = create_key_in_db(days)
                await update.message.reply_text(f"`{new_key}`", parse_mode="MarkdownV2")
                await update.message.reply_text(f"Успешно создан ключ на {days} дней!")
            except Exception as e:
                await update.message.reply_text(f"Ошибка БД: {e}")
        return

    if text == "🔗 Моя ссылка":
        invite_link = f"https://t.me/{bot_username}?start={user_id}"
        await update.message.reply_text(
            f"Вот твоя личная пригласительная ссылка:\n\n{invite_link}\n\n"
            f"Пересылай её друзьям! За каждых 5 человек бот выдаст тебе ключ активации.",
            disable_web_page_preview=True,
        )

    elif text == "👥 Сколько друзей привёл":
        try:
            res = (
                supabase.table("referrals")
                .select("*", count="exact")
                .eq("referrer_id", user_id)
                .execute()
            )
            count = res.count

            await update.message.reply_text(
                f"👥 Вы успешно пригласили друзей: **{count}** / 5", parse_mode="Markdown"
            )

            if count >= 5:
                await update.message.reply_text(
                    "🔥 Отличная работа! Ты выполнил условия акции!\nГенерирую твой бонусный ключ на 12 часов..."
                )

                bonus_key = create_key_in_db(0.5)

                await update.message.reply_text(f"`{bonus_key}`", parse_mode="MarkdownV2")
                await update.message.reply_text(
                    "Приятного пользования! Чтобы получить следующий бонус, нужно пригласить ещё 5 новых друзей."
                )

                ref_ids = [row["id"] for row in res.data[:5]]
                for r_id in ref_ids:
                    supabase.table("referrals").delete().eq("id", r_id).execute()

        except Exception as e:
            await update.message.reply_text(f"Ошибка при проверке рефералов: {e}")


def main():
    print("[~] Инициализация подключения без прокси...")
    # Увеличиваем таймауты до 60 секунд, чтобы скрипт терпеливо ждал ответа от ТГ
    request_config = HTTPXRequest(
        connect_timeout=60.0,
        read_timeout=60.0
    )
    
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).request(request_config).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_messages))

    print("[+] Твой ТГ-генератор запущен!")
    print("[!] Включи VPN на ПК (если ТГ заблокирован), зайди в бота @shaunerBs_bot, нажми /start и посмотри свой ID в этой консоли.")
    app.run_polling()


if __name__ == "__main__":
    main()