"""Unit tests for team module routes."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.infrastructure.database.session import async_session
from src.modules.teams.dependencies import get_team_service
from src.modules.teams.routes import router
from src.modules.teams.schemas import TeamCreate, TeamMemberCreate, TeamMemberUpdate, TeamUpdate


def _sample_team(team_id: int = 1, name: str = "Robotics") -> dict:
    return {
        "id": team_id,
        "name": name,
        "created_at": datetime.now(UTC).isoformat(),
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
        "joined_at": datetime.now(UTC).isoformat(),
        "left_at": None,
    }


@pytest.fixture
def mock_service() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def mock_db() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def client(mock_service: AsyncMock, mock_db: AsyncMock) -> TestClient:
    app = FastAPI()
    app.include_router(router)

    async def _override_db():
        yield mock_db

    app.dependency_overrides[async_session] = _override_db
    app.dependency_overrides[get_team_service] = lambda: mock_service

    # Bypass require_permissions(...) checks so route tests focus on routing and delegation.
    for route in app.routes:
        dependant = getattr(route, "dependant", None)
        if not dependant:
            continue
        for dep in dependant.dependencies:
            if dep.call is not None and dep.call not in (async_session, get_team_service):
                app.dependency_overrides[dep.call] = lambda: None

    return TestClient(app)


def test_list_positions_route(client: TestClient, mock_service: AsyncMock, mock_db: AsyncMock):
    rows = [{"id": 1, "name": "Lead", "created_at": datetime.now(UTC).isoformat(), "updated_at": None}]
    mock_service.get_positions.return_value = rows

    response = client.get("/teams/positions")

    assert response.status_code == 200
    assert response.json()[0]["name"] == "Lead"
    mock_service.get_positions.assert_awaited_once_with(mock_db)


def test_create_team_route(client: TestClient, mock_service: AsyncMock, mock_db: AsyncMock):
    mock_service.create.return_value = _sample_team()

    response = client.post("/teams/", json={"name": "Robotics"})

    assert response.status_code == 201
    assert response.json()["name"] == "Robotics"
    mock_service.create.assert_awaited_once_with(TeamCreate(name="Robotics"), mock_db)


def test_list_teams_route(client: TestClient, mock_service: AsyncMock, mock_db: AsyncMock):
    mock_service.get_all.return_value = [_sample_team(1, "Alpha"), _sample_team(2, "Beta")]

    response = client.get("/teams/")

    assert response.status_code == 200
    assert len(response.json()) == 2
    mock_service.get_all.assert_awaited_once_with(mock_db)


def test_get_team_route(client: TestClient, mock_service: AsyncMock, mock_db: AsyncMock):
    mock_service.get_by_id.return_value = _sample_team(7, "AI")

    response = client.get("/teams/7")

    assert response.status_code == 200
    assert response.json()["id"] == 7
    mock_service.get_by_id.assert_awaited_once_with(7, mock_db)


def test_update_team_route(client: TestClient, mock_service: AsyncMock, mock_db: AsyncMock):
    mock_service.update.return_value = _sample_team(7, "AI Lab")

    response = client.patch("/teams/7", json={"name": "AI Lab"})

    assert response.status_code == 200
    assert response.json()["name"] == "AI Lab"
    mock_service.update.assert_awaited_once_with(7, TeamUpdate(name="AI Lab"), mock_db)


def test_delete_team_route(client: TestClient, mock_service: AsyncMock, mock_db: AsyncMock):
    mock_service.delete.return_value = None

    response = client.delete("/teams/7")

    assert response.status_code == 200
    assert response.json() == {"message": "Team deleted successfully"}
    mock_service.delete.assert_awaited_once_with(7, mock_db)


def test_add_team_member_route(client: TestClient, mock_service: AsyncMock, mock_db: AsyncMock):
    mock_service.add_member.return_value = _sample_member()

    response = client.post("/teams/1/members", json={"user_id": 42, "position_id": 2})

    assert response.status_code == 201
    assert response.json()["user_id"] == 42
    mock_service.add_member.assert_awaited_once_with(1, TeamMemberCreate(user_id=42, position_id=2), mock_db)


def test_list_team_members_route(client: TestClient, mock_service: AsyncMock, mock_db: AsyncMock):
    mock_service.get_members.return_value = [_sample_member()]

    response = client.get("/teams/1/members")

    assert response.status_code == 200
    assert len(response.json()) == 1
    mock_service.get_members.assert_awaited_once_with(1, mock_db)


def test_update_team_member_route(client: TestClient, mock_service: AsyncMock, mock_db: AsyncMock):
    mock_service.update_member_position.return_value = _sample_member(position_id=3)

    response = client.patch("/teams/1/members/42", json={"position_id": 3})

    assert response.status_code == 200
    assert response.json()["position_id"] == 3
    mock_service.update_member_position.assert_awaited_once_with(1, 42, TeamMemberUpdate(position_id=3), mock_db)


def test_remove_team_member_route(client: TestClient, mock_service: AsyncMock, mock_db: AsyncMock):
    mock_service.remove_member.return_value = None

    response = client.delete("/teams/1/members/42")

    assert response.status_code == 200
    assert response.json() == {"message": "Team member removed successfully"}
    mock_service.remove_member.assert_awaited_once_with(1, 42, mock_db)
