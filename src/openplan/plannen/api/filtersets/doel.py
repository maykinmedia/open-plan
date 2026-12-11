from vng_api_common.filtersets import FilterSet

from openplan.plannen.models.doel import Doel


class DoelFilter(FilterSet):
    class Meta:
        model = Doel
        fields = {
            "positie__uuid": ["exact"],
            "status": ["exact"],
            "voortgang__uuid": ["exact"],
            "naam": ["exact", "icontains"],
            "omschrijving": ["icontains"],
            "startdatum": ["exact", "gte", "lte"],
            "einddatum": ["exact", "gte", "lte"],
            "beoogde_startdatum": ["exact", "gte", "lte"],
            "beoogde_einddatum": ["exact", "gte", "lte"],
        }
