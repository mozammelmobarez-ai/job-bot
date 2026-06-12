"""
🔍 ماژول اسکنر کار - اسکن کانال‌های تلگرام برای یافتن فرصت‌های شغلی
"""

import asyncio
import re
from typing import List, Dict, Optional
from telegram import Bot
import os
from datetime import datetime

from database import Database


class JobScanner:
    """اسکنر کانال‌های تلگرام برای یافتن آگهی‌های کار"""
    
    def __init__(self):
        self.bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.bot = Bot(token=self.bot_token)
        self.db = Database()
        
        # الگوهای رایج در آگهی‌های کار
        self.job_patterns = [
            r'(?:استخدام|کارابرا|نیازمندی|فرصت\s*شغلی|همکاری)',
            r'(?:برنامه\s*نویس|developer|programmer|engineer)',
            r'(?:کارشناس|متخصص|senior|junior|فول\s*استک)',
        ]
    
    async def fetch_channel_messages(
        self, 
        channel_username: str, 
        limit: int = 100
    ) -> List[Dict]:
        """دریافت پیام‌های اخیر کانال"""
        try:
            chat = await self.bot.get_chat(channel_username)
            messages = await self.bot.get_chat_history(
                chat_id=chat.id,
                limit=limit
            )
            
            results = []
            for msg in messages:
                if msg.text or msg.caption:
                    results.append({
                        'message_id': msg.message_id,
                        'text': msg.text or msg.caption,
                        'date': msg.date.isoformat() if msg.date else None,
                    })
            
            return results
            
        except Exception as e:
            print(f"❌ خطا در دریافت پیام‌های {channel_username}: {e}")
            return []
    
    def match_keywords(self, text: str, keywords: List[str]) -> Dict:
        """بررسی تطابق کلمات کلیدی"""
        text_lower = text.lower()
        
        matched = []
        for keyword in keywords:
            keyword_lower = keyword.lower()
            if keyword_lower in text_lower:
                matched.append(keyword)
        
        # همچنین بررسی الگوهای کاری
        for pattern in self.job_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                matched.append(f"[الگو: {pattern[:20]}...]")
                break
        
        return {
            'matched': matched,
            'score': len(matched),
            'is_job': len(matched) > 0
        }
    
    def extract_job_info(self, text: str) -> Dict:
        """استخراج اطلاعات شغل از متن"""
        info = {
            'title': '',
            'company': '',
            'location': '',
            'salary': '',
            'contact': '',
        }
        
        # استخراج عنوان
        title_patterns = [
            r'(?:استخدام|نیازمندی)\s*(?:به\s*)?(?: یک | یکی از | یک )?([^\n,]{3,50})',
            r'(?:همکاری\s*با)\s*([^\n,]{3,50})',
        ]
        for pattern in title_patterns:
            match = re.search(pattern, text)
            if match:
                info['title'] = match.group(1).strip()
                break
        
        if not info['title']:
            # استفاده از اولین خط به عنوان عنوان
            first_line = text.split('\n')[0][:100]
            info['title'] = first_line
        
        # استخراج شرکت
        company_patterns = [
            r'(?:شرکت|کانون|گروه|سازمان|تیم)\s*:?\s*([^\n,]{2,30})',
            r'(?:در\s*)?(?:شرکت|کانون)\s+([^\n,]{2,30})',
        ]
        for pattern in company_patterns:
            match = re.search(pattern, text)
            if match:
                info['company'] = match.group(1).strip()
                break
        
        # استخراج حقوق
        salary_patterns = [
            r'((?:از|حداقل|بین)\s*[\d۰-۹]+\s*(?:تا|و|-|الی)\s*[\d۰-۹]+)\s*(?:تومان|هزار|میلیون)',
            r'([\d۰-۹]+\s*(?:تومان|هزار|میلیون))',
        ]
        for pattern in salary_patterns:
            match = re.search(pattern, text)
            if match:
                info['salary'] = match.group(1).strip()
                break
        
        # استخراج موقعیت مکانی
        location_patterns = [
            r'((?:تهران|اصفهان|شیراز|مشهد|تبریز|کرج|قم|اهواز|رشت|کیش|شهرستان).{0,20})',
            r'(?:محل\s*کار\s*:?\s*)([^\n]{3,30})',
        ]
        for pattern in location_patterns:
            match = re.search(pattern, text)
            if match:
                info['location'] = match.group(1).strip()
                break
        
        # استخراج اطلاعات تماس
        contact_patterns = [
            r'(?:تماس\s*:?\s*)([^\n]{5,50})',
            r'(?:تلگرام\s*:?\s*)(@[a-zA-Z_0-9]+)',
            r'([a-zA-Z0-9_.]+@[a-zA-Z0-9_.]+\.[a-zA-Z]+)',
            r'(09[\d۰-۹]{9})',
        ]
        for pattern in contact_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                info['contact'] = match.group(1).strip()
                break
        
        return info
    
    async def scan_channels(
        self, 
        channels: List[str], 
        keywords: List[str],
        limit_per_channel: int = 50
    ) -> List[Dict]:
        """اسکن چند کانال و یافتن فرصت‌های شغلی"""
        all_jobs = []
        
        for channel in channels:
            print(f"🔍 اسکن کانال: {channel}")
            
            # دریافت پیام‌ها
            messages = await self.fetch_channel_messages(channel, limit_per_channel)
            
            for msg in messages:
                # بررسی تطابق
                match_result = self.match_keywords(msg['text'], keywords)
                
                if match_result['is_job']:
                    # استخراج اطلاعات
                    job_info = self.extract_job_info(msg['text'])
                    job_info['source'] = f"{channel} (پیام {msg['message_id']})"
                    job_info['date'] = msg['date']
                    job_info['matched_keywords'] = match_result['matched']
                    job_info['full_text'] = msg['text'][:500]  # محدود کردن طول
                    
                    # بررسی تکراری نبودن
                    if not self.db.is_duplicate(job_info['source'], msg['message_id']):
                        all_jobs.append(job_info)
                        self.db.save_job(job_info)
        
        return all_jobs
    
    async def check_for_new_jobs(self, user_id: str):
        """بررسی دوره‌ای برای کاربر"""
        db = Database()
        channels = db.get_user_channels(user_id)
        keywords = db.get_user_keywords(user_id)
        
        if not channels or not keywords:
            return []
        
        return await self.scan_channels(channels, keywords)


