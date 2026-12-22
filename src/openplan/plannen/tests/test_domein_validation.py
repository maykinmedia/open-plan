from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from openplan.plannen.models.factories.configuratie import ConfiguratieFactory
from openplan.plannen.models.factories.domein import DomeinFactory
from openplan.plannen.models.factories.plan import PlanFactory
from openplan.plannen.models.factories.positie import PositieFactory
from openplan.plannen.models.factories.positietype import PositieTypeFactory
from openplan.plannen.models.factories.subject import SubjectFactory
from openplan.plannen.models.koppelingen import PositietypeConfiguratie
from openplan.plannen.models.validators import validate_configuraties_zelfde_domein


class PositieDomeinTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.werk = DomeinFactory(naam="Werk")
        cls.inkomen = DomeinFactory(naam="Inkomen")

        werk_configuratie = ConfiguratieFactory(domein=cls.werk)
        inkomen_configuratie = ConfiguratieFactory(domein=cls.inkomen)

        cls.werk_type_a = PositieTypeFactory(
            naam="Nog niet beschikbaar", configuraties=[werk_configuratie]
        )
        cls.werk_type_b = PositieTypeFactory(
            naam="Meedoen voor stabiliteit", configuraties=[werk_configuratie]
        )
        cls.inkomen_type = PositieTypeFactory(
            naam="Inkomen", configuraties=[inkomen_configuratie]
        )

        cls.subject = SubjectFactory(plan=PlanFactory.create())

    def test_domein_is_derived_from_positietype(self):
        positie = PositieFactory.build(
            subject=self.subject,
            positietype=self.werk_type_a,
            domein=self.inkomen,
        )

        positie.clean()

        self.assertEqual(positie.domein_id, self.werk.pk)

    def test_positietype_without_configuratie_fails(self):
        positietype = PositieTypeFactory(naam="Zonder configuratie", configuraties=[])
        positie = PositieFactory.build(
            subject=self.subject, positietype=positietype, domein=self.werk
        )

        with self.assertRaises(ValidationError) as cm:
            positie.clean()

        self.assertIn("positietype", cm.exception.message_dict)

    def test_positietype_with_configuraties_in_two_domeinen_fails(self):
        positietype = PositieTypeFactory(naam="Twee domeinen", configuraties=[])
        positietype.configuraties.set(
            [
                ConfiguratieFactory(domein=self.werk),
                ConfiguratieFactory(domein=self.inkomen),
            ]
        )
        positie = PositieFactory.build(
            subject=self.subject, positietype=positietype, domein=self.werk
        )

        with self.assertRaises(ValidationError) as cm:
            positie.clean()

        self.assertIn("positietype", cm.exception.message_dict)

    def test_second_positie_in_same_domein_clean_fails(self):
        PositieFactory.create(subject=self.subject, positietype=self.werk_type_a)
        positie = PositieFactory.build(
            subject=self.subject, positietype=self.werk_type_b
        )

        with self.assertRaises(ValidationError) as cm:
            positie.clean()

        self.assertIn("subject", cm.exception.message_dict)

    def test_second_positie_in_same_domein_database_fails(self):
        PositieFactory.create(subject=self.subject, positietype=self.werk_type_a)

        with self.assertRaises(IntegrityError), transaction.atomic():
            PositieFactory.create(subject=self.subject, positietype=self.werk_type_b)

        self.assertEqual(self.subject.posities.count(), 1)

    def test_positie_in_other_domein_is_valid(self):
        PositieFactory.create(subject=self.subject, positietype=self.werk_type_a)
        positie = PositieFactory.build(
            subject=self.subject, positietype=self.inkomen_type
        )

        positie.clean()

    def test_other_subject_in_same_domein_is_valid(self):
        PositieFactory.create(subject=self.subject, positietype=self.werk_type_a)
        positie = PositieFactory.build(
            subject=SubjectFactory(plan=PlanFactory.create()),
            positietype=self.werk_type_a,
        )

        positie.clean()

    def test_existing_positie_is_not_seen_as_duplicate(self):
        positie = PositieFactory.create(
            subject=self.subject, positietype=self.werk_type_a
        )

        positie.clean()

    def test_changing_subject_fails(self):
        positie = PositieFactory.create(positietype=self.werk_type_a)

        positie.subject = self.subject

        with self.assertRaises(ValidationError) as cm:
            positie.clean()

        self.assertIn("subject", cm.exception.message_dict)

    def test_changing_positietype_within_same_domein_is_valid(self):
        positie = PositieFactory.create(
            subject=self.subject, positietype=self.werk_type_a
        )

        positie.positietype = self.werk_type_b
        positie.clean()

        self.assertEqual(positie.domein_id, self.werk.pk)

    def test_changing_positietype_to_other_domein_fails(self):
        positie = PositieFactory.create(
            subject=self.subject, positietype=self.werk_type_a
        )

        positie.positietype = self.inkomen_type

        with self.assertRaises(ValidationError) as cm:
            positie.clean()

        self.assertIn("positietype", cm.exception.message_dict)


class ValidateConfiguratiesZelfdeDomeinTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.werk = DomeinFactory(naam="Werk")
        cls.inkomen = DomeinFactory(naam="Inkomen")
        cls.subject = SubjectFactory(plan=PlanFactory.create())

    def test_configuraties_from_different_domeinen_fail(self):
        positietype = PositieTypeFactory.build()

        with self.assertRaises(ValidationError) as cm:
            validate_configuraties_zelfde_domein(
                positietype, [self.werk.pk, self.inkomen.pk]
            )

        self.assertIn("configuratie", cm.exception.message_dict)

    def test_configuraties_from_same_domein_are_valid(self):
        positietype = PositieTypeFactory.build()

        validate_configuraties_zelfde_domein(positietype, [self.werk.pk, self.werk.pk])

    def test_no_configuraties_without_posities_is_valid(self):
        positietype = PositieTypeFactory(configuraties=[])

        validate_configuraties_zelfde_domein(positietype, [])

    def test_removing_all_configuraties_with_posities_fails(self):
        positietype = PositieTypeFactory(
            configuraties=[ConfiguratieFactory(domein=self.werk)]
        )
        PositieFactory.create(subject=self.subject, positietype=positietype)

        with self.assertRaises(ValidationError) as cm:
            validate_configuraties_zelfde_domein(positietype, [])

        self.assertIn("configuratie", cm.exception.message_dict)

    def test_existing_posities_in_other_domein_fail(self):
        positietype = PositieTypeFactory(
            configuraties=[ConfiguratieFactory(domein=self.werk)]
        )
        PositieFactory.create(subject=self.subject, positietype=positietype)

        with self.assertRaises(ValidationError) as cm:
            validate_configuraties_zelfde_domein(positietype, [self.inkomen.pk])

        self.assertIn("configuratie", cm.exception.message_dict)

    def test_existing_posities_in_same_domein_are_valid(self):
        positietype = PositieTypeFactory(
            configuraties=[ConfiguratieFactory(domein=self.werk)]
        )
        PositieFactory.create(subject=self.subject, positietype=positietype)

        validate_configuraties_zelfde_domein(positietype, [self.werk.pk])


class PositietypeConfiguratieCleanTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.werk = DomeinFactory(naam="Werk")
        cls.inkomen = DomeinFactory(naam="Inkomen")

    def test_tweede_configuratie_zelfde_domein_is_valid(self):
        positietype = PositieTypeFactory(
            configuraties=[ConfiguratieFactory(domein=self.werk)]
        )
        koppeling = PositietypeConfiguratie(
            positietype=positietype, configuratie=ConfiguratieFactory(domein=self.werk)
        )

        koppeling.clean()

    def test_configuratie_ander_domein_fails(self):
        positietype = PositieTypeFactory(
            configuraties=[ConfiguratieFactory(domein=self.werk)]
        )
        koppeling = PositietypeConfiguratie(
            positietype=positietype,
            configuratie=ConfiguratieFactory(domein=self.inkomen),
        )

        with self.assertRaises(ValidationError) as cm:
            koppeling.clean()

        self.assertIn("configuratie", cm.exception.message_dict)

    def test_bestaande_koppeling_ziet_zichzelf_niet_als_ander_domein(self):
        configuratie = ConfiguratieFactory(domein=self.werk)
        positietype = PositieTypeFactory(configuraties=[configuratie])
        koppeling = positietype.configuratie_koppelingen.get()

        koppeling.clean()
