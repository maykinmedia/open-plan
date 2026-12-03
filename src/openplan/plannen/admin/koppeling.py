from django.contrib import admin

from ..models.koppelingen import (
    DoeltypeConfiguratie,
    PositietypeConfiguratie,
    SubdoeltypeConfiguratie,
)


class DoeltypeConfiguratieInline(admin.TabularInline):
    model = DoeltypeConfiguratie
    extra = 0
    fields = ("doeltype",)
    show_change_link = True


class SubdoeltypeInline(admin.TabularInline):
    model = SubdoeltypeConfiguratie
    extra = 0
    fields = ("subdoeltype",)


@admin.register(PositietypeConfiguratie)
class PositietypeConfiguratieAdmin(admin.ModelAdmin):
    list_display = ("positietype", "configuratie")
    list_filter = ("configuratie", "positietype")
    search_fields = ("positietype__naam", "configuratie__naam")
    inlines = [DoeltypeConfiguratieInline]


@admin.register(DoeltypeConfiguratie)
class DoeltypeConfiguratieAdmin(admin.ModelAdmin):
    list_display = ("positietype_configuratie", "doeltype")
    list_filter = ("positietype_configuratie__configuratie",)
    search_fields = (
        "positietype_configuratie__positietype__naam",
        "positietype_configuratie__configuratie__naam",
        "doeltype__naam",
    )
    inlines = [SubdoeltypeInline]
