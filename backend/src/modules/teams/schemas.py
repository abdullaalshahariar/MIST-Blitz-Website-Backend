
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import BaseModel, ConfigDict, Field

from ..common.schemas import EncodableText, PartialUpdate, PersistentDeletion, TimestampSchema


class TeamCreate(EncodableText):
    """Schema for creating a team."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, Field(min_length=2, max_length=100)]


class TeamUpdate(EncodableText, PartialUpdate):
    """Schema for updating team information."""

    model_config = ConfigDict(extra="forbid")

    NOT_NULLABLE: ClassVar[tuple[str, ...]] = ("name",)

    name: Annotated[str | None, Field(min_length=2, max_length=100)] = None


class TeamRead(TimestampSchema, PersistentDeletion):
    """Schema for reading team information."""

    id: int
    name: str


class PositionRead(TimestampSchema):
    """Schema for reading predefined positions."""

    id: int
    name: str


class TeamMemberCreate(BaseModel):
    """Schema for adding a user to a team."""

    model_config = ConfigDict(extra="forbid")

    user_id: int
    position_id: int


class TeamMemberUpdate(BaseModel):
    """Schema for changing a member's position."""

    model_config = ConfigDict(extra="forbid")

    position_id: int


class TeamMemberRead(BaseModel):
    """Schema for reading team membership information."""

    id: int
    user_id: int
    team_id: int
    position_id: int
    joined_at: datetime
    left_at: datetime | None = None
