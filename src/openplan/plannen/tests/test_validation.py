from datetime import date

from django.core.exceptions import ValidationError
from django.test import TestCase

from openplan.plannen.enums.status import Typestatus
from openplan.plannen.models.factories.doel import DoelFactory
from openplan.plannen.models.factories.doeltype import DoelTypeFactory
from openplan.plannen.models.factories.evaluatie import (
    EvaluatieFactory,
    EvaluatieTypeFactory,
)
from openplan.plannen.models.factories.plan import PlanFactory
from openplan.plannen.models.factories.positie import PositieFactory
from openplan.plannen.models.factories.positietype import PositieTypeFactory
from openplan.plannen.models.factories.subdoel import SubdoelFactory
from openplan.plannen.models.factories.subdoeltype import SubdoelTypeFactory
from openplan.plannen.models.positietype import PositieType
from openplan.plannen.models.validators import validate_positie_type_not_self

GELIJKE_DATUM_ERROR = (
    "2025-01-12 mag niet op een eerdere of dezelfde dag vallen als de 2025-01-12."
)
EERDERE_DATUM_ERROR = (
    "2024-01-12 mag niet op een eerdere of dezelfde dag vallen als de 2025-01-12."
)


class ValidatePositieTypeSelfTests(TestCase):
    def test_position_type_cannot_reference_itself(self):
        positie_type = PositieType(naam="Test")
        positie_type.doelpositie = positie_type

        with self.assertRaises(ValidationError) as context:
            validate_positie_type_not_self(positie_type)

        self.assertIn("doelpositie", context.exception.message_dict)

    def test_position_type_cannot_reference_its_descendant(self):
        grandparent = PositieType(naam="Grandparent")
        parent = PositieType(naam="Parent", doelpositie=grandparent)
        child = PositieType(naam="Child", doelpositie=parent)

        # Create a cycle: grandparent -> child -> parent -> grandparent
        grandparent.doelpositie = child

        with self.assertRaises(ValidationError) as context:
            validate_positie_type_not_self(grandparent)

        self.assertIn("doelpositie", context.exception.message_dict)

    def test_valid_parent_child_relationship(self):
        parent = PositieType(naam="Parent")
        child = PositieType(naam="Child", doelpositie=parent)

        self.assertIsNone(validate_positie_type_not_self(child))

    def test_position_type_without_target_is_valid(self):
        positie_type = PositieType(naam="Test", doelpositie=None)

        self.assertIsNone(validate_positie_type_not_self(positie_type))


class PlanTests(TestCase):
    def test_start_and_eind_datum_are_not_allowed_to_be_the_same(self):
        plan = PlanFactory.build(
            startdatum=date(2025, 1, 12),
            einddatum=date(2025, 1, 12),
        )

        with self.assertRaisesMessage(ValidationError, GELIJKE_DATUM_ERROR):
            plan.clean()

    def test_eind_datum_is_not_allowed_to_be_before_start_datum(self):
        plan = PlanFactory.build(
            startdatum=date(2025, 1, 12),
            einddatum=date(2024, 1, 12),
        )

        with self.assertRaisesMessage(ValidationError, EERDERE_DATUM_ERROR):
            plan.clean()

    def test_eind_datum_is_allowed_to_be_null(self):
        plan = PlanFactory.build(
            startdatum=date(2025, 1, 12),
            einddatum=None,
        )
        plan.clean()

    def test_beoogde_start_and_eind_datum_are_not_allowed_to_be_the_same(self):
        plan = PlanFactory.build(
            beoogde_startdatum=date(2025, 1, 12),
            beoogde_einddatum=date(2025, 1, 12),
        )

        with self.assertRaisesMessage(ValidationError, GELIJKE_DATUM_ERROR):
            plan.clean()

    def test_beoogde_eind_datum_is_not_allowed_to_be_before_beoogde_start_datum(self):
        plan = PlanFactory.build(
            beoogde_startdatum=date(2025, 1, 12),
            beoogde_einddatum=date(2024, 1, 12),
        )

        with self.assertRaisesMessage(ValidationError, EERDERE_DATUM_ERROR):
            plan.clean()

    def test_beoogde_eind_datum_is_allowed_to_be_null(self):
        plan = PlanFactory.build(
            beoogde_startdatum=date(2025, 1, 12),
            beoogde_einddatum=None,
        )
        plan.clean()


class PositieModelTests(TestCase):
    def test_clean_rejects_niet_actief_positietype_on_create(self):
        positie = PositieFactory.build(
            positietype=PositieTypeFactory.create(status=Typestatus.NIET_ACTIEF),
        )

        with self.assertRaises(ValidationError) as cm:
            positie.clean()

        self.assertIn("positietype", cm.exception.message_dict)

    def test_clean_rejects_change_to_niet_actief_positietype(self):
        positie = PositieFactory.create()
        positie.positietype = PositieTypeFactory.create(status=Typestatus.NIET_ACTIEF)

        with self.assertRaises(ValidationError) as cm:
            positie.clean()

        self.assertIn("positietype", cm.exception.message_dict)

    def test_clean_allows_keeping_niet_actief_positietype(self):
        positie = PositieFactory.create()
        positie.positietype.status = Typestatus.NIET_ACTIEF
        positie.positietype.save()

        positie.clean()


