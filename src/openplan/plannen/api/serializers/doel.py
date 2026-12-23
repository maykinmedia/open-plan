from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import OpenApiExample, extend_schema_serializer
from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from openplan.plannen.api.serializers.voortgang import VoortgangSerializer
from openplan.plannen.models import Positie
from openplan.plannen.models.doel import Doel
from openplan.plannen.models.doeltype import DoelType
from openplan.plannen.models.voortgang import Voortgang
from openplan.utils.fields import UUIDRelatedField

from .doeltype import NestedDoelTypeSerializer
from .positie import NestedPositieSerializer
from .validators import IsActiveValidator, IsImmutableValidator, StartBeforeEndValidator


class NestedDoelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Doel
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
            "doel response",
            value={
                "uuid": "2e6b9d1a-4c7f-4a3e-8b5d-1f3a5b7c9d0e",
                "positie": {
                    "uuid": "9d4a2e7c-1b6f-4c3a-8e5d-7f0a1b2c3d4e",
                    "algoritme": "",
                    "naam": "Werkzoekend",
                    "omschrijving": "",
                    "gewijzigdOp": "2026-01-12T09:00:00Z",
                    "redenWijziging": "registreren",
                    "toelichtingReden": "",
                },
                "doeltype": {
                    "uuid": "4f7a2c9e-1d3b-4e5a-8c6f-2a4b6c8e0d1f",
                    "naam": "Werk vinden",
                    "omschrijving": "Toeleiding naar betaald werk.",
                    "status": "actief",
                    "gewenstResultaat": "De inwoner heeft een betaalde baan.",
                    "toelichtingInwoner": "We helpen je bij het vinden van werk.",
                    "toelichtingMedewerker": "Gebruik bij werkzoekenden met een uitkering.",
                },
                "voortgang": {
                    "uuid": "8a1c3e5d-2b4f-4a6c-9e7d-0f2a4b6c8d1e",
                    "naam": "Op schema",
                },
                "naam": "Werk vinden",
                "omschrijving": "Binnen een jaar een betaalde baan.",
                "status": "gestart",
                "notitieIntern": "Eerste gesprek met werkcoach gepland.",
                "notitieExtern": "",
                "startdatum": "2026-01-19",
                "einddatum": "2026-12-19",
                "beoogdeStartdatum": "2026-01-19",
                "beoogdeEinddatum": "2026-12-31",
                "gewijzigdOp": "2026-02-03T10:15:00Z",
                "redenWijziging": "registreren",
                "toelichtingReden": "",
            },
            response_only=True,
        ),
        OpenApiExample(
            "doel request",
            value={
                "positieUuid": "9d4a2e7c-1b6f-4c3a-8e5d-7f0a1b2c3d4e",
                "doeltypeUuid": "4f7a2c9e-1d3b-4e5a-8c6f-2a4b6c8e0d1f",
                "voortgangUuid": "8a1c3e5d-2b4f-4a6c-9e7d-0f2a4b6c8d1e",
                "naam": "Werk vinden",
                "omschrijving": "Binnen een jaar een betaalde baan.",
                "status": "gepland",
                "notitieIntern": "",
                "notitieExtern": "",
                "beoogdeStartdatum": "2026-01-19",
                "beoogdeEinddatum": "2026-12-31",
                "redenWijziging": "registreren",
                "toelichtingReden": "",
            },
            request_only=True,
        ),
    ],
)
class DoelSerializer(serializers.ModelSerializer):
    doeltype = NestedDoelTypeSerializer(
        read_only=True,
    )
    doeltype_uuid = UUIDRelatedField(
        queryset=DoelType.objects.all(),
        write_only=True,
        source="doeltype",
        help_text=_(
            "UUID van het gekoppelde doeltype. Moet actief zijn en kan na "
            "aanmaken niet meer gewijzigd worden."
        ),
        validators=[
            IsImmutableValidator(),
            IsActiveValidator(),
        ],
    )
    positie = NestedPositieSerializer(
        read_only=True,
    )
    positie_uuid = UUIDRelatedField(
        queryset=Positie.objects.all(),
        write_only=True,
        source="positie",
        help_text=_(
            "UUID van de positie waartoe het doel behoort. Kan na aanmaken niet "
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

    class Meta:
        model = Doel
        fields = [
            "uuid",
            "positie",
            "positie_uuid",
            "doeltype",
            "doeltype_uuid",
            "voortgang",
            "voortgang_uuid",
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
            UniqueTogetherValidator(
                queryset=Doel.objects.all(),
                fields=["positie_uuid", "naam"],
                message=_("Deze positie heeft al een doel met deze naam."),
            ),
        ]


class DoelUpdateSerializer(DoelSerializer):
    def get_fields(self):
        fields = super().get_fields()
        fields["doeltype_uuid"].required = False
        fields["positie_uuid"].required = False
        return fields
