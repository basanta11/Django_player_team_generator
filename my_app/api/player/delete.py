## /////////////////////////////////////////////////////////////////////////////
## YOU CAN FREELY MODIFY THE CODE BELOW IN ORDER TO COMPLETE THE TASK
## /////////////////////////////////////////////////////////////////////////////

from typing import Any

from django.http.response import JsonResponse, HttpResponse
from rest_framework.request import Request
from rest_framework import status

from my_app.models.player import Player

EXPECTED_TOKEN = "Bearer SkFabTZibXE1aE14ckpQUUxHc2dnQ2RzdlFRTTM2NFE2cGI4d3RQNjZmdEFITmdBQkE="


def delete_player_handler(request: Request, id: Any):
    """
    DELETE /api/player/{id}
    Strict Bearer token check.
    204 on success, 404 if player missing, 401 if token invalid.
    """

    # ---------------------------
    # Validate Authorization Header
    # ---------------------------
    auth_header = request.headers.get("Authorization") or request.META.get("HTTP_AUTHORIZATION")

    if auth_header != EXPECTED_TOKEN:
        return JsonResponse(
            {"message": "Unauthorized"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    # ---------------------------
    # Validate Player Existence
    # ---------------------------
    try:
        player = Player.objects.get(pk=id)
    except Player.DoesNotExist:
        return JsonResponse(
            {"message": "Player not found"},
            status=status.HTTP_404_NOT_FOUND,
        )

    # ---------------------------
    # Delete Player
    # ---------------------------
    player.delete()

    # 204 must have NO BODY
    return HttpResponse(status=status.HTTP_204_NO_CONTENT)
