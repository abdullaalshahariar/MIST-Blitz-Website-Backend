from typing import Any

from fastapi import APIRouter

from ...infrastructure.auth.authorization import require_permissions
from ...infrastructure.dependencies import AsyncSessionDep
from .dependencies import TeamServiceDep
from .permissions import TeamPermission
from .schemas import (
    PositionRead,
    TeamCreate,
    TeamMemberCreate,
    TeamMemberRead,
    TeamMemberUpdate,
    TeamRead,
    TeamUpdate,
)

router = APIRouter(
    prefix="/teams",
    tags=["Teams"],
)


# ---------------------------------------------------------
# Position management
# ---------------------------------------------------------


@router.get(
    "/positions",
    response_model=list[PositionRead],
    summary="List Team Positions",
    dependencies=[require_permissions(TeamPermission.READ.value)],
)
async def get_positions(
    db: AsyncSessionDep,
    team_service: TeamServiceDep,
) -> list[dict[str, Any]]:
    """Retrieve all predefined team positions.

    Requires the ``team.read`` permission. Results are ordered by position ID
    in ascending order.

    Args:
        db: Asynchronous database session.
        team_service: Service handling team and position operations.

    Returns:
        A list of predefined position records.
    """
    return await team_service.get_positions(db)


# ---------------------------------------------------------
# Team management
# ---------------------------------------------------------


@router.post(
    "/",
    response_model=TeamRead,
    status_code=201,
    summary="Create Team",
    dependencies=[require_permissions(TeamPermission.CREATE.value)],
)
async def create_team(
    values: TeamCreate,
    db: AsyncSessionDep,
    team_service: TeamServiceDep,
) -> dict[str, Any]:
    """Create a new team.

    Requires the ``team.create`` permission.

    Args:
        values: Payload containing the new team's details.
        db: Asynchronous database session.
        team_service: Service handling team operations.

    Returns:
        The newly created team record.

    Raises:
        PersistenceError: If the created team record is not returned after insert.
    """
    return await team_service.create(values, db)


@router.get(
    "/",
    response_model=list[TeamRead],
    summary="List Teams",
    dependencies=[require_permissions(TeamPermission.READ.value)],
)
async def get_teams(
    db: AsyncSessionDep,
    team_service: TeamServiceDep,
) -> list[dict[str, Any]]:
    """Retrieve all active (non-deleted) teams.

    Requires the ``team.read`` permission. Results are sorted by team ID.

    Args:
        db: Asynchronous database session.
        team_service: Service handling team operations.

    Returns:
        A list of active team records.
    """
    return await team_service.get_all(db)


@router.get(
    "/{team_id}",
    response_model=TeamRead,
    summary="Get Team",
    dependencies=[require_permissions(TeamPermission.READ.value)],
)
async def get_team(
    team_id: int,
    db: AsyncSessionDep,
    team_service: TeamServiceDep,
) -> dict[str, Any]:
    """Retrieve a single active team by its ID.

    Requires the ``team.read`` permission.

    Args:
        team_id: Unique identifier of the team to retrieve.
        db: Asynchronous database session.
        team_service: Service handling team operations.

    Returns:
        The matching active team record.

    Raises:
        TeamNotFoundError: If no active team exists with the given ID.
    """
    return await team_service.get_by_id(team_id, db)


@router.patch(
    "/{team_id}",
    response_model=TeamRead,
    summary="Update Team",
    dependencies=[require_permissions(TeamPermission.UPDATE.value)],
)
async def update_team(
    team_id: int,
    values: TeamUpdate,
    db: AsyncSessionDep,
    team_service: TeamServiceDep,
) -> dict[str, Any]:
    """Update an active team's information.

    Requires the ``team.update`` permission. Only fields explicitly provided
    in the request payload are updated.

    Args:
        team_id: Unique identifier of the team to update.
        values: Partial update payload with the fields to modify.
        db: Asynchronous database session.
        team_service: Service handling team operations.

    Returns:
        The updated team record.

    Raises:
        TeamNotFoundError: If no active team exists with the given ID.
        ValidationError: If no fields are provided for update.
    """
    return await team_service.update(team_id, values, db)


