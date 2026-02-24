import os
import json
import asyncio
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, JobQueue

TOKEN = os.environ.get("BOT_TOKEN", "8698509827:AAFnsuunYIJRNoOewPVnxlPIKgdblsAHjA0")

# Ma'lumotlarni saqlash
data_file = "dorilar.json"

def load_data():
    if os.path.exists(data_file):
        with open(data_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(data_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# Asosiy menyu
def main_menu():
    keyboard = [
        ["💊 Dori qo'shish", "📋 Dorilarim"],
        ["🗑️ Dori o'chirish", "ℹ️ Yordam"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    data = load_data()
    if user_id not in data:
        data[user_id] = {"dorilar": [], "holat": None}
        save_data(data)

    await update.message.reply_text(
        "👴👵 Assalomu alaykum!\n\n"
        "💊 *Dori Eslatmasi Botiga xush kelibsiz!*\n\n"
        "Men sizga har kuni dori ichish vaqtida eslatma yuboraman.\n\n"
        "Quyidagi tugmalardan foydalaning:",
        reply_markup=main_menu(),
        parse_mode="Markdown"
    )

# Dori qo'shish
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    text = update.message.text
    data = load_data()

    if user_id not in data:
        data[user_id] = {"dorilar": [], "holat": None}

    holat = data[user_id].get("holat")

    # --- MENYU TUGMALARI ---
    if text == "💊 Dori qo'shish":
        data[user_id]["holat"] = "nom_kutish"
        data[user_id]["yangi_dori"] = {}
        save_data(data)
        await update.message.reply_text(
            "💊 Dori nomini yozing:\n_(Masalan: Aspirin)_",
            parse_mode="Markdown"
        )

    elif text == "📋 Dorilarim":
        dorilar = data[user_id].get("dorilar", [])
        if not dorilar:
            await update.message.reply_text("📋 Hali dori qo'shilmagan.\n\n💊 Dori qo'shish tugmasini bosing!")
        else:
            msg = "📋 *Sizning dorilaringiz:*\n\n"
            for i, d in enumerate(dorilar, 1):
                vaqtlar = ", ".join(d["vaqtlar"])
                msg += f"{i}. 💊 *{d['nom']}* — {d['miqdor']}\n   ⏰ Vaqt: {vaqtlar}\n\n"
            await update.message.reply_text(msg, parse_mode="Markdown")

    elif text == "🗑️ Dori o'chirish":
        dorilar = data[user_id].get("dorilar", [])
        if not dorilar:
            await update.message.reply_text("📋 Hali dori qo'shilmagan.")
        else:
            msg = "🗑️ O'chirmoqchi bo'lgan dori *raqamini* yozing:\n\n"
            for i, d in enumerate(dorilar, 1):
                msg += f"{i}. {d['nom']}\n"
            data[user_id]["holat"] = "ochirish"
            save_data(data)
            await update.message.reply_text(msg, parse_mode="Markdown")

    elif text == "ℹ️ Yordam":
        await update.message.reply_text(
            "ℹ️ *Yordam*\n\n"
            "💊 *Dori qo'shish* — yangi dori va vaqt qo'shish\n"
            "📋 *Dorilarim* — barcha dorilarni ko'rish\n"
            "🗑️ *Dori o'chirish* — dorini o'chirish\n\n"
            "Har kuni belgilangan vaqtda men sizga eslatma yuboraman! 🔔",
            parse_mode="Markdown"
        )

    # --- HOLAT: NOM KUTISH ---
    elif holat == "nom_kutish":
        data[user_id]["yangi_dori"]["nom"] = text
        data[user_id]["holat"] = "miqdor_kutish"
        save_data(data)
        await update.message.reply_text(
            f"✅ Dori nomi: *{text}*\n\n"
            "💊 Miqdorini yozing:\n_(Masalan: 1 dona, 2 tabletkа)_",
            parse_mode="Markdown"
        )

    # --- HOLAT: MIQDOR KUTISH ---
    elif holat == "miqdor_kutish":
        data[user_id]["yangi_dori"]["miqdor"] = text
        data[user_id]["holat"] = "vaqt_kutish"
        data[user_id]["yangi_dori"]["vaqtlar"] = []
        save_data(data)
        await update.message.reply_text(
            f"✅ Miqdor: *{text}*\n\n"
            "⏰ Dori ichish vaqtini yozing:\n_(Masalan: 08:00)_\n\n"
            "Bir nechta vaqt qo'shsangiz, har birini alohida yuboring.\n"
            "Tugagach *tayyor* deb yozing.",
            parse_mode="Markdown"
        )

    # --- HOLAT: VAQT KUTISH ---
    elif holat == "vaqt_kutish":
        if text.lower() == "tayyor":
            vaqtlar = data[user_id]["yangi_dori"].get("vaqtlar", [])
            if not vaqtlar:
                await update.message.reply_text("⚠️ Kamida 1 ta vaqt kiriting!")
                return

            dori = {
                "nom": data[user_id]["yangi_dori"]["nom"],
                "miqdor": data[user_id]["yangi_dori"]["miqdor"],
                "vaqtlar": vaqtlar
            }
            data[user_id]["dorilar"].append(dori)
            data[user_id]["holat"] = None
            data[user_id]["yangi_dori"] = {}
            save_data(data)

            vaqtlar_str = ", ".join(vaqtlar)
            await update.message.reply_text(
                f"✅ *{dori['nom']}* qo'shildi!\n\n"
                f"💊 Miqdor: {dori['miqdor']}\n"
                f"⏰ Vaqtlar: {vaqtlar_str}\n\n"
                f"Har kuni shu vaqtlarda eslatma keladi! 🔔",
                reply_markup=main_menu(),
                parse_mode="Markdown"
            )
        else:
            # Vaqt formatini tekshirish
            try:
                datetime.strptime(text.strip(), "%H:%M")
                data[user_id]["yangi_dori"]["vaqtlar"].append(text.strip())
                save_data(data)
                vaqtlar = data[user_id]["yangi_dori"]["vaqtlar"]
                await update.message.reply_text(
                    f"✅ Vaqt qo'shildi: *{text}*\n"
                    f"Jami vaqtlar: {', '.join(vaqtlar)}\n\n"
                    "Yana vaqt qo'shing yoki *tayyor* deb yozing.",
                    parse_mode="Markdown"
                )
            except ValueError:
                await update.message.reply_text(
                    "⚠️ Noto'g'ri format! Quyidagicha yozing:\n*08:00* yoki *14:30*",
                    parse_mode="Markdown"
                )

    # --- HOLAT: O'CHIRISH ---
    elif holat == "ochirish":
        try:
            raqam = int(text) - 1
            dorilar = data[user_id]["dorilar"]
            if 0 <= raqam < len(dorilar):
                ochirilgan = dorilar.pop(raqam)
                data[user_id]["holat"] = None
                save_data(data)
                await update.message.reply_text(
                    f"🗑️ *{ochirilgan['nom']}* o'chirildi!",
                    reply_markup=main_menu(),
                    parse_mode="Markdown"
                )
            else:
                await update.message.reply_text("⚠️ Noto'g'ri raqam! Qaytadan kiriting.")
        except ValueError:
            await update.message.reply_text("⚠️ Raqam kiriting! Masalan: 1")

# Eslatma yuborish (har daqiqa tekshiradi)
async def eslatma_yuborish(context: ContextTypes.DEFAULT_TYPE):
    now = datetime.now().strftime("%H:%M")
    data = load_data()

    for user_id, user_data in data.items():
        for dori in user_data.get("dorilar", []):
            if now in dori.get("vaqtlar", []):
                try:
                    await context.bot.send_message(
                        chat_id=int(user_id),
                        text=f"⏰ *DORI ICHISH VAQTI!*\n\n"
                             f"💊 Dori: *{dori['nom']}*\n"
                             f"📏 Miqdor: {dori['miqdor']}\n\n"
                             f"Sog'lom bo'ling! 💚",
                        parse_mode="Markdown"
                    )
                except Exception as e:
                    print(f"Xato: {e}")

def main():
    app = Application.builder().token(TOKEN).build()

    # Handlerlar
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Har daqiqa eslatma tekshirish
    job_queue = app.job_queue
    job_queue.run_repeating(eslatma_yuborish, interval=60, first=10)

    print("✅ Bot ishga tushdi!")
    app.run_polling()

if __name__ == "__main__":
    main()
