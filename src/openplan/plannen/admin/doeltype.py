from django.contrib import admin

from ..models.doeltype import DoelType
from ..models.koppelingen import DoeltypeConfiguratie


class DoeltypeConfiguratieInline(admin.StackedInline):
    """Toont bij welke positietype-configuraties dit doeltype hoort."""

    model = DoeltypeConfiguratie
    extra = 0
    fields = ("positietype_configuratie",)
    autocomplete_fields = ("positietype_configuratie",)
    verbose_name = "Positietype-configuratie"
    verbose_name_plural = "Positietype-configuraties"


@admin.register(DoelType)
class DoelTypeAdmin(admin.ModelAdmin):
    list_display = (
        "uuid",
        "naam",
        "status",
    )
    list_filter = ("status",)
    search_fields = ("naam", "uuid")
    readonly_fields = ("uuid",)
    inlines = [DoeltypeConfiguratieInline]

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
                ),
            },
        ),
    )
