from typing import Any

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from rest_framework import fields as drf_fields, serializers
from rest_framework.fields import get_attribute
from rest_framework.serializers import Serializer

from openplan.plannen.models.validators import (
    bepaal_domein_id,
    validate_configuraties_zelfde_domein,
    validate_dates,
    validate_een_positie_per_domein,
    validate_subject_velden,
    validate_type_actief,
)


def get_from_serializer_data_or_instance(
    field: str, data: dict, serializer: Serializer
) -> Any:
    serializer_field = serializer.fields[field]
    data_value = data.get(serializer_field.source, drf_fields.empty)
    if data_value is not drf_fields.empty:
        return data_value

    instance = serializer.instance
    if not instance:
        return None

    return serializer_field.get_attribute(instance)


class StartBeforeEndValidator:
    """
    Validate that start date is before the end date
    """

    code = "date-mismatch"
    message = _("De {} mag niet op een eerdere of dezelfde dag vallen als de {}.")
    requires_context = True

    def __init__(self, start_date_field, end_date_field):
        self.start_date_field = start_date_field
        self.end_date_field = end_date_field

    def __call__(self, attrs, serializer):
        start_date = get_from_serializer_data_or_instance(
            self.start_date_field, attrs, serializer
        )
        end_date = get_from_serializer_data_or_instance(
            self.end_date_field, attrs, serializer
        )
        try:
            validate_dates(start_date, end_date)
        except ValidationError:
            raise serializers.ValidationError(
                {
                    self.end_date_field: self.message.format(
                        self.end_date_field, self.start_date_field
                    ),
                },
                code=self.code,
            )


class SubjectVeldenValidator:
    """
    Validate the required fields per subjecttype:
    - persoon: klant or bsn is required
    - fysiek_object: ruimtelijk_object is required
    """

    code = "required-for-subjecttype"
    requires_context = True

    def __call__(self, attrs, serializer):
        values = {
            field: get_from_serializer_data_or_instance(field, attrs, serializer)
            for field in ("subjecttype", "klant", "bsn", "ruimtelijk_object")
        }
        try:
            validate_subject_velden(**values)
        except ValidationError as exc:
            raise serializers.ValidationError(exc.message_dict, code=self.code)


class IsImmutableValidator:
    """
    Validate that the field should not be changed in update action
    """

    message = _("This field can't be changed")
    code = "immutable-field"
    requires_context = True

    def __call__(self, new_value, serializer_field):
        instance = getattr(serializer_field.parent, "instance", None)
        # no instance -> it's not an update
        if not instance:
            return

        current_value = get_attribute(instance, serializer_field.source_attrs)

        if new_value != current_value:
            raise serializers.ValidationError(self.message, code=self.code)


class UniqueURNsValidator:
    """
    Validate that every URN in a list of objects occurs only once
    """

    code = "unique"
    message = _("Elke URN mag maar één keer voorkomen in de lijst.")

    def __init__(self, field, urn_key="urn"):
        self.field = field
        self.urn_key = urn_key

    def __call__(self, attrs):
        items = attrs.get(self.field)
        if not items:
            return

        urns = [item[self.urn_key] for item in items]
        if len(urns) != len(set(urns)):
            raise serializers.ValidationError(
                {self.field: self.message},
                code=self.code,
            )


class IsActiveValidator:
    """
    Validate that the field isn't linked to an inactive type. Keeping the current
    type is allowed, even if it has become inactive since.
    """

    code = "inactive-type"
    requires_context = True

    def __call__(self, value, serializer_field):
        instance = serializer_field.parent.instance
        if instance and value == get_attribute(instance, serializer_field.source_attrs):
            return

        field_name = serializer_field.source
        try:
            validate_type_actief(value, field_name)
        except ValidationError as error:
            raise serializers.ValidationError(
                error.message_dict[field_name], code=self.code
            ) from error


class PositieDomeinValidator:
    """
    Validate the domein of a positie:
    - the positietype belongs to exactly one domein
    - an existing positie keeps its domein
    - the subject has no other positie in that domein
    """

    code = "invalid-domein"
    requires_context = True

    def __call__(self, attrs, serializer):
        positietype = get_from_serializer_data_or_instance(
            "positietype", attrs, serializer
        )
        subject = get_from_serializer_data_or_instance("subject", attrs, serializer)
        instance = serializer.instance
        if instance is not None and positietype == instance.positietype:
            return
        try:
            domein_id = bepaal_domein_id(
                positietype, getattr(instance, "domein_id", None)
            )
            validate_een_positie_per_domein(
                subject.pk, domein_id, getattr(instance, "pk", None)
            )
        except ValidationError as exc:
            raise serializers.ValidationError(
                {f"{field}_uuid": msgs for field, msgs in exc.message_dict.items()},
                code=self.code,
            ) from exc


class ConfiguratiesZelfdeDomeinValidator:
    """
    Validate the domein of the configuraties of a positietype:
    - all configuraties belong to the same domein
    - that domein matches the domein of its existing posities
    """

    code = "invalid-domein"
    requires_context = True

    def __call__(self, attrs, serializer):
        configuraties = get_from_serializer_data_or_instance(
            "configuratie_uuids", attrs, serializer
        )
        if configuraties is None:
            return

        instance = serializer.instance
        if instance is not None and set(configuraties) == set(
            instance.configuraties.all()
        ):
            return
        try:
            validate_configuraties_zelfde_domein(
                instance,
                [configuratie.domein_id for configuratie in configuraties],
            )
        except ValidationError as exc:
            raise serializers.ValidationError(
                {"configuratie_uuids": exc.message_dict["configuraties"]},
                code=self.code,
            ) from exc
