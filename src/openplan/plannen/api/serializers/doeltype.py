from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers

from openplan.plannen.models import DoeltypeConfiguratie
from openplan.plannen.models.doeltype import DoelType
from openplan.utils.fields import UUIDRelatedField


class NestedDoelTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = DoelType
        fields = [
            "uuid",
            "naam",
            "omschrijving",
            "status",
            "gewenst_resultaat",
            "toelichting_inwoner",
            "toelichting_medewerker",
        ]


class DoeltypePositietypeConfiguratieSerializer(serializers.ModelSerializer):
    """Een positietype in een configuratie waarbij dit doeltype kan horen."""

    configuratie = UUIDRelatedField(
        source="positietype_configuratie.configuratie",
        read_only=True,
        help_text=_("UUID van de configuratie."),
    )
    positietype = UUIDRelatedField(
        source="positietype_configuratie.positietype",
        read_only=True,
        help_text=_("UUID van het positietype binnen deze configuratie."),
    )

    class Meta:
        model = DoeltypeConfiguratie
        fields = ["configuratie", "positietype"]


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "doeltype response",
            value={
                "uuid": "4f7a2c9e-1d3b-4e5a-8c6f-2a4b6c8e0d1f",
                "positietypeConfiguraties": [
                    {
                        "configuratie": "1c4e7a2d-9b3f-4a6e-8d1c-5f7a9b2c4d6e",
                        "positietype": "5c8e1a3d-7b2f-4e6a-9d1c-3f5a7b9c1d2e",
                    },
                    {
                        "configuratie": "6d9f2b4e-1a3c-4e5b-8f7d-2c4e6a8b0d1f",
                        "positietype": "5c8e1a3d-7b2f-4e6a-9d1c-3f5a7b9c1d2e",
                    },
                ],
                "naam": "Werk vinden",
                "omschrijving": "Toeleiding naar betaald werk.",
                "status": "actief",
                "gewenstResultaat": "De inwoner heeft een betaalde baan.",
                "toelichtingInwoner": "We helpen je bij het vinden van werk.",
                "toelichtingMedewerker": "Gebruik bij werkzoekenden met een uitkering.",
            },
            response_only=True,
        ),
        OpenApiExample(
            "doeltype request",
            value={
                "naam": "Werk vinden",
                "omschrijving": "Toeleiding naar betaald werk.",
                "status": "actief",
                "gewenstResultaat": "De inwoner heeft een betaalde baan.",
                "toelichtingInwoner": "We helpen je bij het vinden van werk.",
                "toelichtingMedewerker": "Gebruik bij werkzoekenden met een uitkering.",
            },
            request_only=True,
        ),
    ],
)
class DoelTypeSerializer(serializers.ModelSerializer):
    positietype_configuraties = DoeltypePositietypeConfiguratieSerializer(
        source="sjabloon_koppelingen",
        many=True,
        read_only=True,
        help_text=_(
            "De positietypen, per configuratie, waarbij dit doeltype kan horen. "
            "Wordt ingericht in de beheeromgeving (admin)."
        ),
    )

    class Meta:
        model = DoelType
        fields = [
            "uuid",
            "positietype_configuraties",
            "naam",
            "omschrijving",
            "status",
            "gewenst_resultaat",
            "toelichting_inwoner",
            "toelichting_medewerker",
        ]

        extra_kwargs = {
            "uuid": {"read_only": True},
        }
