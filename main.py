import asyncio
import logging
import requests
from urllib.parse import quote_plus
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ChatAction
from telegram.ext import Application, MessageHandler, CommandHandler, ContextTypes, filters, CallbackQueryHandler

# ---------------- CONFIG ----------------
API_KEY = "7973786870:AAHdxP4QbD1pjKk2aP_HFWoePqae2ASdE_I"  # Bot token
API_URL_BASE = "https://api-chatgpt4.eternalowner06.workers.dev/?prompt="
BOT_NAME = "DEEPGPT"
CHANNEL_ID = "@backuposint"
DEVELOPER_CONTACT = "https://t.me/Thalapathyexchangebot"

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------- DATA ----------------
verified_users = set()

# ---------------- CHANNEL CHECK ----------------
async def check_channel(user_id: int, context: ContextTypes.DEFAULT_TYPE):
    try:
        member = await context.bot.get_chat_member(CHANNEL_ID, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return False

# ---------------- COMMANDS ----------------
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_type = update.effective_chat.type
    user = update.effective_user

    if chat_type != "private":
        await update.message.reply_text("❌ यह बॉट सिर्फ़ private chat में काम करता है।")
        return

    if user.id in verified_users:
        keyboard = [[InlineKeyboardButton("📞 Contact Developer", url=DEVELOPER_CONTACT)]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            f"✅ Welcome back! आप अब *{BOT_NAME}* use कर सकते हैं।",
            parse_mode="Markdown",
            reply_markup=reply_markup
        )
        return

    keyboard = [
        [InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{CHANNEL_ID.replace('@','')}")],
        [InlineKeyboardButton("✅ Verify", callback_data="verify_channel")],
        [InlineKeyboardButton("📞 Contact Developer", url=DEVELOPER_CONTACT)]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("⚠️ पहले हमारे चैनल को Join करें फिर Verify दबाएं।", reply_markup=reply_markup)

async def verify_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    await query.answer()

    joined = await check_channel(user.id, context)
    if joined:
        verified_users.add(user.id)
        keyboard = [[InlineKeyboardButton("📞 Contact Developer", url=DEVELOPER_CONTACT)]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            f"✅ Verification Successful!\nअब आप *{BOT_NAME}* use कर सकते हैं।",
            parse_mode="Markdown",
            reply_markup=reply_markup
        )
    else:
        await query.answer("❌ आप अभी चैनल को Join नहीं किए।", show_alert=True)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("DEEPGPT bot में आपका स्वागत है। बस अपना सवाल भेजें।")

# ---------------- API CALL ----------------
def call_api(prompt_text: str) -> str:
    if not prompt_text.strip():
        return "❌ कृपया कुछ लिखें।"
    try:
        safe_prompt = quote_plus(prompt_text)
        url = API_URL_BASE + safe_prompt
        resp = requests.get(url, timeout=20)
        data = resp.json()
        return data.get("message", "⚠️ API से कोई उत्तर नहीं मिला।")
    except Exception as e:
        logger.exception("API call error")
        return f"❌ API Error: {e}"

# ---------------- MESSAGE HANDLER ----------------
async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_type = update.effective_chat.type
    user = update.effective_user

    if chat_type != "private":
        await update.message.reply_text("❌ यह बॉट सिर्फ़ private chat में काम करता है।")
        return

    if user.id not in verified_users:
        await update.message.reply_text("⚠️ पहले channel join और verify करें।")
        return

    message = update.effective_message
    text = message.text or message.caption or ""
    if not text.strip():
        await update.message.reply_text("❌ कुछ लिखो ताकि मैं जवाब दूँ।")
        return

    try:
        await context.bot.send_chat_action(update.effective_chat.id, ChatAction.TYPING)
    except:
        pass

    # ✅ Only user message as API prompt
    prompt = text
    loop = asyncio.get_event_loop()
    reply_text = await loop.run_in_executor(None, call_api, prompt)

    # API response only, no button
    await update.message.reply_text(reply_text)

# ---------------- ERROR HANDLER ----------------
async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.exception("Update caused error: %s", context.error)
    try:
        if isinstance(update, Update) and update.effective_message:
            await update.effective_message.reply_text("❌ कुछ गड़बड़ी हुई। फिर कोशिश करें।")
    except Exception:
        pass

# ---------------- MAIN ----------------
def main():
    app = Application.builder().token(API_KEY).build()
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(verify_callback, pattern="verify_channel"))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), on_message))
    app.add_error_handler(on_error)

    print(f"{BOT_NAME} is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
