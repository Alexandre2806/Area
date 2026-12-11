from datetime import UTC, datetime, timedelta

import httpx2
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.encryption import TokenDecryptionError
from app.db.subscriptions import Subscription
from app.oauth.providers import PROVIDERS, Provider, redirect_uri

REFRESH_MARGIN = timedelta(seconds=60)


class OAuthError(Exception):
    pass


def request_tokens(provider: Provider, data: dict[str, str]) -> dict:
    body = {**data, "client_id": provider.client_id, "client_secret": provider.client_secret}
    try:
        response = httpx2.post(provider.token_url, data=body, headers={"Accept": "application/json"}, timeout=10)
        response.raise_for_status()
        tokens = response.json()
    except (httpx2.HTTPError, ValueError) as error:
        raise OAuthError(f"{provider.name} token request failed: {type(error).__name__}") from error
    if not isinstance(tokens, dict) or "access_token" not in tokens:
        raise OAuthError(f"{provider.name} token response has no access_token")
    return tokens


def find_subscription(session: Session, user_id: int, service: str) -> Subscription | None:
    query = select(Subscription).where(Subscription.user_id == user_id, Subscription.service == service)
    return session.scalar(query)


def delete_subscription(session: Session, user_id: int, service: str) -> bool:
    query = delete(Subscription).where(Subscription.user_id == user_id, Subscription.service == service)
    deleted = session.execute(query).rowcount
    session.commit()
    return deleted > 0


def save_tokens(session: Session, user_id: int, provider: Provider, tokens: dict) -> Subscription:
    try:
        subscription = find_subscription(session, user_id, provider.name)
    except TokenDecryptionError:
        session.rollback()
        delete_subscription(session, user_id, provider.name)
        subscription = None
    if subscription is None:
        subscription = Subscription(user_id=user_id, service=provider.name)
        session.add(subscription)
    subscription.access_token = tokens["access_token"]
    if tokens.get("refresh_token"):
        subscription.refresh_token = tokens["refresh_token"]
    subscription.expires_at = None
    if tokens.get("expires_in"):
        subscription.expires_at = datetime.now(UTC) + timedelta(seconds=int(tokens["expires_in"]))
    subscription.scopes = tokens.get("scope", " ".join(provider.scopes))
    session.commit()
    return subscription


def exchange_code(session: Session, user_id: int, provider: Provider, code: str) -> Subscription:
    data = {"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri(provider)}
    return save_tokens(session, user_id, provider, request_tokens(provider, data))


def expires_soon(subscription: Subscription) -> bool:
    if subscription.expires_at is None:
        return False
    expires_at = subscription.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at - datetime.now(UTC) < REFRESH_MARGIN


def get_access_token(session: Session, user_id: int, service: str) -> str:
    subscription = find_subscription(session, user_id, service)
    if subscription is None:
        raise OAuthError(f"user {user_id} is not subscribed to {service}")
    if not expires_soon(subscription):
        return subscription.access_token
    if not subscription.refresh_token:
        raise OAuthError(f"{service} token expired and cannot be refreshed")
    provider = PROVIDERS[service]
    data = {"grant_type": "refresh_token", "refresh_token": subscription.refresh_token}
    return save_tokens(session, user_id, provider, request_tokens(provider, data)).access_token
