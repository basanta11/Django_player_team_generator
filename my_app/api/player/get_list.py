## /////////////////////////////////////////////////////////////////////////////
## YOU CAN FREELY MODIFY THE CODE BELOW IN ORDER TO COMPLETE THE TASK
## /////////////////////////////////////////////////////////////////////////////

from typing import Any, Dict, List

from django.http.response import JsonResponse
from rest_framework.request import Request
from rest_framework import status

from my_app.models.player import Player


def _serialize_player(player: Player) -> Dict[str, Any]:
    """
    Serialize a Player with its skills to the JSON structure required by the spec.
    """
    skills: List[Dict[str, Any]] = []
    for ps in player.playerSkills.all():
        skills.append(
            {
                "id": ps.id,
                "skill": ps.skill,
                "value": ps.value,
                "playerId": player.id,
            }
        )

    return {
        "id": player.id,
        "name": player.name,
        "position": player.position,
        "playerSkills": skills,
    }


def get_player_list_handler(request: Request):
    """
    Handle GET /api/player
    """
    # Fetch all players with their skills in one go for efficiency
    players_qs = (
        Player.objects
        .all()
        .prefetch_related("playerSkills")
        .order_by("id")
    )

    data = [_serialize_player(player) for player in players_qs]

    # Even if there are no players, we return an empty list with 200 OK
    return JsonResponse(data, status=status.HTTP_200_OK, safe=False)
