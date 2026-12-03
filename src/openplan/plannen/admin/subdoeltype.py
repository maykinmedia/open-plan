from django.contrib import admin

from ..models.koppelingen import SubdoeltypeConfiguratie
from ..models.subdoeltype import SubdoelType


class SubdoeltypeConfiguratieInline(admin.StackedInline):
    """Toont onder welke doeltype-koppelingen dit subdoeltype valt."""

    model = SubdoeltypeConfiguratie
    extra = 0
    fields = ("doeltype_configuratie",)
    autocomplete_fields = ("doeltype_configuratie",)
    verbose_name = "Doeltype-koppeling"
    verbose_name_plural = "Doeltype-koppelingen"


@admin.register(SubdoelType)
class SubdoelTypeAdmin(admin.ModelAdmin):
    list_display = (
        "uuid",
        "naam",
        "status",
    )
    list_filter = ("status",)
    search_fields = ("naam", "uuid")
    readonly_fields = ("uuid",)
    inlines = [SubdoeltypeConfiguratieInline]

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "uuid",
                    "naam",
                    "omschrijving",
                    "status",
                    "gewenst_resultaat",
                    "toelichting_inwoner",
                    "toelichting_medewerker",
                    "facetten",
                ),
            },
        ),
    )
