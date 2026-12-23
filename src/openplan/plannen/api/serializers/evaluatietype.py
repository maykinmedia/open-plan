from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers

from openplan.plannen.api.serializers.configuratie import NestedConfiguratieSerializer
from openplan.plannen.models import Configuratie, Evaluatietype
from openplan.utils.fields import UUIDRelatedField


class NestedEvaluatietypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Evaluatietype
        fields = [
            "uuid",
            "naam",
            "omschrijving",
            "status",
            "toelichting_inwoner",
            "toelichting_medewerker",
        ]


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "evaluatietype response",
            value={
                "uuid": "c4e6a8b0-2d3f-4b5c-9e7a-0f2b4d6c8e1a",
                "configuraties": [
                    {
                        "uuid": "1c4e7a2d-9b3f-4a6e-8d1c-5f7a9b2c4d6e",
                        "naam": "Werk 2026",
                        "omschrijving": "Inrichting van het domein Werk voor 2026.",
                        "status": "actief",
                    }
                ],
                "naam": "Tussenevaluatie",
                "omschrijving": "Evaluatie halverwege het plan.",
                "status": "actief",
                "toelichtingInwoner": "We bespreken samen hoe het gaat.",
                "toelichtingMedewerker": "Plan binnen zes maanden na start.",
            },
            response_only=True,
        ),
        OpenApiExample(
            "evaluatietype request",
            value={
                "configuratieUuids": ["1c4e7a2d-9b3f-4a6e-8d1c-5f7a9b2c4d6e"],
                "naam": "Tussenevaluatie",
                "omschrijving": "Evaluatie halverwege het plan.",
                "status": "actief",
                "toelichtingInwoner": "We bespreken samen hoe het gaat.",
                "toelichtingMedewerker": "Plan binnen zes maanden na start.",
            },
            request_only=True,
        ),
    ],
)
class EvaluatietypeSerializer(serializers.ModelSerializer):
    configuraties = NestedConfiguratieSerializer(many=True, read_only=True)
    configuratie_uuids = UUIDRelatedField(
        many=True,
        write_only=True,
        queryset=Configuratie.objects.all(),
        source="configuraties",
        required=False,
        help_text=_(
            "UUID's van de configuraties waarin dit evaluatietype gebruikt kan worden."
        ),
    )

    class Meta:
        model = Evaluatietype
        fields = [
            "uuid",
            "configuraties",
            "configuratie_uuids",
            "naam",
            "omschrijving",
            "status",
            "toelichting_inwoner",
            "toelichting_medewerker",
        ]

        extra_kwargs = {
            "uuid": {"read_only": True},
        }
