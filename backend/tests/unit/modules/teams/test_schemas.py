"""Unit tests for team module schemas."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from src.modules.teams.schemas import (
    PositionRead,
    TeamCreate,
    TeamMemberCreate,
    TeamMemberRead,
    TeamMemberUpdate,
    TeamRead,
    TeamUpdate,
)


def test_team_create_valid():
    payload = TeamCreate(name="Blitz Dev")
    assert payload.name == "Blitz Dev"


@pytest.mark.parametrize("name", ["A", "x" * 101])
def test_team_create_rejects_invalid_name_length(name: str):
    with pytest.raises(ValidationError):
        TeamCreate(name=name)


def test_team_create_forbids_extra_fields():
    with pytest.raises(ValidationError):
        TeamCreate(name="Blitz Dev", extra="nope")  # type: ignore[call-arg]


def test_team_update_guards_name_against_null():
    assert TeamUpdate.NOT_NULLABLE == ("name",)
    with pytest.raises(ValidationError, match="cannot be set to null"):
        TeamUpdate(name=None)


def test_team_update_allows_empty_or_valid_partial_update():
    assert TeamUpdate().model_dump(exclude_unset=True) == {}
    assert TeamUpdate(name="New Name").model_dump(exclude_unset=True) == {"name": "New Name"}


@pytest.mark.parametrize("name", ["A", "x" * 101])
def test_team_update_rejects_invalid_name_length(name: str):
    with pytest.raises(ValidationError):
        TeamUpdate(name=name)


def test_team_update_forbids_extra_fields():
    with pytest.raises(ValidationError):
        TeamUpdate(name="Valid", extra="nope")  # type: ignore[call-arg]


def test_team_member_create_valid_and_forbids_extra():
    payload = TeamMemberCreate(user_id=1, position_id=2)
    assert payload.user_id == 1
    assert payload.position_id == 2

    with pytest.raises(ValidationError):
        TeamMemberCreate(user_id=1, position_id=2, extra=3)  # type: ignore[call-arg]


def test_team_member_update_valid_and_forbids_extra():
    payload = TeamMemberUpdate(position_id=3)
    assert payload.position_id == 3

    with pytest.raises(ValidationError):
        TeamMemberUpdate(position_id=3, user_id=1)  # type: ignore[call-arg]


def test_read_schemas_accept_existing_rows():
    now = datetime.now(UTC)

    team = TeamRead(id=1, name="A", created_at=now, updated_at=None, is_deleted=False, deleted_at=None)
    position = PositionRead(id=1, name="Lead", created_at=now, updated_at=None)
    member = TeamMemberRead(id=1, user_id=2, team_id=1, position_id=1, joined_at=now, left_at=None)

    assert team.name == "A"
    assert position.name == "Lead"
    assert member.left_at is None
