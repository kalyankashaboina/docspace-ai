from sqlalchemy import text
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


class PostgreSqlDatabase:
    def __init__(self):
        # Build complete database URL from environment settings
        self.database_url = f"{settings.database_url}/{settings.database_name}"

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
