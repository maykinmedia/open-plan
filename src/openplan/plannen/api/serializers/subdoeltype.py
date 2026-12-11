from django.utils.translation import gettext_lazy as _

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
        read_only_fields = fields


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
            "Lijst met URN's naar FACETten. Bijvoorbeeld: "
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
