from django.utils.translation import gettext_lazy as _

from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from openplan.plannen.models import Positie, PositieType, Subject
from openplan.utils.fields import UUIDRelatedField

from .positietype import NestedPositietypeSerializer
from .subject import NestedSubjectSerializer
from .validators import IsImmutableValidator


class NestedPositieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Positie
        fields = [
            "uuid",
            "algoritme",
            "naam",
            "omschrijving",
            "gewijzigd_op",
            "reden_wijziging",
            "toelichting_reden",
        ]
        extra_kwargs = {
            "uuid": {"read_only": True},
            "gewijzigd_op": {"read_only": True},
        }


class PositieSerializer(serializers.ModelSerializer):
    subject = NestedSubjectSerializer(
        read_only=True,
    )
    subject_uuid = UUIDRelatedField(
        queryset=Subject.objects.all(),
        write_only=True,
        source="subject",
        help_text=_("UUID van het subject."),
        validators=[IsImmutableValidator()],
    )
    positietype = NestedPositietypeSerializer(
        read_only=True,
    )
    positietype_uuid = UUIDRelatedField(
        queryset=PositieType.objects.all(),
        write_only=True,
        source="positietype",
        help_text=_("UUID van de gekoppelde positietype."),
    )

    class Meta:
        model = Positie
        fields = [
            "uuid",
            "subject",
            "subject_uuid",
            "positietype",
            "positietype_uuid",
            "algoritme",
            "naam",
            "omschrijving",
            "gewijzigd_op",
            "reden_wijziging",
            "toelichting_reden",
        ]
        extra_kwargs = {
            "uuid": {"read_only": True},
            "gewijzigd_op": {"read_only": True},
        }
        validators = [
            UniqueTogetherValidator(
                queryset=Positie.objects.all(),
                fields=["subject_uuid", "naam"],
                message=_("Dit subject heeft al een positie met deze naam."),
            ),
        ]


class PositieUpdateSerializer(PositieSerializer):
    def get_fields(self):
        fields = super().get_fields()
        fields["subject_uuid"].required = False
        return fields
