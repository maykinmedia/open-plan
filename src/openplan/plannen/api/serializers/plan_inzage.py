from django.utils.translation import gettext_lazy as _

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
