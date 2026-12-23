from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers

from openplan.plannen.models.plan import Plan
from openplan.utils.serializers import URNSerializer

from .validators import StartBeforeEndValidator, UniqueURNsValidator


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "plan response",
            value={
                "uuid": "0f8c2b6e-3d1a-4e7b-9c5f-2a4b6c8d0e1f",
                "naam": "Werkplan 2026",
                "omschrijving": "Begeleiding naar betaald werk.",
                "status": "vastgesteld",
                "startdatum": "2026-01-12",
                "einddatum": "2026-08-12",
                "beoogdeStartdatum": "2026-01-12",
                "beoogdeEinddatum": "2026-12-31",
                "gewijzigdOp": "2026-02-03T10:15:00Z",
                "tsaverwijzing": "urn:nld:gemeente:tsa:dossier:uuid:7c1d9e2a-4b3f-4a6c-9d8e-1f2a3b4c5d6e",
                "zaken": [
                    {
                        "urn": "urn:nld:gemeente:zaak:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"
                    }
                ],
                "contactmomenten": [
                    {
                        "urn": "urn:nld:gemeente:contactmoment:uuid:1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d"
                    }
                ],
                "eigenaar": "urn:nld:gemeente:medewerker:uuid:6f5e4d3c-2b1a-4c9d-8e7f-a0b1c2d3e4f5",
                "redenWijziging": "",
                "toelichtingReden": "",
            },
            response_only=True,
        ),
        OpenApiExample(
            "plan request",
            value={
                "naam": "Werkplan 2026",
                "omschrijving": "Begeleiding naar betaald werk.",
                "status": "concept",
                "beoogdeStartdatum": "2026-01-12",
                "beoogdeEinddatum": "2026-12-31",
                "tsaverwijzing": "urn:nld:gemeente:tsa:dossier:uuid:7c1d9e2a-4b3f-4a6c-9d8e-1f2a3b4c5d6e",
                "zaken": [
                    {
                        "urn": "urn:nld:gemeente:zaak:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"
                    }
                ],
                "contactmomenten": [
                    {
                        "urn": "urn:nld:gemeente:contactmoment:uuid:1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d"
                    }
                ],
                "eigenaar": "urn:nld:gemeente:medewerker:uuid:6f5e4d3c-2b1a-4c9d-8e7f-a0b1c2d3e4f5",
            },
            request_only=True,
        ),
    ],
)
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
