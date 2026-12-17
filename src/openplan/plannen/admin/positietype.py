from django.contrib import admin

from ..models.koppelingen import PositietypeConfiguratie
from ..models.positietype import PositieType


class PositietypeConfiguratieInline(admin.StackedInline):
    model = PositietypeConfiguratie
    extra = 0
    fields = ("configuratie",)
    show_change_link = True
    verbose_name = "Configuratie"
    verbose_name_plural = "Configuraties"


@admin.register(PositieType)
class PositieTypeAdmin(admin.ModelAdmin):
    list_display = (
        "uuid",
        "naam",
        "status",
    )
    list_filter = ("status",)
    search_fields = ("uuid", "naam")
    readonly_fields = ("uuid",)
    inlines = [PositietypeConfiguratieInline]

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "uuid",
                    "naam",
                    "omschrijving",
                    "status",
                    "startpositie",
                    "eindpositie",
                    "toelichting_inwoner",
                    "toelichting_medewerker",
                    "doelpositie",
                ),
            },
        ),
    )
