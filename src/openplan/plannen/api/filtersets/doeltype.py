from django.db.models import Exists, OuterRef
from django.utils.translation import gettext_lazy as _

from django_filters import filters
from vng_api_common.filtersets import FilterSet

from openplan.plannen.models import DoelType, DoeltypeConfiguratie


class DoelTypeFilter(FilterSet):
    configuratie = filters.UUIDFilter(
        method="filter_inrichting",
        help_text=_("Alleen doeltypen die in deze configuratie zitten."),
    )
    positietype = filters.UUIDFilter(
        method="filter_inrichting",
        help_text=_(
            "Alleen doeltypen die bij dit positietype horen. Combineer met "
            "`configuratie` voor één configuratie."
        ),
    )

    class Meta:
        model = DoelType
        fields = {
            "naam": ["exact", "icontains"],
            "omschrijving": ["icontains"],
            "status": ["exact"],
        }

    def filter_inrichting(self, queryset, name, value):
        # Eén subquery voor beide filters.
        data = self.form.cleaned_data
        koppelingen = DoeltypeConfiguratie.objects.filter(doeltype_id=OuterRef("pk"))
        if data.get("configuratie"):
            koppelingen = koppelingen.filter(
                positietype_configuratie__configuratie__uuid=data["configuratie"]
            )
        if data.get("positietype"):
            koppelingen = koppelingen.filter(
                positietype_configuratie__positietype__uuid=data["positietype"]
            )
        return queryset.filter(Exists(koppelingen))
