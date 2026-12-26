"""Unit tests for TeamService."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

import src.modules.teams.service as service_module
from src.modules.common.exceptions import PersistenceError, ValidationError
from src.modules.teams.exceptions import (
    PositionNotFoundError,
    TeamMemberNotFoundError,
    TeamNotFoundError,
)
from src.modules.teams.schemas import (
    PositionRead,
    TeamCreate,
    TeamMemberCreate,
    TeamMemberRead,
    TeamMemberUpdate,
    TeamRead,
    TeamUpdate,
)
from src.modules.teams.service import ACTIVE_MEMBERSHIP_INDEX, TeamService

pytestmark = pytest.mark.asyncio


@pytest.fixture
def team_service() -> TeamService:
    return TeamService()


@pytest.fixture
def db() -> AsyncMock:
    return AsyncMock()


def _sample_team(team_id: int = 1, name: str = "Robotics") -> dict:
    return {
        "id": team_id,
        "name": name,
        "created_at": datetime.now(UTC),
        "updated_at": None,
        "is_deleted": False,
        "deleted_at": None,
    }


def _sample_member(member_id: int = 10, team_id: int = 1, user_id: int = 42, position_id: int = 2) -> dict:
    return {
        "id": member_id,
        "user_id": user_id,
        "team_id": team_id,
        "position_id": position_id,
        "joined_at": datetime.now(UTC),
        "left_at": None,
    }


def _integrity_error(constraint_name: str | None) -> IntegrityError:
    orig = MagicMock()
    orig.constraint_name = constraint_name
    return IntegrityError("INSERT ...", {}, orig)


# ---------------------------------------------------------
# Team management
# ---------------------------------------------------------


async def test_create_returns_created_team(team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch):
    expected = _sample_team()
    create_mock = AsyncMock(return_value=expected)
    monkeypatch.setattr(service_module.crud_teams, "create", create_mock)

    payload = TeamCreate(name="Robotics")
    result = await team_service.create(payload, db)

    assert result == expected
    create_mock.assert_awaited_once_with(db=db, object=payload, schema_to_select=TeamRead)


async def test_create_raises_persistence_error_when_row_missing(
    team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(service_module.crud_teams, "create", AsyncMock(return_value=None))

    with pytest.raises(PersistenceError, match="not returned after insert"):
        await team_service.create(TeamCreate(name="Robotics"), db)


async def test_get_by_id_returns_active_team(team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch):
    expected = _sample_team(team_id=5)
    get_mock = AsyncMock(return_value=expected)
    monkeypatch.setattr(service_module.crud_teams, "get", get_mock)

    result = await team_service.get_by_id(5, db)

    assert result == expected
    get_mock.assert_awaited_once_with(db=db, schema_to_select=TeamRead, id=5, is_deleted=False)


async def test_get_by_id_raises_not_found(team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(service_module.crud_teams, "get", AsyncMock(return_value=None))

    with pytest.raises(TeamNotFoundError):
        await team_service.get_by_id(999, db)


async def test_get_all_returns_active_teams_sorted(team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch):
    rows = [_sample_team(1, "Alpha"), _sample_team(2, "Beta")]
    get_multi_mock = AsyncMock(return_value={"data": rows})
    monkeypatch.setattr(service_module.crud_teams, "get_multi", get_multi_mock)

    result = await team_service.get_all(db)

    assert result == rows
    get_multi_mock.assert_awaited_once_with(
        db=db,
        schema_to_select=TeamRead,
        is_deleted=False,
        sort_columns="id",
    )


async def test_update_modifies_active_team(team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch):
    existing = _sample_team(1, "Old")
    updated = _sample_team(1, "New")
    monkeypatch.setattr(service_module.crud_teams, "get", AsyncMock(return_value=existing))
    update_mock = AsyncMock(return_value=updated)
    monkeypatch.setattr(service_module.crud_teams, "update", update_mock)

    result = await team_service.update(1, TeamUpdate(name="New"), db)

    assert result == updated
    update_mock.assert_awaited_once_with(
        db=db,
        object={"name": "New"},
        id=1,
        is_deleted=False,
        return_columns=list(TeamRead.model_fields.keys()),
    )


async def test_update_rejects_empty_payload(team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(service_module.crud_teams, "get", AsyncMock(return_value=_sample_team()))

    with pytest.raises(ValidationError, match="No team fields provided"):
        await team_service.update(1, TeamUpdate(), db)


async def test_update_raises_not_found_if_row_disappeared(
    team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(service_module.crud_teams, "get", AsyncMock(return_value=_sample_team()))
    monkeypatch.setattr(service_module.crud_teams, "update", AsyncMock(return_value=None))

    with pytest.raises(TeamNotFoundError):
        await team_service.update(1, TeamUpdate(name="Renamed"), db)


async def test_delete_soft_deletes_active_team(team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(service_module.crud_teams, "get", AsyncMock(return_value=_sample_team(3)))
    delete_mock = AsyncMock(return_value=None)
    monkeypatch.setattr(service_module.crud_teams, "delete", delete_mock)

    await team_service.delete(3, db)

    delete_mock.assert_awaited_once_with(db=db, id=3)


async def test_delete_rolls_back_and_raises_persistence_error_on_integrity_error(
    team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(service_module.crud_teams, "get", AsyncMock(return_value=_sample_team(3)))
    monkeypatch.setattr(service_module.crud_teams, "delete", AsyncMock(side_effect=_integrity_error("fk_constraint")))

    with pytest.raises(PersistenceError, match="Could not delete team"):
        await team_service.delete(3, db)

    db.rollback.assert_awaited_once()


# ---------------------------------------------------------
# Position management
# ---------------------------------------------------------


async def test_get_positions_returns_sorted_data(team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch):
    rows = [{"id": 1, "name": "Lead", "created_at": datetime.now(UTC), "updated_at": None}]
    get_multi_mock = AsyncMock(return_value={"data": rows})
    monkeypatch.setattr(service_module.crud_positions, "get_multi", get_multi_mock)

    result = await team_service.get_positions(db)

    assert result == rows
    get_multi_mock.assert_awaited_once_with(
        db=db,
        schema_to_select=PositionRead,
        sort_columns="id",
        sort_orders="asc",
    )


# ---------------------------------------------------------
# Team membership management
# ---------------------------------------------------------


async def test_add_member_creates_membership(team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch):
    expected = _sample_member()
    monkeypatch.setattr(service_module.crud_teams, "get", AsyncMock(return_value=_sample_team()))
    monkeypatch.setattr(service_module.crud_positions, "get", AsyncMock(return_value={"id": 2, "name": "Member"}))
    create_mock = AsyncMock(return_value=expected)
    monkeypatch.setattr(service_module.crud_team_members, "create", create_mock)

    result = await team_service.add_member(1, TeamMemberCreate(user_id=42, position_id=2), db)

    assert result == expected
    create_mock.assert_awaited_once_with(
        db=db,
        object={"user_id": 42, "team_id": 1, "position_id": 2},
        schema_to_select=TeamMemberRead,
    )


async def test_add_member_raises_when_position_missing(
    team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(service_module.crud_teams, "get", AsyncMock(return_value=_sample_team()))
    monkeypatch.setattr(service_module.crud_positions, "get", AsyncMock(return_value=None))

    with pytest.raises(PositionNotFoundError):
        await team_service.add_member(1, TeamMemberCreate(user_id=42, position_id=99), db)


async def test_add_member_maps_duplicate_active_membership_to_validation_error(
    team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(service_module.crud_teams, "get", AsyncMock(return_value=_sample_team()))
    monkeypatch.setattr(service_module.crud_positions, "get", AsyncMock(return_value={"id": 2, "name": "Member"}))
    monkeypatch.setattr(
        service_module.crud_team_members,
        "create",
        AsyncMock(side_effect=_integrity_error(ACTIVE_MEMBERSHIP_INDEX)),
    )
    monkeypatch.setattr(service_module, "refused_constraint", lambda _err: ACTIVE_MEMBERSHIP_INDEX)

    with pytest.raises(ValidationError, match="already an active member"):
        await team_service.add_member(1, TeamMemberCreate(user_id=42, position_id=2), db)

    db.rollback.assert_awaited_once()


async def test_add_member_reraises_other_integrity_errors(
    team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(service_module.crud_teams, "get", AsyncMock(return_value=_sample_team()))
    monkeypatch.setattr(service_module.crud_positions, "get", AsyncMock(return_value={"id": 2, "name": "Member"}))
    monkeypatch.setattr(
        service_module.crud_team_members,
        "create",
        AsyncMock(side_effect=_integrity_error("team_members_user_id_fkey")),
    )
    monkeypatch.setattr(service_module, "refused_constraint", lambda _err: "team_members_user_id_fkey")

    with pytest.raises(IntegrityError):
        await team_service.add_member(1, TeamMemberCreate(user_id=999, position_id=2), db)

    db.rollback.assert_awaited_once()


async def test_add_member_raises_persistence_error_when_row_missing(
    team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(service_module.crud_teams, "get", AsyncMock(return_value=_sample_team()))
    monkeypatch.setattr(service_module.crud_positions, "get", AsyncMock(return_value={"id": 2, "name": "Member"}))
    monkeypatch.setattr(service_module.crud_team_members, "create", AsyncMock(return_value=None))

    with pytest.raises(PersistenceError, match="not returned after insert"):
        await team_service.add_member(1, TeamMemberCreate(user_id=42, position_id=2), db)


async def test_get_members_returns_active_members(team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch):
    rows = [_sample_member()]
    monkeypatch.setattr(service_module.crud_teams, "get", AsyncMock(return_value=_sample_team()))
    get_multi_mock = AsyncMock(return_value={"data": rows})
    monkeypatch.setattr(service_module.crud_team_members, "get_multi", get_multi_mock)

    result = await team_service.get_members(1, db)

    assert result == rows
    get_multi_mock.assert_awaited_once_with(
        db=db,
        schema_to_select=TeamMemberRead,
        team_id=1,
        left_at=None,
        sort_columns="id",
    )


async def test_get_membership_returns_active_membership(
    team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch
):
    expected = _sample_member()
    get_mock = AsyncMock(return_value=expected)
    monkeypatch.setattr(service_module.crud_team_members, "get", get_mock)

    result = await team_service.get_membership(1, 42, db)

    assert result == expected
    get_mock.assert_awaited_once_with(
        db=db,
        schema_to_select=TeamMemberRead,
        team_id=1,
        user_id=42,
        left_at=None,
    )


async def test_get_membership_raises_not_found(team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(service_module.crud_team_members, "get", AsyncMock(return_value=None))

    with pytest.raises(TeamMemberNotFoundError):
        await team_service.get_membership(1, 42, db)


async def test_update_member_position_updates_active_member(
    team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch
):
    existing = _sample_member(position_id=2)
    updated = _sample_member(position_id=3)
    monkeypatch.setattr(service_module.crud_team_members, "get", AsyncMock(return_value=existing))
    monkeypatch.setattr(service_module.crud_positions, "get", AsyncMock(return_value={"id": 3, "name": "Captain"}))
    update_mock = AsyncMock(return_value=updated)
    monkeypatch.setattr(service_module.crud_team_members, "update", update_mock)

    result = await team_service.update_member_position(1, 42, TeamMemberUpdate(position_id=3), db)

    assert result == updated
    update_mock.assert_awaited_once_with(
        db=db,
        object={"position_id": 3},
        team_id=1,
        user_id=42,
        left_at=None,
        return_columns=list(TeamMemberRead.model_fields.keys()),
    )


async def test_update_member_position_raises_not_found_when_update_returns_none(
    team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(service_module.crud_team_members, "get", AsyncMock(return_value=_sample_member()))
    monkeypatch.setattr(service_module.crud_positions, "get", AsyncMock(return_value={"id": 3, "name": "Captain"}))
    monkeypatch.setattr(service_module.crud_team_members, "update", AsyncMock(return_value=None))

    with pytest.raises(TeamMemberNotFoundError):
        await team_service.update_member_position(1, 42, TeamMemberUpdate(position_id=3), db)


async def test_remove_member_sets_left_at_timestamp(team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(service_module.crud_team_members, "get", AsyncMock(return_value=_sample_member()))
    update_mock = AsyncMock(return_value=_sample_member())
    monkeypatch.setattr(service_module.crud_team_members, "update", update_mock)

    await team_service.remove_member(1, 42, db)

    assert update_mock.await_count == 1
    assert update_mock.await_args is not None
    kwargs = update_mock.await_args.kwargs
    assert kwargs["db"] is db
    assert kwargs["team_id"] == 1
    assert kwargs["user_id"] == 42
    assert kwargs["left_at"] is None
    assert isinstance(kwargs["object"]["left_at"], datetime)
    assert kwargs["object"]["left_at"].tzinfo == UTC


async def test_remove_member_raises_not_found_when_update_returns_none(
    team_service: TeamService, db: AsyncMock, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(service_module.crud_team_members, "get", AsyncMock(return_value=_sample_member()))
    monkeypatch.setattr(service_module.crud_team_members, "update", AsyncMock(return_value=None))

    with pytest.raises(TeamMemberNotFoundError):
        await team_service.remove_member(1, 42, db)
