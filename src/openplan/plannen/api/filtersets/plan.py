from django.utils.translation import gettext_lazy as _

from vng_api_common.filters import ListURNFilter, URNFilter
from vng_api_common.filtersets import FilterSet

from openplan.plannen.models.plan import Plan


class PlanFilter(FilterSet):
    zaken = ListURNFilter(
        field_name="zaken",
        help_text=_(
            "Filter op URN aanwezig in de lijst zaken. "
            "Exacte match op een volledig URN-segment (gescheiden door `:`)."
        ),
    )
    contactmomenten = ListURNFilter(
        field_name="contactmomenten",
        help_text=_(
            "Filter op URN aanwezig in de lijst contactmomenten. "
            "Exacte match op een volledig URN-segment (gescheiden door `:`)."
        ),
    )
    eigenaar = URNFilter(
        field_name="eigenaar",
        help_text=_(
            "Filtert op een exacte match van een volledig segment van de URN "
            "(gescheiden door `:`) in het veld `eigenaar`."
        ),
    )

    class Meta:
        model = Plan
        fields = {
            "status": ["exact"],
            "naam": ["exact", "icontains"],
            "startdatum": ["exact", "gte", "lte"],
            "einddatum": ["exact", "gte", "lte"],
        }
