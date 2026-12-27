import sqlite3
from datetime import datetime, timedelta, timezone
from config import DATABASE_PATH, IP_RETENTION_DAYS

def connect():
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.execute("""
        CREATE TABLE IF NOT EXISTS verifications (
            discord_id TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            email TEXT,
            email_verified INTEGER DEFAULT 0,
            ip_address TEXT,
            user_agent TEXT,
            verified_at TEXT NOT NULL
        )
        """)
        db.execute("CREATE INDEX IF NOT EXISTS idx_verifications_ip ON verifications(ip_address)")

def record_verification(discord_id, username, email, email_verified, ip_address, user_agent):
    now = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        db.execute("""
        INSERT INTO verifications(discord_id, username, email, email_verified, ip_address, user_agent, verified_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(discord_id) DO UPDATE SET
          username=excluded.username, email=excluded.email,
          email_verified=excluded.email_verified, ip_address=excluded.ip_address,
          user_agent=excluded.user_agent, verified_at=excluded.verified_at
        """, (str(discord_id), username, email, int(bool(email_verified)), ip_address, user_agent, now))
        count = db.execute(
            "SELECT COUNT(*) FROM verifications WHERE ip_address=? AND discord_id<>?",
            (ip_address, str(discord_id))
        ).fetchone()[0] if ip_address else 0
    return count, now

def get_ip_accounts(ip_address):
    with connect() as db:
        return db.execute(
            "SELECT discord_id, username, verified_at FROM verifications WHERE ip_address=? ORDER BY verified_at DESC",
            (ip_address,)
        ).fetchall()

def purge_old_records():
    cutoff = (datetime.now(timezone.utc) - timedelta(days=IP_RETENTION_DAYS)).isoformat()
    with connect() as db:
        db.execute("DELETE FROM verifications WHERE verified_at < ?", (cutoff,))
