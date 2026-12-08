import uvicorn
from fastapi import FastAPI

from app import settings
from app.api import about, ping
from app.connectors import registry

registry.load()

app = FastAPI(title="AREA", version="0.1.0")

app.include_router(ping.router)
app.include_router(about.router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=settings.PORT)
