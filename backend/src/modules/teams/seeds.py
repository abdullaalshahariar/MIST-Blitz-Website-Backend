"""Initial seed data for the teams module."""

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from ...infrastructure.database.registry import import_models
from ...infrastructure.database.session import local_session
from ...infrastructure.logging import get_logger
from .models import Position

logger = get_logger()

DEFAULT_POSITIONS: tuple[str, ...] = (
    "Lead",
    "Senior",
    "Junior",
    "Trainee"
)


async def seed_positions() -> None:
    """Seed predefined team positions if they do not already exist."""
    import_models()

    async with local_session() as session:
        try:
            result = await session.execute(
                select(Position.name).where(Position.name.in_(DEFAULT_POSITIONS))
            )
            existing_names = set(result.scalars().all())

            new_positions = [
                Position(name=name)
                for name in DEFAULT_POSITIONS
                if name not in existing_names
            ]

            if not new_positions:
                logger.info("All predefined team positions already exist")
                return

            session.add_all(new_positions)
            await session.commit()
        except (OSError, SQLAlchemyError):
            await session.rollback()
            raise

    created_names = ", ".join(position.name for position in new_positions)
    logger.info(f"Seeded team positions: {created_names}")
