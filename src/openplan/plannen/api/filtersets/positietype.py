from django.utils.translation import gettext_lazy as _

from django_filters import filters
from vng_api_common.filtersets import FilterSet

from openplan.plannen.models.positietype import PositieType


class PositietypeFilter(FilterSet):
    configuratie = filters.UUIDFilter(
        field_name="configuraties__uuid",
        help_text=_("Alleen positietypen die in deze configuratie zitten."),
    )

    class Meta:
        model = PositieType
        fields = {
            "naam": ["exact", "icontains"],
            "omschrijving": ["icontains"],
            "status": ["exact"],
        }
