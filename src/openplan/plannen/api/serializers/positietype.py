from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers

from openplan.plannen.models import PositieType
from openplan.plannen.models.validators import validate_doelpositie_chain
from openplan.utils.fields import UUIDRelatedField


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


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "positietype response",
            value={
                "uuid": "5c8e1a3d-7b2f-4e6a-9d1c-3f5a7b9c1d2e",
                "configuraties": [
                    "1c4e7a2d-9b3f-4a6e-8d1c-5f7a9b2c4d6e",
                    "6d9f2b4e-1a3c-4e5b-8f7d-2c4e6a8b0d1f",
                ],
                "naam": "Werkzoekend",
                "omschrijving": "De inwoner zoekt actief naar betaald werk.",
                "status": "actief",
                "startpositie": "Geen betaald werk, wel beschikbaar voor de arbeidsmarkt.",
                "eindpositie": "Duurzaam aan het werk.",
                "toelichtingInwoner": "Je zoekt werk en wij helpen je daarbij.",
                "toelichtingMedewerker": "Voor inwoners die direct bemiddelbaar zijn.",
                "doelpositie": "a1c3e5b7-9d2f-4a4c-8e6b-0d2f4a6c8e1b",
            },
            response_only=True,
        ),
        OpenApiExample(
            "positietype request",
            value={
                "naam": "Werkzoekend",
                "omschrijving": "De inwoner zoekt actief naar betaald werk.",
                "status": "actief",
                "startpositie": "Geen betaald werk, wel beschikbaar voor de arbeidsmarkt.",
                "eindpositie": "Duurzaam aan het werk.",
                "toelichtingInwoner": "Je zoekt werk en wij helpen je daarbij.",
                "toelichtingMedewerker": "Voor inwoners die direct bemiddelbaar zijn.",
                "doelpositie": "a1c3e5b7-9d2f-4a4c-8e6b-0d2f4a6c8e1b",
            },
            request_only=True,
        ),
    ],
)
class PositietypeSerializer(serializers.ModelSerializer):
    doelpositie = UUIDRelatedField(
        queryset=PositieType.objects.all(),
        required=False,
        allow_null=True,
        help_text=_(
            "UUID van het positietype dat met de uitvoering van het plan "
            "bereikt moet worden (optioneel). Mag niet naar zichzelf verwijzen "
            "of een kring vormen."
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
