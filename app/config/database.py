from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import DatabaseError, OperationalError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config.settings import settings


class Base(DeclarativeBase):
    pass


def build_database_url(database_url: str, database_name: str) -> URL:
    """Normalize local and hosted PostgreSQL URLs for the asyncpg driver."""

    url = make_url(database_url)
    if url.drivername in {"postgres", "postgresql"}:
        drivername = "postgresql+asyncpg"
    elif url.drivername == "postgresql+asyncpg":
        drivername = url.drivername
    else:
        raise ValueError("DATABASE_URL must use PostgreSQL with the asyncpg driver.")

    query = dict(url.query)
    sslmode = query.pop("sslmode", None)
    channel_binding = query.pop("channel_binding", None)

    if sslmode is not None:
        if sslmode not in {
            "disable",
            "allow",
            "prefer",
            "require",
            "verify-ca",
            "verify-full",
        }:
            raise ValueError("DATABASE_URL contains an unsupported sslmode.")
        query["ssl"] = sslmode

    if channel_binding not in {None, "disable", "prefer", "require"}:
        raise ValueError("DATABASE_URL contains an unsupported channel_binding.")

    # asyncpg negotiates SCRAM channel binding itself; this libpq option is not a
    # valid asyncpg connection argument.
    return url.set(
        drivername=drivername,
        database=url.database or database_name,
        query=query,
    )


class PostgreSqlDatabase:
    def __init__(self):
        self.database_url = build_database_url(
            settings.database_url,
            settings.database_name,
        )

        self.engine: AsyncEngine = create_async_engine(
            self.database_url,
            echo=False,
            pool_pre_ping=True,
        )

        self.session_factory = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    async def connect(self) -> None:
        healthy = await self.db_health()

        if not healthy:
            raise ConnectionError("Unable to connect to PostgreSQL")

        print("PostgreSQL connected successfully")

    async def db_health(self) -> bool:
        try:
            async with self.engine.connect() as connection:
                await connection.execute(text("SELECT 1"))

            return True

        except (DatabaseError, OperationalError) as error:
            print(f"Database connection error: {error}")
            return False

    def get_session(self) -> AsyncSession:
        return self.session_factory()

    async def close(self) -> None:
        await self.engine.dispose()

        print("PostgreSQL connection closed")


database = PostgreSqlDatabase()


async def get_db():
    session = database.get_session()

    try:
        yield session
    finally:
        await session.close()
