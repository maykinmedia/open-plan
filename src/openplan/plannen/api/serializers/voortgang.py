from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers

from openplan.plannen.models import Voortgang


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "voortgang response",
            value={
                "uuid": "8a1c3e5d-2b4f-4a6c-9e7d-0f2a4b6c8d1e",
                "naam": "Op schema",
                "omschrijving": "Het doel verloopt volgens planning.",
            },
            response_only=True,
        ),
        OpenApiExample(
            "voortgang request",
            value={
                "naam": "Op schema",
                "omschrijving": "Het doel verloopt volgens planning.",
            },
            request_only=True,
        ),
    ],
)
class VoortgangSerializer(serializers.ModelSerializer):
    class Meta:
        model = Voortgang
        fields = [
            "uuid",
            "naam",
            "omschrijving",
        ]
        extra_kwargs = {
            "uuid": {"read_only": True},
        }
