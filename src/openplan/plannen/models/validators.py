from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from django.apps import apps
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

import structlog
from jsonschema import (
    Draft202012Validator,
    draft202012_format_checker,
)

from openplan.utils.typing import JSONObject

from ..enums.status import SubjectType, Typestatus

logger = structlog.stdlib.get_logger(__name__)

if TYPE_CHECKING:
    from .positietype import PositieType


def validate_doelpositie_chain(
    positie_type: PositieType, doelpositie: PositieType | None
) -> None:
    seen: set[UUID] = set()
    current = doelpositie
    while current is not None and current.uuid not in seen:
        if current == positie_type:
            raise ValidationError(
                {
                    "doelpositie": _(
                        "Een positietype kan niet (via andere positietypen) naar "
                        "zichzelf verwijzen."
                    )
                }
            )
        seen.add(current.uuid)
        current = current.doelpositie


def validate_positie_type_not_self(positie_type: PositieType) -> None:
    validate_doelpositie_chain(positie_type, positie_type.doelpositie)


def validate_dates(start_datum: date | None, eind_datum: date | None) -> None:
    """
    Validate that `eind_datum` is after `start_datum`.

    Args:
        start_datum (date | None): The starting date.
        eind_datum (date | None): The ending date.

    Returns:
        None

    Raises:
        ValidationError: If both dates are provided and `eind_datum` <= `start_datum`.

    """
    if start_datum and eind_datum and eind_datum <= start_datum:
        raise ValidationError(
            _(
                "{eind_datum} mag niet op een eerdere of dezelfde dag vallen "
                "als de {start_datum}.".format(
                    eind_datum=str(eind_datum), start_datum=str(start_datum)
                )
            )
        )


def validate_immutable_field(instance, field_name, message):
    """
    Raise a ValidationError if ``field_name`` on an existing object differs
    from the value stored in the database.
    """
    if instance._state.adding:
        return

    attname = instance._meta.get_field(field_name).attname
    huidige_waarde = (
        type(instance)
        .objects.filter(pk=instance.pk)
        .values_list(attname, flat=True)
        .first()
    )
    if huidige_waarde is not None and huidige_waarde != getattr(instance, attname):
        raise ValidationError({field_name: message})


def validate_subject_velden(
    subjecttype: str,
    klant: str | None,
    bsn: str | None,
    ruimtelijk_object: str | None,
) -> None:
    """
    Validate the fields per subjecttype:
    - persoon: klant and/or bsn is required, ruimtelijk_object is not allowed
    - fysiek_object: ruimtelijk_object is required, klant and bsn are not allowed
    """
    errors = {}

    if subjecttype == SubjectType.PERSOON:
        if not (klant or bsn):
            msg = _("Bij subjecttype 'persoon' is een klant of BSN verplicht.")
            errors["klant"] = msg
            errors["bsn"] = msg
        if ruimtelijk_object:
            errors["ruimtelijk_object"] = _(
                "Bij subjecttype 'persoon' mag geen ruimtelijk object worden opgegeven."
            )

    elif subjecttype == SubjectType.FYSIEK_OBJECT:
        if not ruimtelijk_object:
            errors["ruimtelijk_object"] = _(
                "Bij subjecttype 'fysiek_object' is een ruimtelijk object verplicht."
            )
        msg = _(
            "Bij subjecttype 'fysiek_object' mag geen klant of BSN worden opgegeven."
        )
        if klant:
            errors["klant"] = msg
        if bsn:
            errors["bsn"] = msg

    if errors:
        raise ValidationError(errors)


def validate_jsonschema(
    instance: JSONObject, schema: JSONObject, label: str = "instance"
) -> None:
    """
    Validator for JSONField with appropriate JSON schema.

    A subschema can define a custom ``errorMessage``; it replaces the default
    jsonschema message. ``{value}`` in the message is replaced by the invalid value.

    Raises:
        ValidationError: All validation messages under the key ``label``.
    """
    validator = Draft202012Validator(schema, format_checker=draft202012_format_checker)
    errors = list(validator.iter_errors(instance))
    if not errors:
        return

    logger.info("jsonschema_validation_failed", label=label, error_count=len(errors))

    messages = []
    for error in errors:
        custom = (
            error.schema.get("errorMessage") if isinstance(error.schema, dict) else None
        )
        message = custom.format(value=error.instance) if custom else error.message
        path = ".".join([label, *(str(part) for part in error.absolute_path)])
        messages.append(f"{path}: {message}")

    raise ValidationError({label: messages})


def validate_type_actief(type_obj: models.Model | None, field_name: str) -> None:
    if type_obj is not None and type_obj.status == Typestatus.NIET_ACTIEF:
        raise ValidationError(
            {
                field_name: ValidationError(
                    _("Het gekozen type is niet actief. Kies een actief type."),
                    code="inactive-type",
                )
            }
        )


def validate_newly_linked_type_active(instance: models.Model, field_name: str) -> None:
    """
    Raise a ValidationError if ``field_name`` links to an inactive type, unless it
    is the type already stored: a type that became inactive may be kept.
    """
    attname = instance._meta.get_field(field_name).attname
    if not instance._state.adding:
        stored = (
            type(instance)
            .objects.filter(pk=instance.pk)
            .values_list(attname, flat=True)
            .first()
        )
        if stored == getattr(instance, attname):
            return

    validate_type_actief(getattr(instance, field_name, None), field_name)


def bepaal_domein_id(positietype, huidig_domein_id=None):
    """
    Return the domein of the positietype.

    huidig_domein_id: the domein of an existing positie, which may not change.
    """
    domein_ids = set(positietype.configuraties.values_list("domein_id", flat=True))
    if len(domein_ids) != 1:
        raise ValidationError(
            {
                "positietype": _(
                    "Dit positietype hoort niet bij één domein: koppel "
                    "configuraties uit precies één domein."
                )
            }
        )

    (domein_id,) = domein_ids
    if huidig_domein_id is not None and domein_id != huidig_domein_id:
        raise ValidationError(
            {
                "positietype": _(
                    "Het domein van een positie kan niet veranderen; kies "
                    "een positietype in hetzelfde domein."
                )
            }
        )
    return domein_id


def validate_een_positie_per_domein(subject_id, domein_id, positie_pk=None):
    Positie = apps.get_model("plannen", "Positie")
    if (
        Positie.objects.filter(subject_id=subject_id, domein_id=domein_id)
        .exclude(pk=positie_pk)
        .exists()
    ):
        raise ValidationError(
            {"subject": _("Dit subject heeft al een positie in dit domein.")}
        )


def validate_configuraties_zelfde_domein(positietype, domein_ids):
    """
    domein_ids: the domein_ids of the configuraties the positietype will have.
    """
    domein_ids = set(domein_ids)

    if len(domein_ids) > 1:
        raise ValidationError(
            {
                "configuraties": _(
                    "Alle configuraties van een positietype moeten bij hetzelfde domein horen."
                )
            }
        )

    if positietype is None or positietype._state.adding:
        return

    if not domein_ids:
        if positietype.posities.exists():
            raise ValidationError(
                {
                    "configuraties": _(
                        "Dit positietype heeft posities en moet daarom een "
                        "configuratie houden."
                    )
                }
            )
        return

    (domein_id,) = domein_ids
    if positietype.posities.exclude(domein_id=domein_id).exists():
        raise ValidationError(
            {
                "configuraties": _(
                    "Dit positietype heeft al posities in een ander domein."
                )
            }
        )


nummer_validatie = RegexValidator(
    regex=r"^[0-9]+\Z",
    message=_("Dit veld mag alleen nummers bevatten."),
)
