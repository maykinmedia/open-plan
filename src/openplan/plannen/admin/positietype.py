from django import forms
from django.contrib import admin

from ..models.koppelingen import PositietypeConfiguratie
from ..models.positietype import PositieType
from ..models.validators import validate_configuraties_zelfde_domein


class PositieTypeAdminForm(forms.ModelForm):
    class Meta:
        model = PositieType
        fields = [
            "naam",
            "omschrijving",
            "status",
            "configuraties",
            "startpositie",
            "eindpositie",
            "toelichting_inwoner",
            "toelichting_medewerker",
            "doelpositie",
        ]

    def clean(self):
        cleaned_data = super().clean()
        configuraties = cleaned_data.get("configuraties")
        if configuraties is None:
            return cleaned_data

        if self.instance.pk and set(configuraties) == set(
            self.instance.configuraties.all()
        ):
            return cleaned_data

        validate_configuraties_zelfde_domein(
            self.instance,
            configuraties.values_list("domein_id", flat=True),
        )
        return cleaned_data


class PositietypeConfiguratieInline(admin.StackedInline):
    model = PositietypeConfiguratie
    extra = 0
    fields = ("configuratie",)
    show_change_link = True
    verbose_name = "Configuratie"
    verbose_name_plural = "Configuraties"


@admin.register(PositieType)
class PositieTypeAdmin(admin.ModelAdmin):
    form = PositieTypeAdminForm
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
