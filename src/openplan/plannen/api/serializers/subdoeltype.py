from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers

from openplan.plannen.api.serializers.validators import UniqueURNsValidator
from openplan.plannen.models import SubdoelType, SubdoeltypeConfiguratie
from openplan.utils.fields import UUIDRelatedField
from openplan.utils.serializers import URNSerializer


class NestedSubdoeltypeSerializer(serializers.ModelSerializer):
    facetten = URNSerializer(
        many=True,
        required=False,
        help_text=_(
            "Lijst met URN's naar FACETten. Bijvoorbeeld: "
            "`urn:nld:gemeente:facet:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3`"
        ),
    )

    class Meta:
        model = SubdoelType
        fields = [
            "uuid",
            "facetten",
            "naam",
            "omschrijving",
            "status",
            "gewenst_resultaat",
            "toelichting_inwoner",
            "toelichting_medewerker",
        ]


class SubdoeltypeDoeltypeConfiguratieSerializer(serializers.ModelSerializer):
    """Een doeltype onder een positietype in een configuratie waarbij dit subdoeltype kan horen."""

    configuratie = UUIDRelatedField(
        source="doeltype_configuratie.positietype_configuratie.configuratie",
        read_only=True,
        help_text=_("UUID van de configuratie."),
    )
    positietype = UUIDRelatedField(
        source="doeltype_configuratie.positietype_configuratie.positietype",
        read_only=True,
        help_text=_("UUID van het positietype binnen deze configuratie."),
    )
    doeltype = UUIDRelatedField(
        source="doeltype_configuratie.doeltype",
        read_only=True,
        help_text=_("UUID van het doeltype onder dit positietype."),
    )

    class Meta:
        model = SubdoeltypeConfiguratie
        fields = ["configuratie", "positietype", "doeltype"]


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "subdoeltype response",
            value={
                "uuid": "7e2a4c6d-9b1f-4a3e-8d5c-0f2a4b6c8e1d",
                "doeltypeConfiguraties": [
                    {
                        "configuratie": "1c4e7a2d-9b3f-4a6e-8d1c-5f7a9b2c4d6e",
                        "positietype": "5c8e1a3d-7b2f-4e6a-9d1c-3f5a7b9c1d2e",
                        "doeltype": "4f7a2c9e-1d3b-4e5a-8c6f-2a4b6c8e0d1f",
                    },
                    {
                        "configuratie": "6d9f2b4e-1a3c-4e5b-8f7d-2c4e6a8b0d1f",
                        "positietype": "5c8e1a3d-7b2f-4e6a-9d1c-3f5a7b9c1d2e",
                        "doeltype": "4f7a2c9e-1d3b-4e5a-8c6f-2a4b6c8e0d1f",
                    },
                ],
                "facetten": [
                    {
                        "urn": "urn:nld:gemeente:facet:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"
                    }
                ],
                "naam": "CV maken",
                "omschrijving": "Een actueel cv opstellen.",
                "status": "actief",
                "gewenstResultaat": "De inwoner heeft een cv dat hij kan versturen.",
                "toelichtingInwoner": "Samen maken we een cv dat bij je past.",
                "toelichtingMedewerker": "Gebruik het cv-sjabloon van de gemeente.",
            },
            response_only=True,
        ),
        OpenApiExample(
            "subdoeltype request",
            value={
                "facetten": [
                    {
                        "urn": "urn:nld:gemeente:facet:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"
                    }
                ],
                "naam": "CV maken",
                "omschrijving": "Een actueel cv opstellen.",
                "status": "actief",
                "gewenstResultaat": "De inwoner heeft een cv dat hij kan versturen.",
                "toelichtingInwoner": "Samen maken we een cv dat bij je past.",
                "toelichtingMedewerker": "Gebruik het cv-sjabloon van de gemeente.",
            },
            request_only=True,
        ),
    ],
)
class SubdoeltypeSerializer(serializers.ModelSerializer):
    doeltype_configuraties = SubdoeltypeDoeltypeConfiguratieSerializer(
        source="sjabloon_koppelingen",
        many=True,
        read_only=True,
        help_text=_(
            "De doeltypen, per positietype en configuratie, waarbij dit "
            "subdoeltype kan horen. Wordt ingericht in de beheeromgeving (admin)."
        ),
    )
    facetten = URNSerializer(
        many=True,
        required=False,
        help_text=_(
            "Lijst met URN's naar FACETten. Elke URN mag maar één keer "
            "voorkomen. Bijvoorbeeld: "
            "`urn:nld:gemeente:facet:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3`"
        ),
    )

    class Meta:
        model = SubdoelType
        fields = [
            "uuid",
            "doeltype_configuraties",
            "facetten",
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
        validators = [
            UniqueURNsValidator("facetten"),
        ]
