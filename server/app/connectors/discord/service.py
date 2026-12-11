import re

import httpx2

from app import settings
from app.connectors.base import Context, Param, Reaction, Service
from app.db.session import SessionLocal
from app.oauth.tokens import get_access_token

OAUTH_ACCOUNT = "discord"
API_URL = "https://discord.com/api/v10"
CHANNEL_ID_PATTERN = re.compile(r"^\d{1,20}$")
MAX_LENGTH = 2000
ADMINISTRATOR = 0x8
MANAGE_GUILD = 0x20


def call(method: str, path: str, authorization: str, body: dict | None = None) -> dict | list:
    response = httpx2.request(
        method, f"{API_URL}{path}", json=body, headers={"Authorization": authorization}, timeout=10
    )
    if response.status_code >= 400:
        raise RuntimeError(f"Discord answered {response.status_code}")
    return response.json()


def bot_authorization() -> str:
    if not settings.DISCORD_BOT_TOKEN:
        raise RuntimeError("Discord bot is not configured")
    return f"Bot {settings.DISCORD_BOT_TOKEN}"


def can_manage(guild: dict) -> bool:
    if guild.get("owner"):
        return True
    permissions = int(guild.get("permissions", "0"))
    return permissions & (ADMINISTRATOR | MANAGE_GUILD) != 0


def managed_guild_ids(user_token: str) -> set[str]:
    guilds = call("GET", "/users/@me/guilds", f"Bearer {user_token}")
    guild_ids = set()
    for guild in guilds:
        if can_manage(guild):
            guild_ids.add(guild["id"])
    return guild_ids


class SendMessage(Reaction):
    name = "send_message"
    description = "Envoie un message dans un salon avec le bot AREA"
    params = (
        Param("channel_id", "string", "Identifiant du salon Discord"),
        Param("message", "string", "Texte du message"),
    )

    def execute(self, values: dict, context: Context) -> None:
        channel_id = values["channel_id"].strip()
        message = values["message"]
        if not CHANNEL_ID_PATTERN.match(channel_id):
            raise ValueError(f"invalid channel id: {channel_id}")
        if not message.strip():
            raise ValueError("message is empty")
        if len(message) > MAX_LENGTH:
            raise ValueError(f"message is longer than {MAX_LENGTH} characters")

        with SessionLocal() as session:
            user_token = get_access_token(session, context.user_id, OAUTH_ACCOUNT)
        bot = bot_authorization()
        channel = call("GET", f"/channels/{channel_id}", bot)
        if channel.get("guild_id") not in managed_guild_ids(user_token):
            raise PermissionError("channel is not in a Discord server you manage")
        call("POST", f"/channels/{channel_id}/messages", bot, {"content": message, "allowed_mentions": {"parse": []}})


service = Service(name="discord", description="Discord", oauth=OAUTH_ACCOUNT, reactions=(SendMessage(),))
