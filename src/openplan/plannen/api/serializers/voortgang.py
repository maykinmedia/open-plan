from rest_framework import serializers

from openplan.plannen.models import Voortgang


class VoortgangSerializer(serializers.ModelSerializer):
    class Meta:
        model = Voortgang
        fields = [
            "uuid",
            "naam",
            "omschrijving",
        ]
        extra_kwargs = {
            "uuid": {"read_only": True},
        }
