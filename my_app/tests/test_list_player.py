## /////////////////////////////////////////////////////////////////////////////
## TESTING AREA
## THIS IS AN AREA WHERE YOU CAN TEST YOUR WORK AND WRITE YOUR TESTS
## /////////////////////////////////////////////////////////////////////////////
from rest_framework.test import APITestCase, RequestsClient

from ..models.player import Player
from ..models.player_skill import PlayerSkill


BASE_URL = "http://testserver/api/player"


class ListPlayersTestCase(APITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.client = RequestsClient()

    def setUp(self):
        Player.objects.all().delete()
        PlayerSkill.objects.all().delete()

    # ---------------------------------------------------
    # EMPTY LIST
    # ---------------------------------------------------
    def test_list_empty_returns_empty_array(self):
        response = self.client.get(BASE_URL)

        assert response.status_code == 200
        assert response.json() == []

    # ---------------------------------------------------
    # SINGLE PLAYER LIST
    # ---------------------------------------------------
    def test_list_single_player(self):
        p = Player.objects.create(name="player1", position="midfielder")
        PlayerSkill.objects.create(player=p, skill="speed", value=80)

        response = self.client.get(BASE_URL)
        assert response.status_code == 200

        body = response.json()
        assert len(body) == 1

        item = body[0]
        assert item["name"] == "player1"
        assert item["position"] == "midfielder"
        assert len(item["playerSkills"]) == 1

        skill = item["playerSkills"][0]
        assert skill["skill"] == "speed"
        assert skill["value"] == 80
        assert skill["playerId"] == p.id
        assert "id" in skill

    # ---------------------------------------------------
    # MULTIPLE PLAYERS
    # ---------------------------------------------------
    def test_list_multiple_players(self):
        p1 = Player.objects.create(name="A", position="defender")
        PlayerSkill.objects.create(player=p1, skill="speed", value=30)

        p2 = Player.objects.create(name="B", position="forward")
        PlayerSkill.objects.create(player=p2, skill="attack", value=60)

        response = self.client.get(BASE_URL)
        assert response.status_code == 200

        body = response.json()
        assert len(body) == 2

        # players must be ordered by id (as your handler does)
        assert body[0]["id"] == p1.id
        assert body[1]["id"] == p2.id

        # Validate p1
        assert body[0]["name"] == "A"
        assert body[0]["position"] == "defender"
        assert len(body[0]["playerSkills"]) == 1

        # Validate p2
        assert body[1]["name"] == "B"
        assert body[1]["position"] == "forward"
        assert len(body[1]["playerSkills"]) == 1

    # ---------------------------------------------------
    # CORRECT STRUCTURE OF EACH RETURNED PLAYER
    # ---------------------------------------------------
    def test_list_returns_correct_fields(self):
        p = Player.objects.create(name="TestName", position="midfielder")
        PlayerSkill.objects.create(player=p, skill="strength", value=55)

        response = self.client.get(BASE_URL)
        assert response.status_code == 200

        player = response.json()[0]

        # Required fields
        assert set(player.keys()) == {"id", "name", "position", "playerSkills"}

        skill = player["playerSkills"][0]
        assert set(skill.keys()) == {"id", "skill", "value", "playerId"}