class DoelTests(TestCase):
    def test_start_and_eind_datum_are_not_allowed_to_be_the_same(self):
        doel = DoelFactory.build(
            startdatum=date(2025, 1, 12),
            einddatum=date(2025, 1, 12),
        )

        with self.assertRaisesMessage(ValidationError, GELIJKE_DATUM_ERROR):
            doel.clean()

    def test_eind_datum_is_not_allowed_to_be_before_start_datum(self):
        doel = DoelFactory.build(
            startdatum=date(2025, 1, 12),
            einddatum=date(2024, 1, 12),
        )

        with self.assertRaisesMessage(ValidationError, EERDERE_DATUM_ERROR):
            doel.clean()

    def test_eind_datum_is_allowed_to_be_null(self):
        doel = DoelFactory.build(
            startdatum=date(2025, 1, 12),
            einddatum=None,
        )
        doel.clean()

    def test_beoogde_start_and_eind_datum_are_not_allowed_to_be_the_same(self):
        doel = DoelFactory.build(
            beoogde_startdatum=date(2025, 1, 12),
            beoogde_einddatum=date(2025, 1, 12),
        )

        with self.assertRaisesMessage(ValidationError, GELIJKE_DATUM_ERROR):
            doel.clean()

    def test_beoogde_eind_datum_is_not_allowed_to_be_before_beoogde_start_datum(self):
        doel = DoelFactory.build(
            beoogde_startdatum=date(2025, 1, 12),
            beoogde_einddatum=date(2024, 1, 12),
        )

        with self.assertRaisesMessage(ValidationError, EERDERE_DATUM_ERROR):
            doel.clean()

    def test_beoogde_eind_datum_is_allowed_to_be_null(self):
        doel = DoelFactory.build(
            beoogde_startdatum=date(2025, 1, 12),
            beoogde_einddatum=None,
        )
        doel.clean()


class SubDoelTests(TestCase):
    def test_start_and_eind_datum_are_not_allowed_to_be_the_same(self):
        subdoel = SubdoelFactory.build(
            startdatum=date(2025, 1, 12),
            einddatum=date(2025, 1, 12),
        )

        with self.assertRaisesMessage(ValidationError, GELIJKE_DATUM_ERROR):
            subdoel.clean()

    def test_eind_datum_is_not_allowed_to_be_before_start_datum(self):
        subdoel = SubdoelFactory.build(
            startdatum=date(2025, 1, 12),
            einddatum=date(2024, 1, 12),
        )

        with self.assertRaisesMessage(ValidationError, EERDERE_DATUM_ERROR):
            subdoel.clean()

    def test_eind_datum_is_allowed_to_be_null(self):
        subdoel = SubdoelFactory.build(
            startdatum=date(2025, 1, 12),
            einddatum=None,
        )
        subdoel.clean()

    def test_beoogde_start_and_eind_datum_are_not_allowed_to_be_the_same(self):
        subdoel = SubdoelFactory.build(
            beoogde_startdatum=date(2025, 1, 12),
            beoogde_einddatum=date(2025, 1, 12),
        )

        with self.assertRaisesMessage(ValidationError, GELIJKE_DATUM_ERROR):
            subdoel.clean()

    def test_beoogde_eind_datum_is_not_allowed_to_be_before_beoogde_start_datum(self):
        subdoel = SubdoelFactory.build(
            beoogde_startdatum=date(2025, 1, 12),
            beoogde_einddatum=date(2024, 1, 12),
        )

        with self.assertRaisesMessage(ValidationError, EERDERE_DATUM_ERROR):
            subdoel.clean()

    def test_beoogde_eind_datum_is_allowed_to_be_null(self):
        subdoel = SubdoelFactory.build(
            beoogde_startdatum=date(2025, 1, 12),
            beoogde_einddatum=None,
        )
        subdoel.clean()

    def test_clean_rejects_doel_change(self):
        subdoel = SubdoelFactory.create()
        subdoel.doel = DoelFactory.create()

        with self.assertRaises(ValidationError) as cm:
            subdoel.clean()

        self.assertIn("doel", cm.exception.message_dict)


