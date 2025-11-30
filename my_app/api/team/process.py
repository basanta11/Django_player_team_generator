## /////////////////////////////////////////////////////////////////////////////
## YOU CAN FREELY MODIFY THE CODE BELOW IN ORDER TO COMPLETE THE TASK
## /////////////////////////////////////////////////////////////////////////////
## /////////////////////////////////////////////////////////////////////////////
## YOU CAN FREELY MODIFY THE CODE BELOW IN ORDER TO COMPLETE THE TASK
## /////////////////////////////////////////////////////////////////////////////

from typing import Any, Dict, List, Tuple, Set

from django.http.response import JsonResponse
from rest_framework.request import Request
from rest_framework import status

from my_app.models.player import Player
from my_app.models.player_skill import PlayerSkill

ALLOWED_POSITIONS = {"defender", "midfielder", "forward"}
ALLOWED_SKILLS = {"defense", "attack", "speed", "strength", "stamina"}


def _error_response(field: str, value: Any, status_code: int = status.HTTP_400_BAD_REQUEST):
    """
    MUST match the error pattern used everywhere else:

    {
        "message": "Invalid value for position: midfielder1"
    }
    """
    return JsonResponse(
        {"message": f"Invalid value for {field}: {value}"},
        status=status_code,
    )


def _validate_requirements(payload: Any):
    """
    Validate the body for /api/team/process.

    Body must be a non-empty list of objects:
    {
        "position": "defender",
        "mainSkill": "speed",
        "numberOfPlayers": 2
    }

    - position ∈ ALLOWED_POSITIONS
    - mainSkill ∈ ALLOWED_SKILLS
    - numberOfPlayers: int >= 1
    - (position, mainSkill) combination must be unique in the list
    """
    # body must be a non-empty list
    if not isinstance(payload, list) or len(payload) == 0:
        return False, _error_response("body", payload)

    seen_combinations: Set[Tuple[str, str]] = set()

    for requirement in payload:
        if not isinstance(requirement, dict):
            return False, _error_response("requirement", requirement)

        # position
        if "position" not in requirement:
            return False, _error_response("position", None)
        position = requirement.get("position")
        if position not in ALLOWED_POSITIONS:
            return False, _error_response("position", position)

        # mainSkill
        if "mainSkill" not in requirement:
            return False, _error_response("mainSkill", None)
        main_skill = requirement.get("mainSkill")
        if main_skill not in ALLOWED_SKILLS:
            return False, _error_response("mainSkill", main_skill)

        # numberOfPlayers
        if "numberOfPlayers" not in requirement:
            return False, _error_response("numberOfPlayers", None)
        number_of_players = requirement.get("numberOfPlayers")
        if not isinstance(number_of_players, int) or number_of_players < 1:
            return False, _error_response("numberOfPlayers", number_of_players)

        # same (position, mainSkill) only once
        combo = (position, main_skill)
        if combo in seen_combinations:
            # spec says combo is not allowed twice; treat as invalid mainSkill
            return False, _error_response("mainSkill", main_skill)
        seen_combinations.add(combo)

    return True, None


def _serialize_selected_player(player: Player) -> Dict[str, Any]:
    """
    For /api/team/process the example omits ids and playerId.
    We return ALL skills for the selected player.
    """
    skills: List[Dict[str, Any]] = []
    for ps in player.playerSkills.all():
        skills.append(
            {
                "skill": ps.skill,
                "value": ps.value,
            }
        )

    return {
        "name": player.name,
        "position": player.position,
        "playerSkills": skills,
    }


def _max_skill_value_for_player(player: Player) -> int:
    """
    Max skill value across all skills for a player.
    Used for rule #4 fallback (no players with desired mainSkill).
    Assumes playerSkills prefetched.
    """
    max_val: int | None = None
    for ps in player.playerSkills.all():
        if max_val is None or ps.value > max_val:
            max_val = ps.value
    return max_val or 0


def _select_players_for_requirement(
    position: str,
    main_skill: str,
    number_of_players: int,
    already_used_ids: Set[int],
):
    """
    Implements rules 1, 3, 4, 5, 6 + “no same player twice”.

    - Only players with the correct position.
    - Cannot reuse a player already picked for a previous requirement.
    - Prefer players that have the requested mainSkill, sorted by that value desc.
    - If not enough players with mainSkill, fill remaining slots using rule #4:
      pick players by highest skill value across any of their skills.
    - If even then we cannot fill number_of_players, return error
      “Insufficient number of players for position: {position}”.
    """
    # All players for this position that are not already used
    position_players = (
        Player.objects
        .filter(position=position)
        .exclude(id__in=already_used_ids)
        .prefetch_related("playerSkills")
    )

    total_available = position_players.count()
    if total_available < number_of_players:
        # Rule #6: not enough players in this position
        return [], JsonResponse(
            {"message": f"Insufficient number of players for position: {position}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Players that actually have the requested mainSkill
    players_with_main_skill: List[Tuple[Player, int]] = []

    for player in position_players:
        main_skill_values = [
            ps.value
            for ps in player.playerSkills.all()
            if ps.skill == main_skill
        ]
        if main_skill_values:
            players_with_main_skill.append((player, max(main_skill_values)))

    selected: List[Player] = []

    # Step 1: use players that have the mainSkill, sorted by that value (desc)
    if players_with_main_skill:
        players_with_main_skill.sort(key=lambda t: (-t[1], t[0].id))
        for player, _ in players_with_main_skill:
            if len(selected) >= number_of_players:
                break
            selected.append(player)

    # Step 2: if we still need more, rule #4 fallback (any skill, max value)
    remaining_slots = number_of_players - len(selected)
    if remaining_slots > 0:
        already_selected_ids = {p.id for p in selected}
        remaining_candidates: List[Player] = [
            p for p in position_players
            if p.id not in already_selected_ids
        ]

        candidates_with_max: List[Tuple[Player, int]] = [
            (p, _max_skill_value_for_player(p)) for p in remaining_candidates
        ]
        candidates_with_max.sort(key=lambda t: (-t[1], t[0].id))

        for player, _ in candidates_with_max:
            if len(selected) >= number_of_players:
                break
            selected.append(player)

    # Safety check (per rule #5 + #6)
    if len(selected) < number_of_players:
        return [], JsonResponse(
            {"message": f"Insufficient number of players for position: {position}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return selected, None


def team_process_handler(request: Request):
    """
    POST /api/team/process

    Body: list of requirements, each like:
    {
        "position": "defender",
        "mainSkill": "speed",
        "numberOfPlayers": 2
    }

    Returns: list of selected players, no duplicates, following the rules.
    """
    payload = request.data

    is_valid, error_response = _validate_requirements(payload)
    if not is_valid:
        return error_response

    used_player_ids: Set[int] = set()
    result: List[Dict[str, Any]] = []

    for requirement in payload:
        position = requirement["position"]
        main_skill = requirement["mainSkill"]
        number_of_players = requirement["numberOfPlayers"]

        selected_players, error = _select_players_for_requirement(
            position=position,
            main_skill=main_skill,
            number_of_players=number_of_players,
            already_used_ids=used_player_ids,
        )
        if error is not None:
            return error

        for player in selected_players:
            used_player_ids.add(player.id)
            result.append(_serialize_selected_player(player))

    return JsonResponse(result, status=status.HTTP_200_OK, safe=False)
