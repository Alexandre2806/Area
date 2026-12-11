import os

PORT = int(os.getenv("PORT", "8080"))
PUBLIC_URL = os.getenv("PUBLIC_URL", f"http://localhost:{PORT}")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://area:area@localhost:5432/area")
JWT_SECRET = os.getenv("JWT_SECRET", "")
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "15"))
REFRESH_TOKEN_DAYS = int(os.getenv("REFRESH_TOKEN_DAYS", "7"))
CONFIRM_TOKEN_HOURS = int(os.getenv("CONFIRM_TOKEN_HOURS", "24"))
SMTP_HOST = os.getenv("SMTP_HOST", "localhost")
SMTP_PORT = int(os.getenv("SMTP_PORT", "1025"))
MAIL_FROM = os.getenv("MAIL_FROM", "AREA <no-reply@area.local>")
RATE_LIMIT_ATTEMPTS = int(os.getenv("RATE_LIMIT_ATTEMPTS", "5"))
RATE_LIMIT_SECONDS = int(os.getenv("RATE_LIMIT_SECONDS", "60"))
OAUTH_STATE_MINUTES = int(os.getenv("OAUTH_STATE_MINUTES", "10"))
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID", "")
DISCORD_CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET", "")
DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN", "")
HOOKS_ENABLED = os.getenv("HOOKS_ENABLED", "true") == "true"
HOOKS_POLL_SECONDS = int(os.getenv("HOOKS_POLL_SECONDS", "20"))
TIMEZONE = os.getenv("TIMEZONE", "Europe/Paris")
TOKEN_ENCRYPTION_KEY = os.getenv("TOKEN_ENCRYPTION_KEY", "")
OAUTH_RETURN_ORIGINS = (
    os.getenv("OAUTH_RETURN_ORIGINS") or "http://localhost:8081,http://localhost:5173,area://oauth"
).split(",")
