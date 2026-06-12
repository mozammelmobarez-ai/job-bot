#!/usr/bin/env python3
"""
🚀 ربات جستجوی کار - نسخه دکمه‌ای کامل و تست شده
"""

import os
import asyncio
import logging

os.environ['TELEGRAM_BOT_TOKEN'] = '8025706175:AAHNqM-dW5ZVLpzXVkc0LA1ovqVTumcnddU'
os.environ['ADMIN_TELEGRAM_ID'] = '6652125992'

import nest_asyncio
nest_asyncio.apply()

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, 
    MessageHandler, ContextTypes, filters
)
from database import Database
from job_scanner import JobScanner

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.environ['TELEGRAM_BOT_TOKEN']

# =====================================================
#              کیبوردها
# =====================================================

def get_main_keyboard():
    return ReplyKeyboardMarkup([
        ["🔍 اسکن فوری", "📋 کانال‌ها"],
        ["🔑 کلمات کلیدی", "⏰ زمان‌بندی"],
        ["➕ کانال جدید", "➕ شغل جدید"],
        ["⚙️ تنظیمات", "📊 وضعیت"]
    ], resize_keyboard=True)


def get_keywords_keyboard(keywords: list):
    buttons = []
    if keywords:
        for kw in keywords[:8]:
            buttons.append([InlineKeyboardButton(f"🗑️ {kw}", callback_data=f"del_kw_{kw}")])
    buttons.append([InlineKeyboardButton("➕ کلمه جدید", callback_data="add_kw")])
    buttons.append([InlineKeyboardButton("🧹 پاکسازی همه", callback_data="clear_kw")])
    buttons.append([InlineKeyboardButton("🔙 منوی اصلی", callback_data="main_menu")])
    return InlineKeyboardMarkup(buttons)


def get_channels_keyboard(channels: list):
    buttons = []
    for ch in channels[:8]:
        buttons.append([InlineKeyboardButton(f"❌ {ch}", callback_data=f"del_ch_{ch}")])
    buttons.append([InlineKeyboardButton("➕ کانال جدید", callback_data="add_ch")])
    buttons.append([InlineKeyboardButton("🔙 منوی اصلی", callback_data="main_menu")])
    return InlineKeyboardMarkup(buttons)


def get_time_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🕐 5 دقیقه", callback_data="t_5")],
        [InlineKeyboardButton("🕐 15 دقیقه", callback_data="t_15")],
        [InlineKeyboardButton("🕐 30 دقیقه", callback_data="t_30")],
        [InlineKeyboardButton("🕐 1 ساعت", callback_data="t_60")],
        [InlineKeyboardButton("🕐 3 ساعت", callback_data="t_180")],
        [InlineKeyboardButton("🕐 12 ساعت", callback_data="t_720")],
        [InlineKeyboardButton("🕐 هر روز", callback_data="t_1440")],
        [InlineKeyboardButton("🔙 منوی اصلی", callback_data="main_menu")]
    ])


def get_settings_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⏰ فاصله اسکن", callback_data="set_time")],
        [InlineKeyboardButton("🔕 حالت سکوت", callback_data="set_quiet")],
        [InlineKeyboardButton("🔙 منوی اصلی", callback_data="main_menu")]
    ])


# =====================================================
#                Commands
# =====================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """شروع - ارسال دکمه‌ها"""
    db = Database()
    uid = str(update.effective_user.id)
    if not db.get_user_keywords(uid):
        db.set_user_keywords(uid, [])
    
    await update.message.reply_text(
        "🤖 <b>ربات جستجوی کار</b>\n\n"
        "به ربات خوش آمدید!\n"
        "👇 از دکمه‌های زیر استفاده کنید:",
        parse_mode='HTML',
        reply_markup=get_main_keyboard()
    )


async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """منوی اصلی"""
    await update.message.reply_text("🏠 منوی اصلی:", reply_markup=get_main_keyboard())


# =====================================================
#                Reply Buttons Handler
# =====================================================

