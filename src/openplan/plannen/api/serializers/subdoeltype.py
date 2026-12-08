from django.utils.translation import gettext_lazy as _

from rest_framework import serializers

from openplan.plannen.api.serializers.configuratie import NestedConfiguratieSerializer
from openplan.plannen.api.serializers.validators import UniqueURNsValidator
from openplan.plannen.models import Configuratie, SubdoelType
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


class SubdoeltypeSerializer(serializers.ModelSerializer):
    configuraties = NestedConfiguratieSerializer(many=True, read_only=True)
    configuratie_uuids = UUIDRelatedField(
        many=True,
        write_only=True,
        queryset=Configuratie.objects.all(),
        source="configuraties",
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
            "configuraties",
            "configuratie_uuids",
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
