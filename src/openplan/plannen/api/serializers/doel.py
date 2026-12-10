from django.utils.translation import gettext_lazy as _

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


class DoelSerializer(serializers.ModelSerializer):
    doeltype = NestedDoelTypeSerializer(
        read_only=True,
    )
    doeltype_uuid = UUIDRelatedField(
        queryset=DoelType.objects.all(),
        write_only=True,
        source="doeltype",
        help_text=_("UUID van de gekoppelde doeltype."),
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
        help_text=_("UUID van de positie."),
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
