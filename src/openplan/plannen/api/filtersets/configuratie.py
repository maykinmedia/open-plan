from django.utils.translation import gettext_lazy as _

from django_filters import filters
from vng_api_common.filtersets import FilterSet

from openplan.plannen.models.configuratie import Configuratie


class ConfiguratieFilter(FilterSet):
    domein = filters.UUIDFilter(
        field_name="domein__uuid",
        help_text=_("Alleen configuraties van dit domein."),
    )

    class Meta:
        model = Configuratie
        fields = {
            "naam": ["exact", "icontains"],
            "omschrijving": ["icontains"],
            "status": ["exact"],
        }
