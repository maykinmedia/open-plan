from django.utils.translation import gettext_lazy as _

from rest_framework import serializers

from openplan.plannen.models.configuratie import Configuratie
from openplan.plannen.models.domein import Domein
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
