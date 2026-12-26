from fastcrud import FastCRUD

from .models import Position, Team, TeamMember

crud_teams: FastCRUD = FastCRUD(Team)
crud_positions: FastCRUD = FastCRUD(Position)
crud_team_members: FastCRUD = FastCRUD(TeamMember)