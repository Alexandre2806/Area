import logging
from datetime import datetime
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.current_user import get_current_user
from app.db.models import Subscription, User
from app.db.session import get_session
from app.oauth.providers import PROVIDERS, Provider, redirect_uri
from app.oauth.state import create_state, use_state
from app.oauth.tokens import OAuthError, delete_subscription, exchange_code

router = APIRouter(prefix="/oauth", tags=["oauth"])
logger = logging.getLogger("area.oauth")

NOT_AUTHENTICATED = {401: {"description": "Not authenticated"}}
SERVICE_NOT_FOUND = {404: {"description": "Unknown service"}}


class AuthorizeResponse(BaseModel):
    url: str


class SubscriptionInfo(BaseModel):
    service: str
    scopes: str
    expires_at: datetime | None


class ConnectedResponse(BaseModel):
    service: str
    status: str


def get_provider(service: str) -> Provider:
    provider = PROVIDERS.get(service)
    if provider is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="service_not_found")
    if not provider.client_id or not provider.client_secret:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="service_not_configured")
    return provider


@router.get("/subscriptions", responses=NOT_AUTHENTICATED)
def list_subscriptions(
    user: User = Depends(get_current_user), session: Session = Depends(get_session)
) -> list[SubscriptionInfo]:
    query = (
        select(Subscription.service, Subscription.scopes, Subscription.expires_at)
        .where(Subscription.user_id == user.id)
        .order_by(Subscription.service)
    )
    return [
        SubscriptionInfo(service=row.service, scopes=row.scopes, expires_at=row.expires_at)
        for row in session.execute(query)
    ]


@router.get(
    "/{service}/authorize",
    responses={**NOT_AUTHENTICATED, **SERVICE_NOT_FOUND, 503: {"description": "Service not configured"}},
)
def authorize(service: str, user: User = Depends(get_current_user)) -> AuthorizeResponse:
    provider = get_provider(service)
    params = {
        "client_id": provider.client_id,
        "redirect_uri": redirect_uri(provider),
        "response_type": "code",
        "scope": " ".join(provider.scopes),
        "state": create_state(user.id, provider.name),
        **provider.extra_params,
    }
    return AuthorizeResponse(url=f"{provider.authorize_url}?{urlencode(params)}")


@router.get(
    "/{service}/callback",
    responses={
        400: {"description": "Access denied or invalid state"},
        **SERVICE_NOT_FOUND,
        502: {"description": "The service refused the code"},
    },
)
def callback(
    service: str,
    state: str = "",
    code: str = "",
    error: str = "",
    session: Session = Depends(get_session),
) -> ConnectedResponse:
    provider = get_provider(service)
    user_id = use_state(session, state, provider.name)
    if user_id is None or session.get(User, user_id) is None:
        logger.warning("oauth callback refused service=%s reason=invalid_state", service)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="invalid_oauth_state")
    if error or not code:
        logger.info("oauth denied service=%s user=%s", service, user_id)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="oauth_denied")
    try:
        exchange_code(session, user_id, provider, code)
    except OAuthError as failure:
        logger.error("oauth exchange failed service=%s user=%s: %s", service, user_id, failure)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail="oauth_exchange_failed")
    logger.info("oauth connected service=%s user=%s", service, user_id)
    return ConnectedResponse(service=service, status="connected")


@router.delete(
    "/{service}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**NOT_AUTHENTICATED, 404: {"description": "Not subscribed to this service"}},
)
def unsubscribe(
    service: str, user: User = Depends(get_current_user), session: Session = Depends(get_session)
) -> Response:
    if not delete_subscription(session, user.id, service):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="subscription_not_found")
    logger.info("oauth unsubscribed service=%s user=%s", service, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
