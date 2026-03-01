from telegram import Update, KeyboardButton, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
import csv
import os

TOKEN = "8434078538:AAHpVgoqbud9wRtmyujRpVYFqzfI3n_53NE"
OWNER_ID = 5831419149  # ضع ID الخاص بك هنا

DATA_FILE = "users.csv"

GRADE_POINTS = {
    "AA": 4,
    "A": 3.5,
    "BB": 3,
    "B": 2.5,
    "CC": 2,
    "C": 1.5,
    "DD": 1,
    "D": 0.5,
    "F": 0,
}

COURSES = [
    ("الكترو", 12),
    ("سيركت", 12),
    ("دفرنشل", 12),
    ("ماتيريال", 9),
    ("معمل سيركت", 6),
]

OLD_HOURS = 105
SEM3_TOTAL_HOURS = 51
TOTAL_HOURS_AFTER = OLD_HOURS + SEM3_TOTAL_HOURS


# إنشاء ملف إذا لم يكن موجود
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "first_name", "last_name", "username", "uses"])


def update_user_data(user):
    users = {}

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            users[row["user_id"]] = row

    user_id = str(user.id)

    if user_id in users:
        users[user_id]["uses"] = str(int(users[user_id]["uses"]) + 1)
    else:
        users[user_id] = {
            "user_id": user_id,
            "first_name": user.first_name or "",
            "last_name": user.last_name or "",
            "username": user.username or "",
            "uses": "1"
        }

    with open(DATA_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["user_id", "first_name", "last_name", "username", "uses"])
        writer.writeheader()
        writer.writerows(users.values())


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    update_user_data(user)

    keyboard = [[KeyboardButton("حساب المعدل العام و الفصلي")]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

    context.user_data.clear()
    context.user_data["step"] = "start"

    await update.message.reply_text(
        "مرحبا بك 👋\nفي بوت حساب المعدل للقسم الكهربي – السمستر الثالث",
        reply_markup=reply_markup
    )


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != OWNER_ID:
        return

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        reader = list(csv.DictReader(f))

    total_users = len(reader)
    total_uses = sum(int(user["uses"]) for user in reader)

    text = f"📊 الإحصائيات الكاملة:\n\n"
    text += f"👥 عدد المستخدمين الكلي: {total_users}\n"
    text += f"🔁 عدد مرات الاستخدام الكلي: {total_uses}\n\n"
    text += "📋 قائمة المستخدمين:\n\n"

    for u in reader:
        text += (
            f"👤 {u['first_name']} {u['last_name']}\n"
            f"🔹 Username: @{u['username'] if u['username'] else 'لا يوجد'}\n"
            f"🔹 ID: {u['user_id']}\n"
            f"🔹 استعمل البوت: {u['uses']} مرات\n\n"
        )

    await update.message.reply_text(text)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    step = context.user_data.get("step")

    if text == "حساب المعدل العام و الفصلي" and step == "start":
        context.user_data["step"] = "old_gpa"
        await update.message.reply_text("أدخل المعدل العام لأول سمسترين:")
        return

    if step == "old_gpa":
        try:
            old_gpa = float(text)
            context.user_data["old_gpa"] = old_gpa
            context.user_data["current_course"] = 0
            context.user_data["semester_points"] = 0
            context.user_data["step"] = "grades"

            await update.message.reply_text(f"اكتب تصفية مادة:\n{COURSES[0][0]}")
        except:
            await update.message.reply_text("❌ أدخل رقم صحيح.")
        return

    if step == "grades":
        grade = text.upper()
        if grade not in GRADE_POINTS:
            await update.message.reply_text("❌ التقدير غير صحيح.")
            return

        index = context.user_data["current_course"]
        course_name, hours = COURSES[index]

        context.user_data["semester_points"] += GRADE_POINTS[grade] * hours
        context.user_data["current_course"] += 1

        if context.user_data["current_course"] < len(COURSES):
            await update.message.reply_text(
                f"اكتب تصفية مادة:\n{COURSES[context.user_data['current_course']][0]}"
            )
        else:
            semester_points = context.user_data["semester_points"]
            semester_gpa = semester_points / SEM3_TOTAL_HOURS

            old_points = context.user_data["old_gpa"] * OLD_HOURS
            total_points = old_points + semester_points
            new_cgpa = total_points / TOTAL_HOURS_AFTER

            await update.message.reply_text(
                f"📊 النتائج:\n\n"
                f"📈 المعدل العام: {new_cgpa:.2f}\n"
                f"📘 المعدل الفصلي: {semester_gpa:.2f}"
            )

            context.user_data.clear()


app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("stats", stats))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
app.run_polling(drop_pending_updates=True)