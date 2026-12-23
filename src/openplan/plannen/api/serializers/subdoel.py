from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from openplan.plannen.api.serializers.voortgang import VoortgangSerializer
from openplan.plannen.models import Doel, Subdoel, SubdoelType
from openplan.plannen.models.voortgang import Voortgang
from openplan.utils.fields import UUIDRelatedField
from openplan.utils.serializers import URNSerializer

from .doel import NestedDoelSerializer
from .subdoeltype import NestedSubdoeltypeSerializer
from .validators import (
    IsActiveValidator,
    IsImmutableValidator,
    StartBeforeEndValidator,
    UniqueURNsValidator,
)


class NestedSubdoelSerializer(serializers.ModelSerializer):
    producten = URNSerializer(
        many=True,
        required=False,
        help_text=_(
            "Lijst met URN's naar PRODUCTen. Bijvoorbeeld: "
            "`urn:nld:gemeente:product:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3`"
        ),
    )

    class Meta:
        model = Subdoel
        fields = [
            "uuid",
            "status",
            "naam",
            "omschrijving",
            "notitie_intern",
            "notitie_extern",
            "startdatum",
            "einddatum",
            "beoogde_startdatum",
            "beoogde_einddatum",
            "gewijzigd_op",
            "voortgang",
            "producten",
            "reden_wijziging",
            "toelichting_reden",
        ]
        extra_kwargs = {
            "uuid": {"read_only": True},
            "gewijzigd_op": {"read_only": True},
        }


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "subdoel response",
            value={
                "uuid": "6c3e8a1d-5b2f-4c7a-9e4d-1a3b5c7d9e0f",
                "doel": {
                    "uuid": "2e6b9d1a-4c7f-4a3e-8b5d-1f3a5b7c9d0e",
                    "status": "gestart",
                    "naam": "Werk vinden",
                    "omschrijving": "Binnen een jaar een betaalde baan.",
                    "notitieIntern": "",
                    "notitieExtern": "",
                    "startdatum": "2026-01-19",
                    "einddatum": None,
                    "beoogdeStartdatum": "2026-01-19",
                    "beoogdeEinddatum": "2026-12-31",
                    "gewijzigdOp": "2026-02-03T10:15:00Z",
                    "voortgang": "8a1c3e5d-2b4f-4a6c-9e7d-0f2a4b6c8d1e",
                    "redenWijziging": "registreren",
                    "toelichtingReden": "",
                },
                "subdoeltype": {
                    "uuid": "7e2a4c6d-9b1f-4a3e-8d5c-0f2a4b6c8e1d",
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
                "voortgang": "8e2a4c6d-3b1f-4a3e-8d5c-0f2a4b6c8e1d",
                "producten": [
                    {
                        "urn": "urn:nld:gemeente:product:uuid:da0df49a-cd71-4e24-9bae-5be8b01f2c36"
                    }
                ],
                "naam": "CV maken",
                "omschrijving": "",
                "status": "gepland",
                "notitieIntern": "",
                "notitieExtern": "Neem je diploma's mee naar de afspraak.",
                "startdatum": "2026-02-01",
                "einddatum": "2026-08-01",
                "beoogdeStartdatum": "2026-02-01",
                "beoogdeEinddatum": "2026-02-28",
                "gewijzigdOp": "2026-01-19T14:30:00Z",
                "redenWijziging": "registreren",
                "toelichtingReden": "",
            },
            response_only=True,
        ),
        OpenApiExample(
            "subdoel request",
            value={
                "doelUuid": "2e6b9d1a-4c7f-4a3e-8b5d-1f3a5b7c9d0e",
                "subdoeltypeUuid": "7e2a4c6d-9b1f-4a3e-8d5c-0f2a4b6c8e1d",
                "voortgangUuid": "8e2a4c6d-2b1f-4a3e-8d5c-0f2a4b6c8e1d",
                "producten": [
                    {
                        "urn": "urn:nld:gemeente:product:uuid:da0df49a-cd71-4e24-9bae-5be8b01f2c36"
                    }
                ],
                "naam": "CV maken",
                "omschrijving": "",
                "status": "gepland",
                "notitieIntern": "",
                "notitieExtern": "Neem je diploma's mee naar de afspraak.",
                "beoogdeStartdatum": "2026-02-01",
                "beoogdeEinddatum": "2026-02-28",
                "redenWijziging": "registreren",
                "toelichtingReden": "",
            },
            request_only=True,
        ),
    ],
)
class SubdoelSerializer(serializers.ModelSerializer):
    subdoeltype = NestedSubdoeltypeSerializer(
        read_only=True,
    )
    subdoeltype_uuid = UUIDRelatedField(
        queryset=SubdoelType.objects.all(),
        write_only=True,
        source="subdoeltype",
        help_text=_(
            "UUID van het gekoppelde subdoeltype. Moet actief zijn en kan na "
            "aanmaken niet meer gewijzigd worden."
        ),
        validators=[
            IsImmutableValidator(),
            IsActiveValidator(),
        ],
    )
    doel = NestedDoelSerializer(
        read_only=True,
    )
    doel_uuid = UUIDRelatedField(
        queryset=Doel.objects.all(),
        write_only=True,
        source="doel",
        help_text=_(
            "UUID van het doel waartoe het subdoel behoort. Kan na aanmaken niet "
            "meer gewijzigd worden."
        ),
        validators=[
            IsImmutableValidator(),
        ],
    )
    voortgang = VoortgangSerializer(
        read_only=True,
    )
    voortgang_uuid = UUIDRelatedField(
        queryset=Voortgang.objects.all(),
        write_only=True,
        source="voortgang",
        required=False,
        allow_null=True,
        help_text=_("UUID van de voortgang (optioneel)."),
    )

    producten = URNSerializer(
        many=True,
        required=False,
        help_text=_(
            "Lijst met URN's naar PRODUCTen. Elke URN mag maar één keer "
            "voorkomen. Bijvoorbeeld: "
            "`urn:nld:gemeente:product:uuid:45c8e3f0-5d4f-46e4-a5da-b27c7bf833c3`"
        ),
    )

    class Meta:
        model = Subdoel
        fields = [
            "uuid",
            "doel",
            "doel_uuid",
            "subdoeltype",
            "subdoeltype_uuid",
            "voortgang",
            "voortgang_uuid",
            "producten",
            "naam",
            "omschrijving",
            "status",
            "notitie_intern",
            "notitie_extern",
            "startdatum",
            "einddatum",
            "beoogde_startdatum",
            "beoogde_einddatum",
            "gewijzigd_op",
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
            UniqueURNsValidator("producten"),
            UniqueTogetherValidator(
                queryset=Subdoel.objects.all(),
                fields=["doel_uuid", "naam"],
                message=_("Dit doel heeft al een subdoel met deze naam."),
            ),
        ]


class SubdoelUpdateSerializer(SubdoelSerializer):
    def get_fields(self):
        fields = super().get_fields()
        fields["subdoeltype_uuid"].required = False
        fields["doel_uuid"].required = False
        return fields
