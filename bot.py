import time 
import os
from threading import Thread
from flask import Flask

server = Flask('')

@server.route('/')
def home():
    return "Bot is alive!"

def run():
    port = int(os.environ.get("PORT", 8080))
    server.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run)
    t.start()
from collections import defaultdict
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ChatPermissions
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes,
)

# Apna Bot Token yahan dalein
TOKEN = "8000085018:AAHBtrCeKoqQQWFIDMOh0Vi9DMfZHGj6zwk"

# Bad words list
BAD_WORDS = ["gaali1", "gaali2", "bakwas", "spam"]

# Group Rules
GROUP_RULES = """
Group rules

( Most important :- Yeh group aap ke personal Questions ke liye nhi hai Sirf meri video se related he questions pooch skte ho aap 😃 )

🔥🔥🔥 Admin ke liye disrespectful behaviour dikhana vaale ko permanent ban kiya jaaye ga

Rule No 1 :- Yha koi bhii ( online ) server Side Games ke liye Koi help nhi diya jaaye ga ⚡⚡
Rule No 2 :- Aap Yha koi bhii Promotion Se related kaam nhi kr skte hai ...🙄
Rule No 3 :- Aap yha koi bhii Faaltu Links Nhi share Kr skte hai ...⚡
Rule No 4 :- Group me Gaali dena kisi ke insult krna mnaa hai ...✨
Rule No 5 :- Group me Selling ka message Dekhte he ban kar diya jayega 🤠
Rule No 6 :- Inactive Users (1 month se zyada) ko remove kar diya jayega.
"""

# Data storage (Bot restart hone par reset hoga)
user_warnings = defaultdict(int)          # {(chat_id, user_id): count}
user_msg_times = defaultdict(list)        # {(chat_id, user_id): [timestamps]}
custom_replies = {
    "hi": "Hello! ग्रुप में स्वागत बा।",
    "hello": "Hello! ग्रुप में स्वागत बा।",
    "hii": "Hello! ग्रुप में स्वागत बा।",
    "rules": GROUP_RULES,
}

# Helper: Check karein ki user Admin hai ya nahi
async def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int) -> bool:
    if update.effective_chat.type == "private":
        return True
    try:
        member = await context.bot.get_chat_member(update.effective_chat.id, user_id)
        return member.status in ["administrator", "creator"]
    except Exception:
        return False

# Helper: Warning de aur 3 warnings par ban kare
async def give_warning(chat_id, user, context: ContextTypes.DEFAULT_TYPE, reason: str):
    key = (chat_id, user.id)
    user_warnings[key] += 1
    warns = user_warnings[key]

    if warns >= 3:
        try:
            await context.bot.ban_chat_member(chat_id=chat_id, user_id=user.id)
            user_warnings[key] = 0
            await context.bot.send_message(
                chat_id=chat_id,
                text=f"🚫 {user.first_name} ko 3/3 warnings mil gayi ({reason}). Group se ban kar diya gaya hai!"
            )
        except Exception as e:
            print(f"Ban error: {e}")
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=f"⚠️ {user.first_name}, Warning {warns}/3!\nWajah: {reason}\n3 warnings par ban ho jayenge."
        )

# 1. Start Command
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Namaste! Main aapka Group Management Bot hoon. Mujhe group me add karke Admin bana dein.")

