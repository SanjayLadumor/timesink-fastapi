from contextlib import asynccontextmanager
from fastapi import FastAPI
from sqlalchemy import text
from .database import Base, engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if conn.dialect.name == "postgresql":
            await conn.execute(
                text("ALTER TABLE users ALTER COLUMN image_file TYPE TEXT")
            )
    yield
    # Shutdown
    await engine.dispose()