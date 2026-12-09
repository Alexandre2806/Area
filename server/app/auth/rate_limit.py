import math
import time

from app import settings

ATTEMPTS: dict[str, list[float]] = {}


def hit(key: str) -> int:
    now = time.monotonic()
    oldest_allowed = now - settings.RATE_LIMIT_SECONDS
    for known_key in list(ATTEMPTS):
        ATTEMPTS[known_key] = [moment for moment in ATTEMPTS[known_key] if moment > oldest_allowed]
        if not ATTEMPTS[known_key]:
            del ATTEMPTS[known_key]
    attempts = ATTEMPTS.setdefault(key, [])
    if len(attempts) >= settings.RATE_LIMIT_ATTEMPTS:
        return math.ceil(attempts[0] - oldest_allowed)
    attempts.append(now)
    return 0