class DoelModelTests(TestCase):
    def test_full_clean_rejects_doeltype_change(self):
        doel = DoelFactory.create()
        doel.doeltype = DoelTypeFactory.create()

        with self.assertRaises(ValidationError) as cm:
            doel.clean()

        self.assertIn("doeltype", cm.exception.message_dict)

    def test_clean_rejects_positie_change(self):
        doel = DoelFactory.create()
        doel.positie = PositieFactory.create()

        with self.assertRaises(ValidationError) as cm:
            doel.clean()

        self.assertIn("positie", cm.exception.message_dict)

    def test_full_clean_allows_other_changes(self):
        doel = DoelFactory.create()
        doel.naam = "Nieuwe naam"

        doel.clean()

    def test_clean_rejects_niet_actief_doeltype_on_create(self):
        doel = DoelFactory.build(
            positie=PositieFactory.create(),
            doeltype=DoelTypeFactory.create(status=Typestatus.NIET_ACTIEF),
        )

        with self.assertRaises(ValidationError) as cm:
            doel.clean()

        self.assertIn("doeltype", cm.exception.message_dict)

    def test_clean_rejects_change_to_niet_actief_doeltype(self):
        doel = DoelFactory.create()
        doel.doeltype = DoelTypeFactory.create(status=Typestatus.NIET_ACTIEF)

        with self.assertRaises(ValidationError) as cm:
            doel.clean()

        self.assertIn("doeltype", cm.exception.message_dict)

    def test_clean_allows_keeping_niet_actief_doeltype(self):
        doel = DoelFactory.create()
        doel.doeltype.status = Typestatus.NIET_ACTIEF
        doel.doeltype.save()

        doel.clean()

    def test_naam_uniek_per_positie(self):
        bestaand = DoelFactory.create(naam="Werk vinden")
        doel = DoelFactory.build(
            positie=bestaand.positie, doeltype=bestaand.doeltype, naam="Werk vinden"
        )

        with self.assertRaises(ValidationError):
            doel.validate_constraints()

    def test_zelfde_naam_bij_andere_positie_mag(self):
        DoelFactory.create(naam="Werk vinden")
        doel = DoelFactory.create(naam="Werk vinden")

        doel.validate_constraints()


class SubdoelModelTests(TestCase):
    def test_full_clean_rejects_subdoeltype_change(self):
        subdoel = SubdoelFactory.create()
        subdoel.subdoeltype = SubdoelTypeFactory.create()

        with self.assertRaises(ValidationError) as cm:
            subdoel.clean()

        self.assertIn("subdoeltype", cm.exception.message_dict)

    def test_full_clean_allows_other_changes(self):
        subdoel = SubdoelFactory.create()
        subdoel.naam = "Nieuwe naam"

        subdoel.clean()

    def test_clean_rejects_niet_actief_subdoeltype_on_create(self):
        subdoel = SubdoelFactory.build(
            doel=DoelFactory.create(),
            subdoeltype=SubdoelTypeFactory.create(status=Typestatus.NIET_ACTIEF),
        )

        with self.assertRaises(ValidationError) as cm:
            subdoel.clean()

        self.assertIn("subdoeltype", cm.exception.message_dict)

    def test_clean_rejects_change_to_niet_actief_subdoeltype(self):
        subdoel = SubdoelFactory.create()
        subdoel.subdoeltype = SubdoelTypeFactory.create(status=Typestatus.NIET_ACTIEF)

        with self.assertRaises(ValidationError) as cm:
            subdoel.clean()

        self.assertIn("subdoeltype", cm.exception.message_dict)

    def test_clean_allows_keeping_niet_actief_subdoeltype(self):
        subdoel = SubdoelFactory.create()
        subdoel.subdoeltype.status = Typestatus.NIET_ACTIEF
        subdoel.subdoeltype.save()

        subdoel.clean()

    def test_naam_uniek_per_doel(self):
        bestaand = SubdoelFactory.create(naam="CV maken")
        subdoel = SubdoelFactory.build(
            doel=bestaand.doel, subdoeltype=bestaand.subdoeltype, naam="CV maken"
        )

        with self.assertRaises(ValidationError):
            subdoel.validate_constraints()

    def test_zelfde_naam_bij_ander_doel_mag(self):
        SubdoelFactory.create(naam="CV maken")
        subdoel = SubdoelFactory.create(naam="CV maken")

        subdoel.validate_constraints()


class EvaluatieModelTests(TestCase):
    def test_clean_rejects_niet_actief_evaluatietype_on_create(self):
        evaluatie = EvaluatieFactory.build(
            plan=PlanFactory.create(),
            evaluatietype=EvaluatieTypeFactory.create(status=Typestatus.NIET_ACTIEF),
        )

        with self.assertRaises(ValidationError) as cm:
            evaluatie.clean()

        self.assertIn("evaluatietype", cm.exception.message_dict)

    def test_clean_rejects_change_to_niet_actief_evaluatietype(self):
        evaluatie = EvaluatieFactory.create()
        evaluatie.evaluatietype = EvaluatieTypeFactory.create(
            status=Typestatus.NIET_ACTIEF
        )

        with self.assertRaises(ValidationError) as cm:
            evaluatie.clean()

        self.assertIn("evaluatietype", cm.exception.message_dict)

    def test_clean_allows_keeping_niet_actief_evaluatietype(self):
        evaluatie = EvaluatieFactory.create()
        evaluatie.evaluatietype.status = Typestatus.NIET_ACTIEF
        evaluatie.evaluatietype.save()

        evaluatie.clean()
