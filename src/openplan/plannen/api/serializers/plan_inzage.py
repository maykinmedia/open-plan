from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers

from openplan.plannen.models import Plan
from openplan.utils.fields import UUIDRelatedField
from openplan.utils.serializers import URNSerializer

from .doel import NestedDoelSerializer
from .positie import NestedPositieSerializer
from .subdoel import NestedSubdoelSerializer
from .subject import NestedSubjectSerializer


class InzageSubdoelSerializer(NestedSubdoelSerializer):
    subdoeltype = UUIDRelatedField(read_only=True)
    voortgang = UUIDRelatedField(read_only=True)

    class Meta(NestedSubdoelSerializer.Meta):
        fields = [*NestedSubdoelSerializer.Meta.fields, "subdoeltype"]


class InzageDoelSerializer(NestedDoelSerializer):
    doeltype = UUIDRelatedField(read_only=True)
    voortgang = UUIDRelatedField(read_only=True)
    subdoelen = InzageSubdoelSerializer(many=True, read_only=True)

    class Meta(NestedDoelSerializer.Meta):
        fields = [*NestedDoelSerializer.Meta.fields, "doeltype", "subdoelen"]


class InzagePositieSerializer(NestedPositieSerializer):
    positietype = UUIDRelatedField(read_only=True)
    doelen = InzageDoelSerializer(many=True, read_only=True)

    class Meta(NestedPositieSerializer.Meta):
        fields = [*NestedPositieSerializer.Meta.fields, "positietype", "doelen"]


class InzageSubjectSerializer(NestedSubjectSerializer):
    posities = InzagePositieSerializer(many=True, read_only=True)

    class Meta(NestedSubjectSerializer.Meta):
        fields = [*NestedSubjectSerializer.Meta.fields, "posities"]


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "plan inzage response",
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
                "subjecten": [
                    {
                        "uuid": "3b7e1c9a-5d2f-4a8b-8c6e-0f1a2b3c4d5e",
                        "profiel": "",
                        "klant": "urn:nld:gemeente:klant:uuid:a8d2f4b6-1c3e-4f5a-8b7c-9d0e1f2a3b4c",
                        "bsn": "111222333",
                        "ruimtelijkObject": "",
                        "posities": [
                            {
                                "uuid": "9d4a2e7c-1b6f-4c3a-8e5d-7f0a1b2c3d4e",
                                "algoritme": "",
                                "naam": "Werkzoekend",
                                "omschrijving": "",
                                "gewijzigdOp": "2026-01-12T09:00:00Z",
                                "redenWijziging": "registreren",
                                "toelichtingReden": "",
                                "positietype": "5c8e1a3d-7b2f-4e6a-9d1c-3f5a7b9c1d2e",
                                "doelen": [
                                    {
                                        "uuid": "2e6b9d1a-4c7f-4a3e-8b5d-1f3a5b7c9d0e",
                                        "status": "gestart",
                                        "naam": "Werk vinden",
                                        "omschrijving": "Binnen een jaar een betaalde baan.",
                                        "notitieIntern": "",
                                        "notitieExtern": "",
                                        "startdatum": "2026-01-19",
                                        "einddatum": "2026-07-12",
                                        "beoogdeStartdatum": "2026-01-19",
                                        "beoogdeEinddatum": "2026-12-31",
                                        "gewijzigdOp": "2026-02-03T10:15:00Z",
                                        "voortgang": "8a1c3e5d-2b4f-4a6c-9e7d-0f2a4b6c8d1e",
                                        "redenWijziging": "registreren",
                                        "toelichtingReden": "",
                                        "doeltype": "4f7a2c9e-1d3b-4e5a-8c6f-2a4b6c8e0d1f",
                                        "subdoelen": [
                                            {
                                                "uuid": "6c3e8a1d-5b2f-4c7a-9e4d-1a3b5c7d9e0f",
                                                "status": "gepland",
                                                "naam": "CV maken",
                                                "omschrijving": "",
                                                "notitieIntern": "",
                                                "notitieExtern": "",
                                                "startdatum": "2026-01-12",
                                                "einddatum": "2026-08-12",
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
                                                "subdoeltype": "7e2a4c6d-9b1f-4a3e-8d5c-0f2a4b6c8e1d",
                                            }
                                        ],
                                    }
                                ],
                            }
                        ],
                    }
                ],
            },
            response_only=True,
        ),
    ],
)
class PlanInzageSerializer(serializers.ModelSerializer):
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

    subjecten = InzageSubjectSerializer(many=True, read_only=True)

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
            "subjecten",
        ]
