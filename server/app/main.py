import logging

import uvicorn
from fastapi import FastAPI
from fastapi.routing import APIRoute

from app import settings
from app.api import about, auth, oauth, ping, runs, workflows
from app.auth.tokens import get_secret
from app.connectors import registry
from app.db.encryption import get_key
from app.hooks import scheduler


def operation_name(route: APIRoute) -> str:
    return route.name


logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s %(message)s")
registry.load()

app = FastAPI(title="AREA", version="0.1.0", generate_unique_id_function=operation_name)

app.include_router(ping.router)
app.include_router(about.router)
app.include_router(workflows.router)
app.include_router(runs.router)
app.include_router(auth.router)
app.include_router(oauth.router)

if __name__ == "__main__":
    get_secret()
    get_key()
    if settings.HOOKS_ENABLED:
        scheduler.start()
    uvicorn.run(app, host="0.0.0.0", port=settings.PORT)
