from datetime import date
from unittest.mock import MagicMock, patch

from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from rest_framework import status
from rest_framework.test import APIClient
from vng_api_common.tests import get_validation_errors

from openplan.plannen.enums.status import Doelstatus, Typestatus
from openplan.plannen.models.factories.doel import DoelFactory
from openplan.plannen.models.factories.doeltype import DoelTypeFactory
from openplan.plannen.models.factories.positie import PositieFactory
from openplan.plannen.models.factories.voortgang import VoortgangFactory

from ...metrics import (
    doelen_create_counter,
    doelen_delete_counter,
    doelen_update_counter,
)
from ...models.doel import Doel
from .api_testcase import APITestCase


class DoelAPITests(APITestCase):
    DATUM_ERROR = _(
        "De einddatum mag niet op een eerdere of dezelfde dag vallen als de startdatum."
    )
    BEOOGDE_EINDDATUM_ERROR = _(
        "De beoogde_einddatum mag niet op een eerdere of dezelfde dag vallen "
        "als de beoogde_startdatum."
    )
    TYPE_NIET_ACTIEF_ERROR = _("Het gekozen type is niet actief. Kies een actief type.")

    def setUp(self):
        super().setUp()
        self.hoofddoel_type = DoelTypeFactory.create(naam="hoofddoel")
        self.positie = PositieFactory.create()

        self.data = {
            "doeltypeUuid": str(self.hoofddoel_type.uuid),
            "positieUuid": str(self.positie.uuid),
            "naam": "Test Doel",
            "startdatum": str(date.today()),
            "beoogde_startdatum": date.today().isoformat(),
            "omschrijving": "Beschrijving test",
        }

    def test_create_doel(self):
        url = reverse("plannen:doel-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        doel = Doel.objects.get(uuid=response.data["uuid"])
        self.assertEqual(doel.naam, "Test Doel")

    def test_create_doel_dubbele_naam_zelfde_positie(self):
        bestaand = DoelFactory.create(naam="Werk vinden")
        url = reverse("plannen:doel-list")
        data = {
            "positieUuid": str(bestaand.positie.uuid),
            "doeltypeUuid": str(bestaand.doeltype.uuid),
            "naam": "Werk vinden",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "nonFieldErrors")
        self.assertEqual(error["code"], "unique")

    def test_create_doel_zelfde_naam_andere_positie(self):
        DoelFactory.create(positie=PositieFactory.create(), naam="Test Doel")

        url = reverse("plannen:doel-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertEqual(Doel.objects.filter(naam="Test Doel").count(), 2)

    def test_list_doelens(self):
        DoelFactory.create_batch(3, positie=self.positie)

        url = reverse("plannen:doel-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()["results"]
        self.assertEqual(len(data), 3)

        for doel_data in data:
            self.assertIn("uuid", doel_data)

    def test_retrieve_doel(self):
        doel = DoelFactory.create()

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["uuid"], str(doel.uuid))

    def test_update_doel(self):
        doel = DoelFactory.create()
        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        data = {
            "positieUuid": str(doel.positie.uuid),
            "naam": "Test update Doel",
            "startdatum": str(date.today()),
            "beoogde_startdatum": date.today().isoformat(),
            "omschrijving": "Beschrijving update test",
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        doel.refresh_from_db()
        self.assertEqual(doel.naam, "Test update Doel")

    def test_partial_update_doel(self):
        doel = DoelFactory.create()

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        data = {"naam": "New titel"}
        response = self.client.patch(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        doel.refresh_from_db()

    def test_patch_doeltype_returns_400_and_does_not_write(self):
        doel = DoelFactory.create(naam="Origineel")
        original_doeltype = doel.doeltype

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        data = {
            "doeltypeUuid": str(DoelTypeFactory.create().uuid),
            "naam": "Gewijzigd",
        }

        response = self.client.patch(url, data, format="json")

        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST, response.json()
        )
        invalid_params = response.json()["invalidParams"]
        self.assertEqual(len(invalid_params), 1)
        self.assertEqual(invalid_params[0]["name"], "doeltypeUuid")

        doel.refresh_from_db()
        self.assertEqual(doel.doeltype, original_doeltype)
        self.assertEqual(doel.naam, "Origineel")

    def test_delete_doel(self):
        doel = DoelFactory.create()

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Doel.objects.filter(uuid=doel.uuid).exists())

    def test_create_doel_returns_nested_positie(self):
        url = reverse("plannen:doel-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        data = response.json()
        self.assertEqual(data["positie"]["uuid"], str(self.positie.uuid))
        self.assertEqual(data["positie"]["naam"], self.positie.naam)
        self.assertNotIn("positieUuid", data)

        doel = Doel.objects.get(uuid=data["uuid"])
        self.assertEqual(doel.positie, self.positie)

    def test_create_doel_without_positie(self):
        url = reverse("plannen:doel-list")
        data = {**self.data}
        del data["positieUuid"]
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "positieUuid")
        self.assertEqual(error["code"], "required")
        self.assertFalse(Doel.objects.exists())

    def test_create_doel_unknown_positie(self):
        url = reverse("plannen:doel-list")
        data = {**self.data, "positieUuid": "00000000-0000-4000-8000-000000000000"}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "positieUuid")
        self.assertEqual(error["code"], "does_not_exist")
        self.assertFalse(Doel.objects.exists())

    def test_retrieve_doel_includes_positie(self):
        doel = DoelFactory.create(positie=self.positie)

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["positie"]["uuid"], str(self.positie.uuid))

    def test_create_doel_with_niet_actief_doeltype(self):
        doeltype = DoelTypeFactory.create(status=Typestatus.NIET_ACTIEF)

        url = reverse("plannen:doel-list")
        data = {**self.data, "doeltypeUuid": str(doeltype.uuid)}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "doeltypeUuid")
        self.assertEqual(error["code"], "inactive-type")
        self.assertEqual(error["reason"], self.TYPE_NIET_ACTIEF_ERROR)
        self.assertFalse(Doel.objects.exists())

    def test_create_doel_with_actief_doeltype(self):
        doeltype = DoelTypeFactory.create(status=Typestatus.ACTIEF)

        url = reverse("plannen:doel-list")
        data = {**self.data, "doeltypeUuid": str(doeltype.uuid)}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertTrue(Doel.objects.filter(doeltype=doeltype).exists())

    def test_partial_update_doel_with_niet_actief_doeltype(self):
        doel = DoelFactory.create()
        doel.doeltype.status = Typestatus.NIET_ACTIEF
        doel.doeltype.save()

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        response = self.client.patch(
            url, {"naam": "Nog steeds bewerkbaar"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        doel.refresh_from_db()
        self.assertEqual(doel.naam, "Nog steeds bewerkbaar")

    def test_update_doel_with_niet_actief_doeltype(self):
        doel = DoelFactory.create()
        doel.doeltype.status = Typestatus.NIET_ACTIEF
        doel.doeltype.save()

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        data = {
            "positieUuid": str(doel.positie.uuid),
            "doeltypeUuid": str(doel.doeltype.uuid),
            "naam": "Volledige update",
            "startdatum": str(date.today()),
            "beoogde_startdatum": date.today().isoformat(),
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        doel.refresh_from_db()
        self.assertEqual(doel.naam, "Volledige update")

    def test_update_doel_to_other_niet_actief_doeltype(self):
        doel = DoelFactory.create()
        current_type = doel.doeltype
        inactive_type = DoelTypeFactory.create(status=Typestatus.NIET_ACTIEF)

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        response = self.client.patch(
            url, {"doeltypeUuid": str(inactive_type.uuid)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "doeltypeUuid")
        self.assertIsNotNone(error)

        doel.refresh_from_db()
        self.assertEqual(doel.doeltype, current_type)

    def test_patch_positie_returns_400_and_does_not_write(self):
        doel = DoelFactory.create(naam="Origineel")
        original_positie = doel.positie

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        data = {
            "positieUuid": str(PositieFactory.create().uuid),
            "naam": "Gewijzigd",
        }

        response = self.client.patch(url, data, format="json")

        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST, response.json()
        )
        invalid_params = response.json()["invalidParams"]
        self.assertEqual(len(invalid_params), 1)
        self.assertEqual(invalid_params[0]["name"], "positieUuid")

        doel.refresh_from_db()
        self.assertEqual(doel.positie, original_positie)
        self.assertEqual(doel.naam, "Origineel")

    def test_create_doel_with_voortgang_returns_nested_voortgang(self):
        voortgang = VoortgangFactory.create()

        url = reverse("plannen:doel-list")
        data = {**self.data, "voortgangUuid": str(voortgang.uuid)}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        data = response.json()
        self.assertEqual(data["voortgang"]["uuid"], str(voortgang.uuid))
        self.assertEqual(data["voortgang"]["naam"], voortgang.naam)
        self.assertEqual(data["voortgang"]["omschrijving"], voortgang.omschrijving)
        self.assertNotIn("voortgangUuid", data)

        doel = Doel.objects.get(uuid=data["uuid"])
        self.assertEqual(doel.voortgang, voortgang)

    def test_create_doel_unknown_voortgang(self):
        url = reverse("plannen:doel-list")
        data = {
            **self.data,
            "voortgangUuid": "00000000-0000-4000-8000-000000000000",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "voortgangUuid")
        self.assertEqual(error["code"], "does_not_exist")
        self.assertFalse(Doel.objects.exists())

    def test_retrieve_doel_includes_voortgang(self):
        voortgang = VoortgangFactory.create()
        doel = DoelFactory.create(voortgang=voortgang)

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["voortgang"]["uuid"], str(voortgang.uuid))

    def test_partial_update_voortgang(self):
        doel = DoelFactory.create(voortgang=VoortgangFactory.create())
        nieuwe_voortgang = VoortgangFactory.create()

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        response = self.client.patch(
            url, {"voortgangUuid": str(nieuwe_voortgang.uuid)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        self.assertEqual(
            response.json()["voortgang"]["uuid"], str(nieuwe_voortgang.uuid)
        )
        doel.refresh_from_db()
        self.assertEqual(doel.voortgang, nieuwe_voortgang)

    def test_partial_update_voortgang_to_null(self):
        doel = DoelFactory.create(voortgang=VoortgangFactory.create())

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        response = self.client.patch(url, {"voortgangUuid": None}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        self.assertIsNone(response.json()["voortgang"])
        doel.refresh_from_db()
        self.assertIsNone(doel.voortgang)

    def test_update_doel_without_voortgang_keeps_voortgang(self):
        voortgang = VoortgangFactory.create()
        doel = DoelFactory.create(positie=self.positie, voortgang=voortgang)

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        data = {
            "positieUuid": str(self.positie.uuid),
            "naam": "Test update Doel",
            "startdatum": str(date.today()),
            "beoogde_startdatum": date.today().isoformat(),
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        doel.refresh_from_db()
        self.assertEqual(doel.voortgang, voortgang)

    def test_create_doel_with_valid_einddatums(self):
        url = reverse("plannen:doel-list")
        data = {
            **self.data,
            "startdatum": "2026-01-10",
            "einddatum": "2026-01-20",
            "beoogde_startdatum": "2026-01-10",
            "beoogde_einddatum": "2026-01-20",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_doel_einddatum_before_startdatum(self):
        url = reverse("plannen:doel-list")
        data = {
            **self.data,
            "startdatum": "2026-01-10",
            "einddatum": "2026-01-05",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "einddatum")
        self.assertEqual(error["reason"], self.DATUM_ERROR)
        self.assertFalse(Doel.objects.exists())

    def test_create_doel_einddatum_same_as_startdatum(self):
        url = reverse("plannen:doel-list")
        data = {
            **self.data,
            "startdatum": "2026-01-10",
            "einddatum": "2026-01-10",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "einddatum")
        self.assertEqual(error["reason"], self.DATUM_ERROR)

    def test_create_doel_beoogde_einddatum_before_beoogde_startdatum(self):
        url = reverse("plannen:doel-list")
        data = {
            **self.data,
            "beoogde_startdatum": "2026-01-10",
            "beoogde_einddatum": "2026-01-05",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "beoogdeEinddatum")
        self.assertEqual(error["reason"], self.BEOOGDE_EINDDATUM_ERROR)
        self.assertFalse(Doel.objects.exists())

    def test_partial_update_einddatum_before_existing_startdatum(self):
        doel = DoelFactory.create(startdatum=date(2026, 1, 10), einddatum=None)

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        response = self.client.patch(url, {"einddatum": "2026-01-05"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "einddatum")
        self.assertEqual(error["reason"], self.DATUM_ERROR)
        doel.refresh_from_db()
        self.assertIsNone(doel.einddatum)

    def test_partial_update_startdatum_after_existing_einddatum(self):
        doel = DoelFactory.create(
            startdatum=date(2026, 1, 10), einddatum=date(2026, 1, 20)
        )

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        response = self.client.patch(url, {"startdatum": "2026-01-25"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "einddatum")
        self.assertEqual(error["reason"], self.DATUM_ERROR)
        doel.refresh_from_db()
        self.assertEqual(doel.startdatum, date(2026, 1, 10))

    def test_partial_update_valid_einddatum(self):
        doel = DoelFactory.create(startdatum=date(2026, 1, 10), einddatum=None)

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        response = self.client.patch(url, {"einddatum": "2026-01-20"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        doel.refresh_from_db()
        self.assertEqual(doel.einddatum, date(2026, 1, 20))

    def test_authentication_required(self):
        client = APIClient()
        url = reverse("plannen:doel-list")

        response = client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_filter_positie_uuid(self):
        doel_with_positie = DoelFactory(positie=self.positie)
        DoelFactory(
            positie=PositieFactory.create(),
        )

        url = reverse("plannen:doel-list")
        response = self.client.get(url, {"positie__uuid": str(self.positie.uuid)})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["uuid"], str(doel_with_positie.uuid)
        )

    def test_filter_status(self):
        doel1 = DoelFactory(status=Doelstatus.GEPLAND)
        DoelFactory(status=Doelstatus.GESTART)

        url = reverse("plannen:doel-list")
        response = self.client.get(url, {"status": "gepland"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(doel1.uuid))

    def test_filter_naam(self):
        doel1 = DoelFactory(naam="taalcursus")
        DoelFactory(naam="Rijden")

        url = reverse("plannen:doel-list")
        response = self.client.get(url, {"naam__icontains": "taal"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(doel1.uuid))

    def test_filter_voortgang_uuid(self):
        voortgang = VoortgangFactory.create()
        doel_with_voortgang = DoelFactory(voortgang=voortgang)
        DoelFactory(voortgang=VoortgangFactory.create())

        url = reverse("plannen:doel-list")
        response = self.client.get(url, {"voortgang__uuid": str(voortgang.uuid)})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["uuid"], str(doel_with_voortgang.uuid)
        )

    def test_filter_omschrijving_icontains(self):
        doel1 = DoelFactory(omschrijving="Leren fietsen in de stad")
        DoelFactory(omschrijving="Iets anders")

        url = reverse("plannen:doel-list")
        response = self.client.get(url, {"omschrijving__icontains": "fietsen"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(doel1.uuid))

    def _assert_date_filter(self, field, start, eind):
        """Shared exact/lte/gte checks for a date field filter."""
        url = reverse("plannen:doel-list")
        first = DoelFactory(**start)
        DoelFactory(**eind)

        with self.subTest(f"{field} exact"):
            response = self.client.get(url, {field: start[field].isoformat()})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)
            self.assertEqual(response.data["results"][0]["uuid"], str(first.uuid))

        with self.subTest(f"{field} lte"):
            response = self.client.get(url, {f"{field}__lte": start[field].isoformat()})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)

        with self.subTest(f"{field} gte"):
            response = self.client.get(url, {f"{field}__gte": eind[field].isoformat()})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)

    def test_startdatum_filter(self):
        self._assert_date_filter(
            "startdatum",
            {"startdatum": date(2026, 1, 1)},
            {"startdatum": date(2026, 2, 1)},
        )

    def test_einddatum_filter(self):
        self._assert_date_filter(
            "einddatum",
            {"startdatum": date(2026, 1, 1), "einddatum": date(2026, 1, 15)},
            {"startdatum": date(2026, 2, 1), "einddatum": date(2026, 2, 15)},
        )

    def test_beoogde_startdatum_filter(self):
        self._assert_date_filter(
            "beoogde_startdatum",
            {"beoogde_startdatum": date(2026, 1, 1)},
            {"beoogde_startdatum": date(2026, 2, 1)},
        )

    def test_beoogde_einddatum_filter(self):
        self._assert_date_filter(
            "beoogde_einddatum",
            {
                "beoogde_startdatum": date(2026, 1, 1),
                "beoogde_einddatum": date(2026, 1, 15),
            },
            {
                "beoogde_startdatum": date(2026, 2, 1),
                "beoogde_einddatum": date(2026, 2, 15),
            },
        )

    @patch.object(doelen_create_counter, "add", wraps=doelen_create_counter.add)
    def test_create_doel_increments_metric(self, mock_add: MagicMock):
        url = reverse("plannen:doel-list")

        response = self.client.post(url, self.data, format="json")
        self.assertEqual(response.status_code, 201)
        mock_add.assert_called_once_with(1)

    @patch.object(doelen_update_counter, "add", wraps=doelen_update_counter.add)
    def test_update_doel_increments_metric(self, mock_add: MagicMock):
        doel = DoelFactory.create(positie=self.positie)

        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        data = {
            "positieUuid": str(doel.positie.uuid),
            "naam": "Test update Doel",
            "startdatum": str(date.today()),
            "beoogde_startdatum": date.today().isoformat(),
            "omschrijving": "Beschrijving update test",
        }
        response = self.client.put(url, data, format="json")
        self.assertEqual(response.status_code, 200)
        mock_add.assert_called_once_with(1)

    @patch.object(doelen_delete_counter, "add", wraps=doelen_delete_counter.add)
    def test_delete_doel_increments_metric(self, mock_add: MagicMock):
        doel = DoelFactory.create(positie=self.positie)
        url = reverse("plannen:doel-detail", kwargs={"uuid": doel.uuid})
        response = self.client.delete(url)
        self.assertIn(response.status_code, (200, 204))
        mock_add.assert_called_once_with(1)
