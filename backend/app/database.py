import os
import os
import sqlite3
from pathlib import Path

if os.getenv("VERCEL"):
    DB_PATH = Path("/tmp/traceroute.db")
else:
    DB_PATH = Path(__file__).resolve().parent.parent / "traceroute.db"
    
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS logins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            ip_address TEXT NOT NULL,
            city TEXT NOT NULL,
            country TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            asn TEXT NOT NULL,
            user_agent TEXT NOT NULL,
            success INTEGER NOT NULL DEFAULT 1
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ip_cache (
            ip_address TEXT PRIMARY KEY,
            city TEXT NOT NULL,
            country TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            asn TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()
