import uvicorn
from fastapi import FastAPI
from fastapi.routing import APIRoute

from app import settings
from app.api import about, ping, runs, workflows
from app.connectors import registry


def operation_name(route: APIRoute) -> str:
    return route.name


registry.load()

app = FastAPI(title="AREA", version="0.1.0", generate_unique_id_function=operation_name)

app.include_router(ping.router)
app.include_router(about.router)
app.include_router(workflows.router)
app.include_router(runs.router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=settings.PORT)
