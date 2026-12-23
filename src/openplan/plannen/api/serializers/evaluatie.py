from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers

from openplan.plannen.models.doel import Doel
from openplan.plannen.models.evaluatie import Evaluatie
from openplan.plannen.models.evaluatietype import Evaluatietype
from openplan.plannen.models.plan import Plan
from openplan.plannen.models.positie import Positie
from openplan.plannen.models.subdoel import Subdoel
from openplan.utils.fields import UUIDRelatedField
from openplan.utils.serializers import URNSerializer

from .doel import NestedDoelSerializer
from .evaluatietype import NestedEvaluatietypeSerializer
from .plan import PlanSerializer
from .positie import NestedPositieSerializer
from .subdoel import NestedSubdoelSerializer
from .validators import IsActiveValidator, IsImmutableValidator, UniqueURNsValidator


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "evaluatie response",
            value={
                "uuid": "b3d5f7a9-1c2e-4a4b-8d6f-9e1a3c5b7d0f",
                "plan": {
                    "uuid": "0f8c2b6e-3d1a-4e7b-9c5f-2a4b6c8d0e1f",
                    "naam": "Werkplan 2026",
                    "omschrijving": "Begeleiding naar betaald werk.",
                    "status": "vastgesteld",
                    "startdatum": "2026-01-12",
                    "einddatum": "2026-12-01",
                    "beoogdeStartdatum": "2026-01-12",
                    "beoogdeEinddatum": "2026-12-31",
                    "gewijzigdOp": "2026-02-03T10:15:00Z",
                    "tsaverwijzing": "urn:nld:gemeente:tsa:dossier:uuid:7c1d9e2a-4b3f-4a6c-9d8e-1f2a3b4c5d6e",
                    "zaken": [
                        {
                            "urn": "urn:nld:gemeente:zaak:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"
                        }
                    ],
                    "contactmomenten": [],
                    "eigenaar": "urn:nld:gemeente:medewerker:uuid:6f5e4d3c-2b1a-4c9d-8e7f-a0b1c2d3e4f5",
                    "redenWijziging": "",
                    "toelichtingReden": "",
                },
                "evaluatietype": {
                    "uuid": "c4e6a8b0-2d3f-4b5c-9e7a-0f2b4d6c8e1a",
                    "naam": "Tussenevaluatie",
                    "omschrijving": "Evaluatie halverwege het plan.",
                    "status": "actief",
                    "toelichtingInwoner": "We bespreken samen hoe het gaat.",
                    "toelichtingMedewerker": "Plan binnen zes maanden na start.",
                },
                "posities": [
                    {
                        "uuid": "9d4a2e7c-1b6f-4c3a-8e5d-7f0a1b2c3d4e",
                        "algoritme": "",
                        "naam": "Werkzoekend",
                        "omschrijving": "",
                        "gewijzigdOp": "2026-01-12T09:00:00Z",
                        "redenWijziging": "registreren",
                        "toelichtingReden": "",
                    }
                ],
                "doelen": [
                    {
                        "uuid": "2e6b9d1a-4c7f-4a3e-8b5d-1f3a5b7c9d0e",
                        "status": "gestart",
                        "naam": "Werk vinden",
                        "omschrijving": "Binnen een jaar een betaalde baan.",
                        "notitieIntern": "",
                        "notitieExtern": "",
                        "startdatum": "2026-01-19",
                        "einddatum": "2026-12-01",
                        "beoogdeStartdatum": "2026-01-19",
                        "beoogdeEinddatum": "2026-12-31",
                        "gewijzigdOp": "2026-02-03T10:15:00Z",
                        "voortgang": "8a1c3e5d-2b4f-4a6c-9e7d-0f2a4b6c8d1e",
                        "redenWijziging": "registreren",
                        "toelichtingReden": "",
                    }
                ],
                "subdoelen": [
                    {
                        "uuid": "6c3e8a1d-5b2f-4c7a-9e4d-1a3b5c7d9e0f",
                        "status": "gepland",
                        "naam": "CV maken",
                        "omschrijving": "",
                        "notitieIntern": "",
                        "notitieExtern": "",
                        "startdatum": "2026-02-01",
                        "einddatum": "2026-08-01",
                        "beoogdeStartdatum": "2026-02-01",
                        "beoogdeEinddatum": "2026-02-28",
                        "gewijzigdOp": "2026-01-19T14:30:00Z",
                        "voortgang": None,
                        "producten": [
                            {
                                "urn": "urn:nld:gemeente:product:uuid:da0df49a-cd71-4e24-9bae-5be8b01f2c36"
                            }
                        ],
                        "redenWijziging": "registreren",
                        "toelichtingReden": "",
                    }
                ],
                "naam": "Tussenevaluatie juni 2026",
                "omschrijving": "Voortgang op werk en scholing besproken.",
                "status": "gepland",
                "datum": "2026-06-15",
                "contactmoment": "urn:nld:gemeente:contactmoment:uuid:1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d",
                "eigenaar": "urn:nld:gemeente:medewerker:uuid:6f5e4d3c-2b1a-4c9d-8e7f-a0b1c2d3e4f5",
                "zaken": [
                    {
                        "urn": "urn:nld:gemeente:zaak:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"
                    }
                ],
                "verslag": "urn:nld:gemeente:document:uuid:99a8bd4f-4144-4105-9850-e477628852fc",
            },
            response_only=True,
        ),
        OpenApiExample(
            "evaluatie request",
            value={
                "planUuid": "0f8c2b6e-3d1a-4e7b-9c5f-2a4b6c8d0e1f",
                "evaluatietypeUuid": "c4e6a8b0-2d3f-4b5c-9e7a-0f2b4d6c8e1a",
                "positieUuids": ["9d4a2e7c-1b6f-4c3a-8e5d-7f0a1b2c3d4e"],
                "doelUuids": ["2e6b9d1a-4c7f-4a3e-8b5d-1f3a5b7c9d0e"],
                "subdoelUuids": ["6c3e8a1d-5b2f-4c7a-9e4d-1a3b5c7d9e0f"],
                "naam": "Tussenevaluatie juni 2026",
                "omschrijving": "Voortgang op werk en scholing bespreken.",
                "status": "gepland",
                "datum": "2026-06-15",
                "contactmoment": "urn:nld:gemeente:contactmoment:uuid:1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d",
                "eigenaar": "urn:nld:gemeente:medewerker:uuid:6f5e4d3c-2b1a-4c9d-8e7f-a0b1c2d3e4f5",
                "zaken": [
                    {
                        "urn": "urn:nld:gemeente:zaak:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3"
                    }
                ],
                "verslag": "",
            },
            request_only=True,
        ),
    ],
)
class EvaluatieSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(
        read_only=True,
    )
    plan_uuid = UUIDRelatedField(
        queryset=Plan.objects.all(),
        write_only=True,
        source="plan",
        help_text=_(
            "UUID van het plan waarbij deze evaluatie hoort. Kan na aanmaken "
            "niet meer gewijzigd worden."
        ),
        validators=[IsImmutableValidator()],
    )

    evaluatietype = NestedEvaluatietypeSerializer(
        read_only=True,
    )
    evaluatietype_uuid = UUIDRelatedField(
        queryset=Evaluatietype.objects.all(),
        write_only=True,
        source="evaluatietype",
        help_text=_("UUID van het type evaluatie. Moet actief zijn bij koppelen."),
        validators=[
            IsActiveValidator(),
        ],
    )
    posities = NestedPositieSerializer(
        read_only=True,
        many=True,
    )
    positie_uuids = UUIDRelatedField(
        queryset=Positie.objects.all(),
        many=True,
        write_only=True,
        required=False,
        source="posities",
        help_text=_(
            "UUID's van de posities uit het plan die in deze evaluatie besproken zijn."
        ),
    )
    doelen = NestedDoelSerializer(
        read_only=True,
        many=True,
    )
    doel_uuids = UUIDRelatedField(
        queryset=Doel.objects.all(),
        many=True,
        write_only=True,
        required=False,
        source="doelen",
        help_text=_(
            "UUID's van de doelen uit het plan die in deze evaluatie besproken zijn."
        ),
    )
    subdoelen = NestedSubdoelSerializer(
        read_only=True,
        many=True,
    )
    subdoel_uuids = UUIDRelatedField(
        queryset=Subdoel.objects.all(),
        many=True,
        write_only=True,
        required=False,
        source="subdoelen",
        help_text=_(
            "UUID's van de subdoelen uit het plan die in deze evaluatie besproken zijn."
        ),
    )

    zaken = URNSerializer(
        many=True,
        required=False,
        help_text=_(
            "Lijst met URN's naar ZAAKen. Bijvoorbeeld: "
            "`urn:nld:gemeente:zaak:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3`"
        ),
    )

    class Meta:
        model = Evaluatie
        fields = [
            "uuid",
            "plan",
            "plan_uuid",
            "evaluatietype",
            "evaluatietype_uuid",
            "posities",
            "positie_uuids",
            "doelen",
            "doel_uuids",
            "subdoelen",
            "subdoel_uuids",
            "naam",
            "omschrijving",
            "status",
            "datum",
            "contactmoment",
            "eigenaar",
            "zaken",
            "verslag",
        ]
        extra_kwargs = {
            "uuid": {"read_only": True},
        }
        validators = [
            UniqueURNsValidator("zaken"),
        ]


class EvaluatieUpdateSerializer(EvaluatieSerializer):
    def get_fields(self):
        fields = super().get_fields()
        fields["plan_uuid"].required = False
        return fields
