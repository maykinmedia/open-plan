from django.utils.translation import gettext_lazy as _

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


class ConfiguratieSerializer(serializers.ModelSerializer):
    domein = DomeinSerializer(
        read_only=True,
    )
    domein_uuid = UUIDRelatedField(
        queryset=Domein.objects.all(),
        write_only=True,
        source="domein",
        help_text=_("UUID van het gekoppelde domein."),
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
                    "Het domein kan niet gewijzigd worden, deze configuratie is "
                    "gekoppeld aan een positietype."
                )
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
