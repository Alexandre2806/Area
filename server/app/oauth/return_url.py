from urllib.parse import urlencode, urlparse

from app import settings


def is_allowed(return_to: str) -> bool:
    parsed = urlparse(return_to)
    if not parsed.scheme or not parsed.netloc or parsed.fragment:
        return False
    return f"{parsed.scheme}://{parsed.netloc}" in settings.OAUTH_RETURN_ORIGINS


def with_result(return_to: str, result: dict[str, str]) -> str:
    separator = "&" if urlparse(return_to).query else "?"
    return f"{return_to}{separator}{urlencode(result)}"
