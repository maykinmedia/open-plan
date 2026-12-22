from datetime import date, datetime
from unittest.mock import MagicMock, patch

from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from rest_framework import status
from rest_framework.test import APIClient
from vng_api_common.tests import get_validation_errors

from openplan.plannen.enums.status import Planstatus
from openplan.plannen.metrics import (
    plannen_create_counter,
    plannen_delete_counter,
    plannen_update_counter,
)
from openplan.plannen.models.factories.doel import DoelFactory
from openplan.plannen.models.factories.plan import PlanFactory
from openplan.plannen.models.factories.positie import PositieFactory
from openplan.plannen.models.factories.subdoel import SubdoelFactory
from openplan.plannen.models.factories.subject import SubjectFactory

from ...models.plan import Plan
from ..serializers.validators import UniqueURNsValidator
from .api_testcase import APITestCase


class PlanAPITests(APITestCase):
    DATUM_ERROR = _(
        "De einddatum mag niet op een eerdere of dezelfde dag vallen als de startdatum."
    )
    BEOOGDE_EINDDATUM_ERROR = _(
        "De beoogde_einddatum mag niet op een eerdere of dezelfde dag vallen "
        "als de beoogde_startdatum."
    )
    URN_ERROR = (
        "Voer een geldige URN in. Juiste indeling: ‘urn:<namespace>:<resource>’ "
        "(bijv., urn:isbn:9780143127796)."
    )

    ZAAK_URN_1 = "urn:nld:gemeente:zaak:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"
    ZAAK_URN_2 = "urn:nld:gemeente:zaak:uuid:9b1e2c4a-7d3f-4e8a-b6c1-2f5d8e9a0b17"
    CONTACTMOMENT_URN_1 = (
        "urn:nld:gemeente:contactmoment:uuid:1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d"
    )
    CONTACTMOMENT_URN_2 = (
        "urn:nld:gemeente:contactmoment:uuid:6f5e4d3c-2b1a-4c9d-8e7f-a0b1c2d3e4f5"
    )

    def setUp(self):
        super().setUp()
        self.data = {
            "naam": "Test Plan",
            "startdatum": date.today().isoformat(),
            "beoogde_startdatum": date.today().isoformat(),
        }

    def test_create_plan(self):
        url = reverse("plannen:plan-list")
        data = {
            "naam": "Test Instrument",
            "startdatum": date.today().isoformat(),
            "beoogde_startdatum": date.today().isoformat(),
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        plan = Plan.objects.get(uuid=response.data["uuid"])
        self.assertEqual(str(plan.uuid), response.data["uuid"])

    def test_list_plans(self):
        PlanFactory.create_batch(3)

        url = reverse("plannen:plan-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()["results"]
        self.assertEqual(len(data), 3)

        for plan_data in data:
            self.assertIn("uuid", plan_data)

    def test_retrieve_plan(self):
        plan = PlanFactory.create()

        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["uuid"], str(plan.uuid))

    def test_update_plan(self):
        plan = PlanFactory.create()

        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        data = {
            "naam": "Test update instrument",
            "startdatum": date.today().isoformat(),
            "beoogde_startdatum": date.today().isoformat(),
        }
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        plan.refresh_from_db()
        self.assertEqual(plan.naam, "Test update instrument")

    def test_partial_update_plan(self):
        plan = PlanFactory.create()

        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        data = {"naam": "Test update instrument"}
        response = self.client.patch(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        plan.refresh_from_db()
        self.assertEqual(plan.naam, "Test update instrument")

    def test_delete_plan(self):
        plan = PlanFactory.create()

        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Plan.objects.filter(uuid=plan.uuid).exists())

    def test_create_plan_with_valid_einddatums(self):
        url = reverse("plannen:plan-list")
        data = {
            **self.data,
            "startdatum": "2026-01-10",
            "einddatum": "2026-01-20",
            "beoogde_startdatum": "2026-01-10",
            "beoogde_einddatum": "2026-01-20",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_plan_einddatum_before_startdatum(self):
        url = reverse("plannen:plan-list")
        data = {
            **self.data,
            "startdatum": "2026-01-10",
            "einddatum": "2026-01-05",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "einddatum")
        self.assertEqual(error["reason"], self.DATUM_ERROR)
        self.assertFalse(Plan.objects.exists())

    def test_create_plan_einddatum_same_as_startdatum(self):
        url = reverse("plannen:plan-list")
        data = {
            **self.data,
            "startdatum": "2026-01-10",
            "einddatum": "2026-01-10",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "einddatum")
        self.assertEqual(error["reason"], self.DATUM_ERROR)

    def test_create_plan_beoogde_einddatum_before_beoogde_startdatum(self):
        url = reverse("plannen:plan-list")
        data = {
            **self.data,
            "beoogde_startdatum": "2026-01-10",
            "beoogde_einddatum": "2026-01-05",
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "beoogdeEinddatum")
        self.assertEqual(error["reason"], self.BEOOGDE_EINDDATUM_ERROR)
        self.assertFalse(Plan.objects.exists())

    def test_partial_update_plan_einddatum_before_existing_startdatum(self):
        plan = PlanFactory.create(startdatum=date(2026, 1, 10), einddatum=None)

        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        response = self.client.patch(url, {"einddatum": "2026-01-05"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "einddatum")
        self.assertEqual(error["reason"], self.DATUM_ERROR)
        plan.refresh_from_db()
        self.assertIsNone(plan.einddatum)

    def test_partial_update_plan_startdatum_after_existing_einddatum(self):
        plan = PlanFactory.create(
            startdatum=date(2026, 1, 10), einddatum=date(2026, 1, 20)
        )

        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        response = self.client.patch(url, {"startdatum": "2026-01-25"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "einddatum")
        self.assertEqual(error["reason"], self.DATUM_ERROR)
        plan.refresh_from_db()
        self.assertEqual(plan.startdatum, date(2026, 1, 10))

    def test_partial_update_plan_valid_einddatum(self):
        plan = PlanFactory.create(
            startdatum=date(2026, 1, 10),
            einddatum=None,
            beoogde_startdatum=date(2026, 1, 10),
            beoogde_einddatum=None,
        )

        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        response = self.client.patch(url, {"einddatum": "2026-01-20"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        plan.refresh_from_db()
        self.assertEqual(plan.einddatum, date(2026, 1, 20))

    def test_create_plan_with_zaken_and_contactmomenten(self):
        url = reverse("plannen:plan-list")
        zaken = [{"urn": self.ZAAK_URN_1}, {"urn": self.ZAAK_URN_2}]
        contactmomenten = [{"urn": self.CONTACTMOMENT_URN_1}]
        data = {**self.data, "zaken": zaken, "contactmomenten": contactmomenten}
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertEqual(response.json()["zaken"], zaken)
        self.assertEqual(response.json()["contactmomenten"], contactmomenten)
        plan = Plan.objects.get(uuid=response.data["uuid"])
        self.assertEqual(plan.zaken, zaken)
        self.assertEqual(plan.contactmomenten, contactmomenten)

    def test_create_plan_without_zaken_and_contactmomenten_defaults_to_empty_list(
        self,
    ):
        url = reverse("plannen:plan-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        self.assertEqual(response.json()["zaken"], [])
        self.assertEqual(response.json()["contactmomenten"], [])

    def test_create_plan_duplicate_zaken_does_not_write(self):
        url = reverse("plannen:plan-list")
        data = {
            **self.data,
            "zaken": [{"urn": self.ZAAK_URN_2}, {"urn": self.ZAAK_URN_2}],
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "zaken")
        self.assertEqual(error["code"], UniqueURNsValidator.code)
        self.assertFalse(Plan.objects.exists())

    def test_create_contactmomenten_duplicate_zaken_does_not_write(self):
        url = reverse("plannen:plan-list")
        data = {
            **self.data,
            "contactmomenten": [
                {"urn": self.CONTACTMOMENT_URN_2},
                {"urn": self.CONTACTMOMENT_URN_2},
            ],
        }
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "contactmomenten")
        self.assertEqual(error["code"], UniqueURNsValidator.code)
        self.assertFalse(Plan.objects.exists())

    def test_retrieve_plan_includes_zaken_and_contactmomenten(self):
        plan = PlanFactory.create(
            zaken=[{"urn": self.ZAAK_URN_1}],
            contactmomenten=[{"urn": self.CONTACTMOMENT_URN_1}],
        )

        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["zaken"], [{"urn": self.ZAAK_URN_1}])
        self.assertEqual(
            response.json()["contactmomenten"], [{"urn": self.CONTACTMOMENT_URN_1}]
        )

    def test_partial_update_zaken(self):
        plan = PlanFactory.create(zaken=[{"urn": self.ZAAK_URN_1}])

        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        response = self.client.patch(
            url, {"zaken": [{"urn": self.ZAAK_URN_2}]}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        plan.refresh_from_db()
        self.assertEqual(plan.zaken, [{"urn": self.ZAAK_URN_2}])

    def test_partial_update_zaken_to_empty_list(self):
        plan = PlanFactory.create(zaken=[{"urn": self.ZAAK_URN_1}])

        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        response = self.client.patch(url, {"zaken": []}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        plan.refresh_from_db()
        self.assertEqual(plan.zaken, [])

    def test_partial_update_contactmomenten(self):
        plan = PlanFactory.create(contactmomenten=[{"urn": self.CONTACTMOMENT_URN_1}])

        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        response = self.client.patch(
            url,
            {"contactmomenten": [{"urn": self.CONTACTMOMENT_URN_2}]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        plan.refresh_from_db()
        self.assertEqual(plan.contactmomenten, [{"urn": self.CONTACTMOMENT_URN_2}])

    def test_invalid_create_urn_fields_plan(self):
        self.assertFalse(Plan.objects.exists())

        data = {
            **self.data,
            "zaken": [{"urn": "invalid"}],
            "contactmomenten": [{"urn": "urn:1"}],
            "eigenaar": "test:maykin:organisatie:medewerker:1234567892",
        }

        url = reverse("plannen:plan-list")
        response = self.client.post(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(
            get_validation_errors(response, "zaken.0.urn"),
            {
                "name": "zaken.0.urn",
                "code": "invalid_urn",
                "reason": self.URN_ERROR,
            },
        )
        self.assertEqual(
            get_validation_errors(response, "contactmomenten.0.urn"),
            {
                "name": "contactmomenten.0.urn",
                "code": "invalid_urn",
                "reason": self.URN_ERROR,
            },
        )
        self.assertEqual(
            get_validation_errors(response, "eigenaar"),
            {
                "name": "eigenaar",
                "code": "invalid_urn",
                "reason": self.URN_ERROR,
            },
        )
        self.assertFalse(Plan.objects.exists())

    def test_authentication_required(self):
        client = APIClient()
        url = reverse("plannen:plan-list")

        response = client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_filter_status(self):
        plan1 = PlanFactory.create(status=Planstatus.CONCEPT)
        PlanFactory.create(status=Planstatus.VASTGESTELD)

        url = reverse("plannen:plan-list")
        response = self.client.get(url, {"status": "concept"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(plan1.uuid))

    def test_filter_naam(self):
        plan1 = PlanFactory.create(naam="Project Start")
        PlanFactory.create(naam="Project End")

        url = reverse("plannen:plan-list")
        with self.subTest("exact"):
            response = self.client.get(url, {"naam": "Project Start"})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)
            self.assertEqual(response.data["results"][0]["uuid"], str(plan1.uuid))

        with self.subTest("icontains"):
            response = self.client.get(url, {"naam__icontains": "Start"})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)
            self.assertEqual(response.data["results"][0]["uuid"], str(plan1.uuid))

    def test_filter_eigenaar(self):
        plan1 = PlanFactory.create(eigenaar="urn:example:persoon:1")
        PlanFactory.create(eigenaar="urn:example:persoon:2")

        url = reverse("plannen:plan-list")
        response = self.client.get(url, {"eigenaar": "urn:example:persoon:1"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(plan1.uuid))

    def test_filter_zaken(self):
        plan1 = PlanFactory.create(
            zaken=[{"urn": self.ZAAK_URN_1}, {"urn": self.ZAAK_URN_2}]
        )
        PlanFactory.create(zaken=[{"urn": self.ZAAK_URN_2}])

        url = reverse("plannen:plan-list")
        response = self.client.get(url, {"zaken": self.ZAAK_URN_1})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(plan1.uuid))

    def test_filter_zaken_on_urn_segment(self):
        plan1 = PlanFactory.create(zaken=[{"urn": self.ZAAK_URN_1}])
        PlanFactory.create(zaken=[{"urn": self.ZAAK_URN_2}])

        url = reverse("plannen:plan-list")

        with self.subTest("full segment"):
            response = self.client.get(
                url, {"zaken": "45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"}
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)
            self.assertEqual(response.data["results"][0]["uuid"], str(plan1.uuid))

        with self.subTest("partial segment"):
            response = self.client.get(url, {"zaken": "45c8e3f0"})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 0)

    def test_filter_contactmomenten(self):
        plan1 = PlanFactory.create(contactmomenten=[{"urn": self.CONTACTMOMENT_URN_1}])
        PlanFactory.create(contactmomenten=[{"urn": self.CONTACTMOMENT_URN_2}])

        url = reverse("plannen:plan-list")
        response = self.client.get(url, {"contactmomenten": self.CONTACTMOMENT_URN_1})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["uuid"], str(plan1.uuid))

    def test_startdatum_filter(self):
        plan1 = PlanFactory.create(startdatum=timezone.make_aware(datetime(2026, 1, 1)))
        PlanFactory.create(startdatum=timezone.make_aware(datetime(2026, 2, 1)))

        url = reverse("plannen:plan-list")
        with self.subTest("exact"):
            response = self.client.get(url, {"startdatum": "2026-01-01"})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)
            self.assertEqual(response.data["results"][0]["uuid"], str(plan1.uuid))

        with self.subTest("lte"):
            response = self.client.get(url, {"startdatum__lte": "2026-01-31"})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)

        with self.subTest("gte"):
            response = self.client.get(url, {"startdatum__gte": "2026-02-01"})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)

    def test_einddatum_filter(self):
        plan1 = PlanFactory.create(
            startdatum=timezone.make_aware(datetime(2026, 1, 1)),
            einddatum=timezone.make_aware(datetime(2026, 1, 15)),
        )
        PlanFactory.create(
            startdatum=timezone.make_aware(datetime(2026, 2, 1)),
            einddatum=timezone.make_aware(datetime(2026, 2, 15)),
        )

        url = reverse("plannen:plan-list")
        with self.subTest("exact"):
            response = self.client.get(url, {"einddatum": "2026-01-15"})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)
            self.assertEqual(response.data["results"][0]["uuid"], str(plan1.uuid))

        with self.subTest("lte"):
            response = self.client.get(url, {"einddatum__lte": "2026-01-31"})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)

        with self.subTest("gte"):
            response = self.client.get(url, {"einddatum__gte": "2026-02-01"})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["count"], 1)

    @patch.object(plannen_create_counter, "add", wraps=plannen_create_counter.add)
    def test_create_plan_increments_metric(self, mock_add: MagicMock):
        url = reverse("plannen:plan-list")
        data = {
            "naam": "Test Instrument",
            "startdatum": date.today().isoformat(),
            "beoogde_startdatum": date.today().isoformat(),
        }
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, 201)
        mock_add.assert_called_once_with(1)

    @patch.object(plannen_update_counter, "add", wraps=plannen_update_counter.add)
    def test_update_plan_increments_metric(self, mock_add: MagicMock):
        plan = PlanFactory.create()
        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        data = {"naam": "Updated Plan"}
        response = self.client.patch(url, data, format="json")
        self.assertEqual(response.status_code, 200)
        mock_add.assert_called_once_with(1)

    @patch.object(plannen_delete_counter, "add", wraps=plannen_delete_counter.add)
    def test_delete_plan_increments_metric(self, mock_add: MagicMock):
        plan = PlanFactory.create()
        url = reverse("plannen:plan-detail", kwargs={"uuid": plan.uuid})
        response = self.client.delete(url)
        self.assertIn(response.status_code, (200, 204))
        mock_add.assert_called_once_with(1)


