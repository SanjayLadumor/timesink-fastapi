from contextlib import asynccontextmanager
from fastapi import FastAPI
from .database import Base, engine

@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield 
    # Shutdown
    await engine.dispose()