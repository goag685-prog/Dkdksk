# DC Security

Discord OAuth2 + CAPTCHA verification bot starter.

## Included
- `/setup` posts a verification panel and selects the verified role.
- CAPTCHA before OAuth2 redirect.
- OAuth2 `identify email` scopes; the user sees Discord's authorization screen.
- Records Discord ID, username, email (if Discord returns it), email verified flag,
  IP address, browser User-Agent and timestamp.
- Counts other verified accounts recorded with the same IP.
- Sends administrator audit details to the configured webhook.
- Deletes records older than `IP_RETENTION_DAYS`.

## Important limitations
- A Discord bot cannot read a user's browser login session or extract account details
  from browser cookies. This project uses Discord OAuth2 authorization.
- IP matching is only a risk signal. Shared Wi-Fi, schools, homes, mobile carrier NAT
  and VPNs can produce shared IPs. Do not automatically ban solely on IP match.
- Device data here is limited to the browser User-Agent. It is not a unique hardware ID.
- The app does not bypass Discord protections or collect passwords/cookies.
- Inform users before collecting IP/email/browser data. Configure retention and restrict
  the audit webhook to trusted administrators.
- The included Flask development server is for testing only. Deploy behind HTTPS using
  a production WSGI server/reverse proxy.

## Setup
1. Create a Discord application and bot at https://discord.com/developers/applications
2. Enable the Server Members Intent for the bot if you need member operations.
3. Add the bot to your server with `bot` and `applications.commands` scopes and
   `Manage Roles`, `Send Messages`, `Embed Links` permissions.
4. In OAuth2 settings, add the exact redirect URI, e.g. `https://your-domain/callback`.
5. Copy `.env.example` to `.env` and fill in all values.
6. Ensure the bot's highest role is above the role it will assign.
7. Install dependencies: `pip install -r requirements.txt`
8. Run: `python main.py`
9. In Discord, run `/setup` and select the verified role.

## Important: role assignment configuration
For production, set `GUILD_ID` and `VERIFIED_ROLE_ID` in the environment, or adapt
`/setup` to persist the selected guild and role in a database. The current starter
stores the selected role in process memory; role assignment is completed only when
the guild and role IDs are configured. The panel link uses `DISCORD_REDIRECT_URI`
to infer the verification base URL.

## Production checklist
- Use HTTPS.
- Set a strong `FLASK_SECRET`.
- Keep `.env` out of source control.
- Use a private webhook and rotate it if exposed.
- Add rate limiting and CAPTCHA attempt throttling.
- Configure trusted proxy handling before using a reverse proxy. Do not trust arbitrary
  `X-Forwarded-For` headers.
- Consider encrypting stored email/IP fields at rest.