class PlanInzageAPITests(APITestCase):
    ZAAK_URN = "urn:nld:gemeente:zaak:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"
    CONTACTMOMENT_URN = (
        "urn:nld:gemeente:contactmoment:uuid:1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d"
    )
    PRODUCT_URN = "urn:nld:gemeente:product:uuid:9b1e2c4a-7d3f-4e8a-b6c1-2f5d8e9a0b17"

    def setUp(self):
        super().setUp()
        self.plan = PlanFactory.create()
        self.subject = SubjectFactory.create(plan=self.plan)
        self.positie = PositieFactory.create(subject=self.subject)
        self.doel = DoelFactory.create(positie=self.positie)
        self.subdoel = SubdoelFactory.create(
            doel=self.doel, producten=[{"urn": self.PRODUCT_URN}]
        )

    def test_inzage_plan(self):
        url = reverse("plannen:plan-inzage", kwargs={"uuid": self.plan.uuid})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data["uuid"], str(self.plan.uuid))

        subject = data["subjecten"][0]
        self.assertEqual(subject["uuid"], str(self.subject.uuid))

        positie = subject["posities"][0]
        self.assertEqual(positie["uuid"], str(self.positie.uuid))
        self.assertEqual(positie["positietype"], str(self.positie.positietype.uuid))

        doel = positie["doelen"][0]
        self.assertEqual(doel["uuid"], str(self.doel.uuid))
        self.assertEqual(doel["doeltype"], str(self.doel.doeltype.uuid))

        subdoel = doel["subdoelen"][0]
        self.assertEqual(subdoel["uuid"], str(self.subdoel.uuid))
        self.assertEqual(subdoel["subdoeltype"], str(self.subdoel.subdoeltype.uuid))
        self.assertEqual(subdoel["producten"], [{"urn": self.PRODUCT_URN}])

    def test_inzage_plan_includes_zaken_and_contactmomenten(self):
        plan = PlanFactory.create(
            zaken=[{"urn": self.ZAAK_URN}],
            contactmomenten=[{"urn": self.CONTACTMOMENT_URN}],
        )

        url = reverse("plannen:plan-inzage", kwargs={"uuid": plan.uuid})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["zaken"], [{"urn": self.ZAAK_URN}])
        self.assertEqual(
            response.json()["contactmomenten"], [{"urn": self.CONTACTMOMENT_URN}]
        )

    def test_inzage_plan_zonder_subjecten(self):
        plan = PlanFactory.create()

        url = reverse("plannen:plan-inzage", kwargs={"uuid": plan.uuid})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["subjecten"], [])

    def test_inzage_plan_toont_alleen_eigen_onderdelen(self):
        ander_plan = PlanFactory.create()
        ander_subject = SubjectFactory.create(plan=ander_plan)
        PositieFactory.create(subject=ander_subject)

        url = reverse("plannen:plan-inzage", kwargs={"uuid": self.plan.uuid})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        subjecten = response.json()["subjecten"]
        self.assertEqual([s["uuid"] for s in subjecten], [str(self.subject.uuid)])
        self.assertEqual(
            [p["uuid"] for p in subjecten[0]["posities"]], [str(self.positie.uuid)]
        )

    def test_inzage_unknown_plan(self):
        url = reverse(
            "plannen:plan-inzage",
            kwargs={"uuid": "00000000-0000-4000-8000-000000000000"},
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_inzage_is_read_only(self):
        url = reverse("plannen:plan-inzage", kwargs={"uuid": self.plan.uuid})

        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method):
                response = getattr(self.client, method)(url, {}, format="json")
                self.assertEqual(
                    response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
                )

        self.assertTrue(Plan.objects.filter(uuid=self.plan.uuid).exists())

    def test_inzage_ignores_list_filters(self):
        url = reverse("plannen:plan-inzage", kwargs={"uuid": self.plan.uuid})
        response = self.client.get(url, {"naam": "bestaat niet"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["uuid"], str(self.plan.uuid))

    def test_inzage_no_query_per_row(self):
        url = reverse("plannen:plan-inzage", kwargs={"uuid": self.plan.uuid})
        with CaptureQueriesContext(connection) as before:
            self.client.get(url)

        positie = PositieFactory.create(subject=self.subject)
        doel = DoelFactory.create(positie=positie)
        SubdoelFactory.create(doel=doel)
        SubdoelFactory.create(doel=self.doel)

        with CaptureQueriesContext(connection) as after:
            self.client.get(url)

        self.assertEqual(
            len(after),
            len(before),
            f"{len(before)} queries, {len(after)} with more rows",
        )

    def test_inzage_authentication_required(self):
        client = APIClient()
        url = reverse("plannen:plan-inzage", kwargs={"uuid": self.plan.uuid})

        response = client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
