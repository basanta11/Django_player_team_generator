## /////////////////////////////////////////////////////////////////////////////
## TESTING AREA
## THIS IS AN AREA WHERE YOU CAN TEST YOUR WORK AND WRITE YOUR TESTS
## /////////////////////////////////////////////////////////////////////////////
from rest_framework.test import APITestCase, RequestsClient

from ..models.player import Player
from ..models.player_skill import PlayerSkill


BASE_URL = "http://testserver/api/team/process"


class ProcessTeamTestCase(APITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.client = RequestsClient()

    def setUp(self):
        Player.objects.all().delete()
        PlayerSkill.objects.all().delete()

    # ---------------------------------------------------
    # BASIC VALIDATION
    # ---------------------------------------------------
    def test_body_must_be_non_empty_list(self):
        # Not a list
        data = {"position": "defender"}
        response = self.client.post(BASE_URL, data=data, format="json")

        assert response.status_code == 400
        assert response.json()["message"].startswith("Invalid value for body:")

        # Empty list
        data = []
        response = self.client.post(BASE_URL, data=data, format="json")
        assert response.status_code == 400
        assert response.json()["message"] == "Invalid value for body: []"

    def test_requirement_must_be_object(self):
        data = ["not an object"]
        response = self.client.post(BASE_URL, data=data, format="json")

        assert response.status_code == 400
        assert response.json()["message"].startswith("Invalid value for requirement:")

    def test_invalid_position_in_requirement(self):
        data = [
            {
                "position": "goalkeeper",  # invalid
                "mainSkill": "speed",
                "numberOfPlayers": 1,
            }
        ]

        response = self.client.post(BASE_URL, data=data, format="json")
        assert response.status_code == 400
        assert response.json()["message"] == "Invalid value for position: goalkeeper"

    def test_invalid_main_skill_in_requirement(self):
        data = [
            {
                "position": "defender",
                "mainSkill": "magic",  # invalid
                "numberOfPlayers": 1,
            }
        ]

        response = self.client.post(BASE_URL, data=data, format="json")
        assert response.status_code == 400
        assert response.json()["message"] == "Invalid value for mainSkill: magic"

    def test_invalid_number_of_players_in_requirement(self):
        data = [
            {
                "position": "defender",
                "mainSkill": "speed",
                "numberOfPlayers": 0,  # must be >= 1
            }
        ]

        response = self.client.post(BASE_URL, data=data, format="json")
        assert response.status_code == 400
        assert response.json()["message"] == "Invalid value for numberOfPlayers: 0"

    def test_duplicate_position_mainskill_combination_not_allowed(self):
        data = [
            {
                "position": "defender",
                "mainSkill": "speed",
                "numberOfPlayers": 1,
            },
            {
                "position": "defender",
                "mainSkill": "speed",
                "numberOfPlayers": 1,
            },
        ]

        response = self.client.post(BASE_URL, data=data, format="json")
        assert response.status_code == 400
        assert response.json()["message"] == "Invalid value for mainSkill: speed"

    # ---------------------------------------------------
    # INSUFFICIENT PLAYERS RULE
    # ---------------------------------------------------
    def test_insufficient_players_for_position_returns_error(self):
        # No defenders at all
        data = [
            {
                "position": "defender",
                "mainSkill": "speed",
                "numberOfPlayers": 1,
            }
        ]

        response = self.client.post(BASE_URL, data=data, format="json")
        assert response.status_code == 400
        assert response.json()["message"] == "Insufficient number of players for position: defender"

        # Create only 1 defender but ask for 2
        d1 = Player.objects.create(name="d1", position="defender")
        PlayerSkill.objects.create(player=d1, skill="speed", value=50)

        data = [
            {
                "position": "defender",
                "mainSkill": "speed",
                "numberOfPlayers": 2,
            }
        ]
        response = self.client.post(BASE_URL, data=data, format="json")
        assert response.status_code == 400
        assert response.json()["message"] == "Insufficient number of players for position: defender"

    # ---------------------------------------------------
    # MAIN SKILL SELECTION
    # ---------------------------------------------------
    def test_selects_highest_player_by_main_skill(self):
        # defender 1: strength 60
        d1 = Player.objects.create(name="d1", position="defender")
        PlayerSkill.objects.create(player=d1, skill="strength", value=60)

        # defender 2: strength 80
        d2 = Player.objects.create(name="d2", position="defender")
        PlayerSkill.objects.create(player=d2, skill="strength", value=80)

        data = [
            {
                "position": "defender",
                "mainSkill": "strength",
                "numberOfPlayers": 1,
            }
        ]

        response = self.client.post(BASE_URL, data=data, format="json")
        assert response.status_code == 200

        players = response.json()
        assert len(players) == 1
        assert players[0]["name"] == "d2"
        assert players[0]["position"] == "defender"

    # ---------------------------------------------------
    # FALLBACK WHEN NO ONE HAS THE MAIN SKILL
    # ---------------------------------------------------
    def test_fallback_to_highest_any_skill_when_main_skill_absent(self):
        # This setup mirrors the spec example:
        # player 1: {stamina: 90, speed: 100, strength: 20}
        p1 = Player.objects.create(name="p1", position="defender")
        PlayerSkill.objects.create(player=p1, skill="stamina", value=90)
        PlayerSkill.objects.create(player=p1, skill="speed", value=100)
        PlayerSkill.objects.create(player=p1, skill="strength", value=20)

        # player 2: {stamina: 80, speed: 80, strength: 80}
        p2 = Player.objects.create(name="p2", position="defender")
        PlayerSkill.objects.create(player=p2, skill="stamina", value=80)
        PlayerSkill.objects.create(player=p2, skill="speed", value=80)
        PlayerSkill.objects.create(player=p2, skill="strength", value=80)

        # player 3: {stamina: 95, speed: 90, strength: 50}
        p3 = Player.objects.create(name="p3", position="defender")
        PlayerSkill.objects.create(player=p3, skill="stamina", value=95)
        PlayerSkill.objects.create(player=p3, skill="speed", value=90)
        PlayerSkill.objects.create(player=p3, skill="strength", value=50)

        # Request defender with "defense" mainSkill (none has defense)
        data = [
            {
                "position": "defender",
                "mainSkill": "defense",
                "numberOfPlayers": 1,
            }
        ]

        response = self.client.post(BASE_URL, data=data, format="json")
        assert response.status_code == 200

        players = response.json()
        assert len(players) == 1
        # Should pick player with highest single skill value: p1 (speed 100)
        assert players[0]["name"] == "p1"

    # ---------------------------------------------------
    # MULTIPLE PLAYERS REQUIRED (COMBINED MAIN + FALLBACK)
    # ---------------------------------------------------
    def test_uses_main_skill_then_fallback_to_fill_slots(self):
        # d1: strength 90
        d1 = Player.objects.create(name="d1", position="defender")
        PlayerSkill.objects.create(player=d1, skill="strength", value=90)

        # d2: no strength, but speed 95
        d2 = Player.objects.create(name="d2", position="defender")
        PlayerSkill.objects.create(player=d2, skill="speed", value=95)

        # Ask for 2 defenders by mainSkill=strength
        data = [
            {
                "position": "defender",
                "mainSkill": "strength",
                "numberOfPlayers": 2,
            }
        ]

        response = self.client.post(BASE_URL, data=data, format="json")
        assert response.status_code == 200

        players = response.json()
        names = {p["name"] for p in players}
        # Should include both d1 (has strength) and d2 (fallback via speed)
        assert names == {"d1", "d2"}

    # ---------------------------------------------------
    # NO PLAYER REUSE ACROSS REQUIREMENTS
    # ---------------------------------------------------
    def test_same_player_is_not_reused_for_different_requirements(self):
        # d1: strength 90, speed 90
        d1 = Player.objects.create(name="d1", position="defender")
        PlayerSkill.objects.create(player=d1, skill="strength", value=90)
        PlayerSkill.objects.create(player=d1, skill="speed", value=90)

        # d2: strength 80, speed 85
        d2 = Player.objects.create(name="d2", position="defender")
        PlayerSkill.objects.create(player=d2, skill="strength", value=80)
        PlayerSkill.objects.create(player=d2, skill="speed", value=85)

        data = [
            {
                "position": "defender",
                "mainSkill": "strength",
                "numberOfPlayers": 1,
            },
            {
                "position": "defender",
                "mainSkill": "speed",
                "numberOfPlayers": 1,
            },
        ]

        response = self.client.post(BASE_URL, data=data, format="json")
        assert response.status_code == 200

        players = response.json()
        assert len(players) == 2

        names = {p["name"] for p in players}
        # If reuse were allowed, both might be d1; we require distinct players
        assert names == {"d1", "d2"}

    # ---------------------------------------------------
    # SAME MAIN SKILL FOR DIFFERENT POSITIONS IS ALLOWED
    # ---------------------------------------------------
    def test_same_main_skill_for_different_positions_is_allowed(self):
        # defender with speed 70
        d = Player.objects.create(name="d", position="defender")
        PlayerSkill.objects.create(player=d, skill="speed", value=70)

        # midfielder with speed 80
        m = Player.objects.create(name="m", position="midfielder")
        PlayerSkill.objects.create(player=m, skill="speed", value=80)

        data = [
            {
                "position": "defender",
                "mainSkill": "speed",
                "numberOfPlayers": 1,
            },
            {
                "position": "midfielder",
                "mainSkill": "speed",
                "numberOfPlayers": 1,
            },
        ]

        response = self.client.post(BASE_URL, data=data, format="json")
        assert response.status_code == 200

        players = response.json()
        assert len(players) == 2

        names = {p["name"] for p in players}
        assert names == {"d", "m"}
