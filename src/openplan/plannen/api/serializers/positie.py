from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from openplan.plannen.models import Positie, PositieType, Subject
from openplan.plannen.models.validators import bepaal_domein_id
from openplan.utils.fields import UUIDRelatedField

from .domein import DomeinSerializer
from .positietype import NestedPositietypeSerializer
from .subject import NestedSubjectSerializer
from .validators import IsActiveValidator, IsImmutableValidator, PositieDomeinValidator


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


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "positie response",
            value={
                "uuid": "9d4a2e7c-1b6f-4c3a-8e5d-7f0a1b2c3d4e",
                "subject": {
                    "uuid": "3b7e1c9a-5d2f-4a8b-8c6e-0f1a2b3c4d5e",
                    "profiel": "",
                    "klant": "urn:nld:gemeente:klant:uuid:a8d2f4b6-1c3e-4f5a-8b7c-9d0e1f2a3b4c",
                    "bsn": "111222333",
                    "ruimtelijkObject": "",
                },
                "positietype": {
                    "uuid": "5c8e1a3d-7b2f-4e6a-9d1c-3f5a7b9c1d2e",
                    "naam": "Werkzoekend",
                    "omschrijving": "De inwoner zoekt actief naar betaald werk.",
                    "status": "actief",
                    "startpositie": "Geen betaald werk, wel beschikbaar voor de arbeidsmarkt.",
                    "eindpositie": "Duurzaam aan het werk.",
                    "toelichtingInwoner": "Je zoekt werk en wij helpen je daarbij.",
                    "toelichtingMedewerker": "Voor inwoners die direct bemiddelbaar zijn.",
                    "doelpositie": None,
                },
                "domein": {
                    "uuid": "8e2b5d1a-3c7f-4e9a-b6d2-0f4a8c1e3b5d",
                    "naam": "Werk",
                    "omschrijving": "Begeleiding naar werk en dagbesteding.",
                    "status": "actief",
                },
                "algoritme": "",
                "naam": "Werkzoekend",
                "omschrijving": "Zoekt een baan in de zorg.",
                "gewijzigdOp": "2026-01-12T09:00:00Z",
                "redenWijziging": "registreren",
                "toelichtingReden": "",
            },
            response_only=True,
        ),
        OpenApiExample(
            "positie request",
            value={
                "subjectUuid": "3b7e1c9a-5d2f-4a8b-8c6e-0f1a2b3c4d5e",
                "positietypeUuid": "5c8e1a3d-7b2f-4e6a-9d1c-3f5a7b9c1d2e",
                "algoritme": "",
                "naam": "Werkzoekend",
                "omschrijving": "Zoekt een baan in de zorg.",
                "redenWijziging": "registreren",
                "toelichtingReden": "",
            },
            request_only=True,
        ),
    ],
)
class PositieSerializer(serializers.ModelSerializer):
    subject = NestedSubjectSerializer(
        read_only=True,
    )
    subject_uuid = UUIDRelatedField(
        queryset=Subject.objects.all(),
        write_only=True,
        source="subject",
        help_text=_(
            "UUID van het subject waartoe de positie behoort. Kan na aanmaken "
            "niet meer gewijzigd worden."
        ),
        validators=[IsImmutableValidator()],
    )
    positietype = NestedPositietypeSerializer(
        read_only=True,
    )
    positietype_uuid = UUIDRelatedField(
        queryset=PositieType.objects.all(),
        write_only=True,
        source="positietype",
        help_text=_(
            "UUID van het gekoppelde positietype. Moet actief zijn bij koppelen, "
            "en mag alleen gewijzigd worden naar een positietype in hetzelfde "
            "domein."
        ),
        validators=[
            IsActiveValidator(),
        ],
    )
    domein = DomeinSerializer(
        read_only=True,
        help_text=_(
            "Het domein van de positie. Volgt bij aanmaken uit het positietype "
            "en verandert daarna niet."
        ),
    )

    class Meta:
        model = Positie
        fields = [
            "uuid",
            "subject",
            "subject_uuid",
            "positietype",
            "positietype_uuid",
            "domein",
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
            PositieDomeinValidator(),
            UniqueTogetherValidator(
                queryset=Positie.objects.all(),
                fields=["subject_uuid", "naam"],
                message=_("Dit subject heeft al een positie met deze naam."),
            ),
        ]

    def create(self, validated_data):
        validated_data["domein_id"] = bepaal_domein_id(validated_data["positietype"])
        return super().create(validated_data)


class PositieUpdateSerializer(PositieSerializer):
    def get_fields(self):
        fields = super().get_fields()
        fields["subject_uuid"].required = False
        return fields
