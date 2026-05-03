import sqlite3
import datetime

DB_PATH = "memory.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS memories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        content TEXT NOT NULL,
        created_at TEXT NOT NULL
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        content TEXT NOT NULL,
        remind_at TEXT,
        completed INTEGER DEFAULT 0
    )''')
    conn.commit()
    conn.close()

def add_memory(content):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO memories (content, created_at) VALUES (?, ?)",
              (content, datetime.datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_memories():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT content FROM memories ORDER BY created_at DESC LIMIT 10")
    results = [row[0] for row in c.fetchall()]
    conn.close()
    return results

def add_reminder(content):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO reminders (content, remind_at) VALUES (?, ?)",
              (content, datetime.datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_reminders():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT content FROM reminders WHERE completed = 0")
    results = [row[0] for row in c.fetchall()]
    conn.close()
    return results

def complete_reminder(content):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE reminders SET completed = 1 WHERE content = ?", (content,))
    conn.commit()
    conn.close()

init_db()