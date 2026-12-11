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
    search_fields = ("positietype__naam", "configuratie__naam")
    inlines = [DoeltypeConfiguratieInline]

    def has_module_permission(self, request):
        return False


@admin.register(DoeltypeConfiguratie)
class DoeltypeConfiguratieAdmin(admin.ModelAdmin):
    search_fields = (
        "positietype_configuratie__positietype__naam",
        "positietype_configuratie__configuratie__naam",
        "doeltype__naam",
    )
    inlines = [SubdoeltypeInline]

    def has_module_permission(self, request):
        return False
