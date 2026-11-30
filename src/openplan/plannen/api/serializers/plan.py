from django.utils.translation import gettext_lazy as _

from rest_framework import serializers

from openplan.plannen.models.plan import Plan
from openplan.utils.serializers import URNSerializer

from .validators import StartBeforeEndValidator, UniqueURNsValidator


class PlanSerializer(serializers.ModelSerializer):
    zaken = URNSerializer(
        many=True,
        required=False,
        help_text=_(
            "Lijst met URN's naar ZAAKen. Bijvoorbeeld: "
            "`urn:nld:gemeente:zaak:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3`"
        ),
    )
    contactmomenten = URNSerializer(
        many=True,
        required=False,
        help_text=_(
            "Lijst met URN's naar CONTACTMOMENTen. Bijvoorbeeld: "
            "`urn:nld:gemeente:contactmoment:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3`"
        ),
    )

    class Meta:
        model = Plan
        fields = [
            "uuid",
            "naam",
            "omschrijving",
            "status",
            "startdatum",
            "einddatum",
            "beoogde_startdatum",
            "beoogde_einddatum",
            "gewijzigd_op",
            "tsaverwijzing",
            "zaken",
            "contactmomenten",
            "eigenaar",
            "reden_wijziging",
            "toelichting_reden",
        ]
        extra_kwargs = {
            "uuid": {"read_only": True},
            "gewijzigd_op": {"read_only": True},
        }

        validators = [
            StartBeforeEndValidator("startdatum", "einddatum"),
            StartBeforeEndValidator("beoogde_startdatum", "beoogde_einddatum"),
            UniqueURNsValidator("zaken"),
            UniqueURNsValidator("contactmomenten"),
        ]