async def handle_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """پردازش دکمه‌های ریپلای"""
    text = update.message.text
    db = Database()
    uid = str(update.effective_user.id)
    
    logger.info(f"User pressed: {text}")
    
    # اسکن فوری
    if text == "🔍 اسکن فوری":
        await update.message.reply_text("🔍 در حال اسکن کانال‌ها... ⏳")
        
        channels = db.get_user_channels(uid)
        keywords = db.get_user_keywords(uid)
        
        if not channels:
            await update.message.reply_text("❌ کانالی اضافه نکردید!\n➕ از «کانال جدید» استفاده کنید", reply_markup=get_main_keyboard())
            return
        
        if not keywords:
            await update.message.reply_text("❌ کلمه‌ای تنظیم نکردید!\n🔑 از «کلمات کلیدی» استفاده کنید", reply_markup=get_main_keyboard())
            return
        
        scanner = JobScanner()
        jobs = await scanner.scan_channels(channels, keywords)
        
        if jobs:
            await update.message.reply_text(f"🎉 <b>{len(jobs)} فرصت شغلی یافت شد!</b>", parse_mode='HTML')
            for job in jobs[:10]:
                keywords_str = ', '.join(job.get('matched_keywords', [])[:3])
                msg = f"🏢 <b>{job['title']}</b>\n🏢 {job.get('company', 'نامشخص')}\n📍 {job.get('location', 'نامشخص')}\n🔗 {job['source']}\n🔑 {keywords_str}"
                await update.message.reply_text(msg, parse_mode='HTML')
        else:
            await update.message.reply_text("🔍 کاری یافت نشد!\n⏰下次 اسکن خودکار به زودی", reply_markup=get_main_keyboard())
    
    # کانال‌ها
    elif text == "📋 کانال‌ها":
        channels = db.get_user_channels(uid)
        if channels:
            text = f"📺 <b>کانال‌های شما ({len(channels)})</b>\n\nبرای حذف کانال، روی آن بزنید:"
        else:
            text = "❌ هنوز کانالی اضافه نکردید!"
        await update.message.reply_text(text, parse_mode='HTML', reply_markup=get_channels_keyboard(channels))
    
    # کلمات کلیدی
    elif text == "🔑 کلمات کلیدی":
        keywords = db.get_user_keywords(uid)
        if keywords:
            text = f"🔑 <b>کلمات کلیدی شما ({len(keywords)})</b>\n\n"
            text += '\n'.join([f"• {k}" for k in keywords])
            text += "\n\n🗑️ برای حذف، روی کلمه بزنید:"
        else:
            text = "❌ هنوز کلمه‌ای تنظیم نکردید!\n\n➕ یکی اضافه کنید:"
        await update.message.reply_text(text, parse_mode='HTML', reply_markup=get_keywords_keyboard(keywords))
    
    # زمان‌بندی
    elif text == "⏰ زمان‌بندی":
        interval = int(db.get_setting(uid, 'interval', 15) or 15)
        text = f"⏰ <b>فاصله اسکن خودکار</b>\n\nفاصله فعلی: <b>{interval} دقیقه</b>\n\n⏱️ انتخاب کنید:"
        await update.message.reply_text(text, parse_mode='HTML', reply_markup=get_time_keyboard())
    
    # کانال جدید
    elif text == "➕ کانال جدید":
        context.user_data['waiting_for'] = 'channel'
        await update.message.reply_text(
            "📢 <b>اضافه کردن کانال</b>\n\n"
            "یوزرنیم کانال را بفرستید:\n"
            "مثال: @job_iran",
            parse_mode='HTML', reply_markup=get_main_keyboard()
        )
    
    # شغل جدید
    elif text == "➕ شغل جدید":
        context.user_data['waiting_for'] = 'keyword'
        await update.message.reply_text(
            "🏢 <b>اضافه کردن کلمه کلیدی</b>\n\n"
            "عنوان شغل مورد نظر را بنویسید:\n"
            "مثال: برنامه‌نویس پایتون",
            parse_mode='HTML', reply_markup=get_main_keyboard()
        )
    
    # تنظیمات
    elif text == "⚙️ تنظیمات":
        await update.message.reply_text("⚙️ <b>تنظیمات</b>", parse_mode='HTML', reply_markup=get_settings_keyboard())
    
    # وضعیت
    elif text == "📊 وضعیت":
        channels = db.get_user_channels(uid)
        keywords = db.get_user_keywords(uid)
        interval = int(db.get_setting(uid, 'interval', 15) or 15)
        
        text = f"""
📊 <b>وضعیت ربات شما</b>

📢 کانال‌ها: <b>{len(channels)}</b>
🔑 کلمات کلیدی: <b>{len(keywords)}</b>
⏰ فاصله اسکن: <b>{interval} دقیقه</b>
✅ وضعیت: <b>فعال</b>
"""
        await update.message.reply_text(text.strip(), parse_mode='HTML', reply_markup=get_main_keyboard())
    
    # ورودی متنی - کانال
    elif context.user_data.get('waiting_for') == 'channel':
        ch = text.strip()
        if not ch.startswith('@'):
            ch = '@' + ch
        
        if db.add_channel(uid, ch):
            await update.message.reply_text(f"✅ کانال {ch} اضافه شد!", reply_markup=get_main_keyboard())
        else:
            await update.message.reply_text(f"ℹ️ {ch} قبلاً اضافه شده!", reply_markup=get_main_keyboard())
        context.user_data.pop('waiting_for', None)
    
    # ورودی متنی - کلمه
    elif context.user_data.get('waiting_for') == 'keyword':
        keywords = db.get_user_keywords(uid)
        keywords.append(text.strip())
        db.set_user_keywords(uid, keywords)
        await update.message.reply_text(f"✅ «{text}» اضافه شد!\n🔑 تعداد: {len(keywords)}", reply_markup=get_main_keyboard())
        context.user_data.pop('waiting_for', None)
    
    # ناشناخته
    else:
        await update.message.reply_text("❓ از دکمه‌ها استفاده کنید!", reply_markup=get_main_keyboard())


