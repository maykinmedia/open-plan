from django.utils.translation import gettext_lazy as _

from vng_api_common.filters import ListURNFilter
from vng_api_common.filtersets import FilterSet

from openplan.plannen.models.subdoel import Subdoel


class SubdoelFilter(FilterSet):
    producten = ListURNFilter(
        field_name="producten",
        help_text=_(
            "Filter op URN aanwezig in de lijst producten. "
            "Exacte match op een volledig URN-segment (gescheiden door `:`)."
        ),
    )

    class Meta:
        model = Subdoel
        fields = {
            "doel__uuid": ["exact"],
            "status": ["exact"],
            "voortgang__uuid": ["exact"],
            "naam": ["exact", "icontains"],
            "omschrijving": ["icontains"],
            "startdatum": ["exact", "gte", "lte"],
            "einddatum": ["exact", "gte", "lte"],
            "beoogde_startdatum": ["exact", "gte", "lte"],
            "beoogde_einddatum": ["exact", "gte", "lte"],
        }
