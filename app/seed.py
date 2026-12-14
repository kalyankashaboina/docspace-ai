import asyncio
from uuid import uuid4

from app.config.database import database
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User


async def seed() -> None:
    async with database.engine.begin() as conn:
        # Seed data is for development/testing.
        # Clear existing data so running the seed is repeatable.
        await conn.run_sync(
            lambda sync_conn: (
                sync_conn.execute(Message.__table__.delete()),
                sync_conn.execute(Conversation.__table__.delete()),
                sync_conn.execute(User.__table__.delete()),
            )
        )

    async with database.session_factory() as db:
        user = User(
            id=uuid4(),
            name="Seed User",
            email="kalyan.seed@example.com",
            google_id="seed-google-user-001",
        )

        conversation_1 = Conversation(
            id=uuid4(),
            user=user,
            title="First Chat",
        )

        conversation_2 = Conversation(
            id=uuid4(),
            user=user,
            title="Python Help",
        )

        message_1 = Message(
            id=uuid4(),
            conversation=conversation_1,
            role="user",
            content="Hello, how does FastAPI authentication work?",
        )

        message_2 = Message(
            id=uuid4(),
            conversation=conversation_1,
            role="assistant",
            content=("FastAPI can use dependencies to resolve the authenticated user."),
        )

        message_3 = Message(
            id=uuid4(),
            conversation=conversation_2,
            role="user",
            content="How do I connect a conversation to a user?",
        )

        message_4 = Message(
            id=uuid4(),
            conversation=conversation_2,
            role="assistant",
            content=("Store the authenticated user's UUID in conversations.user_id."),
        )

        db.add_all(
            [
                user,
                conversation_1,
                conversation_2,
                message_1,
                message_2,
                message_3,
                message_4,
            ]
        )

        await db.commit()

        print("Seed data created successfully.")


if __name__ == "__main__":
    asyncio.run(seed())
