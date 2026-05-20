import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from flask import Flask, request
import find_artists
import os
import asyncio
import threading

BOT_TOKEN = '8738660128:AAEBX4x329eF0M7NcDquEFDnb64FJB3fZgs'
SPOTIFY_CLIENT_ID = 'cfa98bda830a4d5b9f9e00a6ca8bdaa3'
SPOTIFY_CLIENT_SECRET = '20281dc6b8de4aa58a7743fd89ea4e08'

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

flask_app = Flask(__name__)
telegram_app = None
bot_thread = None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎧 Привет! Я ищу неизвестных рэперов.\n\nПросто отправь мне ссылку на артиста Spotify, и я найду похожих!",
        disable_web_page_preview=True
    )

async def handle_artist_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message_text = update.message.text.strip()
    if 'open.spotify.com/artist/' not in message_text:
        await update.message.reply_text("Пожалуйста, отправь ссылку на артиста Spotify (например, https://open.spotify.com/artist/...)")
        return
    status_msg = await update.message.reply_text("🔍 Ищу похожих артистов... Это может занять до 30 секунд.")
    try:
        artist_info = find_artists.get_artist_by_url(message_text, SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET)
        similar_artists = find_artists.find_similar_artists(message_text, SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, max_popularity=10)
        if not similar_artists:
            await status_msg.edit_text("😕 Не удалось найти похожих артистов с низкой популярностью. Попробуй другого артиста.")
            return
        result_text = f"🎤 Исходный артист: **{artist_info['name']}** (популярность: {artist_info['popularity']})\n\n"
        result_text += f"📋 Найдено **{len(similar_artists)}** похожих артистов:\n\n"
        for i, artist in enumerate(similar_artists[:15], 1):
            instagram_line = ""
            if artist['instagram_url'] and artist['instagram_url'] != 'не найден':
                instagram_line = f" | [Instagram]({artist['instagram_url']})"
            result_text += f"{i}. [{artist['name']}]({artist['spotify_url']}) (поп. {artist['popularity']}){instagram_line}\n"
        keyboard = [[InlineKeyboardButton("📥 Получить полный список", callback_data="get_all")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        context.user_data['artists_list'] = similar_artists
        await status_msg.edit_text(result_text, reply_markup=reply_markup, parse_mode='Markdown', disable_web_page_preview=True)
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await status_msg.edit_text(f"❌ Произошла ошибка: {str(e)}\n\nПроверь ссылку или попробуй позже.")

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "get_all":
        artists = context.user_data.get('artists_list', [])
        if not artists:
            await query.edit_message_text("Список артистов не найден.")
            return
        result_text = ""
        for i, artist in enumerate(artists, 1):
            instagram_line = ""
            if artist.get('instagram_url') and artist['instagram_url'] != 'не найден':
                instagram_line = f" | Instagram: {artist['instagram_url']}"
            result_text += f"{i}. {artist['name']} — [Spotify]({artist['spotify_url']}){instagram_line}\n"
            if len(result_text) > 3800:
                await query.message.reply_text(result_text, parse_mode='Markdown', disable_web_page_preview=True)
                result_text = ""
        if result_text:
            await query.message.reply_text(result_text, parse_mode='Markdown', disable_web_page_preview=True)
        await query.edit_message_reply_markup(reply_markup=None)

@flask_app.route(f'/{BOT_TOKEN}', methods=['POST'])
def webhook():
    if telegram_app:
        update = Update.de_json(request.get_json(force=True), telegram_app.bot)
        asyncio.run_coroutine_threadsafe(telegram_app.process_update(update), asyncio.get_event_loop())
    return 'ok'

@flask_app.route('/')
def home():
    return 'Bot is running!'

def start_bot():
    global telegram_app
    try:
        telegram_app = Application.builder().token(BOT_TOKEN).build()
        telegram_app.add_handler(CommandHandler("start", start))
        telegram_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_artist_link))
        telegram_app.add_handler(CallbackQueryHandler(button_callback))
        print("Бот запущен и готов к работе!")
        telegram_app.run_polling(allowed_updates=Update.ALL_TYPES)
    except Exception as e:
        print(f"Ошибка при запуске бота: {e}")

if __name__ == '__main__':
    bot_thread = threading.Thread(target=start_bot, daemon=True)
    bot_thread.start()
    port = int(os.environ.get('PORT', 8080))
    flask_app.run(host='0.0.0.0', port=port)