# =====================================================
#                Callback Handler
# =====================================================

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """پردازش دکمه‌های اینلاین"""
    query = update.callback_query
    await query.answer()
    
    db = Database()
    uid = str(query.from_user.id)
    data = query.data
    
    logger.info(f"Callback: {data}")
    
    # منوی اصلی
    if data == "main_menu":
        await query.message.edit_text("🏠 منوی اصلی:", reply_markup=get_main_keyboard())
        return
    
    # کلمات کلیدی - افزودن
    if data == "add_kw":
        context.user_data['waiting_for'] = 'keyword'
        await query.message.edit_text(
            "🏢 کلمه جدید را بنویسید:",
            reply_markup=get_main_keyboard()
        )
        return
    
    # کلمات کلیدی - حذف
    if data.startswith("del_kw_"):
        kw = data[7:]
        keywords = db.get_user_keywords(uid)
        if kw in keywords:
            keywords.remove(kw)
            db.set_user_keywords(uid, keywords)
        await query.message.edit_text(f"✅ «{kw}» حذف شد!", reply_markup=get_keywords_keyboard(keywords))
        return
    
    # کلمات کلیدی - پاکسازی
    if data == "clear_kw":
        db.set_user_keywords(uid, [])
        await query.message.edit_text("✅ همه کلمات حذف شدند!", reply_markup=get_keywords_keyboard([]))
        return
    
    # کانال - افزودن
    if data == "add_ch":
        context.user_data['waiting_for'] = 'channel'
        await query.message.edit_text(
            "📢 یوزرنیم کانال را بفرستید:",
            reply_markup=get_main_keyboard()
        )
        return
    
    # کانال - حذف
    if data.startswith("del_ch_"):
        ch = data[7:]
        db.remove_channel(uid, ch)
        channels = db.get_user_channels(uid)
        if channels:
            text = f"✅ {ch} حذف شد!\n\n📺 کانال‌های باقی ({len(channels)}):"
        else:
            text = "✅ حذف شد!\n\n❌ کانالی باقی نماند!"
        await query.message.edit_text(text, reply_markup=get_channels_keyboard(channels))
        return
    
    # زمان‌بندی
    if data == "set_time":
        interval = int(db.get_setting(uid, 'interval', 15) or 15)
        await query.message.edit_text(f"⏰ فاصله فعلی: {interval} دقیقه\n\nانتخاب کنید:", reply_markup=get_time_keyboard())
        return
    
    if data.startswith("t_"):
        minutes = int(data[2:])
        db.set_setting(uid, 'interval', minutes)
        
        if minutes >= 1440:
            txt = f"✅ اسکن هر <b>روز</b>"
        elif minutes >= 60:
            txt = f"✅ اسکن هر <b>{minutes//60} ساعت</b>"
        else:
            txt = f"✅ اسکن هر <b>{minutes} دقیقه</b>"
        
        await query.message.edit_text(txt, parse_mode='HTML', reply_markup=get_time_keyboard())
        return
    
    # تنظیمات - سکوت
    if data == "set_quiet":
        current = db.get_setting(uid, 'quiet', 'off')
        new_val = 'on' if current == 'off' else 'off'
        db.set_setting(uid, 'quiet', new_val)
        status = "🔕 فعال" if new_val == 'on' else "🔔 غیرفعال"
        await query.message.edit_text(f"✅ حالت سکوت: {status}", reply_markup=get_settings_keyboard())
        return


# =====================================================
#              Periodic Checker
# =====================================================

async def periodic_check(app):
    """چک دوره‌ای هر 15 دقیقه"""
    db = Database()
    scanner = JobScanner()
    
    while True:
        try:
            for user in db.get_all_users():
                uid = user['user_id']
                channels = db.get_user_channels(uid)
                keywords = db.get_user_keywords(uid)
                
                if not channels or not keywords:
                    continue
                
                jobs = await scanner.scan_channels(channels, keywords)
                
                for job in jobs:
                    kw_str = ', '.join(job.get('matched_keywords', [])[:5])
                    msg = f"🔔 <b>شغل جدید!</b>\n\n🏢 <b>{job['title']}</b>\n🏢 {job.get('company','')}\n📍 {job.get('location','')}\n🔗 {job['source']}\n🔑 {kw_str}"
                    try:
                        await app.bot.send_message(int(uid), msg.strip(), parse_mode='HTML')
                        await asyncio.sleep(1)
                    except Exception as e:
                        logger.error(f"خطا: {e}")
            
            await asyncio.sleep(900)
        except Exception as e:
            logger.error(f"Checker error: {e}")
            await asyncio.sleep(60)


# =====================================================
#                    Main
# =====================================================

async def post_init(app):
    app.create_task(periodic_check(app))
    logger.info("✅ Bot ready!")


async def main():
    app = (
        Application.builder()
        .token(TOKEN)
        .post_init(post_init)
        .build()
    )
    
    # Handlers - ORDER MATTERS!
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_reply))
    
    print("🤖 Bot is running...")
    await app.run_polling(allowed_updates=True)


if __name__ == '__main__':
    asyncio.run(main())