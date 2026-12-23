import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from openplan.plannen.enums.status import Doelstatus, RedenWijziging

from ..schemas import URN_SCHEMA
from .validators import (
    validate_dates,
    validate_immutable_field,
    validate_jsonschema,
    validate_newly_linked_type_active,
)


class Subdoel(models.Model):
    uuid = models.UUIDField(
        primary_key=True,
        editable=False,
        default=uuid.uuid4,
        help_text=_("Unieke resource identifier (UUID4)."),
    )
    doel = models.ForeignKey(
        "plannen.Doel",
        on_delete=models.CASCADE,
        related_name="subdoelen",
        help_text=_(
            "Het doel waartoe dit subdoel behoort. Kan na aanmaken niet meer "
            "gewijzigd worden."
        ),
    )
    subdoeltype = models.ForeignKey(
        "plannen.Subdoeltype",
        on_delete=models.PROTECT,
        related_name="subdoelen",
        help_text=_(
            "Het type van het subdoel. Moet bij aanmaken actief zijn en kan "
            "daarna niet meer gewijzigd worden."
        ),
    )
    naam = models.CharField(
        max_length=255,
        help_text=_("Naam van het subdoel. Uniek binnen het doel."),
    )
    omschrijving = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Omschrijving van het subdoel."),
    )
    status = models.CharField(
        max_length=20,
        choices=Doelstatus.choices,
        default=Doelstatus.GEPLAND,
        help_text=_("Status van het subdoel."),
    )
    startdatum = models.DateField(
        null=True,
        blank=True,
        help_text=_("Datum waarop het subdoel daadwerkelijk is gestart."),
        db_index=True,
    )
    einddatum = models.DateField(
        null=True,
        blank=True,
        help_text=_(
            "Datum waarop het subdoel daadwerkelijk is afgerond. Moet na de "
            "startdatum liggen."
        ),
    )
    beoogde_startdatum = models.DateField(
        null=True,
        blank=True,
        help_text=_("Datum waarop het subdoel gepland is te starten."),
        db_index=True,
    )
    beoogde_einddatum = models.DateField(
        null=True,
        blank=True,
        help_text=_(
            "Datum waarop het subdoel gepland is af te ronden. Moet na de "
            "beoogde startdatum liggen."
        ),
    )
    gewijzigd_op = models.DateTimeField(
        auto_now=True,
        help_text=_("Datum en tijd waarop het subdoel voor het laatst is gewijzigd."),
    )
    notitie_intern = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Notitie voor medewerkers; niet bedoeld voor de inwoner."),
    )
    notitie_extern = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Notitie die met de inwoner gedeeld mag worden."),
    )
    voortgang = models.ForeignKey(
        "plannen.Voortgang",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="subdoelen",
        help_text=_("De voortgang van het subdoel (optioneel)."),
    )
    reden_wijziging = models.CharField(
        max_length=30,
        choices=RedenWijziging.choices,
        default=RedenWijziging.REGISTREREN,
        help_text=_("Reden van de laatste wijziging van het subdoel."),
    )
    toelichting_reden = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Toelichting op de reden van de laatste wijziging."),
    )
    producten = models.JSONField(
        _("producten"),
        default=list,
        blank=True,
        help_text=_("URN's naar de producten die voor dit subdoel zijn ingezet."),
    )

    class Meta:
        verbose_name = _("Subdoel")
        verbose_name_plural = _("Subdoelen")
        ordering = ("-startdatum",)
        constraints = [
            models.UniqueConstraint(
                fields=["doel", "naam"],
                name="uniek_subdoel_naam_per_doel",
                violation_error_message=_(
                    "Dit doel heeft al een subdoel met deze naam."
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
            "subdoeltype",
            _("Het subdoeltype kan niet gewijzigd worden. Maak een nieuw subdoel aan."),
        )
        validate_immutable_field(
            self,
            "doel",
            _("Het doel kan niet gewijzigd worden. Maak een nieuw subdoel aan."),
        )
        validate_jsonschema(
            instance=self.producten,
            label="producten",
            schema=URN_SCHEMA,
        )
        validate_newly_linked_type_active(self, "subdoeltype")
