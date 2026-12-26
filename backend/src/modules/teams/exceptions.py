
"""Team-related errors."""

from ..common.exceptions import ResourceNotFoundError


class TeamNotFoundError(ResourceNotFoundError):
    """Raised when a team cannot be found."""

    public_detail = "Team not found."


class TeamMemberNotFoundError(ResourceNotFoundError):
    """Raised when a team membership cannot be found."""

    public_detail = "Team membership not found."


class PositionNotFoundError(ResourceNotFoundError):
    """Raised when a position cannot be found."""

    public_detail = "Position not found."
