from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers

from openplan.plannen.models.domein import Domein


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "domein response",
            value={
                "uuid": "8e2b5d1a-3c7f-4e9a-b6d2-0f4a8c1e3b5d",
                "naam": "Werk",
                "omschrijving": "Begeleiding naar werk en dagbesteding.",
                "status": "actief",
            },
            response_only=True,
        ),
        OpenApiExample(
            "domein request",
            value={
                "naam": "Werk",
                "omschrijving": "Begeleiding naar werk en dagbesteding.",
                "status": "actief",
            },
            request_only=True,
        ),
    ],
)
class DomeinSerializer(serializers.ModelSerializer):
    class Meta:
        model = Domein
        fields = [
            "uuid",
            "naam",
            "omschrijving",
            "status",
        ]
        extra_kwargs = {
            "uuid": {"read_only": True},
        }
