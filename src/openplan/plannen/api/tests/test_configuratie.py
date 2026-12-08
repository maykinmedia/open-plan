import uuid

from django.urls import reverse

from rest_framework import status
from rest_framework.test import APIClient
from vng_api_common.tests import get_validation_errors

from openplan.plannen.models import (
    DoeltypeConfiguratie,
    PositietypeConfiguratie,
    SubdoelType,
    SubdoeltypeConfiguratie,
)
from openplan.plannen.models.doeltype import DoelType
from openplan.plannen.models.factories.configuratie import ConfiguratieFactory
from openplan.plannen.models.factories.domein import DomeinFactory
from openplan.plannen.models.factories.positietype import PositieTypeFactory
from openplan.plannen.models.positietype import PositieType

from ...enums.status import Typestatus
from ...models.configuratie import Configuratie
from .api_testcase import APITestCase


class ConfiguratieAPITests(APITestCase):
    def setUp(self):
        super().setUp()

        self.domein = DomeinFactory.create()

        self.data = {
            "domein_uuid": str(self.domein.uuid),
            "naam": "Test Configuratie",
            "omschrijving": "Beschrijving test configuratie",
            "status": Typestatus.ACTIEF,
        }

    def test_create_configuratie(self):
        url = reverse("plannen:configuratie-list")
        response = self.client.post(url, self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        configuratie = Configuratie.objects.get(uuid=response.data["uuid"])
        self.assertEqual(configuratie.naam, "Test Configuratie")
        self.assertEqual(configuratie.omschrijving, "Beschrijving test configuratie")
        self.assertEqual(configuratie.domein, self.domein)

    def test_list_configuraties(self):
        ConfiguratieFactory.create_batch(3, domein=self.domein)

        url = reverse("plannen:configuratie-list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()["results"]
        self.assertEqual(len(data), 3)

        for configuratie_data in data:
            self.assertIn("uuid", configuratie_data)
            self.assertIn("domein", configuratie_data)

    def test_retrieve_configuratie(self):
        configuratie = ConfiguratieFactory.create(domein=self.domein)

        url = reverse(
            "plannen:configuratie-detail",
            kwargs={"uuid": configuratie.uuid},
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["uuid"], str(configuratie.uuid))
        self.assertEqual(
            response.data["domein"]["uuid"],
            str(self.domein.uuid),
        )

    def test_update_configuratie(self):
        configuratie = ConfiguratieFactory.create(domein=self.domein)
        nieuw_domein = DomeinFactory.create()

        url = reverse(
            "plannen:configuratie-detail",
            kwargs={"uuid": configuratie.uuid},
        )
        data = {
            "domein_uuid": str(nieuw_domein.uuid),
            "naam": "Test update Configuratie",
            "omschrijving": "Beschrijving update test",
            "status": Typestatus.NIET_ACTIEF,
        }

        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        configuratie.refresh_from_db()
        self.assertEqual(configuratie.naam, "Test update Configuratie")
        self.assertEqual(configuratie.omschrijving, "Beschrijving update test")
        self.assertEqual(configuratie.status, Typestatus.NIET_ACTIEF)
        self.assertEqual(configuratie.domein, nieuw_domein)

    def test_partial_update_configuratie(self):
        configuratie = ConfiguratieFactory.create(domein=self.domein)

        url = reverse(
            "plannen:configuratie-detail",
            kwargs={"uuid": configuratie.uuid},
        )
        data = {"naam": "New configuratie naam"}

        response = self.client.patch(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        configuratie.refresh_from_db()
        self.assertEqual(configuratie.naam, "New configuratie naam")

    def test_partial_update_domein(self):
        configuratie = ConfiguratieFactory.create(domein=self.domein)
        nieuw_domein = DomeinFactory.create()

        url = reverse(
            "plannen:configuratie-detail",
            kwargs={"uuid": configuratie.uuid},
        )
        data = {"domein_uuid": str(nieuw_domein.uuid)}

        response = self.client.patch(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        configuratie.refresh_from_db()
        self.assertEqual(configuratie.domein, nieuw_domein)

    def test_delete_configuratie(self):
        configuratie = ConfiguratieFactory.create(domein=self.domein)

        url = reverse(
            "plannen:configuratie-detail",
            kwargs={"uuid": configuratie.uuid},
        )
        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Configuratie.objects.filter(uuid=configuratie.uuid).exists())

    def test_partial_update_domein_with_positietype_gives_400(self):
        configuratie = ConfiguratieFactory.create(domein=self.domein)
        PositieTypeFactory.create().configuraties.add(configuratie)
        nieuw_domein = DomeinFactory.create()

        url = reverse(
            "plannen:configuratie-detail",
            kwargs={"uuid": configuratie.uuid},
        )
        response = self.client.patch(
            url, {"domein_uuid": str(nieuw_domein.uuid)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error = get_validation_errors(response, "domeinUuid")
        self.assertEqual(error["code"], "invalid")
        configuratie.refresh_from_db()
        self.assertEqual(configuratie.domein, self.domein)

    def test_update_configuratie_with_positietype_same_domein(self):
        configuratie = ConfiguratieFactory.create(domein=self.domein)
        PositieTypeFactory.create().configuraties.add(configuratie)

        url = reverse(
            "plannen:configuratie-detail",
            kwargs={"uuid": configuratie.uuid},
        )
        data = {**self.data, "naam": "Nieuwe naam"}
        response = self.client.put(url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        configuratie.refresh_from_db()
        self.assertEqual(configuratie.naam, "Nieuwe naam")
        self.assertEqual(configuratie.domein, self.domein)

    def test_authentication_required(self):
        client = APIClient()
        url = reverse("plannen:configuratie-list")

        response = client.get(url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_filter_domein_uuid(self):
        configuratie1 = ConfiguratieFactory.create(domein=self.domein)
        ConfiguratieFactory.create(domein=DomeinFactory.create())

        url = reverse("plannen:configuratie-list")
        response = self.client.get(
            url,
            {"domein__uuid": str(self.domein.uuid)},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["uuid"],
            str(configuratie1.uuid),
        )

    def test_filter_naam_exact(self):
        configuratie1 = ConfiguratieFactory.create(
            naam="Onderwijs",
            domein=self.domein,
        )
        ConfiguratieFactory.create(
            naam="Zorg",
            domein=self.domein,
        )

        url = reverse("plannen:configuratie-list")
        response = self.client.get(url, {"naam": "Onderwijs"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["uuid"],
            str(configuratie1.uuid),
        )

    def test_filter_naam_icontains(self):
        configuratie1 = ConfiguratieFactory.create(
            naam="Onderwijs en ontwikkeling",
            domein=self.domein,
        )
        ConfiguratieFactory.create(
            naam="Zorg",
            domein=self.domein,
        )

        url = reverse("plannen:configuratie-list")
        response = self.client.get(url, {"naam__icontains": "onderwijs"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["uuid"],
            str(configuratie1.uuid),
        )

    def test_filter_omschrijving_icontains(self):
        configuratie1 = ConfiguratieFactory.create(
            omschrijving="Dit gaat over werk",
            domein=self.domein,
        )
        ConfiguratieFactory.create(
            omschrijving="Dit gaat over inkomen",
            domein=self.domein,
        )

        url = reverse("plannen:configuratie-list")
        response = self.client.get(
            url,
            {"omschrijving__icontains": "werk"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["uuid"],
            str(configuratie1.uuid),
        )

    def test_filter_status(self):
        configuratie1 = ConfiguratieFactory.create(
            status=Typestatus.ACTIEF,
            domein=self.domein,
        )
        ConfiguratieFactory.create(
            status=Typestatus.NIET_ACTIEF,
            domein=self.domein,
        )

        url = reverse("plannen:configuratie-list")
        response = self.client.get(url, {"status": "actief"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["uuid"],
            str(configuratie1.uuid),
        )


class ConfiguratiePositietypenAPITests(APITestCase):
    def setUp(self):
        super().setUp()

        self.configuratie = ConfiguratieFactory.create(domein=DomeinFactory.create())

        self.werkzoekend = PositieType.objects.create(naam="Werkzoekend")
        self.re_integratie = PositieType.objects.create(naam="Re-integratie")

        self.werk_vinden = DoelType.objects.create(naam="Werk vinden")
        self.scholing = DoelType.objects.create(naam="Scholing")

        self.solliciteren = SubdoelType.objects.create(naam="Solliciteren")
        self.jobcoach = SubdoelType.objects.create(naam="Jobcoach inzetten")

        # Werkzoekend: Werk vinden (Solliciteren) en Scholing
        sjabloon = PositietypeConfiguratie.objects.create(
            configuratie=self.configuratie, positietype=self.werkzoekend
        )
        koppeling = DoeltypeConfiguratie.objects.create(
            positietype_configuratie=sjabloon, doeltype=self.werk_vinden
        )
        SubdoeltypeConfiguratie.objects.create(
            doeltype_configuratie=koppeling, subdoeltype=self.solliciteren
        )
        DoeltypeConfiguratie.objects.create(
            positietype_configuratie=sjabloon, doeltype=self.scholing
        )

        # Re-integratie: Werk vinden (Jobcoach inzetten)
        sjabloon = PositietypeConfiguratie.objects.create(
            configuratie=self.configuratie, positietype=self.re_integratie
        )
        koppeling = DoeltypeConfiguratie.objects.create(
            positietype_configuratie=sjabloon, doeltype=self.werk_vinden
        )
        SubdoeltypeConfiguratie.objects.create(
            doeltype_configuratie=koppeling, subdoeltype=self.jobcoach
        )

    def test_list_positietypen(self):
        url = reverse(
            "plannen:configuratie-positietypen",
            kwargs={"uuid": self.configuratie.uuid},
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        self.assertEqual(
            [str(item["positietype"]) for item in response.data],
            [str(self.re_integratie.uuid), str(self.werkzoekend.uuid)],
        )

    def test_list_positietypen_lege_configuratie(self):
        configuratie = ConfiguratieFactory.create(domein=self.configuratie.domein)

        url = reverse(
            "plannen:configuratie-positietypen",
            kwargs={"uuid": configuratie.uuid},
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    def test_list_positietypen_onbekende_configuratie(self):
        url = reverse(
            "plannen:configuratie-positietypen",
            kwargs={"uuid": uuid.uuid4()},
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_retrieve_positietype(self):
        url = reverse(
            "plannen:configuratie-positietype",
            kwargs={
                "uuid": self.configuratie.uuid,
                "positietype_uuid": self.werkzoekend.uuid,
            },
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(str(response.data["positietype"]), str(self.werkzoekend.uuid))

        doeltypen = response.data["doeltypen"]
        self.assertEqual(len(doeltypen), 2)
        self.assertEqual(str(doeltypen[0]["doeltype"]), str(self.scholing.uuid))
        self.assertEqual(doeltypen[0]["subdoeltypen"], [])
        self.assertEqual(str(doeltypen[1]["doeltype"]), str(self.werk_vinden.uuid))
        self.assertEqual(
            [str(subdoeltype) for subdoeltype in doeltypen[1]["subdoeltypen"]],
            [str(self.solliciteren.uuid)],
        )

    def test_retrieve_positietype_andere_subdoeltypen_per_positietype(self):
        url = reverse(
            "plannen:configuratie-positietype",
            kwargs={
                "uuid": self.configuratie.uuid,
                "positietype_uuid": self.re_integratie.uuid,
            },
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        doeltypen = response.data["doeltypen"]
        self.assertEqual(len(doeltypen), 1)
        self.assertEqual(str(doeltypen[0]["doeltype"]), str(self.werk_vinden.uuid))
        self.assertEqual(
            [str(subdoeltype) for subdoeltype in doeltypen[0]["subdoeltypen"]],
            [str(self.jobcoach.uuid)],
        )

    def test_retrieve_positietype_niet_in_configuratie(self):
        positietype = PositieType.objects.create(naam="Niet ingericht")

        url = reverse(
            "plannen:configuratie-positietype",
            kwargs={
                "uuid": self.configuratie.uuid,
                "positietype_uuid": positietype.uuid,
            },
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_retrieve_onbekend_positietype(self):
        url = reverse(
            "plannen:configuratie-positietype",
            kwargs={
                "uuid": self.configuratie.uuid,
                "positietype_uuid": uuid.uuid4(),
            },
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_positietype_alleen_lezen(self):
        url = reverse(
            "plannen:configuratie-positietype",
            kwargs={
                "uuid": self.configuratie.uuid,
                "positietype_uuid": self.werkzoekend.uuid,
            },
        )

        response = self.client.put(url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_delete_configuratie_verwijdert_inrichting(self):
        url = reverse(
            "plannen:configuratie-detail",
            kwargs={"uuid": self.configuratie.uuid},
        )
        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            PositietypeConfiguratie.objects.filter(
                configuratie=self.configuratie
            ).exists()
        )
        self.assertTrue(PositieType.objects.filter(uuid=self.werkzoekend.uuid).exists())
        self.assertTrue(DoelType.objects.filter(uuid=self.werk_vinden.uuid).exists())

    def test_positietypen_authentication_required(self):
        client = APIClient()
        url = reverse(
            "plannen:configuratie-positietypen",
            kwargs={"uuid": self.configuratie.uuid},
        )

        response = client.get(url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
