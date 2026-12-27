import asyncio
import threading
from discord.ext import commands
from config import TOKEN, WEB_HOST, WEB_PORT
from web_app import create_app

intents = __import__("discord").Intents.default()
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} ({bot.user.id})")
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash command(s)")
    except Exception as exc:
        print(f"Slash sync failed: {exc}")

async def main():
    app = create_app(bot)
    thread = threading.Thread(
        target=lambda: app.run(host=WEB_HOST, port=WEB_PORT, threaded=True, use_reloader=False),
        daemon=True,
    )
    thread.start()
    async with bot:
        await bot.start(TOKEN)

if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("DISCORD_BOT_TOKEN is missing in .env")
    asyncio.run(main())
