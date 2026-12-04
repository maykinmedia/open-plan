from django.utils.translation import gettext_lazy as _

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
from .validators import IsActiveValidator, IsImmutableValidator, UniqueURNsValidator


# TODO: Remove comments when other api's are implemented
class EvaluatieSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(
        read_only=True,
    )
    plan_uuid = UUIDRelatedField(
        queryset=Plan.objects.all(),
        write_only=True,
        source="plan",
        help_text=_("UUID van het plan waarbij deze evaluatie hoort."),
        validators=[IsImmutableValidator()],
    )

    evaluatietype = NestedEvaluatietypeSerializer(
        read_only=True,
    )
    evaluatietype_uuid = UUIDRelatedField(
        queryset=Evaluatietype.objects.all(),
        write_only=True,
        source="evaluatietype",
        help_text=_("UUID van het type evaluatie."),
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
        help_text=_("UUID's van de posities die bij deze evaluatie horen."),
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
        help_text=_("UUID's van de doelen die bij deze evaluatie horen."),
    )
    # subdoelen = NestedSubdoelSerializer(
    #         read_only=True,
    #         many=True,
    #     )
    subdoel_uuids = UUIDRelatedField(
        queryset=Subdoel.objects.all(),
        many=True,
        write_only=True,
        required=False,
        source="subdoelen",
        help_text=_("UUID's van de subdoelen die bij deze evaluatie horen."),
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
            # "subdoelen",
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
