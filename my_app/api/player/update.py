## /////////////////////////////////////////////////////////////////////////////
## YOU CAN FREELY MODIFY THE CODE BELOW IN ORDER TO COMPLETE THE TASK
## /////////////////////////////////////////////////////////////////////////////
from typing import Any, Dict, List

from django.http.response import JsonResponse
from rest_framework.request import Request
from rest_framework import status

from my_app.models.player import Player
from my_app.models.player_skill import PlayerSkill

ALLOWED_POSITIONS = {"defender", "midfielder", "forward"}
ALLOWED_SKILLS = {"defense", "attack", "speed", "strength", "stamina"}
MIN_SKILL_VALUE = 0
MAX_SKILL_VALUE = 100


def _error_response(field: str, value: Any, status_code=status.HTTP_400_BAD_REQUEST):
    return JsonResponse(
        {"message": f"Invalid value for {field}: {value}"},
        status=status_code,
    )


def _validate_player_payload(payload: Dict[str, Any]):
    # name
    if "name" not in payload:
        return False, _error_response("name", None)

    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        return False, _error_response("name", name)

    # position
    if "position" not in payload:
        return False, _error_response("position", None)

    position = payload.get("position")
    if position not in ALLOWED_POSITIONS:
        return False, _error_response("position", position)

    # playerSkills
    if "playerSkills" not in payload:
        return False, _error_response("playerSkills", None)

    skills = payload.get("playerSkills")
    if not isinstance(skills, list) or len(skills) == 0:
        return False, _error_response("playerSkills", skills)

    seen = set()

    for entry in skills:
        if not isinstance(entry, dict):
            return False, _error_response("skill", None)

        if "skill" not in entry:
            return False, _error_response("skill", None)

        skill_name = entry.get("skill")
        if skill_name not in ALLOWED_SKILLS:
            return False, _error_response("skill", skill_name)

        if skill_name in seen:
            return False, _error_response("skill", skill_name)
        seen.add(skill_name)

        if "value" not in entry:
            return False, _error_response("value", None)

        value = entry.get("value")
        if not isinstance(value, int):
            return False, _error_response("value", value)

        if value < MIN_SKILL_VALUE or value > MAX_SKILL_VALUE:
            return False, _error_response("value", value)

    return True, None


def _serialize_player(player: Player) -> Dict[str, Any]:
    skills = []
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


def update_player_handler(request: Request, id: Any):
    payload = request.data

    is_valid, error_response = _validate_player_payload(payload)
    if not is_valid:
        return error_response

    # Player must exist
    try:
        player = Player.objects.get(pk=id)
    except Player.DoesNotExist:
        return JsonResponse(
            {"message": "Player not found"},
            status=status.HTTP_404_NOT_FOUND,
        )

    # Update basic fields
    player.name = payload["name"].strip()
    player.position = payload["position"]
    player.save()

    # Replace skills entirely
    PlayerSkill.objects.filter(player=player).delete()

    for entry in payload["playerSkills"]:
        PlayerSkill.objects.create(
            player=player,
            skill=entry["skill"],
            value=entry["value"],
        )

    player.refresh_from_db()
    return JsonResponse(_serialize_player(player), status=status.HTTP_200_OK)
