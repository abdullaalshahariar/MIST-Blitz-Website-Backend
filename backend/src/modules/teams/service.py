
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ...infrastructure.logging import get_logger
from ..common.collisions import refused_constraint
from ..common.exceptions import PersistenceError, ValidationError
from .crud import crud_positions, crud_team_members, crud_teams
from .exceptions import (
    PositionNotFoundError,
    TeamMemberNotFoundError,
    TeamNotFoundError,
)
from .schemas import (
    PositionRead,
    TeamCreate,
    TeamMemberCreate,
    TeamMemberRead,
    TeamMemberUpdate,
    TeamRead,
    TeamUpdate,
)

logger = get_logger()

ACTIVE_MEMBERSHIP_INDEX = "uq_active_team_membership"


class TeamService:
    """Service class for team and team membership operations."""

    # ---------------------------------------------------------
    # Team management
    # ---------------------------------------------------------

    async def create(
        self,
        team: TeamCreate,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Create a new team."""

        created_team = await crud_teams.create(
            db=db,
            object=team,
            schema_to_select=TeamRead,
        )

        if not created_team:
            raise PersistenceError("Team row was not returned after insert")

        return created_team

    async def get_by_id(
        self,
        team_id: int,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Retrieve an active team by ID."""

        team = await crud_teams.get(
            db=db,
            schema_to_select=TeamRead,
            id=team_id,
            is_deleted=False,
        )

        if not team:
            raise TeamNotFoundError(f"Team with ID '{team_id}' not found")

        return team

    async def get_all(
        self,
        db: AsyncSession,
    ) -> list[dict[str, Any]]:
        """Retrieve all active teams."""

        teams = await crud_teams.get_multi(
            db=db,
            schema_to_select=TeamRead,
            is_deleted=False,
            sort_columns="id",
        )

        return teams["data"]

    async def update(
        self,
        team_id: int,
        team_update: TeamUpdate,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Update an active team's information."""

        await self.get_by_id(team_id, db)

        update_data = team_update.model_dump(exclude_unset=True)

        if not update_data:
            raise ValidationError("No team fields provided for update")

        updated_team = await crud_teams.update(
            db=db,
            object=update_data,
            id=team_id,
            is_deleted=False,
            return_columns=list(TeamRead.model_fields.keys()),
        )

        if not updated_team:
            raise TeamNotFoundError(f"Team with ID '{team_id}' not found")

        return updated_team

    async def delete(
        self,
        team_id: int,
        db: AsyncSession,
    ) -> None:
        """Soft-delete a team."""

        await self.get_by_id(team_id, db)

        try:
            await crud_teams.delete(
                db=db,
                id=team_id,
            )
        except IntegrityError as error:
            await db.rollback()
            raise PersistenceError("Could not delete team") from error

    # ---------------------------------------------------------
    # Position management
    # ---------------------------------------------------------

    async def get_positions(
        self,
        db: AsyncSession,
    ) -> list[dict[str, Any]]:
        """Retrieve all predefined positions."""

        positions = await crud_positions.get_multi(
            db=db,
            schema_to_select=PositionRead,
            sort_columns="id",
            sort_orders="asc",
        )

        return positions["data"]

    async def _validate_position(
        self,
        position_id: int,
        db: AsyncSession,
    ) -> None:
        """Ensure a predefined position exists."""

        position = await crud_positions.get(
            db=db,
            id=position_id,
        )

        if not position:
            raise PositionNotFoundError(
                f"Position with ID '{position_id}' not found"
            )

    # ---------------------------------------------------------
    # Team membership management
    # ---------------------------------------------------------

    async def add_member(
        self,
        team_id: int,
        member: TeamMemberCreate,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Add a user to a team."""

        await self.get_by_id(team_id, db)

        await self._validate_position(member.position_id, db)

        try:
            created_member = await crud_team_members.create(
                db=db,
                object={
                    "user_id": member.user_id,
                    "team_id": team_id,
                    "position_id": member.position_id,
                },
                schema_to_select=TeamMemberRead,
            )
        except IntegrityError as error:
            await db.rollback()

            if refused_constraint(error) == ACTIVE_MEMBERSHIP_INDEX:
                raise ValidationError(
                    "User is already an active member of this team"
                ) from error

            raise

        if not created_member:
            raise PersistenceError(
                "Team membership was not returned after insert"
            )

        return created_member

    async def get_members(
        self,
        team_id: int,
        db: AsyncSession,
    ) -> list[dict[str, Any]]:
        """Retrieve active members of a team."""

        await self.get_by_id(team_id, db)

        members = await crud_team_members.get_multi(
            db=db,
            schema_to_select=TeamMemberRead,
            team_id=team_id,
            left_at=None,
            sort_columns="id",
        )

        return members["data"]

    async def get_membership(
        self,
        team_id: int,
        user_id: int,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Retrieve a user's active membership in a team."""

        membership = await crud_team_members.get(
            db=db,
            schema_to_select=TeamMemberRead,
            team_id=team_id,
            user_id=user_id,
            left_at=None,
        )

        if not membership:
            raise TeamMemberNotFoundError(
                "Active team membership not found"
            )

        return membership

    async def update_member_position(
        self,
        team_id: int,
        user_id: int,
        member_update: TeamMemberUpdate,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Change an active member's position."""

        await self.get_membership(team_id, user_id, db)

        await self._validate_position(member_update.position_id, db)

        updated_member = await crud_team_members.update(
            db=db,
            object={
                "position_id": member_update.position_id,
            },
            team_id=team_id,
            user_id=user_id,
            left_at=None,
            return_columns=list(TeamMemberRead.model_fields.keys()),
        )

        if not updated_member:
            raise TeamMemberNotFoundError(
                "Active team membership not found"
            )

        return updated_member

    async def remove_member(
        self,
        team_id: int,
        user_id: int,
        db: AsyncSession,
    ) -> None:
        """End a membership without deleting its history."""

        await self.get_membership(team_id, user_id, db)

        result = await crud_team_members.update(
            db=db,
            object={
                "left_at": datetime.now(UTC),
            },
            team_id=team_id,
            user_id=user_id,
            left_at=None,
        )

        if not result:
            raise TeamMemberNotFoundError(
                "Active team membership not found"
            )
