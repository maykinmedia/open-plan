import uuid

from django.urls import reverse

from rest_framework import status
from rest_framework.test import APIClient

from openplan.plannen.models.factories.voortgang import VoortgangFactory

from ...models.voortgang import Voortgang
from .api_testcase import APITestCase


class VoortgangAPITests(APITestCase):
    def setUp(self):
        super().setUp()

        self.data = {
            "naam": "Test Voortgang",
            "omschrijving": "Beschrijving test voortgang",
        }

    def test_create_voortgang(self):
        url = reverse("plannen:voortgang-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        voortgang = Voortgang.objects.get(uuid=response.data["uuid"])
        self.assertEqual(voortgang.naam, "Test Voortgang")
        self.assertEqual(voortgang.omschrijving, "Beschrijving test voortgang")

    def test_list_voortgangen(self):
        VoortgangFactory.create_batch(3)

        url = reverse("plannen:voortgang-list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()["results"]
        self.assertEqual(len(data), 3)

        for voortgang_data in data:
            self.assertIn("uuid", voortgang_data)
            self.assertIn("naam", voortgang_data)
            self.assertIn("omschrijving", voortgang_data)

    def test_retrieve_voortgang(self):
        voortgang = VoortgangFactory.create()

        url = reverse("plannen:voortgang-detail", kwargs={"uuid": voortgang.uuid})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["uuid"], str(voortgang.uuid))
        self.assertEqual(response.data["naam"], voortgang.naam)
        self.assertEqual(response.data["omschrijving"], voortgang.omschrijving)

    def test_update_voortgang(self):
        voortgang = VoortgangFactory.create()

        url = reverse("plannen:voortgang-detail", kwargs={"uuid": voortgang.uuid})
        data = {
            "naam": "Test update Voortgang",
            "omschrijving": "Beschrijving update test",
        }

        response = self.client.put(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        voortgang.refresh_from_db()
        self.assertEqual(voortgang.naam, "Test update Voortgang")
        self.assertEqual(voortgang.omschrijving, "Beschrijving update test")

    def test_partial_update_voortgang(self):
        voortgang = VoortgangFactory.create()
        original_omschrijving = voortgang.omschrijving

        url = reverse("plannen:voortgang-detail", kwargs={"uuid": voortgang.uuid})
        data = {"naam": "New voortgang naam"}

        response = self.client.patch(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        voortgang.refresh_from_db()
        self.assertEqual(voortgang.naam, "New voortgang naam")
        self.assertEqual(voortgang.omschrijving, original_omschrijving)

    def test_delete_voortgang(self):
        voortgang = VoortgangFactory.create()

        url = reverse("plannen:voortgang-detail", kwargs={"uuid": voortgang.uuid})
        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Voortgang.objects.filter(uuid=voortgang.uuid).exists())

    def test_retrieve_nonexistent_voortgang(self):
        url = reverse("plannen:voortgang-detail", kwargs={"uuid": uuid.uuid4()})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_authentication_required(self):
        client = APIClient()
        url = reverse("plannen:voortgang-list")

        response = client.get(url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
