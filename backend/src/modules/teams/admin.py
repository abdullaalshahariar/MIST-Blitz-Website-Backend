"""Admin views for teams, predefined positions, and team memberships."""

from typing import Any

from sqladmin import ModelView
from sqlalchemy import Select, select
from starlette.requests import Request
from wtforms import Form, SelectField
from wtforms.validators import DataRequired

from ...infrastructure.database.session import local_session
from ...interfaces.admin.mixins import DataclassModelMixin, TextCsvExportMixin
from ..user.models import User
from .models import Position, Team, TeamMember
from .service import TeamService


def _coerce_optional_int(value: Any) -> int | None:
    """Coerce select-field form values to ``int``, treating blanks as ``None``."""
    if value in (None, ""):
        return None
    return int(value)


class TeamAdmin(DataclassModelMixin, TextCsvExportMixin, ModelView, model=Team):
    """Admin view for creating, updating, and soft-deleting teams."""

    name = "Team"
    name_plural = "Teams"
    icon = "fa-solid fa-people-group"
    category = "Teams"

    column_list = [Team.id, Team.name, Team.created_at, Team.updated_at]
    column_searchable_list = [Team.name]
    column_sortable_list = [Team.id, Team.name, Team.created_at]
    column_default_sort = [(Team.id, True)]

    can_create = True
    can_edit = True
    can_delete = True
    can_view_details = True
    can_export = True

    form_columns = [Team.name]

    def list_query(self, request: Request) -> Select:
        """The listing, excluding soft-deleted teams."""
        return super().list_query(request).filter(Team.is_deleted.is_(False))

    def count_query(self, request: Request) -> Select:
        """The count of active (non-deleted) teams."""
        return super().count_query(request).filter(Team.is_deleted.is_(False))

    async def delete_model(self, request: Request, pk: str) -> None:
        """Soft-delete a team using TeamService so behavior matches the API.

        Args:
            request: The incoming request object.
            pk: Primary key (ID) of the team to soft-delete.
        """
        async with local_session() as db:
            await TeamService().delete(int(pk), db)


class PositionAdmin(DataclassModelMixin, TextCsvExportMixin, ModelView, model=Position):
    """Read-only admin view for predefined team positions."""

    name = "Position"
    name_plural = "Positions"
    icon = "fa-solid fa-id-badge"
    category = "Teams"

    column_list = [Position.id, Position.name, Position.created_at, Position.updated_at]
    column_searchable_list = [Position.name]
    column_sortable_list = [Position.id, Position.name]
    column_default_sort = [(Position.id, False)]

    can_create = False
    can_edit = False
    can_delete = False
    can_view_details = True
    can_export = True


