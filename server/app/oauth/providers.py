from dataclasses import dataclass

from app import settings


@dataclass(frozen=True)
class Provider:
    name: str
    authorize_url: str
    token_url: str
    scopes: tuple[str, ...]
    client_id: str
    client_secret: str
    extra_params: dict[str, str]


PROVIDERS = {
    "google": Provider(
        name="google",
        authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
        token_url="https://oauth2.googleapis.com/token",
        scopes=("https://www.googleapis.com/auth/gmail.send",),
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        extra_params={"access_type": "offline", "prompt": "consent"},
    ),
    "discord": Provider(
        name="discord",
        authorize_url="https://discord.com/oauth2/authorize",
        token_url="https://discord.com/api/oauth2/token",
        scopes=("identify", "guilds", "bot"),
        client_id=settings.DISCORD_CLIENT_ID,
        client_secret=settings.DISCORD_CLIENT_SECRET,
        extra_params={"permissions": "3072"},
    ),
}


def redirect_uri(provider: Provider) -> str:
    return f"{settings.PUBLIC_URL}/oauth/{provider.name}/callback"
