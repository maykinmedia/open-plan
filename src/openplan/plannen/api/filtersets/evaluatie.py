from django.utils.translation import gettext_lazy as _

from vng_api_common.filters import ListURNFilter, URNFilter
from vng_api_common.filtersets import FilterSet

from openplan.plannen.models.evaluatie import Evaluatie


class EvaluatieFilter(FilterSet):
    zaken = ListURNFilter(
        field_name="zaken",
        help_text=_(
            "Filter op URN aanwezig in de lijst zaken. "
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
    verslag = URNFilter(
        field_name="verslag",
        help_text=_(
            "Filtert op een exacte match van een volledig segment van de URN "
            "(gescheiden door `:`) in het veld `verslag`."
        ),
    )
    contactmoment = URNFilter(
        field_name="contactmoment",
        help_text=_(
            "Filtert op een exacte match van een volledig segment van de URN "
            "(gescheiden door `:`) in het veld `contactmoment`."
        ),
    )

    class Meta:
        model = Evaluatie
        fields = {
            "plan__uuid": ["exact"],
            "naam": ["exact", "icontains"],
            "omschrijving": ["icontains"],
            "status": ["exact"],
            "datum": ["exact", "gte", "lte"],
        }
