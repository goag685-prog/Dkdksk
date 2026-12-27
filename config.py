import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_BOT_TOKEN", "")
CLIENT_ID = os.getenv("DISCORD_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET", "")
REDIRECT_URI = os.getenv("DISCORD_REDIRECT_URI", "https://dkdksk.onrender.com/callback")
FLASK_SECRET = os.getenv("FLASK_SECRET", "CHANGE-ME-TO-A-LONG-RANDOM-SECRET")
LOG_WEBHOOK_URL = os.getenv("LOG_WEBHOOK_URL", "")
WEB_HOST = "0.0.0.0"
WEB_PORT = int(os.environ.get("SERVER_PORT", 5000))
DATABASE_PATH = os.getenv("DATABASE_PATH", "security.db")
IP_RETENTION_DAYS = int(os.getenv("IP_RETENTION_DAYS", "30"))
