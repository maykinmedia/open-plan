from django.utils.translation import gettext_lazy as _

from vng_api_common.filters import ListURNFilter
from vng_api_common.filtersets import FilterSet

from openplan.plannen.models.subdoeltype import SubdoelType
from openplan.utils.filters import UUIDFInFilter


class SubdoeltypeFilter(FilterSet):
    configuraties__uuids = UUIDFInFilter(
        field_name="configuraties__uuid",
        distinct=True,
        help_text=_("Lijst van configuratie uuids waarop kan worden gezocht."),
    )
    facetten = ListURNFilter(
        field_name="facetten",
        help_text=_(
            "Filter op URN aanwezig in de lijst facetten. "
            "Exacte match op een volledig URN-segment (gescheiden door `:`)."
        ),
    )

    class Meta:
        model = SubdoelType
        fields = {
            "configuraties__uuid": ["exact"],
            "naam": ["exact", "icontains"],
            "status": ["exact"],
            "omschrijving": ["icontains"],
        }
