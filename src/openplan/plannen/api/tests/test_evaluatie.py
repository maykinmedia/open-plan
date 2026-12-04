import uuid
from datetime import date
from unittest.mock import MagicMock, patch

from django.db.models import ProtectedError
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from rest_framework import status
from rest_framework.test import APIClient
from vng_api_common.tests import get_validation_errors

from openplan.plannen.api.serializers.validators import UniqueURNsValidator
from openplan.plannen.enums.status import Doelstatus, Typestatus
from openplan.plannen.metrics import (
    evaluatie_create_counter,
    evaluatie_delete_counter,
    evaluatie_update_counter,
)
from openplan.plannen.models.factories.doel import DoelFactory
from openplan.plannen.models.factories.evaluatie import (
    EvaluatieFactory,
    EvaluatieTypeFactory,
)
from openplan.plannen.models.factories.plan import PlanFactory
from openplan.plannen.models.factories.positie import PositieFactory
from openplan.plannen.models.factories.subdoel import SubdoelFactory

from ...models.evaluatie import Evaluatie
from .api_testcase import APITestCase


class EvaluatieAPITests(APITestCase):
    TYPE_NIET_ACTIEF_ERROR = _("Het gekozen type is niet actief. Kies een actief type.")

    def setUp(self):
        super().setUp()
        self.plan = PlanFactory.create()
        self.other_plan = PlanFactory.create()

    def test_create_evaluatie(self):
        evaluatietype = EvaluatieTypeFactory.create()
        plan = PlanFactory.create()
        url = reverse("plannen:evaluatie-list")
        data = {
            "evaluatietype_uuid": str(evaluatietype.uuid),
            "plan_uuid": str(plan.uuid),
            "naam": "Eerste evaluatie",
            "datum": date.today().isoformat(),
        }

        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        evaluatie = Evaluatie.objects.get(uuid=response.data["uuid"])
        self.assertEqual(evaluatie.plan, plan)
        self.assertEqual(evaluatie.evaluatietype, evaluatietype)
        self.assertEqual(evaluatie.naam, "Eerste evaluatie")
        self.assertEqual(evaluatie.status, Doelstatus.GEPLAND)

    def test_create_evaluatie_missing_required_fields(self):
        url = reverse("plannen:evaluatie-list")
        data = {
            "plan_uuid": str(self.plan.uuid),
            "datum": date.today().isoformat(),
        }

        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        for field in ("evaluatietypeUuid", "naam"):
            with self.subTest(field=field):
                error = get_validation_errors(response, field)
                self.assertIsNotNone(error)
                self.assertEqual(error["code"], "required")

    def test_list_evaluaties(self):
        EvaluatieFactory.create_batch(3)

        url = reverse("plannen:evaluatie-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()["results"]
        self.assertEqual(len(data), 3)
        for item in data:
            self.assertIn("uuid", item)
            self.assertIn("plan", item)
            self.assertIn("naam", item)
            self.assertIn("evaluatietype", item)

    def test_retrieve_evaluatie(self):
        evaluatie = EvaluatieFactory.create()
        url = reverse("plannen:evaluatie-detail", kwargs={"uuid": evaluatie.uuid})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["uuid"], str(evaluatie.uuid))
        self.assertEqual(response.data["plan"]["uuid"], str(evaluatie.plan.uuid))
        self.assertEqual(response.data["naam"], evaluatie.naam)
        self.assertEqual(response.data["status"], Doelstatus.GEPLAND)
        self.assertEqual(
            response.data["evaluatietype"]["uuid"], str(evaluatie.evaluatietype.uuid)
        )
        self.assertEqual(
            response.data["evaluatietype"]["naam"], evaluatie.evaluatietype.naam
        )

    def test_update_evaluatie(self):
        evaluatietype = EvaluatieTypeFactory.create()
        evaluatie = EvaluatieFactory.create()

        url = reverse("plannen:evaluatie-detail", kwargs={"uuid": evaluatie.uuid})
        data = {
            "evaluatietype_uuid": str(evaluatietype.uuid),
            "naam": "Bijgewerkte evaluatie",
            "datum": date.today().isoformat(),
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        evaluatie.refresh_from_db()
        self.assertEqual(evaluatie.evaluatietype, evaluatietype)
        self.assertEqual(evaluatie.naam, "Bijgewerkte evaluatie")

    def test_partial_update_evaluatie(self):
        evaluatie = EvaluatieFactory.create()

        url = reverse("plannen:evaluatie-detail", kwargs={"uuid": evaluatie.uuid})
        data = {
            "naam": "Update",
        }
        response = self.client.patch(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        evaluatie.refresh_from_db()
        self.assertEqual(evaluatie.naam, "Update")

    def test_patch_plan_returns_400_and_does_not_write(self):
        evaluatie = EvaluatieFactory.create()
        original_plan = evaluatie.plan

        url = reverse("plannen:evaluatie-detail", kwargs={"uuid": evaluatie.uuid})
        data = {
            "planUuid": str(PlanFactory.create().uuid),
        }

        response = self.client.patch(url, data, format="json")

        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST, response.json()
        )
        invalid_params = response.json()["invalidParams"]
        self.assertEqual(len(invalid_params), 1)

        evaluatie.refresh_from_db()
        self.assertEqual(evaluatie.plan, original_plan)

    def test_delete_evaluatie(self):
        evaluatie = EvaluatieFactory.create()
        url = reverse("plannen:evaluatie-detail", kwargs={"uuid": evaluatie.uuid})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Evaluatie.objects.filter(uuid=evaluatie.uuid).exists())

    def test_delete_evaluatietype_in_use_is_protected(self):
        # Evaluatie.evaluatietype uses on_delete=PROTECT
        evaluatie = EvaluatieFactory.create()
        with self.assertRaises(ProtectedError):
            evaluatie.evaluatietype.delete()

    def test_create_evaluatie_with_niet_actief_evaluatietype(self):
        evaluatietype = EvaluatieTypeFactory.create(status=Typestatus.NIET_ACTIEF)

        url = reverse("plannen:evaluatie-list")
        data = {
            "plan_uuid": str(self.plan.uuid),
            "evaluatietype_uuid": str(evaluatietype.uuid),
            "naam": "Evaluatie met niet-actief type",
            "datum": date.today().isoformat(),
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "evaluatietypeUuid")
        self.assertEqual(error["code"], "inactive-type")
        self.assertEqual(error["reason"], self.TYPE_NIET_ACTIEF_ERROR)
        self.assertFalse(Evaluatie.objects.exists())

    def test_create_evaluatie_with_actief_evaluatietype(self):
        evaluatietype = EvaluatieTypeFactory.create(status=Typestatus.ACTIEF)

        url = reverse("plannen:evaluatie-list")
        data = {
            "plan_uuid": str(self.plan.uuid),
            "evaluatietype_uuid": str(evaluatietype.uuid),
            "naam": "Evaluatie met actief type",
            "datum": date.today().isoformat(),
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertTrue(Evaluatie.objects.filter(evaluatietype=evaluatietype).exists())

    def test_partial_update_evaluatie_with_niet_actief_evaluatietype(self):
        evaluatie = EvaluatieFactory.create()
        evaluatie.evaluatietype.status = Typestatus.NIET_ACTIEF
        evaluatie.evaluatietype.save()

        url = reverse("plannen:evaluatie-detail", kwargs={"uuid": evaluatie.uuid})
        response = self.client.patch(
            url, {"naam": "Nog steeds bewerkbaar"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        evaluatie.refresh_from_db()
        self.assertEqual(evaluatie.naam, "Nog steeds bewerkbaar")

    def test_update_evaluatie_with_niet_actief_evaluatietype(self):
        evaluatie = EvaluatieFactory.create()
        evaluatie.evaluatietype.status = Typestatus.NIET_ACTIEF
        evaluatie.evaluatietype.save()

        url = reverse("plannen:evaluatie-detail", kwargs={"uuid": evaluatie.uuid})
        data = {
            "evaluatietype_uuid": str(evaluatie.evaluatietype.uuid),
            "naam": "Volledige update",
            "datum": date.today().isoformat(),
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        evaluatie.refresh_from_db()
        self.assertEqual(evaluatie.naam, "Volledige update")

    def test_update_evaluatie_to_other_niet_actief_evaluatietype(self):
        evaluatie = EvaluatieFactory.create()
        current_type = evaluatie.evaluatietype
        inactive_type = EvaluatieTypeFactory.create(status=Typestatus.NIET_ACTIEF)

        url = reverse("plannen:evaluatie-detail", kwargs={"uuid": evaluatie.uuid})
        response = self.client.patch(
            url, {"evaluatietype_uuid": str(inactive_type.uuid)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "evaluatietypeUuid")
        self.assertEqual(error["code"], "inactive-type")

        evaluatie.refresh_from_db()
        self.assertEqual(evaluatie.evaluatietype, current_type)

    def test_authentication_required(self):
        client = APIClient()
        url = reverse("plannen:evaluatie-list")
        response = client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_filter_by_plan_uuid(self):
        evaluatie1 = EvaluatieFactory.create(plan=self.plan)
        EvaluatieFactory.create(plan=self.other_plan)

        url = reverse("plannen:evaluatie-list")
        response = self.client.get(url, {"plan__uuid": str(self.plan.uuid)})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(evaluatie1.uuid))

    def test_filter_by_status(self):
        other_status = next(s for s in Doelstatus if s != Doelstatus.GEPLAND)
        evaluatie1 = EvaluatieFactory.create(status=Doelstatus.GEPLAND)
        EvaluatieFactory.create(status=other_status)

        url = reverse("plannen:evaluatie-list")
        response = self.client.get(url, {"status": Doelstatus.GEPLAND.value})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(evaluatie1.uuid))

    def test_filter_datum(self):
        EvaluatieFactory.create(datum="2024-06-07")
        EvaluatieFactory.create(datum="2025-06-07")

        url = reverse("plannen:evaluatie-list")

        with self.subTest("exact"):
            response = self.client.get(url, {"datum": "2024-06-07"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data["count"], 1)

        with self.subTest("lte"):
            response = self.client.get(url, {"datum__lte": "2024-07-07"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data["count"], 1)

        with self.subTest("gte"):
            response = self.client.get(url, {"datum__gte": "2025-04-07"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data["count"], 1)

    @patch.object(evaluatie_create_counter, "add", wraps=evaluatie_create_counter.add)
    def test_create_evaluatie_increments_metric(self, mock_add: MagicMock):
        evaluatietype = EvaluatieTypeFactory.create()
        url = reverse("plannen:evaluatie-list")
        data = {
            "plan_uuid": str(self.plan.uuid),
            "evaluatietype_uuid": str(evaluatietype.uuid),
            "naam": "Evaluatie metric",
            "datum": date.today().isoformat(),
        }

        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        mock_add.assert_called_once_with(1)

    @patch.object(evaluatie_update_counter, "add", wraps=evaluatie_update_counter.add)
    def test_update_evaluatie_increments_metric(self, mock_add: MagicMock):
        evaluatie = EvaluatieFactory.create()
        evaluatietype = EvaluatieTypeFactory.create()
        url = reverse("plannen:evaluatie-detail", kwargs={"uuid": evaluatie.uuid})
        data = {
            "evaluatietype_uuid": str(evaluatietype.uuid),
            "naam": "Bijgewerkte evaluatie metric",
            "datum": date.today().isoformat(),
        }

        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        mock_add.assert_called_once_with(1)

    @patch.object(evaluatie_delete_counter, "add", wraps=evaluatie_delete_counter.add)
    def test_delete_evaluatie_increments_metric(self, mock_add: MagicMock):
        evaluatie = EvaluatieFactory.create()
        url = reverse("plannen:evaluatie-detail", kwargs={"uuid": evaluatie.uuid})

        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        mock_add.assert_called_once_with(1)


class EvaluatieRelatiesAPITests(APITestCase):
    def setUp(self):
        super().setUp()
        self.plan = PlanFactory.create()
        self.evaluatietype = EvaluatieTypeFactory.create()
        self.list_url = reverse("plannen:evaluatie-list")

    def _base_data(self, **extra):
        data = {
            "evaluatietype_uuid": str(self.evaluatietype.uuid),
            "naam": "Evaluatie met relaties",
            "datum": date.today().isoformat(),
        }
        data.update(extra)
        return data

    def _detail_url(self, evaluatie):
        return reverse("plannen:evaluatie-detail", kwargs={"uuid": evaluatie.uuid})

    def test_uuid_fields_are_write_only(self):
        evaluatie = EvaluatieFactory.create()

        response = self.client.get(self._detail_url(evaluatie))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        body = response.json()
        for field in (
            "evaluatietypeUuid",
            "positieUuids",
            "doelUuids",
            "subdoelUuids",
        ):
            with self.subTest(field=field):
                self.assertNotIn(field, body)

    def test_create_with_unknown_evaluatietype_uuid(self):
        data = self._base_data(evaluatietype_uuid=str(uuid.uuid4()))

        response = self.client.post(self.list_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIsNotNone(get_validation_errors(response, "evaluatietypeUuid"))
        self.assertFalse(Evaluatie.objects.exists())

    def test_create_with_invalid_evaluatietype_uuid_format(self):
        data = self._base_data(evaluatietype_uuid="geen-uuid")

        response = self.client.post(self.list_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIsNotNone(get_validation_errors(response, "evaluatietypeUuid"))

    def test_partial_update_evaluatietype(self):
        evaluatie = EvaluatieFactory.create()
        new_type = EvaluatieTypeFactory.create()

        response = self.client.patch(
            self._detail_url(evaluatie),
            {"evaluatietype_uuid": str(new_type.uuid)},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        evaluatie.refresh_from_db()
        self.assertEqual(evaluatie.evaluatietype, new_type)

    def test_create_without_relations(self):
        response = self.client.post(
            self.list_url,
            self._base_data(
                plan_uuid=str(self.plan.uuid),
            ),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["doelen"], [])
        self.assertEqual(response.data["posities"], [])
        evaluatie = Evaluatie.objects.get(uuid=response.data["uuid"])
        self.assertFalse(evaluatie.posities.exists())
        self.assertFalse(evaluatie.doelen.exists())
        self.assertFalse(evaluatie.subdoelen.exists())

    def test_create_with_relations(self):
        posities = PositieFactory.create_batch(2)
        doelen = DoelFactory.create_batch(2)
        subdoelen = SubdoelFactory.create_batch(2)
        data = self._base_data(
            plan_uuid=str(self.plan.uuid),
            positie_uuids=[str(p.uuid) for p in posities],
            doel_uuids=[str(d.uuid) for d in doelen],
            subdoel_uuids=[str(s.uuid) for s in subdoelen],
        )

        response = self.client.post(self.list_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        evaluatie = Evaluatie.objects.get(uuid=response.data["uuid"])
        self.assertEqual(set(evaluatie.posities.all()), set(posities))
        self.assertEqual(set(evaluatie.doelen.all()), set(doelen))
        self.assertEqual(set(evaluatie.subdoelen.all()), set(subdoelen))

        self.assertEqual(
            {str(p["uuid"]) for p in response.data["posities"]},
            {str(p.uuid) for p in posities},
        )
        self.assertEqual(
            {str(d["uuid"]) for d in response.data["doelen"]},
            {str(d.uuid) for d in doelen},
        )

    def test_retrieve_shows_nested_posities_and_doelen(self):
        evaluatie = EvaluatieFactory.create()
        positie = PositieFactory.create()
        doel = DoelFactory.create()
        evaluatie.posities.add(positie)
        evaluatie.doelen.add(doel)

        response = self.client.get(self._detail_url(evaluatie))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["posities"]), 1)
        self.assertEqual(str(response.data["posities"][0]["uuid"]), str(positie.uuid))
        self.assertEqual(response.data["posities"][0]["naam"], positie.naam)

        self.assertEqual(len(response.data["doelen"]), 1)
        self.assertEqual(str(response.data["doelen"][0]["uuid"]), str(doel.uuid))
        # TODO: check subdoelen once the nested serializer exists

    def test_update_replaces_relations(self):
        evaluatie = EvaluatieFactory.create()
        evaluatie.posities.add(PositieFactory.create())
        evaluatie.doelen.add(DoelFactory.create())
        evaluatie.subdoelen.add(SubdoelFactory.create())
        new_positie = PositieFactory.create()
        new_doel = DoelFactory.create()
        new_subdoel = SubdoelFactory.create()

        response = self.client.put(
            self._detail_url(evaluatie),
            self._base_data(
                positie_uuids=[str(new_positie.uuid)],
                doel_uuids=[str(new_doel.uuid)],
                subdoel_uuids=[str(new_subdoel.uuid)],
            ),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(list(evaluatie.posities.all()), [new_positie])
        self.assertEqual(list(evaluatie.doelen.all()), [new_doel])
        self.assertEqual(list(evaluatie.subdoelen.all()), [new_subdoel])

    def test_partial_update_clears_relations(self):
        evaluatie = EvaluatieFactory.create()
        evaluatie.posities.add(PositieFactory.create())
        evaluatie.doelen.add(DoelFactory.create())
        evaluatie.subdoelen.add(SubdoelFactory.create())

        response = self.client.patch(
            self._detail_url(evaluatie),
            {"positie_uuids": [], "doel_uuids": [], "subdoel_uuids": []},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(evaluatie.posities.exists())
        self.assertFalse(evaluatie.doelen.exists())
        self.assertFalse(evaluatie.subdoelen.exists())

    def test_partial_update_without_relations_keeps_them(self):
        evaluatie = EvaluatieFactory.create()
        positie = PositieFactory.create()
        doel = DoelFactory.create()
        subdoel = SubdoelFactory.create()
        evaluatie.posities.add(positie)
        evaluatie.doelen.add(doel)
        evaluatie.subdoelen.add(subdoel)

        response = self.client.patch(
            self._detail_url(evaluatie), {"naam": "Andere naam"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(list(evaluatie.posities.all()), [positie])
        self.assertEqual(list(evaluatie.doelen.all()), [doel])
        self.assertEqual(list(evaluatie.subdoelen.all()), [subdoel])


class EvaluatieURNAPITests(APITestCase):
    URN_ERROR = (
        "Voer een geldige URN in. Juiste indeling: ‘urn:<namespace>:<resource>’ "
        "(bijv., urn:isbn:9780143127796)."
    )

    ZAAK_URN_1 = "urn:nld:gemeente:zaak:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"
    ZAAK_URN_2 = "urn:nld:gemeente:zaak:uuid:9b1e2c4a-7d3f-4e8a-b6c1-2f5d8e9a0b17"

    def setUp(self):
        super().setUp()
        self.plan = PlanFactory.create()
        self.evaluatietype = EvaluatieTypeFactory.create()
        self.list_url = reverse("plannen:evaluatie-list")

    def _base_data(self, **extra):
        data = {
            "plan_uuid": str(self.plan.uuid),
            "evaluatietype_uuid": str(self.evaluatietype.uuid),
            "naam": "Evaluatie met URN's",
            "datum": date.today().isoformat(),
        }
        data.update(extra)
        return data

    def _detail_url(self, evaluatie):
        return reverse("plannen:evaluatie-detail", kwargs={"uuid": evaluatie.uuid})

    def test_create_with_zaken(self):
        zaken = [{"urn": self.ZAAK_URN_1}, {"urn": self.ZAAK_URN_2}]

        response = self.client.post(
            self.list_url, self._base_data(zaken=zaken), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertEqual(response.json()["zaken"], zaken)
        evaluatie = Evaluatie.objects.get(uuid=response.data["uuid"])
        self.assertEqual(evaluatie.zaken, zaken)

    def test_create_without_zaken_defaults_to_empty_list(self):
        response = self.client.post(self.list_url, self._base_data(), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertEqual(response.json()["zaken"], [])
        evaluatie = Evaluatie.objects.get(uuid=response.data["uuid"])
        self.assertEqual(evaluatie.zaken, [])

    def test_retrieve_includes_zaken(self):
        evaluatie = EvaluatieFactory.create(zaken=[{"urn": self.ZAAK_URN_1}])

        response = self.client.get(self._detail_url(evaluatie))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["zaken"], [{"urn": self.ZAAK_URN_1}])

    def test_partial_update_zaken(self):
        evaluatie = EvaluatieFactory.create(zaken=[{"urn": self.ZAAK_URN_1}])

        response = self.client.patch(
            self._detail_url(evaluatie),
            {"zaken": [{"urn": self.ZAAK_URN_2}]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        evaluatie.refresh_from_db()
        self.assertEqual(evaluatie.zaken, [{"urn": self.ZAAK_URN_2}])

    def test_partial_update_zaken_to_empty_list(self):
        evaluatie = EvaluatieFactory.create(zaken=[{"urn": self.ZAAK_URN_1}])

        response = self.client.patch(
            self._detail_url(evaluatie), {"zaken": []}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        evaluatie.refresh_from_db()
        self.assertEqual(evaluatie.zaken, [])

    def test_create_with_urn_fields(self):
        data = self._base_data(
            contactmoment="urn:nld:gemeente:contactmoment:1",
            eigenaar="urn:nld:gemeente:medewerker:1",
            verslag="urn:nld:gemeente:document:1",
        )

        response = self.client.post(self.list_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        evaluatie = Evaluatie.objects.get(uuid=response.data["uuid"])
        self.assertEqual(evaluatie.contactmoment, "urn:nld:gemeente:contactmoment:1")
        self.assertEqual(evaluatie.eigenaar, "urn:nld:gemeente:medewerker:1")
        self.assertEqual(evaluatie.verslag, "urn:nld:gemeente:document:1")

    def test_create_duplicate_zaken_does_not_write(self):
        data = self._base_data(
            zaken=[{"urn": self.ZAAK_URN_1}, {"urn": self.ZAAK_URN_1}]
        )

        response = self.client.post(self.list_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "zaken")
        self.assertEqual(error["code"], UniqueURNsValidator.code)
        self.assertFalse(Evaluatie.objects.exists())

    def test_invalid_create_urn_fields_evaluatie(self):
        data = self._base_data(
            zaken=[{"urn": "invalid"}],
            contactmoment="invalid",
            eigenaar="test:maykin:organisatie:medewerker:1234567892",
            verslag="urn:1",
        )

        response = self.client.post(self.list_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        for name in ("zaken.0.urn", "contactmoment", "eigenaar", "verslag"):
            with self.subTest(name=name):
                self.assertEqual(
                    get_validation_errors(response, name),
                    {
                        "name": name,
                        "code": "invalid_urn",
                        "reason": self.URN_ERROR,
                    },
                )
        self.assertFalse(Evaluatie.objects.exists())

    def test_filter_zaken(self):
        evaluatie1 = EvaluatieFactory.create(
            zaken=[{"urn": self.ZAAK_URN_1}, {"urn": self.ZAAK_URN_2}]
        )
        EvaluatieFactory.create(zaken=[{"urn": self.ZAAK_URN_2}])

        response = self.client.get(self.list_url, {"zaken": self.ZAAK_URN_1})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(evaluatie1.uuid))

    def test_filter_zaken_on_urn_segment(self):
        evaluatie1 = EvaluatieFactory.create(zaken=[{"urn": self.ZAAK_URN_1}])
        EvaluatieFactory.create(zaken=[{"urn": self.ZAAK_URN_2}])

        with self.subTest("full segment"):
            response = self.client.get(
                self.list_url, {"zaken": "45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"}
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)
            self.assertEqual(response.data["results"][0]["uuid"], str(evaluatie1.uuid))

        with self.subTest("partial segment"):
            response = self.client.get(self.list_url, {"zaken": "45c8e3f0"})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 0)

    def test_filter_urn_fields(self):
        for field in ("contactmoment", "eigenaar", "verslag"):
            with self.subTest(field=field):
                Evaluatie.objects.all().delete()
                evaluatie1 = EvaluatieFactory.create(
                    **{field: f"urn:example:{field}:1"}
                )
                EvaluatieFactory.create(**{field: f"urn:example:{field}:2"})

                response = self.client.get(
                    self.list_url, {field: f"urn:example:{field}:1"}
                )

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data["count"], 1)
                self.assertEqual(
                    response.data["results"][0]["uuid"], str(evaluatie1.uuid)
                )
