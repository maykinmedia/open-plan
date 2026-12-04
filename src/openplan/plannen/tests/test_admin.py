import json

from django.urls import reverse, reverse_lazy
from django.utils import timezone

from django_webtest import WebTest
from maykin_2fa.test import disable_admin_mfa

from openplan.accounts.tests.factories import UserFactory

from ..models import Subdoel, SubdoelType
from ..models.factories.doel import DoelFactory
from ..models.factories.subdoel import SubdoelFactory
from ..models.factories.subdoeltype import SubdoelTypeFactory

URN_1 = "urn:nld:gemeente:product:uuid:2f463a72-83fd-48bc-a3cf-901755c1644c"
URN_2 = "urn:nld:gemeente:product:uuid:8a1b2c3d-1234-4abc-9def-0123456789ab"


@disable_admin_mfa()
class SubDoelAdminTests(WebTest):
    url = reverse_lazy("admin:plannen_subdoel_add")

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.user = UserFactory.create(superuser=True)
        cls.doel = DoelFactory.create()
        cls.subdoeltype = SubdoelTypeFactory.create()

    def setUp(self) -> None:
        super().setUp()
        self.app.set_user(self.user)

    def _fill_required_fields(self, form):
        form["naam"] = "Test subdoel"
        form["doel"] = self.doel.pk
        form["subdoeltype"] = self.subdoeltype.pk
        form["startdatum"] = timezone.now().date()
        form["beoogde_startdatum"] = timezone.now().date()

    def _producten_errors(self, response):
        return response.html.find_all(
            "ul", {"class": "errorlist", "id": "id_producten_error"}
        )

    def _producten_meldingen(self, response):
        errors = self._producten_errors(response)
        self.assertEqual(len(errors), 1)
        return [li.get_text(strip=True) for li in errors[0].find_all("li")]

    def test_create_subdoel_with_one_product(self):
        self.assertEqual(Subdoel.objects.count(), 0)
        response = self.app.get(self.url)
        form = response.forms.get("subdoel_form")
        self._fill_required_fields(form)

        form["producten"] = json.dumps([{"urn": URN_1}])
        response = form.submit()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Subdoel.objects.count(), 1)
        self.assertEqual(Subdoel.objects.get().producten, [{"urn": URN_1}])

    def test_create_subdoel_with_multiple_products(self):
        response = self.app.get(self.url)
        form = response.forms.get("subdoel_form")
        self._fill_required_fields(form)

        form["producten"] = json.dumps([{"urn": URN_1}, {"urn": URN_2}])
        response = form.submit()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Subdoel.objects.get().producten,
            [{"urn": URN_1}, {"urn": URN_2}],
        )

    def test_create_subdoel_without_products(self):
        response = self.app.get(self.url)
        form = response.forms.get("subdoel_form")
        self._fill_required_fields(form)

        form["producten"] = json.dumps([])
        response = form.submit()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Subdoel.objects.get().producten, [])

    def test_create_subdoel_invalid_urn(self):
        response = self.app.get(self.url)
        form = response.forms.get("subdoel_form")
        self._fill_required_fields(form)

        form["producten"] = json.dumps([{"urn": URN_1}, {"urn": "geen-geldige-urn"}])
        response = form.submit()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Subdoel.objects.count(), 0)
        self.assertEqual(
            self._producten_meldingen(response),
            [
                "producten.1.urn: 'geen-geldige-urn' is geen geldige URN.",
            ],
        )

    def test_create_subdoel_invalid_property(self):
        response = self.app.get(self.url)
        form = response.forms.get("subdoel_form")
        self._fill_required_fields(form)

        form["producten"] = json.dumps([{"test": ""}])
        response = form.submit()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Subdoel.objects.count(), 0)

        errors = self._producten_errors(response)
        self.assertEqual(len(errors), 1)
        self.assertIn(
            "Additional properties are not allowed ('test' was unexpected)",
            errors[0].get_text(strip=True),
        )

    def test_create_subdoel_duplicate_urns(self):
        response = self.app.get(self.url)
        form = response.forms.get("subdoel_form")
        self._fill_required_fields(form)

        form["producten"] = json.dumps([{"urn": URN_1}, {"urn": URN_1}])
        response = form.submit()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Subdoel.objects.count(), 0)

        errors = self._producten_errors(response)
        self.assertEqual(len(errors), 1)
        self.assertIn("non-unique elements", errors[0].get_text(strip=True))

    def test_create_subdoel_invalid_json(self):
        response = self.app.get(self.url)
        form = response.forms.get("subdoel_form")
        self._fill_required_fields(form)

        form["producten"] = f'[{{"urn": "{URN_1}"}},]'
        response = form.submit()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Subdoel.objects.count(), 0)
        self.assertEqual(len(self._producten_errors(response)), 1)

    def test_change_subdoel_remove_product(self):
        subdoel = SubdoelFactory.create(producten=[{"urn": URN_1}, {"urn": URN_2}])
        url = reverse("admin:plannen_subdoel_change", args=[subdoel.pk])

        response = self.app.get(url)
        form = response.forms.get("subdoel_form")
        form["producten"] = json.dumps([{"urn": URN_2}])
        response = form.submit()

        self.assertEqual(response.status_code, 302)
        subdoel.refresh_from_db()
        self.assertEqual(subdoel.producten, [{"urn": URN_2}])


