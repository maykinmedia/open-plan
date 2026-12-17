from django.utils.translation import gettext_lazy as _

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


class SubdoelSerializer(serializers.ModelSerializer):
    subdoeltype = NestedSubdoeltypeSerializer(
        read_only=True,
    )
    subdoeltype_uuid = UUIDRelatedField(
        queryset=SubdoelType.objects.all(),
        write_only=True,
        source="subdoeltype",
        help_text=_("UUID van het gekoppelde subdoeltype."),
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
        help_text=_("UUID van het doel."),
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
        help_text=_("UUID van de voortgang."),
    )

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
