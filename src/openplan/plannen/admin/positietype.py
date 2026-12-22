from django.contrib import admin
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet

from ..models.koppelingen import PositietypeConfiguratie
from ..models.positietype import PositieType
from ..models.validators import validate_configuraties_zelfde_domein


class PositietypeConfiguratieFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        domein_ids = [
            form.cleaned_data["configuratie"].domein_id
            for form in self.forms
            if form.cleaned_data
            and not form.cleaned_data.get("DELETE")
            and form.cleaned_data.get("configuratie")
        ]
        try:
            validate_configuraties_zelfde_domein(self.instance, domein_ids)
        except ValidationError as error:
            raise ValidationError(error.messages) from error


class PositietypeConfiguratieInline(admin.StackedInline):
    model = PositietypeConfiguratie
    formset = PositietypeConfiguratieFormSet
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
