import os

PORT = int(os.getenv("PORT", "8080"))
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://area:area@localhost:5432/area")
