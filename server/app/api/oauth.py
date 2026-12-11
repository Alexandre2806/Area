import logging
from datetime import datetime
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.current_user import get_current_user
from app.db.models import Subscription, User
from app.db.session import get_session
from app.oauth.providers import PROVIDERS, Provider, redirect_uri
from app.oauth.return_url import is_allowed, with_result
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
    responses={
        400: {"description": "return_to is not an allowed client address"},
        **NOT_AUTHENTICATED,
        **SERVICE_NOT_FOUND,
        503: {"description": "Service not configured"},
    },
)
def authorize(service: str, return_to: str = "", user: User = Depends(get_current_user)) -> AuthorizeResponse:
    provider = get_provider(service)
    if return_to and not is_allowed(return_to):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="invalid_return_to")
    params = {
        "client_id": provider.client_id,
        "redirect_uri": redirect_uri(provider),
        "response_type": "code",
        "scope": " ".join(provider.scopes),
        "state": create_state(user.id, provider.name, return_to),
        **provider.extra_params,
    }
    return AuthorizeResponse(url=f"{provider.authorize_url}?{urlencode(params)}")


def failed(return_to: str, service: str, code: str, status_code: int) -> RedirectResponse:
    if not return_to:
        raise HTTPException(status_code, detail=code)
    return RedirectResponse(with_result(return_to, {"service": service, "error": code}), status.HTTP_302_FOUND)


@router.get(
    "/{service}/callback",
    response_model=ConnectedResponse,
    responses={
        302: {"description": "Redirect to return_to with service=<service>, plus error=<code> on failure"},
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
) -> ConnectedResponse | RedirectResponse:
    provider = get_provider(service)
    used = use_state(session, state, provider.name)
    if used is None or session.get(User, used.user_id) is None:
        logger.warning("oauth callback refused service=%s reason=invalid_state", service)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="invalid_oauth_state")
    if error or not code:
        logger.info("oauth denied service=%s user=%s", service, used.user_id)
        return failed(used.return_to, service, "oauth_denied", status.HTTP_400_BAD_REQUEST)
    try:
        exchange_code(session, used.user_id, provider, code)
    except OAuthError as failure:
        logger.error("oauth exchange failed service=%s user=%s: %s", service, used.user_id, failure)
        return failed(used.return_to, service, "oauth_exchange_failed", status.HTTP_502_BAD_GATEWAY)
    logger.info("oauth connected service=%s user=%s", service, used.user_id)
    if used.return_to:
        return RedirectResponse(with_result(used.return_to, {"service": service}), status.HTTP_302_FOUND)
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