class TeamMemberAdmin(DataclassModelMixin, TextCsvExportMixin, ModelView, model=TeamMember):
    """Admin view for assigning users to teams with predefined positions."""

    name = "Team member"
    name_plural = "Team members"
    icon = "fa-solid fa-user-tag"
    category = "Teams"

    column_list = [
        TeamMember.id,
        TeamMember.user_id,
        TeamMember.team_id,
        TeamMember.position_id,
        TeamMember.joined_at,
    ]
    column_labels = {
        TeamMember.user_id: "User",
        TeamMember.team_id: "Team",
        TeamMember.position_id: "Position",
    }
    column_sortable_list = [
        TeamMember.id,
        TeamMember.user_id,
        TeamMember.team_id,
        TeamMember.position_id,
        TeamMember.joined_at,
    ]
    column_default_sort = [(TeamMember.id, True)]

    can_create = True
    can_edit = True
    can_delete = True
    can_view_details = True
    can_export = True

    form_columns = [TeamMember.user_id, TeamMember.team_id, TeamMember.position_id]

    def list_query(self, request: Request) -> Select:
        """The listing, showing only active memberships."""
        return super().list_query(request).filter(TeamMember.left_at.is_(None))

    def count_query(self, request: Request) -> Select:
        """The count of active memberships."""
        return super().count_query(request).filter(TeamMember.left_at.is_(None))

    async def scaffold_form(self, rules: list[str] | None = None) -> type[Form]:
        """Build the form with SelectField dropdowns for user, team, and position.

        SQLAdmin omits raw foreign-key columns unless a SQLAlchemy relationship is
        declared, so we attach the three FK fields explicitly. When no active users,
        teams, or positions exist, a clear placeholder option is shown instead of
        crashing or rendering an empty picker.
        """
        form_class = await super().scaffold_form(rules)

        async with self.session_maker() as session:
            users_result = await session.execute(
                select(User.id, User.name, User.email)
                .where(User.is_deleted.is_(False))
                .order_by(User.id.asc())
            )
            teams_result = await session.execute(
                select(Team.id, Team.name)
                .where(Team.is_deleted.is_(False))
                .order_by(Team.id.asc())
            )
            positions_result = await session.execute(
                select(Position.id, Position.name).order_by(Position.id.asc())
            )

        users = users_result.all()
        teams = teams_result.all()
        positions = positions_result.all()

        user_choices = (
            [(user_id, f"{name} ({email})") for user_id, name, email in users]
            if users
            else [("", "No active users available — create a user first")]
        )
        team_choices = (
            [(team_id, name) for team_id, name in teams]
            if teams
            else [("", "No active teams available — create a team first")]
        )
        position_choices = (
            [(position_id, name) for position_id, name in positions]
            if positions
            else [("", "No positions available — run the seed script first")]
        )

        fields = {
            "user_id": SelectField(
                "User",
                coerce=_coerce_optional_int,
                choices=user_choices,
                validators=[
                    DataRequired(
                        message="No active user selected. Create a user first if the list is empty."
                    )
                ],
            ),
            "team_id": SelectField(
                "Team",
                coerce=_coerce_optional_int,
                choices=team_choices,
                validators=[
                    DataRequired(
                        message="No active team selected. Create a team first if the list is empty."
                    )
                ],
            ),
            "position_id": SelectField(
                "Position",
                coerce=_coerce_optional_int,
                choices=position_choices,
                validators=[
                    DataRequired(
                        message="No position selected. Run the seed script first if the list is empty."
                    )
                ],
            ),
        }

        return type(form_class.__name__, (form_class,), fields)

    async def on_model_change(
        self,
        data: dict[str, Any],
        model: Any,
        is_created: bool,
        request: Request,
    ) -> None:
        """Validate referenced user, team, position, and active membership uniqueness."""
        if not data.get("user_id"):
            raise ValueError("No active user selected. Please create a user first.")
        if not data.get("team_id"):
            raise ValueError("No active team selected. Please create a team first.")
        if not data.get("position_id"):
            raise ValueError("No position selected. Please seed positions first.")

        user_id = int(data["user_id"])
        team_id = int(data["team_id"])
        position_id = int(data["position_id"])

        async with self.session_maker() as session:
            user = await session.get(User, user_id)
            if user is None or user.is_deleted:
                raise ValueError("Selected user does not exist or has been deleted.")

            team = await session.get(Team, team_id)
            if team is None or team.is_deleted:
                raise ValueError("Selected team does not exist or has been deleted.")

            position = await session.get(Position, position_id)
            if position is None:
                raise ValueError("Selected position does not exist.")

            existing_query = select(TeamMember.id).where(
                TeamMember.user_id == user_id,
                TeamMember.team_id == team_id,
                TeamMember.left_at.is_(None),
            )
            if not is_created and model is not None:
                existing_query = existing_query.where(TeamMember.id != model.id)

            existing = await session.execute(existing_query)
            if existing.scalar_one_or_none() is not None:
                raise ValueError("User is already an active member of this team.")

    async def delete_model(self, request: Request, pk: str) -> None:
        """End an active membership while preserving its history.

        Args:
            request: The incoming request object.
            pk: Primary key (ID) of the team membership to end.

        Raises:
            ValueError: If the active membership does not exist.
        """
        async with local_session() as db:
            membership = await db.get(TeamMember, int(pk))
            if membership is None or membership.left_at is not None:
                raise ValueError(f"Active team membership with ID {pk} not found.")

            await TeamService().remove_member(
                team_id=membership.team_id,
                user_id=membership.user_id,
                db=db,
            )
