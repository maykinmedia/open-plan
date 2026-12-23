from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers

from openplan.plannen.models import (
    Configuratie,
    DoeltypeConfiguratie,
    Domein,
    PositietypeConfiguratie,
)
from openplan.utils.fields import UUIDRelatedField

from .domein import DomeinSerializer


class NestedConfiguratieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Configuratie
        fields = [
            "uuid",
            "naam",
            "omschrijving",
            "status",
        ]
        extra_kwargs = {
            "uuid": {"read_only": True},
        }


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "configuratie response",
            value={
                "uuid": "1c4e7a2d-9b3f-4a6e-8d1c-5f7a9b2c4d6e",
                "domein": {
                    "uuid": "8e2b5d1a-3c7f-4e9a-b6d2-0f4a8c1e3b5d",
                    "naam": "Werk",
                    "omschrijving": "Begeleiding naar werk en dagbesteding.",
                    "status": "actief",
                },
                "naam": "Werk 2026",
                "omschrijving": "Inrichting van het domein Werk voor 2026.",
                "status": "actief",
            },
            response_only=True,
        ),
        OpenApiExample(
            "configuratie request",
            value={
                "domeinUuid": "8e2b5d1a-3c7f-4e9a-b6d2-0f4a8c1e3b5d",
                "naam": "Werk 2026",
                "omschrijving": "Inrichting van het domein Werk voor 2026.",
                "status": "actief",
            },
            request_only=True,
        ),
    ],
)
class ConfiguratieSerializer(serializers.ModelSerializer):
    domein = DomeinSerializer(
        read_only=True,
    )
    domein_uuid = UUIDRelatedField(
        queryset=Domein.objects.all(),
        write_only=True,
        source="domein",
        help_text=_(
            "UUID van het gekoppelde domein. Kan niet meer gewijzigd worden "
            "zodra de configuratie aan een positietype is gekoppeld."
        ),
    )

    class Meta:
        model = Configuratie
        fields = [
            "uuid",
            "domein",
            "domein_uuid",
            "naam",
            "omschrijving",
            "status",
        ]
        extra_kwargs = {
            "uuid": {"read_only": True},
        }

    def validate_domein_uuid(self, domein: Domein) -> Domein:
        instance = self.instance
        if (
            instance is not None
            and domein != instance.domein
            and instance.positietypen.exists()
        ):
            raise serializers.ValidationError(
                _(
                    "Het domein kan niet gewijzigd worden, omdat deze configuratie "
                    "aan een of meer positietypen is gekoppeld."
                ),
            )
        return domein


class InrichtingDoeltypeSerializer(serializers.ModelSerializer):
    doeltype = UUIDRelatedField(
        read_only=True,
        help_text=_("UUID van het doeltype."),
    )
    subdoeltypen = UUIDRelatedField(
        many=True,
        read_only=True,
        help_text=_("UUID's van de subdoeltypen onder dit doeltype."),
    )

    class Meta:
        model = DoeltypeConfiguratie
        fields = ["doeltype", "subdoeltypen"]


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "sjabloon response",
            value={
                "positietype": "5c8e1a3d-7b2f-4e6a-9d1c-3f5a7b9c1d2e",
                "doeltypen": [
                    {
                        "doeltype": "4f7a2c9e-1d3b-4e5a-8c6f-2a4b6c8e0d1f",
                        "subdoeltypen": [
                            "7e2a4c6d-9b1f-4a3e-8d5c-0f2a4b6c8e1d",
                            "3a9c5e1b-7d2f-4b6a-9c8e-1d3f5a7b9c0e",
                        ],
                    },
                    {
                        "doeltype": "9b1d3f5a-2c4e-4a6b-8d0f-3e5a7c9b1d2f",
                        "subdoeltypen": [],
                    },
                ],
            },
            response_only=True,
        ),
    ],
)
class SjabloonSerializer(serializers.ModelSerializer):
    """
    Eén positietype binnen een configuratie, met zijn doeltypen en
    subdoeltypen (alleen lezen).
    """

    positietype = UUIDRelatedField(
        read_only=True,
        help_text=_("UUID van het positietype."),
    )
    doeltypen = InrichtingDoeltypeSerializer(
        source="doeltype_koppelingen",
        many=True,
        read_only=True,
        help_text=_("De doeltypen van dit positietype, elk met hun subdoeltypen."),
    )

    class Meta:
        model = PositietypeConfiguratie
        fields = ["positietype", "doeltypen"]
