from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers

from openplan.plannen.models import Plan
from openplan.plannen.models.subject import Subject
from openplan.utils.fields import UUIDRelatedField

from .plan import PlanSerializer
from .validators import IsImmutableValidator, SubjectVeldenValidator


class NestedSubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = [
            "uuid",
            "profiel",
            "klant",
            "bsn",
            "ruimtelijk_object",
        ]
        extra_kwargs = {
            "uuid": {"read_only": True},
        }


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "subject response",
            value={
                "uuid": "3b7e1c9a-5d2f-4a8b-8c6e-0f1a2b3c4d5e",
                "plan": {
                    "uuid": "0f8c2b6e-3d1a-4e7b-9c5f-2a4b6c8d0e1f",
                    "naam": "Werkplan 2026",
                    "omschrijving": "Begeleiding naar betaald werk.",
                    "status": "vastgesteld",
                    "startdatum": "2026-01-12",
                    "einddatum": None,
                    "beoogdeStartdatum": "2026-01-12",
                    "beoogdeEinddatum": "2026-12-31",
                    "gewijzigdOp": "2026-02-03T10:15:00Z",
                    "tsaverwijzing": "urn:nld:gemeente:tsa:dossier:uuid:7c1d9e2a-4b3f-4a6c-9d8e-1f2a3b4c5d6e",
                    "zaken": [
                        {
                            "urn": "urn:nld:gemeente:zaak:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"
                        }
                    ],
                    "contactmomenten": [],
                    "eigenaar": "urn:nld:gemeente:medewerker:uuid:6f5e4d3c-2b1a-4c9d-8e7f-a0b1c2d3e4f5",
                    "redenWijziging": "",
                    "toelichtingReden": "",
                },
                "subjecttype": "persoon",
                "profiel": "",
                "klant": "urn:nld:gemeente:klant:uuid:a8d2f4b6-1c3e-4f5a-8b7c-9d0e1f2a3b4c",
                "bsn": "111222333",
                "ruimtelijkObject": "",
            },
            response_only=True,
        ),
        OpenApiExample(
            "subject request (persoon)",
            summary="Een persoon: klant en/of BSN verplicht, geen ruimtelijk object",
            value={
                "planUuid": "0f8c2b6e-3d1a-4e7b-9c5f-2a4b6c8d0e1f",
                "subjecttype": "persoon",
                "klant": "urn:nld:gemeente:klant:uuid:a8d2f4b6-1c3e-4f5a-8b7c-9d0e1f2a3b4c",
                "bsn": "111222333",
            },
            request_only=True,
        ),
        OpenApiExample(
            "subject request (fysiek object)",
            summary="Een fysiek object: ruimtelijk object verplicht, geen klant of BSN",
            value={
                "planUuid": "0f8c2b6e-3d1a-4e7b-9c5f-2a4b6c8d0e1f",
                "subjecttype": "fysiek_object",
                "ruimtelijkObject": "urn:nld:gemeente:adres:uuid:2f4a6c8e-1b3d-4f5a-9c7e-0d2b4f6a8c1e",
            },
            request_only=True,
        ),
    ],
)
class SubjectSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(
        read_only=True,
    )
    plan_uuid = UUIDRelatedField(
        queryset=Plan.objects.all(),
        write_only=True,
        source="plan",
        help_text=_(
            "UUID van het plan waartoe het subject behoort. Kan na aanmaken niet "
            "meer gewijzigd worden."
        ),
        validators=[IsImmutableValidator()],
    )

    class Meta:
        model = Subject
        fields = [
            "uuid",
            "plan",
            "plan_uuid",
            "subjecttype",
            "profiel",
            "klant",
            "bsn",
            "ruimtelijk_object",
        ]
        extra_kwargs = {
            "uuid": {"read_only": True},
        }
        validators = [SubjectVeldenValidator()]


class SubjectUpdateSerializer(SubjectSerializer):
    def get_fields(self):
        fields = super().get_fields()
        fields["plan_uuid"].required = False
        return fields
