## /////////////////////////////////////////////////////////////////////////////
## TESTING AREA
## THIS IS AN AREA WHERE YOU CAN TEST YOUR WORK AND WRITE YOUR TESTS
## /////////////////////////////////////////////////////////////////////////////
from rest_framework.test import APITestCase, RequestsClient

from ..models.player import Player
from ..models.player_skill import PlayerSkill


BASE_URL = "http://testserver/api/player"
VALID_TOKEN = "Bearer SkFabTZibXE1aE14ckpQUUxHc2dnQ2RzdlFRTTM2NFE2cGI4d3RQNjZmdEFITmdBQkE="


class DeletePlayerTestCase(APITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.client = RequestsClient()

    def setUp(self):
        Player.objects.all().delete()
        PlayerSkill.objects.all().delete()

        # Base player for delete tests
        self.player = Player.objects.create(name="to delete", position="defender")

    # ---------------------------------------------------
    # AUTHORIZATION TESTS
    # ---------------------------------------------------
    def test_delete_without_authorization_header_returns_401(self):
        url = f"{BASE_URL}/{self.player.id}"

        response = self.client.delete(url)

        assert response.status_code == 401
        body = response.json()
        assert body["message"] == "Unauthorized"

        # Ensure player still exists
        assert Player.objects.filter(id=self.player.id).exists()

    def test_delete_with_invalid_token_returns_401(self):
        url = f"{BASE_URL}/{self.player.id}"

        response = self.client.delete(
            url,
            headers={"Authorization": "Bearer WRONGTOKEN"},
        )

        assert response.status_code == 401
        body = response.json()
        assert body["message"] == "Unauthorized"
        assert Player.objects.filter(id=self.player.id).exists()

    # ---------------------------------------------------
    # NOT FOUND TEST
    # ---------------------------------------------------
    def test_delete_non_existing_player_returns_404(self):
        url = f"{BASE_URL}/999999"

        response = self.client.delete(
            url,
            headers={"Authorization": VALID_TOKEN},
        )

        assert response.status_code == 404
        body = response.json()
        assert body["message"] == "Player not found"

    # ---------------------------------------------------
    # SUCCESS CASE
    # ---------------------------------------------------
    def test_delete_player_success_returns_204_and_removes_player(self):
        url = f"{BASE_URL}/{self.player.id}"

        response = self.client.delete(
            url,
            headers={"Authorization": VALID_TOKEN},
        )

        assert response.status_code == 204

        # No body expected for 204, but RequestsClient may give empty string / None
        # Just assert player is actually gone
        assert not Player.objects.filter(id=self.player.id).exists()
