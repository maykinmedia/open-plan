from datetime import date

from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from rest_framework import status
from rest_framework.test import APIClient
from vng_api_common.tests import get_validation_errors

from openplan.plannen.enums.status import Doelstatus, Typestatus
from openplan.plannen.models.factories.doel import DoelFactory
from openplan.plannen.models.factories.subdoel import SubdoelFactory
from openplan.plannen.models.factories.subdoeltype import SubdoelTypeFactory
from openplan.plannen.models.factories.voortgang import VoortgangFactory

from ...models.subdoel import Subdoel
from .api_testcase import APITestCase


class SubdoelAPITests(APITestCase):
    DATUM_ERROR = _(
        "De einddatum mag niet op een eerdere of dezelfde dag vallen als de startdatum."
    )
    BEOOGDE_EINDDATUM_ERROR = _(
        "De beoogde_einddatum mag niet op een eerdere of dezelfde dag vallen "
        "als de beoogde_startdatum."
    )
    TYPE_NIET_ACTIEF_ERROR = _("Het gekozen type is niet actief. Kies een actief type.")
    PRODUCT_URN_1 = "urn:nld:gemeente:product:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"
    PRODUCT_URN_2 = "urn:nld:gemeente:product:uuid:9b1e2c4a-7d3f-4e8a-b6c1-2f5d8e9a0b17"
    PRODUCT_DUBBEL_ERROR = _("Elke URN mag maar één keer voorkomen in de lijst.")

    def setUp(self):
        super().setUp()
        self.subdoeltype = SubdoelTypeFactory.create()
        self.doel = DoelFactory.create()

        self.data = {
            "subdoeltypeUuid": str(self.subdoeltype.uuid),
            "doelUuid": str(self.doel.uuid),
            "naam": "Test Subdoel",
            "startdatum": str(date.today()),
            "beoogde_startdatum": date.today().isoformat(),
            "omschrijving": "Beschrijving test",
        }

    def test_create_subdoel(self):
        url = reverse("plannen:subdoel-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())

        subdoel = Subdoel.objects.get(uuid=response.data["uuid"])
        self.assertEqual(subdoel.naam, "Test Subdoel")
        self.assertEqual(subdoel.doel, self.doel)
        self.assertEqual(subdoel.subdoeltype, self.subdoeltype)

    def test_create_subdoel_dubbele_naam_zelfde_doel(self):
        bestaand = SubdoelFactory.create(naam="Werk vinden")
        url = reverse("plannen:subdoel-list")
        data = {
            "subdoeltypeUuid": str(bestaand.subdoeltype.uuid),
            "doelUuid": str(bestaand.doel.uuid),
            "naam": "Werk vinden",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "nonFieldErrors")
        self.assertEqual(error["code"], "unique")

    def test_create_subdoel_zelfde_naam_ander_doel(self):
        SubdoelFactory.create(doel=DoelFactory.create(), naam=self.data["naam"])

        url = reverse("plannen:subdoel-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertEqual(Subdoel.objects.filter(naam=self.data["naam"]).count(), 2)

    def test_list_subdoelen(self):
        SubdoelFactory.create_batch(3, doel=self.doel)

        url = reverse("plannen:subdoel-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()["results"]
        self.assertEqual(len(data), 3)

        for subdoel_data in data:
            self.assertIn("uuid", subdoel_data)

    def test_retrieve_subdoel(self):
        subdoel = SubdoelFactory.create()

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["uuid"], str(subdoel.uuid))

    def test_update_subdoel(self):
        subdoel = SubdoelFactory.create()
        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        data = {
            "doelUuid": str(subdoel.doel.uuid),
            "naam": "Test update Subdoel",
            "startdatum": str(date.today()),
            "beoogde_startdatum": date.today().isoformat(),
            "omschrijving": "Beschrijving update test",
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        subdoel.refresh_from_db()
        self.assertEqual(subdoel.naam, "Test update Subdoel")

    def test_update_subdoel_without_subdoeltype_is_allowed(self):
        subdoel = SubdoelFactory.create()
        original_subdoeltype = subdoel.subdoeltype

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        data = {
            "doelUuid": str(subdoel.doel.uuid),
            "naam": "Zonder subdoeltype",
            "startdatum": str(date.today()),
            "beoogde_startdatum": date.today().isoformat(),
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        subdoel.refresh_from_db()
        self.assertEqual(subdoel.subdoeltype, original_subdoeltype)

    def test_partial_update_subdoel(self):
        subdoel = SubdoelFactory.create()

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.patch(url, {"naam": "Nieuwe naam"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        subdoel.refresh_from_db()
        self.assertEqual(subdoel.naam, "Nieuwe naam")

    def test_patch_subdoeltype_returns_400_and_does_not_write(self):
        subdoel = SubdoelFactory.create(naam="Origineel")
        original_subdoeltype = subdoel.subdoeltype

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        data = {
            "subdoeltypeUuid": str(SubdoelTypeFactory.create().uuid),
            "naam": "Gewijzigd",
        }

        response = self.client.patch(url, data, format="json")

        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST, response.json()
        )
        invalid_params = response.json()["invalidParams"]
        self.assertEqual(len(invalid_params), 1)
        self.assertEqual(invalid_params[0]["name"], "subdoeltypeUuid")

        subdoel.refresh_from_db()
        self.assertEqual(subdoel.subdoeltype, original_subdoeltype)
        self.assertEqual(subdoel.naam, "Origineel")

    def test_delete_subdoel(self):
        subdoel = SubdoelFactory.create()

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Subdoel.objects.filter(uuid=subdoel.uuid).exists())

    def test_create_subdoel_returns_nested_doel_and_subdoeltype(self):
        url = reverse("plannen:subdoel-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        data = response.json()
        self.assertEqual(data["doel"]["uuid"], str(self.doel.uuid))
        self.assertEqual(data["doel"]["naam"], self.doel.naam)
        self.assertEqual(data["subdoeltype"]["uuid"], str(self.subdoeltype.uuid))
        self.assertNotIn("doelUuid", data)
        self.assertNotIn("subdoeltypeUuid", data)

    def test_create_subdoel_without_doel(self):
        url = reverse("plannen:subdoel-list")
        data = {**self.data}
        del data["doelUuid"]
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "doelUuid")
        self.assertEqual(error["code"], "required")
        self.assertFalse(Subdoel.objects.exists())

    def test_create_subdoel_unknown_doel(self):
        url = reverse("plannen:subdoel-list")
        data = {**self.data, "doelUuid": "00000000-0000-4000-8000-000000000000"}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "doelUuid")
        self.assertEqual(error["code"], "does_not_exist")
        self.assertFalse(Subdoel.objects.exists())

    def test_create_subdoel_without_subdoeltype(self):
        url = reverse("plannen:subdoel-list")
        data = {**self.data}
        del data["subdoeltypeUuid"]
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "subdoeltypeUuid")
        self.assertEqual(error["code"], "required")
        self.assertFalse(Subdoel.objects.exists())

    def test_create_subdoel_unknown_subdoeltype(self):
        url = reverse("plannen:subdoel-list")
        data = {
            **self.data,
            "subdoeltypeUuid": "00000000-0000-4000-8000-000000000000",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "subdoeltypeUuid")
        self.assertEqual(error["code"], "does_not_exist")
        self.assertFalse(Subdoel.objects.exists())

    def test_retrieve_subdoel_includes_doel(self):
        subdoel = SubdoelFactory.create(doel=self.doel)

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["doel"]["uuid"], str(self.doel.uuid))

    def test_create_subdoel_with_valid_einddatums(self):
        url = reverse("plannen:subdoel-list")
        data = {
            **self.data,
            "startdatum": "2026-01-10",
            "einddatum": "2026-01-20",
            "beoogde_startdatum": "2026-01-10",
            "beoogde_einddatum": "2026-01-20",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())

    def test_create_subdoel_einddatum_before_startdatum(self):
        url = reverse("plannen:subdoel-list")
        data = {**self.data, "startdatum": "2026-01-10", "einddatum": "2026-01-05"}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "einddatum")
        self.assertEqual(error["reason"], self.DATUM_ERROR)
        self.assertFalse(Subdoel.objects.exists())

    def test_create_subdoel_einddatum_same_as_startdatum(self):
        url = reverse("plannen:subdoel-list")
        data = {**self.data, "startdatum": "2026-01-10", "einddatum": "2026-01-10"}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "einddatum")
        self.assertEqual(error["reason"], self.DATUM_ERROR)

    def test_create_subdoel_beoogde_einddatum_before_beoogde_startdatum(self):
        url = reverse("plannen:subdoel-list")
        data = {
            **self.data,
            "beoogde_startdatum": "2026-01-10",
            "beoogde_einddatum": "2026-01-05",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "beoogdeEinddatum")
        self.assertEqual(error["reason"], self.BEOOGDE_EINDDATUM_ERROR)
        self.assertFalse(Subdoel.objects.exists())

    def test_partial_update_einddatum_before_existing_startdatum(self):
        subdoel = SubdoelFactory.create(startdatum=date(2026, 1, 10), einddatum=None)

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.patch(url, {"einddatum": "2026-01-05"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "einddatum")
        self.assertEqual(error["reason"], self.DATUM_ERROR)
        subdoel.refresh_from_db()
        self.assertIsNone(subdoel.einddatum)

    def test_partial_update_startdatum_after_existing_einddatum(self):
        subdoel = SubdoelFactory.create(
            startdatum=date(2026, 1, 10), einddatum=date(2026, 1, 20)
        )

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.patch(url, {"startdatum": "2026-01-25"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "einddatum")
        self.assertEqual(error["reason"], self.DATUM_ERROR)
        subdoel.refresh_from_db()
        self.assertEqual(subdoel.startdatum, date(2026, 1, 10))

    def test_partial_update_valid_einddatum(self):
        subdoel = SubdoelFactory.create(startdatum=date(2026, 1, 10), einddatum=None)

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.patch(url, {"einddatum": "2026-01-20"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        subdoel.refresh_from_db()
        self.assertEqual(subdoel.einddatum, date(2026, 1, 20))

    def test_create_subdoel_with_niet_actief_subdoeltype(self):
        subdoeltype = SubdoelTypeFactory.create(status=Typestatus.NIET_ACTIEF)

        url = reverse("plannen:subdoel-list")
        data = {**self.data, "subdoeltypeUuid": str(subdoeltype.uuid)}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "subdoeltypeUuid")
        self.assertEqual(error["code"], "inactive-type")
        self.assertEqual(error["reason"], self.TYPE_NIET_ACTIEF_ERROR)
        self.assertFalse(Subdoel.objects.exists())

    def test_create_subdoel_with_actief_subdoeltype(self):
        subdoeltype = SubdoelTypeFactory.create(status=Typestatus.ACTIEF)

        url = reverse("plannen:subdoel-list")
        data = {**self.data, "subdoeltypeUuid": str(subdoeltype.uuid)}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertTrue(Subdoel.objects.filter(subdoeltype=subdoeltype).exists())

    def test_update_subdoel_to_other_niet_actief_subdoeltype(self):
        subdoel = SubdoelFactory.create()
        current_type = subdoel.subdoeltype
        inactive_type = SubdoelTypeFactory.create(status=Typestatus.NIET_ACTIEF)

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.patch(
            url, {"subdoeltypeUuid": str(inactive_type.uuid)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "subdoeltypeUuid")
        self.assertIsNotNone(error)

        subdoel.refresh_from_db()
        self.assertEqual(subdoel.subdoeltype, current_type)

    def test_partial_update_subdoel_with_niet_actief_subdoeltype(self):
        subdoel = SubdoelFactory.create()
        subdoel.subdoeltype.status = Typestatus.NIET_ACTIEF
        subdoel.subdoeltype.save()

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.patch(
            url, {"naam": "Nog steeds bewerkbaar"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        subdoel.refresh_from_db()
        self.assertEqual(subdoel.naam, "Nog steeds bewerkbaar")

    def test_update_subdoel_with_niet_actief_subdoeltype(self):
        subdoel = SubdoelFactory.create()
        subdoel.subdoeltype.status = Typestatus.NIET_ACTIEF
        subdoel.subdoeltype.save()

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        data = {
            "doelUuid": str(subdoel.doel.uuid),
            "subdoeltypeUuid": str(subdoel.subdoeltype.uuid),
            "naam": "Volledige update",
            "startdatum": str(date.today()),
            "beoogde_startdatum": date.today().isoformat(),
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        subdoel.refresh_from_db()
        self.assertEqual(subdoel.naam, "Volledige update")

    def test_patch_doel_returns_400_and_does_not_write(self):
        subdoel = SubdoelFactory.create(naam="Origineel")
        original_doel = subdoel.doel

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        data = {
            "doelUuid": str(DoelFactory.create().uuid),
            "naam": "Gewijzigd",
        }

        response = self.client.patch(url, data, format="json")

        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST, response.json()
        )
        invalid_params = response.json()["invalidParams"]
        self.assertEqual(len(invalid_params), 1)
        self.assertEqual(invalid_params[0]["name"], "doelUuid")

        subdoel.refresh_from_db()
        self.assertEqual(subdoel.doel, original_doel)
        self.assertEqual(subdoel.naam, "Origineel")

    def test_create_subdoel_with_producten(self):
        url = reverse("plannen:subdoel-list")
        producten = [{"urn": self.PRODUCT_URN_1}, {"urn": self.PRODUCT_URN_2}]
        data = {**self.data, "producten": producten}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertEqual(response.json()["producten"], producten)
        subdoel = Subdoel.objects.get(uuid=response.data["uuid"])
        self.assertEqual(subdoel.producten, producten)

    def test_create_subdoel_without_producten_defaults_to_empty_list(self):
        url = reverse("plannen:subdoel-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertEqual(response.json()["producten"], [])
        subdoel = Subdoel.objects.get(uuid=response.data["uuid"])
        self.assertEqual(subdoel.producten, [])

    def test_retrieve_subdoel_includes_producten(self):
        subdoel = SubdoelFactory.create(producten=[{"urn": self.PRODUCT_URN_1}])

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["producten"], [{"urn": self.PRODUCT_URN_1}])

    def test_create_subdoel_with_duplicate_producten(self):
        url = reverse("plannen:subdoel-list")
        data = {
            **self.data,
            "producten": [{"urn": self.PRODUCT_URN_1}, {"urn": self.PRODUCT_URN_1}],
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "producten")
        self.assertEqual(error["reason"], self.PRODUCT_DUBBEL_ERROR)
        self.assertFalse(Subdoel.objects.exists())

    def test_create_subdoel_with_invalid_product_urn(self):
        url = reverse("plannen:subdoel-list")
        data = {**self.data, "producten": [{"urn": "geen-geldige-urn"}]}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "producten.0.urn")
        self.assertIsNotNone(error, response.json())
        self.assertFalse(Subdoel.objects.exists())

    def test_create_subdoel_with_product_without_urn(self):
        url = reverse("plannen:subdoel-list")
        data = {**self.data, "producten": [{}]}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "producten.0.urn")
        self.assertEqual(error["code"], "required")
        self.assertFalse(Subdoel.objects.exists())

    def test_create_subdoel_with_flat_producten_list_is_rejected(self):
        url = reverse("plannen:subdoel-list")
        data = {**self.data, "producten": [self.PRODUCT_URN_1]}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "producten.0.nonFieldErrors")
        self.assertEqual(error["code"], "invalid")
        self.assertFalse(Subdoel.objects.exists())

    def test_partial_update_producten(self):
        subdoel = SubdoelFactory.create(producten=[{"urn": self.PRODUCT_URN_1}])

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.patch(
            url, {"producten": [{"urn": self.PRODUCT_URN_2}]}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        subdoel.refresh_from_db()
        self.assertEqual(subdoel.producten, [{"urn": self.PRODUCT_URN_2}])

    def test_partial_update_producten_to_empty_list(self):
        subdoel = SubdoelFactory.create(producten=[{"urn": self.PRODUCT_URN_1}])

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.patch(url, {"producten": []}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        subdoel.refresh_from_db()
        self.assertEqual(subdoel.producten, [])

    def test_create_subdoel_with_voortgang_returns_nested_voortgang(self):
        voortgang = VoortgangFactory.create()

        url = reverse("plannen:subdoel-list")
        data = {**self.data, "voortgangUuid": str(voortgang.uuid)}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        data = response.json()
        self.assertEqual(data["voortgang"]["uuid"], str(voortgang.uuid))
        self.assertEqual(data["voortgang"]["naam"], voortgang.naam)
        self.assertEqual(data["voortgang"]["omschrijving"], voortgang.omschrijving)
        self.assertNotIn("voortgangUuid", data)

        subdoel = Subdoel.objects.get(uuid=data["uuid"])
        self.assertEqual(subdoel.voortgang, voortgang)

    def test_create_subdoel_unknown_voortgang(self):
        url = reverse("plannen:subdoel-list")
        data = {
            **self.data,
            "voortgangUuid": "00000000-0000-4000-8000-000000000000",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "voortgangUuid")
        self.assertEqual(error["code"], "does_not_exist")
        self.assertFalse(Subdoel.objects.exists())

    def test_retrieve_subdoel_includes_voortgang(self):
        voortgang = VoortgangFactory.create()
        subdoel = SubdoelFactory.create(voortgang=voortgang)

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["voortgang"]["uuid"], str(voortgang.uuid))

    def test_partial_update_voortgang(self):
        subdoel = SubdoelFactory.create(voortgang=VoortgangFactory.create())
        nieuwe_voortgang = VoortgangFactory.create()

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.patch(
            url, {"voortgangUuid": str(nieuwe_voortgang.uuid)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        self.assertEqual(
            response.json()["voortgang"]["uuid"], str(nieuwe_voortgang.uuid)
        )
        subdoel.refresh_from_db()
        self.assertEqual(subdoel.voortgang, nieuwe_voortgang)

    def test_partial_update_voortgang_to_null(self):
        subdoel = SubdoelFactory.create(voortgang=VoortgangFactory.create())

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        response = self.client.patch(url, {"voortgangUuid": None}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        self.assertIsNone(response.json()["voortgang"])
        subdoel.refresh_from_db()
        self.assertIsNone(subdoel.voortgang)

    def test_update_subdoel_without_voortgang_keeps_voortgang(self):
        voortgang = VoortgangFactory.create()
        subdoel = SubdoelFactory.create(doel=self.doel, voortgang=voortgang)

        url = reverse("plannen:subdoel-detail", kwargs={"uuid": subdoel.uuid})
        data = {
            "doelUuid": str(self.doel.uuid),
            "naam": "Test update Subdoel",
            "startdatum": str(date.today()),
            "beoogde_startdatum": date.today().isoformat(),
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        subdoel.refresh_from_db()
        self.assertEqual(subdoel.voortgang, voortgang)

    def test_authentication_required(self):
        client = APIClient()
        url = reverse("plannen:subdoel-list")

        response = client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_filter_doel_uuid(self):
        subdoel = SubdoelFactory(doel=self.doel)
        SubdoelFactory(doel=DoelFactory.create())

        url = reverse("plannen:subdoel-list")
        response = self.client.get(url, {"doel__uuid": str(self.doel.uuid)})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(subdoel.uuid))

    def test_filter_status(self):
        subdoel1 = SubdoelFactory(status=Doelstatus.GEPLAND)
        SubdoelFactory(status=Doelstatus.GESTART)

        url = reverse("plannen:subdoel-list")
        response = self.client.get(url, {"status": Doelstatus.GEPLAND})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(subdoel1.uuid))

    def test_filter_naam(self):
        subdoel1 = SubdoelFactory(naam="taalcursus")
        SubdoelFactory(naam="Rijden")

        url = reverse("plannen:subdoel-list")

        with self.subTest("exact"):
            response = self.client.get(url, {"naam": "taalcursus"})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)
            self.assertEqual(response.data["results"][0]["uuid"], str(subdoel1.uuid))

        with self.subTest("icontains"):
            response = self.client.get(url, {"naam__icontains": "TAAL"})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)
            self.assertEqual(response.data["results"][0]["uuid"], str(subdoel1.uuid))

    def test_filter_omschrijving_icontains(self):
        subdoel1 = SubdoelFactory(omschrijving="Leren fietsen in de stad")
        SubdoelFactory(omschrijving="Iets anders")

        url = reverse("plannen:subdoel-list")
        response = self.client.get(url, {"omschrijving__icontains": "fietsen"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(subdoel1.uuid))

    def test_filter_producten(self):
        subdoel1 = SubdoelFactory(producten=[{"urn": self.PRODUCT_URN_1}])
        SubdoelFactory(producten=[{"urn": self.PRODUCT_URN_2}])
        SubdoelFactory(producten=[])

        url = reverse("plannen:subdoel-list")
        response = self.client.get(url, {"producten": self.PRODUCT_URN_1})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(subdoel1.uuid))

    def test_filter_producten_matches_any_item_in_list(self):
        subdoel1 = SubdoelFactory(
            producten=[{"urn": self.PRODUCT_URN_2}, {"urn": self.PRODUCT_URN_1}]
        )
        SubdoelFactory(producten=[{"urn": self.PRODUCT_URN_2}])

        url = reverse("plannen:subdoel-list")
        response = self.client.get(url, {"producten": self.PRODUCT_URN_1})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(subdoel1.uuid))

    def test_filter_producten_full_segment(self):
        subdoel1 = SubdoelFactory(producten=[{"urn": self.PRODUCT_URN_1}])
        SubdoelFactory(producten=[{"urn": self.PRODUCT_URN_2}])

        url = reverse("plannen:subdoel-list")
        response = self.client.get(
            url, {"producten": "45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(subdoel1.uuid))

    def test_filter_producten_partial_segment_does_not_match(self):
        SubdoelFactory(producten=[{"urn": self.PRODUCT_URN_1}])

        url = reverse("plannen:subdoel-list")
        response = self.client.get(url, {"producten": "45c8e3f0"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)

    def test_filter_voortgang_uuid(self):
        voortgang = VoortgangFactory.create()
        subdoel_met_voortgang = SubdoelFactory.create(voortgang=voortgang)
        SubdoelFactory.create(voortgang=VoortgangFactory.create())
        SubdoelFactory.create(voortgang=None)

        url = reverse("plannen:subdoel-list")
        response = self.client.get(url, {"voortgang__uuid": str(voortgang.uuid)})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["uuid"], str(subdoel_met_voortgang.uuid)
        )

    def _assert_date_filter(self, field, start, eind):
        """Shared exact/lte/gte checks for a date field filter."""
        url = reverse("plannen:subdoel-list")
        first = SubdoelFactory(**start)
        SubdoelFactory(**eind)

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