# 2. Welcome + Inline Buttons + Auto-delete Join message
async def welcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    # Telegram ka default "X joined" message delete karein
    try:
        await update.message.delete()
    except Exception:
        pass

    for member in update.message.new_chat_members:
        if member.is_bot:
            continue
        user_id = member.id
        username = f"@{member.username}" if member.username else "-"
        first_name = member.first_name

        keyboard = [
            [
                InlineKeyboardButton("📜 Rules Padhein", callback_data="show_rules"),
                InlineKeyboardButton("ℹ️ Bot Info", callback_data="bot_info"),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        msg = (
            f"Hello {first_name}! Group me swagat hai 🎉\n\n"
            f"User ID: {user_id}\n"
            f"Username: {username}\n\n"
            f"Niyam padhne ke liye neeche button dabayein."
        )
        await context.bot.send_message(chat_id=chat_id, text=msg, reply_markup=reply_markup)

# 3. Auto-delete Leave message
async def left_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        await update.message.delete()
    except Exception:
        pass

# 4. Inline Button Click Handler
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "show_rules":
        await query.message.reply_text(GROUP_RULES)
    elif query.data == "bot_info":
        await query.message.reply_text("Main group ki raksha aur moderation ke liye banaya gaya bot hoon!")

# 5. Admin Commands: /ban, /mute, /unmute, /warn
async def ban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context, update.effective_user.id):
        await update.message.reply_text("Ye command sirf Admins ke liye hai.")
        return
    if not update.message.reply_to_message:
        await update.message.reply_text("Kisi user ke message par reply karke /ban likhein.")
        return
    target = update.message.reply_to_message.from_user
    try:
        await context.bot.ban_chat_member(update.effective_chat.id, target.id)
        await update.message.reply_text(f"🚫 {target.first_name} ko ban kar diya gaya.")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def mute_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context, update.effective_user.id):
        await update.message.reply_text("Ye command sirf Admins ke liye hai.")
        return
    if not update.message.reply_to_message:
        await update.message.reply_text("Kisi user ke message par reply karke /mute likhein.")
        return
    target = update.message.reply_to_message.from_user
    try:
        perms = ChatPermissions(can_send_messages=False)
        await context.bot.restrict_chat_member(update.effective_chat.id, target.id, permissions=perms)
        await update.message.reply_text(f"🔇 {target.first_name} ko mute kar diya gaya.")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def unmute_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context, update.effective_user.id):
        await update.message.reply_text("Ye command sirf Admins ke liye hai.")
        return
    if not update.message.reply_to_message:
        await update.message.reply_text("Kisi user ke message par reply karke /unmute likhein.")
        return
    target = update.message.reply_to_message.from_user
    try:
        perms = ChatPermissions(
            can_send_messages=True,
            can_send_media_messages=True,
            can_send_other_messages=True,
            can_add_web_page_previews=True,
        )
        await context.bot.restrict_chat_member(update.effective_chat.id, target.id, permissions=perms)
        await update.message.reply_text(f"🔊 {target.first_name} ko unmute kar diya gaya.")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def warn_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context, update.effective_user.id):
        await update.message.reply_text("Ye command sirf Admins ke liye hai.")
        return
    if not update.message.reply_to_message:
        await update.message.reply_text("Kisi user ke message par reply karke /warn likhein.")
        return
    target = update.message.reply_to_message.from_user
    await give_warning(update.effective_chat.id, target, context, "Admin ne warning di")

# 6. Custom Auto-Replies: /add word | reply  &  /filters
async def add_filter_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context, update.effective_user.id):
        await update.message.reply_text("Ye command sirf Admins ke liye hai.")
        return
    raw = " ".join(context.args)
    if "|" not in raw:
        await update.message.reply_text("Format: /add keyword | aapka reply\nExample: /add boo | Kya hua bhai?")
        return
    keyword, reply_text = raw.split("|", 1)
    custom_replies[keyword.strip().lower()] = reply_text.strip()
    await update.message.reply_text(f"✅ Auto-reply save ho gaya: '{keyword.strip().lower()}'")

async def list_filters_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not custom_replies:
        await update.message.reply_text("Abhi koi auto-reply set nahi hai.")
        return
    words = "\n".join([f"• {k}" for k in custom_replies.keys()])
    await update.message.reply_text(f"Save kiye gaye auto-replies:\n{words}")

# 7. Main Message Handler (Anti-Spam, Bad Words, Links, Auto-Reply)
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    text = update.message.text.lower().strip()
    user = update.message.from_user
    chat_id = update.effective_chat.id
    admin_user = await is_admin(update, context, user.id)

    # Anti-Spam & Moderation (sirf non-admins ke liye)
    if not admin_user and update.effective_chat.type != "private":
        # Anti-Flood: 5 seconds me 5+ messages
        now = time.time()
        key = (chat_id, user.id)
        user_msg_times[key] = [t for t in user_msg_times[key] if now - t < 5]
        user_msg_times[key].append(now)

        if len(user_msg_times[key]) >= 5:
            try:
                perms = ChatPermissions(can_send_messages=False)
                until = int(now + 600)  # 10 minute mute
                await context.bot.restrict_chat_member(chat_id, user.id, permissions=perms, until_date=until)
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=f"🔇 {user.first_name} spam kar rahe the, isliye 10 minute ke liye mute kar diya gaya!"
                )
                user_msg_times[key].clear()
            except Exception as e:
                print(f"Mute error: {e}")
            return

        # Bad words / Link check
        has_bad_word = any(word in text for word in BAD_WORDS)
        has_link = "http://" in text or "https://" in text or "t.me/" in text

        if has_bad_word or has_link:
            try:
                await update.message.delete()
            except Exception:
                pass
            reason = "Link share karna mana hai" if has_link else "Kharab shabd ka istemal"
            await give_warning(chat_id, user, context, reason)
            return

    # Custom Auto-Replies check
    if text in custom_replies:
        await update.message.reply_text(custom_replies[text])

# Bot start karein
if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("ban", ban_cmd))
    app.add_handler(CommandHandler("mute", mute_cmd))
    app.add_handler(CommandHandler("unmute", unmute_cmd))
    app.add_handler(CommandHandler("warn", warn_cmd))
    app.add_handler(CommandHandler("add", add_filter_cmd))
    app.add_handler(CommandHandler("filters", list_filters_cmd))

    # Buttons & Events
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome))
    app.add_handler(MessageHandler(filters.StatusUpdate.LEFT_CHAT_MEMBER, left_member))

    # Normal text messages
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    keep_alive()
    print("Bot chalu ho gail ba (Full Version)...")
    app.run_polling()
