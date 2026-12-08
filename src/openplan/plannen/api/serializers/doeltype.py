from rest_framework import serializers

from openplan.plannen.api.serializers.configuratie import NestedConfiguratieSerializer
from openplan.plannen.models.doeltype import DoelType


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

        extra_kwargs = {
            "uuid": {"read_only": True},
        }


class DoelTypeSerializer(serializers.ModelSerializer):
    configuraties = NestedConfiguratieSerializer(many=True, read_only=True)

    class Meta:
        model = DoelType
        fields = [
            "uuid",
            "configuraties",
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
