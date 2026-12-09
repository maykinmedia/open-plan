from django.utils.translation import gettext_lazy as _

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
        read_only_fields = fields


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
