from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from rest_framework import serializers

from openplan.plannen.api.serializers.validators import (
    ConfiguratiesZelfdeDomeinValidator,
)
from openplan.plannen.models import Configuratie, PositieType
from openplan.plannen.models.validators import validate_doelpositie_chain
from openplan.utils.fields import UUIDRelatedField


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


class NestedPositietypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PositieType
        fields = [
            "uuid",
            "naam",
            "omschrijving",
            "status",
            "startpositie",
            "eindpositie",
            "toelichting_inwoner",
            "toelichting_medewerker",
            "doelpositie",
        ]

        extra_kwargs = {
            "uuid": {"read_only": True},
        }


class PositietypeSerializer(serializers.ModelSerializer):
    doelpositie = UUIDRelatedField(
        queryset=PositieType.objects.all(),
        required=False,
        allow_null=True,
        help_text=_(
            "UUID van het positietype dat met de uitvoering van het plan "
            "bereikt moet worden (optioneel)."
        ),
    )

    configuraties = UUIDRelatedField(
        many=True,
        read_only=True,
        help_text=_(
            "UUID's van de configuraties waarin dit positietype zit. Wordt "
            "ingericht in de beheeromgeving (admin)."
        ),
    )

    class Meta:
        model = PositieType
        fields = [
            "uuid",
            "configuraties",
            "naam",
            "omschrijving",
            "status",
            "startpositie",
            "eindpositie",
            "toelichting_inwoner",
            "toelichting_medewerker",
            "doelpositie",
        ]

        extra_kwargs = {
            "uuid": {"read_only": True},
        }
        validators = [ConfiguratiesZelfdeDomeinValidator()]

    def validate_doelpositie(
        self, doelpositie: PositieType | None
    ) -> PositieType | None:
        # Nothing can point at a positietype that doesn't exist yet,
        # so only an update can close a loop.
        if self.instance is not None:
            try:
                validate_doelpositie_chain(self.instance, doelpositie)
            except ValidationError as error:
                raise serializers.ValidationError(
                    error.message_dict["doelpositie"], code="cycle"
                ) from error
        return doelpositie
