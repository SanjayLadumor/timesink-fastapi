# from sqlalchemy.engine import URL
# from sqlalchemy.ext.declarative import declarative_base
# from sqlalchemy.orm import sessionmaker
# import psycopg2
# import asyncpg
# from psycopg2.extras import RealDictCursor
# from .config import settings
# from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
# from sqlalchemy.orm import DeclarativeBase

# SQLALCHEMY_DATABASE_URL = URL.create(
#     "postgresql+asyncpg",
#     username=settings.database_username,
#     password=settings.database_password.get_secret_value(),
#     host=settings.database_hostname,
#     port=settings.database_port,
#     database=settings.database_name,
# )

# engine = create_async_engine(SQLALCHEMY_DATABASE_URL)

# SessionLocal = async_sessionmaker(
#     engine,
#     class_=AsyncSession,
#     expire_on_commit=False
# )

# Base = declarative_base()

# async def get_db():
#     async with SessionLocal() as db:
#         yield db

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.ext.declarative import declarative_base
from .config import settings

if settings.database_url:
    raw_url = settings.database_url.get_secret_value()
    if raw_url.startswith("postgres://"):
        SQLALCHEMY_DATABASE_URL = raw_url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif raw_url.startswith("postgresql://"):
        SQLALCHEMY_DATABASE_URL = raw_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    else:
        SQLALCHEMY_DATABASE_URL = raw_url
else:
    SQLALCHEMY_DATABASE_URL = URL.create(
        "postgresql+asyncpg",
        username=settings.database_username,
        password=settings.database_password.get_secret_value() if settings.database_password else None,
        host=settings.database_hostname,
        port=settings.database_port,
        database=settings.database_name,
    )

engine = create_async_engine(SQLALCHEMY_DATABASE_URL)

SessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

Base = declarative_base()


async def get_db():
    async with SessionLocal() as db:
        yield db