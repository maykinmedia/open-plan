from collections.abc import Callable
from typing import TypedDict

from django.db import connection
from django.db.models import Model
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from openplan.plannen.models.factories.configuratie import ConfiguratieFactory
from openplan.plannen.models.factories.doel import DoelFactory
from openplan.plannen.models.factories.doeltype import DoelTypeFactory
from openplan.plannen.models.factories.evaluatie import (
    EvaluatieFactory,
    EvaluatieTypeFactory,
)
from openplan.plannen.models.factories.positie import PositieFactory
from openplan.plannen.models.factories.positietype import PositieTypeFactory
from openplan.plannen.models.factories.subdoel import SubdoelFactory
from openplan.plannen.models.factories.subdoeltype import SubdoelTypeFactory
from openplan.plannen.models.koppelingen import (
    DoeltypeConfiguratie,
    PositietypeConfiguratie,
)

from ...models import Doel, DoelType, Evaluatie, Evaluatietype, Positie, PositieType
from .api_testcase import APITestCase


class Page(TypedDict):
    count: int
    next: str | None
    previous: str | None
    results: list[dict[str, object]]


class ListQueryCountTests(APITestCase):
    """For one row shape a list costs a + b·rows queries, so two lengths give b.
    The rows fill every optional relation: an empty one costs no query."""

    def assert_no_query_per_row(
        self, url_name: str, add_row: Callable[[], object]
    ) -> None:
        url = reverse(f"plannen:{url_name}-list")
        add_row()
        with CaptureQueriesContext(connection) as before:
            self.client.get(url)
        add_row()
        with CaptureQueriesContext(connection) as after:
            self.client.get(url)

        self.assertEqual(
            len(after),
            len(before),
            f"{len(before)} queries, {len(after)} with a row more",
        )

    def test_positie_list(self) -> None:
        self.assert_no_query_per_row("positie", PositieFactory.create)

    def test_positietype_list(self) -> None:
        doelpositie = PositieTypeFactory.create()
        configuratie = ConfiguratieFactory.create()

        def add_positietype() -> None:
            positietype = PositieTypeFactory.create(doelpositie=doelpositie)
            positietype.configuraties.add(configuratie)

        self.assert_no_query_per_row("positietype", add_positietype)

    def test_doel_list(self) -> None:
        self.assert_no_query_per_row("doel", DoelFactory.create)

    def test_doeltype_list(self) -> None:
        def add_doeltype() -> None:
            doeltype = DoelTypeFactory.create()
            sjabloon = PositietypeConfiguratie.objects.create(
                positietype=PositieTypeFactory.create(),
                configuratie=ConfiguratieFactory.create(),
            )
            doeltype.configuraties.add(sjabloon)

        self.assert_no_query_per_row("doeltype", add_doeltype)

    def test_subdoel_list(self) -> None:
        self.assert_no_query_per_row("subdoel", SubdoelFactory.create)

    def test_subdoeltype_list(self) -> None:
        def add_subdoeltype() -> None:
            subdoeltype = SubdoelTypeFactory.create()
            positietype_configuratie = PositietypeConfiguratie.objects.create(
                positietype=PositieTypeFactory.create(),
                configuratie=ConfiguratieFactory.create(),
            )
            doeltype_configuratie = DoeltypeConfiguratie.objects.create(
                positietype_configuratie=positietype_configuratie,
                doeltype=DoelTypeFactory.create(),
            )
            subdoeltype.configuraties.add(doeltype_configuratie)

        self.assert_no_query_per_row("subdoeltype", add_subdoeltype)

    def test_evaluatie_list(self) -> None:
        positie = PositieFactory.create()
        doel = DoelFactory.create()
        subdoel = SubdoelFactory.create()

        def add_evaluatie() -> None:
            evaluatie = EvaluatieFactory.create()
            evaluatie.posities.add(positie)
            evaluatie.doelen.add(doel)
            evaluatie.subdoelen.add(subdoel)

        self.assert_no_query_per_row("evaluatie", add_evaluatie)

    def test_evaluatietype_list(self) -> None:
        configuratie = ConfiguratieFactory.create()

        def add_evaluatietype() -> None:
            evaluatietype = EvaluatieTypeFactory.create()
            evaluatietype.configuraties.add(configuratie)

        self.assert_no_query_per_row("evaluatietype", add_evaluatietype)


def uuids(model: type[Model]) -> list[str]:
    return [str(uuid) for uuid in model.objects.values_list("uuid", flat=True)]


class PagingTests(APITestCase):
    def page(self, url_name: str, number: int) -> list[str]:
        body: Page = self.client.get(
            reverse(f"plannen:{url_name}-list"), {"pageSize": 1, "page": number}
        ).json()
        return [row["uuid"] for row in body["results"]]

    def assert_edit_keeps_rows_on_their_page(
        self, url_name: str, model: type[Model]
    ) -> None:
        first = self.page(url_name, 1)
        model.objects.filter(uuid=first[0]).update(omschrijving="bijgewerkt")

        self.assertCountEqual(first + self.page(url_name, 2), uuids(model))

    def test_positie_list(self) -> None:
        PositieFactory.create_batch(2)
        self.assert_edit_keeps_rows_on_their_page("positie", Positie)

    def test_positietype_list(self) -> None:
        PositieTypeFactory.create_batch(2)
        self.assert_edit_keeps_rows_on_their_page("positietype", PositieType)

    def test_doel_list(self) -> None:
        DoelFactory.create_batch(2)
        self.assert_edit_keeps_rows_on_their_page("doel", Doel)

    def test_doeltype_list(self) -> None:
        DoelTypeFactory.create_batch(2)
        self.assert_edit_keeps_rows_on_their_page("doeltype", DoelType)

    def test_evaluatie_list(self) -> None:
        EvaluatieFactory.create_batch(2)
        self.assert_edit_keeps_rows_on_their_page("evaluatie", Evaluatie)

    def test_evaluatietype_list(self) -> None:
        EvaluatieTypeFactory.create_batch(2)
        self.assert_edit_keeps_rows_on_their_page("evaluatietype", Evaluatietype)