@router.delete(
    "/{team_id}",
    summary="Delete Team",
    dependencies=[require_permissions(TeamPermission.DELETE.value)],
)
async def delete_team(
    team_id: int,
    db: AsyncSessionDep,
    team_service: TeamServiceDep,
) -> dict[str, str]:
    """Soft-delete an active team by its ID.

    Requires the ``team.delete`` permission. Marks the team as deleted rather
    than removing the row from the database.

    Args:
        team_id: Unique identifier of the team to soft-delete.
        db: Asynchronous database session.
        team_service: Service handling team operations.

    Returns:
        A confirmation message indicating the team was deleted.

    Raises:
        TeamNotFoundError: If no active team exists with the given ID.
        PersistenceError: If the deletion fails due to an integrity error.
    """
    await team_service.delete(team_id, db)
    return {"message": "Team deleted successfully"}


# ---------------------------------------------------------
# Team membership management
# ---------------------------------------------------------


@router.post(
    "/{team_id}/members",
    response_model=TeamMemberRead,
    status_code=201,
    summary="Add Team Member",
    dependencies=[require_permissions(TeamPermission.MANAGE_MEMBERS.value)],
)
async def add_team_member(
    team_id: int,
    values: TeamMemberCreate,
    db: AsyncSessionDep,
    team_service: TeamServiceDep,
) -> dict[str, Any]:
    """Add a user to an active team with a predefined position.

    Requires the ``team.manage_members`` permission.

    Args:
        team_id: Unique identifier of the target team.
        values: Payload containing the ``user_id`` and ``position_id``.
        db: Asynchronous database session.
        team_service: Service handling team membership operations.

    Returns:
        The newly created team membership record.

    Raises:
        TeamNotFoundError: If no active team exists with the given ID.
        PositionNotFoundError: If the specified position does not exist.
        ValidationError: If the user is already an active member of the team.
        PersistenceError: If the membership record is not returned after insert.
    """
    return await team_service.add_member(team_id, values, db)


@router.get(
    "/{team_id}/members",
    response_model=list[TeamMemberRead],
    summary="List Team Members",
    dependencies=[require_permissions(TeamPermission.READ.value)],
)
async def get_team_members(
    team_id: int,
    db: AsyncSessionDep,
    team_service: TeamServiceDep,
) -> list[dict[str, Any]]:
    """Retrieve all active members of a team.

    Requires the ``team.read`` permission. Only memberships where ``left_at``
    is ``None`` are returned, sorted by membership ID.

    Args:
        team_id: Unique identifier of the team whose members to retrieve.
        db: Asynchronous database session.
        team_service: Service handling team membership operations.

    Returns:
        A list of active team membership records.

    Raises:
        TeamNotFoundError: If no active team exists with the given ID.
    """
    return await team_service.get_members(team_id, db)


@router.patch(
    "/{team_id}/members/{user_id}",
    response_model=TeamMemberRead,
    summary="Update Team Member Position",
    dependencies=[require_permissions(TeamPermission.MANAGE_MEMBERS.value)],
)
async def update_team_member(
    team_id: int,
    user_id: int,
    values: TeamMemberUpdate,
    db: AsyncSessionDep,
    team_service: TeamServiceDep,
) -> dict[str, Any]:
    """Change an active team member's position.

    Requires the ``team.manage_members`` permission.

    Args:
        team_id: Unique identifier of the team.
        user_id: Unique identifier of the member user.
        values: Payload containing the new ``position_id``.
        db: Asynchronous database session.
        team_service: Service handling team membership operations.

    Returns:
        The updated team membership record.

    Raises:
        TeamMemberNotFoundError: If no active membership exists for the user in the team.
        PositionNotFoundError: If the specified position does not exist.
    """
    return await team_service.update_member_position(
        team_id,
        user_id,
        values,
        db,
    )


@router.delete(
    "/{team_id}/members/{user_id}",
    summary="Remove Team Member",
    dependencies=[require_permissions(TeamPermission.MANAGE_MEMBERS.value)],
)
async def remove_team_member(
    team_id: int,
    user_id: int,
    db: AsyncSessionDep,
    team_service: TeamServiceDep,
) -> dict[str, str]:
    """End an active team membership while preserving its history.

    Requires the ``team.manage_members`` permission. Sets the membership's
    ``left_at`` timestamp to the current UTC time instead of deleting the row.

    Args:
        team_id: Unique identifier of the team.
        user_id: Unique identifier of the member user to remove.
        db: Asynchronous database session.
        team_service: Service handling team membership operations.

    Returns:
        A confirmation message indicating the team member was removed.

    Raises:
        TeamMemberNotFoundError: If no active membership exists for the user in the team.
    """
    await team_service.remove_member(team_id, user_id, db)
    return {"message": "Team member removed successfully"}