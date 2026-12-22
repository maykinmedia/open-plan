from django.db.models import Exists, OuterRef
from django.utils.translation import gettext_lazy as _

from django_filters import filters
from vng_api_common.filters import ListURNFilter
from vng_api_common.filtersets import FilterSet

from openplan.plannen.models import SubdoelType, SubdoeltypeConfiguratie


class SubdoeltypeFilter(FilterSet):
    configuratie = filters.UUIDFilter(
        method="filter_inrichting",
        help_text=_("Alleen subdoeltypen die in deze configuratie zitten."),
    )
    positietype = filters.UUIDFilter(
        method="filter_inrichting",
        help_text=_(
            "Alleen subdoeltypen die onder dit positietype horen. Combineer met "
            "`configuratie` voor één configuratie."
        ),
    )
    doeltype = filters.UUIDFilter(
        method="filter_inrichting",
        help_text=_(
            "Alleen subdoeltypen die onder dit doeltype hangen. Gebruik samen met "
            "`configuratie` en `positietype` voor de subdoeltypen van één positietype "
            "in één configuratie."
        ),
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
            "naam": ["exact", "icontains"],
            "omschrijving": ["icontains"],
            "status": ["exact"],
        }

    def filter_inrichting(self, queryset, name, value):
        # Elke gegeven parameter roept deze methode aan; filter alleen bij de eerste.
        data = self.form.cleaned_data
        if name != next(
            n for n in ("configuratie", "positietype", "doeltype") if data.get(n)
        ):
            return queryset

        pad = "doeltype_configuratie__positietype_configuratie"
        koppelingen = SubdoeltypeConfiguratie.objects.filter(
            subdoeltype_id=OuterRef("pk")
        )
        if data.get("configuratie"):
            koppelingen = koppelingen.filter(
                **{f"{pad}__configuratie__uuid": data["configuratie"]}
            )
        if data.get("positietype"):
            koppelingen = koppelingen.filter(
                **{f"{pad}__positietype__uuid": data["positietype"]}
            )
        if data.get("doeltype"):
            koppelingen = koppelingen.filter(
                doeltype_configuratie__doeltype__uuid=data["doeltype"]
            )
        return queryset.filter(Exists(koppelingen))
