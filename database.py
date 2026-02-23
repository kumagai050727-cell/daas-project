import sqlite3
import os
from datetime import datetime

DB_FILE = "daas_market.db"

def get_connection():
    return sqlite3.connect(DB_FILE)

def init_db():
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS market_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            keyword TEXT,
            title TEXT,
            price_jpy INTEGER,
            url TEXT,
            scraped_at DATETIME
        )
    ''')
    # URLを一意にして、同じオークションの重複を防ぐ
    c.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_url ON market_data(url)')
    # キーワード検索を早くするためのインデックス
    c.execute('CREATE INDEX IF NOT EXISTS idx_keyword ON market_data(keyword)')
    conn.commit()
    conn.close()

def save_items(keyword, items):
    """
    スクレイピングしたアイテムリストをDBに保存
    """
    conn = get_connection()
    c = conn.cursor()
    
    now = datetime.now().isoformat()
    saved_count = 0
    
    for item in items:
        try:
            c.execute('''
                INSERT OR IGNORE INTO market_data (keyword, title, price_jpy, url, scraped_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (keyword, item['title'], item['price_jpy'], item['url'], now))
            if c.rowcount > 0:
                saved_count += 1
        except Exception as e:
            print(f"DB Insert Error: {e}")
            
    conn.commit()
    conn.close()
    return saved_count

def get_items_by_keyword(keyword, limit=50):
    """
    指定キーワードの最新データを取得
    """
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    c.execute('''
        SELECT title, price_jpy, url, scraped_at 
        FROM market_data 
        WHERE keyword = ? 
        ORDER BY scraped_at DESC, id DESC
        LIMIT ?
    ''', (keyword, limit))
    
    rows = c.fetchall()
    conn.close()
    
    # 辞書のリストに変換して返す
    return [dict(row) for row in rows]
