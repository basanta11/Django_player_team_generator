## /////////////////////////////////////////////////////////////////////////////
## TESTING AREA
## THIS IS AN AREA WHERE YOU CAN TEST YOUR WORK AND WRITE YOUR TESTS
## /////////////////////////////////////////////////////////////////////////////
from rest_framework.test import APITestCase, RequestsClient
from rest_framework import status

from ..models.player import Player
from ..models.player_skill import PlayerSkill


BASE_URL = "http://testserver/api/player"


class CreatePlayerTestCase(APITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.client = RequestsClient()

    def setUp(self):
        Player.objects.all().delete()
        PlayerSkill.objects.all().delete()

    # ---------------------------------------------------
    # SUCCESS CASE
    # ---------------------------------------------------
    def test_create_player_success(self):
        data = {
            'name': 'player one',
            'position': 'midfielder',
            'playerSkills': [
                {'skill': 'attack', 'value': 60},
                {'skill': 'speed', 'value': 80},
            ]
        }

        response = self.client.post(BASE_URL, data=data, format='json')
        assert response.status_code == 200

        body = response.json()
        assert body["name"] == "player one"
        assert body["position"] == "midfielder"
        assert len(body["playerSkills"]) == 2

    # ---------------------------------------------------
    # POSITION VALIDATION
    # ---------------------------------------------------
    def test_invalid_position(self):
        data = {
            'name': 'p1',
            'position': 'goalkeeper',  # invalid
            'playerSkills': [{'skill': 'attack', 'value': 60}],
        }
        response = self.client.post(BASE_URL, data=data, format='json')

        assert response.status_code == 400
        assert response.json()["message"] == "Invalid value for position: goalkeeper"

    def test_missing_position(self):
        data = {
            'name': 'p1',
            'playerSkills': [{'skill': 'attack', 'value': 60}],
        }
        response = self.client.post(BASE_URL, data=data, format='json')
        assert response.json()["message"] == "Invalid value for position: None"

    # ---------------------------------------------------
    # NAME VALIDATION
    # ---------------------------------------------------
    def test_missing_name(self):
        data = {
            'position': 'defender',
            'playerSkills': [{'skill': 'speed', 'value': 50}],
        }
        response = self.client.post(BASE_URL, data=data, format='json')

        assert response.json()["message"] == "Invalid value for name: None"

    def test_blank_name(self):
        data = {
            'name': '',
            'position': 'defender',
            'playerSkills': [{'skill': 'speed', 'value': 50}],
        }
        response = self.client.post(BASE_URL, data=data, format='json')
        assert response.json()["message"] == "Invalid value for name: "

    # ---------------------------------------------------
    # playerSkills VALIDATION
    # ---------------------------------------------------
    def test_missing_player_skills(self):
        data = {
            'name': 'p1',
            'position': 'forward'
        }
        response = self.client.post(BASE_URL, data=data, format='json')
        assert response.json()["message"] == "Invalid value for playerSkills: None"

    def test_empty_player_skills(self):
        data = {
            'name': 'p1',
            'position': 'midfielder',
            'playerSkills': []
        }
        response = self.client.post(BASE_URL, data=data, format='json')
        assert response.json()["message"] == "Invalid value for playerSkills: []"

    def test_skill_entry_not_a_dict(self):
        data = {
            'name': 'p1',
            'position': 'defender',
            'playerSkills': ["not an object"]
        }
        response = self.client.post(BASE_URL, data=data, format='json')

        assert response.json()["message"] == "Invalid value for skill: None"

    # ---------------------------------------------------
    # INDIVIDUAL SKILL VALIDATION
    # ---------------------------------------------------
    def test_missing_skill_field(self):
        data = {
            'name': 'abc',
            'position': 'forward',
            'playerSkills': [{'value': 50}]
        }
        response = self.client.post(BASE_URL, data=data, format='json')

        assert response.json()["message"] == "Invalid value for skill: None"

    def test_invalid_skill_name(self):
        data = {
            'name': 'abc',
            'position': 'forward',
            'playerSkills': [{'skill': 'power', 'value': 20}]
        }

        response = self.client.post(BASE_URL, data=data, format='json')
        assert response.json()["message"] == "Invalid value for skill: power"

    def test_missing_value_field(self):
        data = {
            'name': 'abc',
            'position': 'forward',
            'playerSkills': [{'skill': 'speed'}]
        }

        response = self.client.post(BASE_URL, data=data, format='json')
        assert response.json()["message"] == "Invalid value for value: None"

    def test_invalid_value_type(self):
        data = {
            'name': 'abc',
            'position': 'forward',
            'playerSkills': [{'skill': 'attack', 'value': "80"}]
        }

        response = self.client.post(BASE_URL, data=data, format='json')
        assert response.json()["message"] == "Invalid value for value: 80"

    def test_value_out_of_range(self):
        data = {
            'name': 'abc',
            'position': 'forward',
            'playerSkills': [{'skill': 'attack', 'value': 200}]
        }

        response = self.client.post(BASE_URL, data=data, format='json')
        assert response.json()["message"] == "Invalid value for value: 200"

    # ---------------------------------------------------
    # DUPLICATE SKILLS
    # ---------------------------------------------------
    def test_duplicate_skills(self):
        data = {
            'name': 'abc',
            'position': 'forward',
            'playerSkills': [
                {'skill': 'speed', 'value': 40},
                {'skill': 'speed', 'value': 90},
            ]
        }
        response = self.client.post(BASE_URL, data=data, format='json')

        assert response.json()["message"] == "Invalid value for skill: speed"

    # ---------------------------------------------------
    # ONLY FIRST ERROR SHOULD BE RETURNED
    # ---------------------------------------------------
    def test_only_first_error_returned(self):
        data = {
            'name': '',
            'position': 'goalkeeper',  # also invalid
            'playerSkills': [{'skill': 'power', 'value': -10}]
        }

        # First error should be "name"
        response = self.client.post(BASE_URL, data=data, format='json')
        assert response.json()["message"] == "Invalid value for name: "
