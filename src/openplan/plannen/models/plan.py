import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from vng_api_common.fields import URNField

from ..enums.status import Planstatus
from ..schemas import URN_SCHEMA
from .validators import validate_dates, validate_jsonschema


class Plan(models.Model):
    uuid = models.UUIDField(
        primary_key=True,
        editable=False,
        default=uuid.uuid4,
        help_text=_("Unieke resource identifier (UUID4)."),
    )
    naam = models.CharField(
        max_length=255,
        unique=True,
        help_text=_("Naam van het plan."),
    )
    omschrijving = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Omschrijving van het plan."),
    )
    status = models.CharField(
        max_length=20,
        choices=Planstatus.choices,
        default=Planstatus.CONCEPT,
        help_text=_("Status van het plan."),
    )
    startdatum = models.DateField(
        null=True,
        blank=True,
        help_text=_("Datum waarop het plan daadwerkelijk is gestart."),
        db_index=True,
    )
    einddatum = models.DateField(
        null=True,
        blank=True,
        help_text=_(
            "Datum waarop het plan daadwerkelijk is afgerond. Moet na de "
            "startdatum liggen."
        ),
    )
    beoogde_startdatum = models.DateField(
        null=True,
        blank=True,
        help_text=_("Datum waarop het plan gepland is te starten."),
        db_index=True,
    )
    beoogde_einddatum = models.DateField(
        null=True,
        blank=True,
        help_text=_(
            "Datum waarop het plan gepland is af te ronden. Moet na de beoogde "
            "startdatum liggen."
        ),
    )
    gewijzigd_op = models.DateTimeField(
        auto_now=True,
        help_text=_("Datum en tijd waarop het plan voor het laatst is gewijzigd."),
    )
    reden_wijziging = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Reden van de laatste wijziging van het plan."),
    )
    toelichting_reden = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Toelichting op de reden van de laatste wijziging."),
    )
    tsaverwijzing = URNField(
        help_text=_(
            "URN-verwijzing naar het dossier van de ZAAK in een taakspecifieke "
            "applicatie (TSA)."
        ),
        blank=True,
    )
    zaken = models.JSONField(
        _("zaken"),
        default=list,
        blank=True,
        help_text=_("URN's naar de bijbehorende zaken in het zaaksysteem."),
    )
    contactmomenten = models.JSONField(
        _("contactmomenten"),
        default=list,
        blank=True,
        help_text=_("URN's naar de bijbehorende contactmomenten in Open Klant."),
    )
    eigenaar = URNField(
        help_text=_(
            "URN naar de medewerker die eigenaar is van het plan, in het HR-systeem."
        ),
        blank=True,
    )

    class Meta:
        verbose_name = _("Plan")
        verbose_name_plural = _("Plannen")
        ordering = ("-startdatum",)

    def __str__(self):
        return self.naam

    def clean(self):
        super().clean()
        validate_dates(self.startdatum, self.einddatum)
        validate_dates(self.beoogde_startdatum, self.beoogde_einddatum)

        validate_jsonschema(
            instance=self.zaken,
            label="zaken",
            schema=URN_SCHEMA,
        )
        validate_jsonschema(
            instance=self.contactmomenten,
            label="contactmomenten",
            schema=URN_SCHEMA,
        )