@disable_admin_mfa()
class SubdoelTypeAdminTests(WebTest):
    url = reverse_lazy("admin:plannen_subdoeltype_add")

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.user = UserFactory.create(superuser=True)

    def setUp(self) -> None:
        super().setUp()
        self.app.set_user(self.user)

    def _fill_required_fields(self, form):
        form["naam"] = "Test subdoeltype"

    def _facetten_errors(self, response):
        return response.html.find_all(
            "ul", {"class": "errorlist", "id": "id_facetten_error"}
        )

    def _facetten_meldingen(self, response):
        errors = self._facetten_errors(response)
        self.assertEqual(len(errors), 1)
        return [li.get_text(strip=True) for li in errors[0].find_all("li")]

    def test_create_subdoeltype_with_one_facet(self):
        self.assertEqual(SubdoelType.objects.count(), 0)
        response = self.app.get(self.url)
        form = response.forms.get("subdoeltype_form")
        self._fill_required_fields(form)

        form["facetten"] = json.dumps([{"urn": URN_1}])
        response = form.submit()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(SubdoelType.objects.count(), 1)
        self.assertEqual(SubdoelType.objects.get().facetten, [{"urn": URN_1}])

    def test_create_subdoeltype_with_multiple_facetten(self):
        response = self.app.get(self.url)
        form = response.forms.get("subdoeltype_form")
        self._fill_required_fields(form)

        form["facetten"] = json.dumps([{"urn": URN_1}, {"urn": URN_2}])
        response = form.submit()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            SubdoelType.objects.get().facetten,
            [{"urn": URN_1}, {"urn": URN_2}],
        )

    def test_create_subdoeltype_without_facetten(self):
        response = self.app.get(self.url)
        form = response.forms.get("subdoeltype_form")
        self._fill_required_fields(form)

        form["facetten"] = json.dumps([])
        response = form.submit()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(SubdoelType.objects.get().facetten, [])

    def test_create_subdoeltype_invalid_urn(self):
        response = self.app.get(self.url)
        form = response.forms.get("subdoeltype_form")
        self._fill_required_fields(form)

        form["facetten"] = json.dumps([{"urn": URN_1}, {"urn": "geen-geldige-urn"}])
        response = form.submit()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(SubdoelType.objects.count(), 0)
        self.assertEqual(
            self._facetten_meldingen(response),
            [
                "facetten.1.urn: 'geen-geldige-urn' is geen geldige URN.",
            ],
        )

    def test_create_subdoeltype_invalid_property(self):
        response = self.app.get(self.url)
        form = response.forms.get("subdoeltype_form")
        self._fill_required_fields(form)

        form["facetten"] = json.dumps([{"test": ""}])
        response = form.submit()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(SubdoelType.objects.count(), 0)

        errors = self._facetten_errors(response)
        self.assertEqual(len(errors), 1)
        self.assertIn(
            "Additional properties are not allowed ('test' was unexpected)",
            errors[0].get_text(strip=True),
        )

    def test_create_subdoeltype_duplicate_urns(self):
        response = self.app.get(self.url)
        form = response.forms.get("subdoeltype_form")
        self._fill_required_fields(form)

        form["facetten"] = json.dumps([{"urn": URN_1}, {"urn": URN_1}])
        response = form.submit()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(SubdoelType.objects.count(), 0)

        errors = self._facetten_errors(response)
        self.assertEqual(len(errors), 1)
        self.assertIn("non-unique elements", errors[0].get_text(strip=True))

    def test_create_subdoeltype_invalid_json(self):
        response = self.app.get(self.url)
        form = response.forms.get("subdoeltype_form")
        self._fill_required_fields(form)

        form["facetten"] = f'[{{"urn": "{URN_1}"}},]'
        response = form.submit()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(SubdoelType.objects.count(), 0)
        self.assertEqual(len(self._facetten_errors(response)), 1)

    def test_change_subdoeltype_remove_facet(self):
        subdoeltype = SubdoelTypeFactory.create(
            facetten=[{"urn": URN_1}, {"urn": URN_2}]
        )
        url = reverse("admin:plannen_subdoeltype_change", args=[subdoeltype.pk])

        response = self.app.get(url)
        form = response.forms.get("subdoeltype_form")
        form["facetten"] = json.dumps([{"urn": URN_2}])
        response = form.submit()

        self.assertEqual(response.status_code, 302)
        subdoeltype.refresh_from_db()
        self.assertEqual(subdoeltype.facetten, [{"urn": URN_2}])
