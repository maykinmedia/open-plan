import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from openplan.plannen.enums.status import Doelstatus, RedenWijziging

from .validators import (
    validate_dates,
    validate_immutable_field,
    validate_newly_linked_type_active,
)


class Doel(models.Model):
    uuid = models.UUIDField(
        primary_key=True,
        editable=False,
        default=uuid.uuid4,
        help_text=_("Unieke resource identifier (UUID4)."),
    )
    positie = models.ForeignKey(
        "plannen.Positie",
        on_delete=models.CASCADE,
        related_name="doelen",
        help_text=_("De positie waartoe dit doel behoort."),
    )
    doeltype = models.ForeignKey(
        "plannen.Doeltype",
        on_delete=models.PROTECT,
        related_name="doelen",
        help_text=_("Type van het doel"),
    )
    naam = models.CharField(
        max_length=255,
        help_text=_("Naam van het doel."),
    )
    omschrijving = models.TextField(
        blank=True,
        help_text=_("omschrijving van het doel."),
    )
    status = models.CharField(
        max_length=20,
        choices=Doelstatus.choices,
        default=Doelstatus.GEPLAND,
        help_text=_("Status van het doel."),
    )
    startdatum = models.DateField(
        null=True,
        blank=True,
        help_text=_("Startdatum van het doel."),
        db_index=True,
    )
    einddatum = models.DateField(
        null=True,
        blank=True,
        help_text=_("Einddatum van het doel."),
    )
    beoogde_startdatum = models.DateField(
        null=True,
        blank=True,
        help_text=_("Beoogde startdatum van het doel."),
        db_index=True,
    )
    beoogde_einddatum = models.DateField(
        null=True,
        blank=True,
        help_text=_("Beoogde einddatum van het doel."),
    )
    gewijzigd_op = models.DateTimeField(
        auto_now=True,
        help_text=_("Datum en tijd waarop het doel voor het laatst is gewijzigd."),
    )
    notitie_intern = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Notitie intern."),
    )
    notitie_extern = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Notitie extern."),
    )
    voortgang = models.ForeignKey(
        "plannen.Voortgang",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="doelen",
        help_text=_("Voortgang van het doel."),
    )
    reden_wijziging = models.CharField(
        max_length=30,
        choices=RedenWijziging.choices,
        default=RedenWijziging.REGISTREREN,
        help_text=_("Reden waarom het gewijzigd is."),
    )
    toelichting_reden = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Toelichting reden wijziging van het doel."),
    )

    class Meta:
        verbose_name = _("Doel")
        verbose_name_plural = _("Doelen")
        ordering = ("-startdatum",)
        constraints = [
            models.UniqueConstraint(
                fields=["positie", "naam"],
                name="uniek_doel_naam_per_positie",
                violation_error_message=_(
                    "Deze positie heeft al een doel met deze naam."
                ),
            ),
        ]

    def __str__(self):
        return self.naam

    def clean(self):
        super().clean()
        validate_dates(self.startdatum, self.einddatum)
        validate_dates(self.beoogde_startdatum, self.beoogde_einddatum)

        validate_immutable_field(
            self,
            "doeltype",
            _("Het doeltype kan niet gewijzigd worden. Maak een nieuw doel aan."),
        )
        validate_immutable_field(
            self,
            "positie",
            _("De positie kan niet gewijzigd worden. Maak een nieuw doel aan."),
        )
        validate_newly_linked_type_active(self, "doeltype")
