"""
🗄️ دیتابیس - ذخیره‌سازی داده‌ها
"""

import sqlite3
import json
from typing import List, Dict, Optional


class Database:
    def __init__(self, db_path: str = "job_finder.db"):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Users table
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                keywords TEXT DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Channels table
        c.execute("""
            CREATE TABLE IF NOT EXISTS user_channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                channel_username TEXT,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, channel_username)
            )
        """)
        
        # Found jobs table
        c.execute("""
            CREATE TABLE IF NOT EXISTS found_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT,
                message_id TEXT,
                title TEXT,
                company TEXT,
                location TEXT,
                salary TEXT,
                full_text TEXT,
                keywords TEXT,
                found_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(source, message_id)
            )
        """)
        
        # Settings table
        c.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                user_id TEXT,
                key TEXT,
                value TEXT,
                PRIMARY KEY(user_id, key)
            )
        """)
        
        conn.commit()
        conn.close()
    
    # Keywords
    def set_user_keywords(self, user_id: str, keywords: List[str]):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("""
            INSERT OR REPLACE INTO users (user_id, keywords)
            VALUES (?, ?)
        """, (user_id, json.dumps(keywords, ensure_ascii=False)))
        conn.commit()
        conn.close()
    
    def get_user_keywords(self, user_id: str) -> List[str]:
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("SELECT keywords FROM users WHERE user_id = ?", (user_id,))
        row = c.fetchone()
        conn.close()
        return json.loads(row[0]) if row and row[0] else []
    
    # Channels
    def add_channel(self, user_id: str, channel: str) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            c.execute("INSERT INTO user_channels (user_id, channel_username) VALUES (?, ?)", (user_id, channel))
            conn.commit()
            conn.close()
            return True
        except:
            return False
    
    def remove_channel(self, user_id: str, channel: str):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("DELETE FROM user_channels WHERE user_id=? AND channel_username=?", (user_id, channel))
        conn.commit()
        conn.close()
    
    def get_user_channels(self, user_id: str) -> List[str]:
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("SELECT channel_username FROM user_channels WHERE user_id = ?", (user_id,))
        rows = c.fetchall()
        conn.close()
        return [r[0] for r in rows]
    
    # Settings
    def set_setting(self, user_id: str, key: str, value):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("""
            INSERT OR REPLACE INTO settings (user_id, key, value)
            VALUES (?, ?, ?)
        """, (user_id, key, str(value)))
        conn.commit()
        conn.close()
    
    def get_setting(self, user_id: str, key: str, default=None):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("SELECT value FROM settings WHERE user_id=? AND key=?", (user_id, key))
        row = c.fetchone()
        conn.close()
        return row[0] if row else default
    
    # Jobs
    def save_job(self, job: Dict):
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            c.execute("""
                INSERT OR IGNORE INTO found_jobs (source, message_id, title, company, location, salary, full_text, keywords)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                job.get('source', ''),
                job.get('message_id', ''),
                job.get('title', ''),
                job.get('company', ''),
                job.get('location', ''),
                job.get('salary', ''),
                job.get('full_text', ''),
                json.dumps(job.get('matched_keywords', []), ensure_ascii=False)
            ))
            conn.commit()
            conn.close()
        except: pass
    
    def is_duplicate(self, source: str, message_id: str) -> bool:
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM found_jobs WHERE source=? AND message_id=?", (source, str(message_id)))
        count = c.fetchone()[0]
        conn.close()
        return count > 0
    
    # Users
    def get_all_users(self) -> List[Dict]:
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("SELECT user_id FROM users")
        rows = c.fetchall()
        conn.close()
        return [{'user_id': r[0]} for r in rows]