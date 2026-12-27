import secrets
import string
import requests
from flask import Flask, request, session, redirect, url_for, render_template, abort
import discord
from discord import app_commands
from discord.ext import commands
from config import CLIENT_ID, CLIENT_SECRET, REDIRECT_URI, FLASK_SECRET, LOG_WEBHOOK_URL
from database import init_db, record_verification, get_ip_accounts, purge_old_records
from utils import send_log

OAUTH_AUTHORIZE = "https://discord.com/oauth2/authorize"
OAUTH_TOKEN = "https://discord.com/api/oauth2/token"
API_ME = "https://discord.com/api/users/@me"

def create_app(bot: commands.Bot):
    app = Flask(__name__, template_folder="templates")
    app.secret_key = FLASK_SECRET
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=REDIRECT_URI.startswith("https://"),
    )
    init_db()

    @bot.tree.command(name="setup", description="현재 채널에 인증 패널을 게시합니다.")
    @app_commands.describe(role="인증 성공 시 지급할 역할")
    async def setup(interaction: discord.Interaction, role: discord.Role):
        if not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("서버 관리 권한이 필요합니다.", ephemeral=True)
            return
        view_url = f"{REDIRECT_URI.rsplit('/callback', 1)[0]}/verify"
        embed = __import__("discord").Embed(
            title="🛡️ DC Security 인증",
            description=(
                "서버 입장을 위해 Discord OAuth2 계정 확인과 캡차 인증을 완료해주세요.\\n\\n"
                f"[인증 페이지 열기]({view_url})\\n\\n"
                "인증 과정에서 계정 ID·이메일(Discord가 제공하는 경우)·접속 IP·브라우저 정보가 "
                "중복 가입 방지 및 보안 로그 목적으로 처리될 수 있습니다. 계속하면 이에 동의하는 것으로 간주됩니다."
            ),
            color=0x5865F2,
        )
        await interaction.response.send_message(embed=embed)
        # The role ID is held in memory for this running process.
        app.config["VERIFIED_ROLE_ID"] = role.id
        app.config["GUILD_ID"] = interaction.guild_id

    @app.get("/")
    def home():
        return redirect(url_for("verify"))

    @app.get("/verify")
    def verify():
        a, b = secrets.randbelow(8) + 2, secrets.randbelow(8) + 2
        session["captcha_answer"] = str(a + b)
        session["oauth_state"] = secrets.token_urlsafe(24)
        return render_template("verify.html", question=f"{a} + {b} = ?", state=session["oauth_state"])

    @app.post("/start")
    def start():
        if request.form.get("consent") != "yes":
            abort(400, "보안 정보 처리 안내를 확인하고 동의해야 인증을 진행할 수 있습니다.")
        if request.form.get("captcha", "").strip() != session.get("captcha_answer"):
            send_log("캡차 실패", "사용자가 캡차 답안을 올바르게 입력하지 못했습니다.", 0xED4245)
            return "캡차가 틀렸습니다. 인증 페이지를 새로고침하고 다시 시도하세요.", 400
        state = session.get("oauth_state")
        if not state:
            abort(400, "인증 세션이 만료되었습니다. 다시 시작해주세요.")
        params = {
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "scope": "identify email",
            "state": state,
            "prompt": "consent",
        }
        return redirect(requests.Request("GET", OAUTH_AUTHORIZE, params=params).prepare().url)

    @app.get("/callback")
    def callback():
        if not secrets.compare_digest(request.args.get("state", ""), session.get("oauth_state", "")):
            abort(400, "OAuth state 검증에 실패했습니다.")
        code = request.args.get("code")
        if not code:
            abort(400, "Discord 인증이 취소되었거나 실패했습니다.")
        token_response = requests.post(OAUTH_TOKEN, data={
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
        }, headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=15)
        token_response.raise_for_status()
        access_token = token_response.json()["access_token"]
        user_response = requests.get(API_ME, headers={"Authorization": f"Bearer {access_token}"}, timeout=15)
        user_response.raise_for_status()
        user = user_response.json()

        # Do not retain or log the OAuth access token.
        ip = request.remote_addr or "unknown"
        # If deployed behind a trusted reverse proxy, configure that proxy securely.
        # Do not blindly trust X-Forwarded-For from arbitrary clients.
        ua = request.headers.get("User-Agent", "unknown")[:300]
        email = user.get("email")
        email_verified = bool(user.get("verified", False))
        dup_count, timestamp = record_verification(
            user["id"], user.get("username", "unknown"), email, email_verified, ip, ua
        )
        role_id = app.config.get("VERIFIED_ROLE_ID")
        guild_id = app.config.get("GUILD_ID")
        result = "인증 완료. 이 창을 닫아도 됩니다."

        if role_id and guild_id:
            guild = bot.get_guild(int(guild_id))
            if guild:
                async def assign_role():
                    member = guild.get_member(int(user["id"]))
                    if member is None:
                        member = await guild.fetch_member(int(user["id"]))
                    role = guild.get_role(int(role_id))
                    if role is None:
                        raise RuntimeError("Configured verified role no longer exists")
                    await member.add_roles(role, reason="DC Security OAuth2 verification")

                future = __import__("asyncio").run_coroutine_threadsafe(assign_role(), bot.loop)
                try:
                    future.result(timeout=10)
                except Exception as exc:
                    print(f"Role assignment failed: {exc}")

        risk = "HIGH" if dup_count >= 2 else ("MEDIUM" if dup_count == 1 else "LOW")
        send_log(
            "🛡️ 인증 완료",
            f"**사용자:** {user.get('username')}\\n**Discord ID:** `{user['id']}`\\n"
            f"**이메일:** `{email or 'Discord에서 제공되지 않음'}`\\n"
            f"**이메일 인증:** {'예' if email_verified else '아니오'}\\n"
            f"**접속 IP:** `{ip}`\\n**동일 IP의 기존 계정 수:** `{dup_count}`\\n"
            f"**위험도:** `{risk}`\\n**인증 시간:** `{timestamp}`",
            0x57F287 if risk == "LOW" else 0xFEE75C,
            fields=[{"name": "브라우저 정보", "value": f"```{ua}```", "inline": False}],
        )
        purge_old_records()
        session.clear()
        return result

    return app
