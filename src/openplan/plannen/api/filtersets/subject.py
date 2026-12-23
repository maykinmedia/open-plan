from django.utils.translation import gettext_lazy as _

from vng_api_common.filters import URNFilter
from vng_api_common.filtersets import FilterSet

from openplan.plannen.models.subject import Subject


class SubjectFilter(FilterSet):
    profiel = URNFilter(
        field_name="profiel",
        help_text=_(
            "Filtert op een exacte match van een volledig segment van de URN "
            "(gescheiden door `:`) in het veld `profiel`."
        ),
    )
    klant = URNFilter(
        field_name="klant",
        help_text=_(
            "Filtert op een exacte match van een volledig segment van de URN "
            "(gescheiden door `:`) in het veld `klant`."
        ),
    )
    ruimtelijk_object = URNFilter(
        field_name="ruimtelijk_object",
        help_text=_(
            "Filtert op een exacte match van een volledig segment van de URN "
            "(gescheiden door `:`) in het veld `ruimtelijk_object`."
        ),
    )

    class Meta:
        model = Subject
        fields = {
            "plan__uuid": ["exact"],
            "subjecttype": ["exact"],
            "bsn": ["exact"],
        }