# --- Scheduler برای چک دوره‌ای ---

async def periodic_check(application):
    """چک دوره‌ای کانال‌ها"""
    db = Database()
    scanner = JobScanner()
    
    while True:
        try:
            # دریافت همه کاربران فعال
            users = db.get_all_users()
            
            for user in users:
                user_id = user['user_id']
                
                # اسکن کانال‌ها
                jobs = await scanner.check_for_new_jobs(user_id)
                
                # ارسال نتایج
                for job in jobs:
                    try:
                        await application.bot.send_message(
                            chat_id=int(user_id),
                            text=f"""
🎯 شغل جدید یافت شد!

📌 <b>{job['title']}</b>
🏢 شرکت: {job.get('company', 'نامشخص')}
📍 موقعیت: {job.get('location', 'نامشخص')}
💰 حقوق: {job.get('salary', 'توافقی')}

🔗 {job['source']}

🔑 کلمات تطابق: {', '.join(job['matched_keywords'][:5])}
""",
                            parse_mode='HTML'
                        )
                    except Exception as e:
                        print(f"❌ خطا در ارسال پیام به {user_id}: {e}")
            
            # انتظار برای چک بعدی (هر 15 دقیقه)
            await asyncio.sleep(900)
            
        except Exception as e:
            print(f"❌ خطا در periodic_check: {e}")
            await asyncio.sleep(60)