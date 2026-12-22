from django.urls import reverse

from rest_framework import status
from rest_framework.test import APIClient
from vng_api_common.tests import get_validation_errors

from openplan.plannen.enums.status import Typestatus
from openplan.plannen.models.factories.configuratie import ConfiguratieFactory
from openplan.plannen.models.factories.domein import DomeinFactory
from openplan.plannen.models.factories.positie import PositieFactory
from openplan.plannen.models.factories.positietype import PositieTypeFactory
from openplan.plannen.models.factories.subject import SubjectFactory

from ...models.positie import Positie
from .api_testcase import APITestCase


class PositieAPITests(APITestCase):
    def setUp(self):
        super().setUp()
        self.subject = SubjectFactory.create()
        self.werk = DomeinFactory.create(naam="Werk")
        self.inkomen = DomeinFactory.create(naam="Inkomen")
        self.werk_configuratie = ConfiguratieFactory.create(domein=self.werk)
        self.inkomen_configuratie = ConfiguratieFactory.create(domein=self.inkomen)
        self.positietype = PositieTypeFactory.create(
            configuraties=[self.werk_configuratie]
        )

        self.data = {
            "subjectUuid": str(self.subject.uuid),
            "positietypeUuid": str(self.positietype.uuid),
            "naam": "Test Positie",
            "omschrijving": "Beschrijving test",
        }

    def test_create_positie(self):
        url = reverse("plannen:positie-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())

        positie = Positie.objects.get(uuid=response.data["uuid"])
        self.assertEqual(positie.naam, "Test Positie")
        self.assertEqual(positie.subject, self.subject)
        self.assertEqual(positie.positietype, self.positietype)

    def test_create_positie_returns_nested_relations(self):
        url = reverse("plannen:positie-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()
        self.assertEqual(data["subject"]["uuid"], str(self.subject.uuid))
        self.assertEqual(data["positietype"]["uuid"], str(self.positietype.uuid))
        self.assertNotIn("subjectUuid", data)
        self.assertNotIn("positietypeUuid", data)

    def test_create_positie_without_subject(self):
        url = reverse("plannen:positie-list")
        data = {**self.data}
        del data["subjectUuid"]
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        invalid_params = response.json()["invalidParams"]
        self.assertEqual(invalid_params[0]["name"], "subjectUuid")
        self.assertFalse(Positie.objects.exists())

    def test_create_positie_without_positietype(self):
        url = reverse("plannen:positie-list")
        data = {**self.data}
        del data["positietypeUuid"]
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        invalid_params = response.json()["invalidParams"]
        self.assertEqual(invalid_params[0]["name"], "positietypeUuid")
        self.assertFalse(Positie.objects.exists())

    def test_create_positie_unknown_subject(self):
        url = reverse("plannen:positie-list")
        data = {
            **self.data,
            "subjectUuid": "00000000-0000-4000-8000-000000000000",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        invalid_params = response.json()["invalidParams"]
        self.assertEqual(invalid_params[0]["name"], "subjectUuid")
        self.assertFalse(Positie.objects.exists())

    def test_create_positie_dubbele_naam_zelfde_subject(self):
        PositieFactory.create(subject=self.subject, naam="Test Positie")

        url = reverse("plannen:positie-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        invalid_params = response.json()["invalidParams"]
        self.assertEqual(invalid_params[0]["name"], "nonFieldErrors")
        self.assertEqual(invalid_params[0]["code"], "unique")
        self.assertEqual(Positie.objects.filter(subject=self.subject).count(), 1)

    def test_create_positie_zelfde_naam_ander_subject(self):
        PositieFactory.create(subject=SubjectFactory.create(), naam="Test Positie")

        url = reverse("plannen:positie-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertEqual(Positie.objects.filter(naam="Test Positie").count(), 2)

    def test_create_positie_derives_domein(self):
        url = reverse("plannen:positie-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertEqual(response.json()["domein"]["uuid"], str(self.werk.uuid))

        positie = Positie.objects.get(uuid=response.data["uuid"])
        self.assertEqual(positie.domein, self.werk)

    def test_create_positie_positietype_without_configuratie(self):
        positietype = PositieTypeFactory.create(configuraties=[])

        url = reverse("plannen:positie-list")
        data = {**self.data, "positietypeUuid": str(positietype.uuid)}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "positietypeUuid")
        self.assertEqual(error["code"], "invalid-domein")
        self.assertFalse(Positie.objects.exists())

    def test_create_second_positie_in_same_domein(self):
        PositieFactory.create(subject=self.subject, positietype=self.positietype)
        ander_positietype = PositieTypeFactory.create(
            configuraties=[self.werk_configuratie]
        )

        url = reverse("plannen:positie-list")
        data = {**self.data, "positietypeUuid": str(ander_positietype.uuid)}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "subjectUuid")
        self.assertEqual(error["code"], "invalid-domein")
        self.assertEqual(self.subject.posities.count(), 1)

    def test_create_positie_in_other_domein(self):
        PositieFactory.create(subject=self.subject, positietype=self.positietype)
        inkomen_positietype = PositieTypeFactory.create(
            configuraties=[self.inkomen_configuratie]
        )

        url = reverse("plannen:positie-list")
        data = {**self.data, "positietypeUuid": str(inkomen_positietype.uuid)}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertEqual(self.subject.posities.count(), 2)

    def test_create_positie_ignores_domein(self):
        url = reverse("plannen:positie-list")
        data = {**self.data, "domein": str(self.inkomen.uuid)}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        positie = Positie.objects.get(uuid=response.data["uuid"])
        self.assertEqual(positie.domein, self.werk)

    def test_list_posities(self):
        PositieFactory.create_batch(3, subject=self.subject)

        url = reverse("plannen:positie-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()["results"]
        self.assertEqual(len(data), 3)

        for positie_data in data:
            self.assertIn("uuid", positie_data)

    def test_retrieve_positie(self):
        positie = PositieFactory.create()

        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["uuid"], str(positie.uuid))

    def test_retrieve_unknown_positie(self):
        url = reverse(
            "plannen:positie-detail",
            kwargs={"uuid": "00000000-0000-4000-8000-000000000000"},
        )
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_positie(self):
        positie = PositieFactory.create()
        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        data = {
            "subjectUuid": str(positie.subject.uuid),
            "positietypeUuid": str(positie.positietype.uuid),
            "naam": "Test update Positie",
            "omschrijving": "Beschrijving update test",
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        positie.refresh_from_db()
        self.assertEqual(positie.naam, "Test update Positie")
        self.assertEqual(positie.omschrijving, "Beschrijving update test")

    def test_partial_update_positie(self):
        positie = PositieFactory.create(naam="Origineel")

        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        response = self.client.patch(url, {"naam": "Nieuwe naam"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        positie.refresh_from_db()
        self.assertEqual(positie.naam, "Nieuwe naam")

    def test_partial_update_positietype(self):
        positie = PositieFactory.create(positietype=self.positietype)
        nieuw_positietype = PositieTypeFactory.create(
            configuraties=[self.werk_configuratie]
        )

        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        response = self.client.patch(
            url, {"positietypeUuid": str(nieuw_positietype.uuid)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        positie.refresh_from_db()
        self.assertEqual(positie.positietype, nieuw_positietype)
        self.assertEqual(positie.domein, self.werk)

    def test_partial_update_positietype_other_domein(self):
        positie = PositieFactory.create(positietype=self.positietype)
        inkomen_positietype = PositieTypeFactory.create(
            configuraties=[self.inkomen_configuratie]
        )

        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        response = self.client.patch(
            url, {"positietypeUuid": str(inkomen_positietype.uuid)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "positietypeUuid")
        self.assertEqual(error["code"], "invalid-domein")

        positie.refresh_from_db()
        self.assertEqual(positie.positietype, self.positietype)
        self.assertEqual(positie.domein, self.werk)

    def test_partial_update_ignores_domein(self):
        positie = PositieFactory.create(positietype=self.positietype)

        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        response = self.client.patch(
            url, {"domein": str(self.inkomen.uuid)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        positie.refresh_from_db()
        self.assertEqual(positie.domein, self.werk)

    def test_create_positie_with_niet_actief_positietype(self):
        positietype = PositieTypeFactory.create(status=Typestatus.NIET_ACTIEF)

        url = reverse("plannen:positie-list")
        data = {**self.data, "positietypeUuid": str(positietype.uuid)}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "positietypeUuid")
        self.assertEqual(error["code"], "inactive-type")
        self.assertFalse(Positie.objects.exists())

    def test_create_positie_with_actief_positietype(self):
        positietype = PositieTypeFactory.create(
            status=Typestatus.ACTIEF,
            configuraties=[ConfiguratieFactory.create()],
        )

        url = reverse("plannen:positie-list")
        data = {**self.data, "positietypeUuid": str(positietype.uuid)}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertTrue(Positie.objects.filter(positietype=positietype).exists())

    def test_partial_update_positie_with_niet_actief_positietype(self):
        positie = PositieFactory.create()
        positie.positietype.status = Typestatus.NIET_ACTIEF
        positie.positietype.save()

        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        response = self.client.patch(
            url, {"naam": "Nog steeds bewerkbaar"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        positie.refresh_from_db()
        self.assertEqual(positie.naam, "Nog steeds bewerkbaar")

    def test_update_positie_with_niet_actief_positietype(self):
        positie = PositieFactory.create()
        positie.positietype.status = Typestatus.NIET_ACTIEF
        positie.positietype.save()

        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        data = {
            "subjectUuid": str(positie.subject.uuid),
            "positietypeUuid": str(positie.positietype.uuid),
            "naam": "Volledige update",
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        positie.refresh_from_db()
        self.assertEqual(positie.naam, "Volledige update")

    def test_update_positie_to_other_niet_actief_positietype(self):
        positie = PositieFactory.create()
        current_type = positie.positietype
        inactive_type = PositieTypeFactory.create(status=Typestatus.NIET_ACTIEF)

        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        response = self.client.patch(
            url, {"positietypeUuid": str(inactive_type.uuid)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "positietypeUuid")
        self.assertEqual(error["code"], "inactive-type")

        positie.refresh_from_db()
        self.assertEqual(positie.positietype, current_type)

    def test_subject_cannot_change(self) -> None:
        positie = PositieFactory.create()
        subject = positie.subject

        response = self.client.patch(
            reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid}),
            {"subjectUuid": str(SubjectFactory.create().uuid)},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        error = get_validation_errors(response, "subjectUuid")
        self.assertEqual(error["code"], "immutable-field")
        positie.refresh_from_db()
        self.assertEqual(positie.subject, subject)

    def test_update_positie_without_subject(self):
        positie = PositieFactory.create()
        subject = positie.subject
        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        data = {
            "positietypeUuid": str(positie.positietype.uuid),
            "naam": "Zonder subject",
            "omschrijving": "Update zonder subjectUuid",
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        positie.refresh_from_db()
        self.assertEqual(positie.subject, subject)
        self.assertEqual(positie.naam, "Zonder subject")

    def test_partial_update_after_last_configuratie_deleted(self):
        positie = PositieFactory.create(
            subject=self.subject, positietype=self.positietype
        )

        response = self.client.delete(
            reverse(
                "plannen:configuratie-detail",
                kwargs={"uuid": self.werk_configuratie.uuid},
            )
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        response = self.client.patch(url, {"naam": "Nieuwe naam"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        positie.refresh_from_db()
        self.assertEqual(positie.naam, "Nieuwe naam")
        self.assertEqual(positie.domein, self.werk)

    def test_update_to_other_positietype_without_configuratie(self):
        positie = PositieFactory.create(
            subject=self.subject, positietype=self.positietype
        )
        ander_positietype = PositieTypeFactory.create()

        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        response = self.client.patch(
            url, {"positietypeUuid": str(ander_positietype.uuid)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "positietypeUuid")
        self.assertEqual(error["code"], "invalid-domein")
        positie.refresh_from_db()
        self.assertEqual(positie.positietype, self.positietype)

    def test_update_same_positietype_after_last_configuratie_deleted(self):
        positie = PositieFactory.create(
            subject=self.subject, positietype=self.positietype
        )
        self.werk_configuratie.delete()

        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        response = self.client.put(
            url, {**self.data, "naam": "Nieuwe naam"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        positie.refresh_from_db()
        self.assertEqual(positie.naam, "Nieuwe naam")
        self.assertEqual(positie.domein, self.werk)

    def test_delete_positie(self):
        positie = PositieFactory.create()

        url = reverse("plannen:positie-detail", kwargs={"uuid": positie.uuid})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Positie.objects.filter(uuid=positie.uuid).exists())

    def test_authentication_required(self):
        client = APIClient()
        url = reverse("plannen:positie-list")

        response = client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_filter_subject_uuid(self):
        positie_with_subject = PositieFactory(subject=self.subject)
        PositieFactory(subject=SubjectFactory.create())

        url = reverse("plannen:positie-list")
        response = self.client.get(url, {"subject__uuid": str(self.subject.uuid)})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["uuid"], str(positie_with_subject.uuid)
        )

    def test_filter_domein_uuid(self):
        positie_in_werk = PositieFactory(
            subject=self.subject, positietype=self.positietype
        )
        inkomen_positietype = PositieTypeFactory.create(
            configuraties=[self.inkomen_configuratie]
        )
        PositieFactory(subject=self.subject, positietype=inkomen_positietype)

        url = reverse("plannen:positie-list")
        response = self.client.get(url, {"domein__uuid": str(self.werk.uuid)})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(positie_in_werk.uuid))

    def test_filter_naam_icontains(self):
        positie1 = PositieFactory(naam="Werkzoekende")
        PositieFactory(naam="Student")

        url = reverse("plannen:positie-list")
        response = self.client.get(url, {"naam__icontains": "werk"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(positie1.uuid))
