import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from ..enums.status import Typestatus
from ..schemas import URN_SCHEMA
from .validators import validate_jsonschema


class SubdoelType(models.Model):
    uuid = models.UUIDField(
        primary_key=True,
        editable=False,
        default=uuid.uuid4,
        help_text=_("Unieke resource identifier (UUID4)."),
    )
    configuraties = models.ManyToManyField(
        "plannen.DoeltypeConfiguratie",
        through="plannen.SubdoeltypeConfiguratie",
        blank=True,
        related_name="subdoeltypen",
        help_text=_(
            "De doeltypen, per positietype en configuratie, waarbij dit "
            "subdoeltype gekozen kan worden. Wordt ingericht in de "
            "beheeromgeving (admin)."
        ),
    )
    naam = models.CharField(
        max_length=255,
        unique=True,
        help_text=_("Unieke naam van het subdoeltype, bijvoorbeeld 'CV maken'."),
    )
    omschrijving = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Omschrijving van het subdoeltype."),
    )
    status = models.CharField(
        max_length=20,
        choices=Typestatus.choices,
        default=Typestatus.ACTIEF,
        help_text=_(
            "Status van het subdoeltype. Alleen een actief subdoeltype kan aan "
            "een nieuw subdoel gekoppeld worden; bestaande subdoelen houden hun "
            "subdoeltype."
        ),
    )
    gewenst_resultaat = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_(
            "Het resultaat dat met een subdoel van dit type bereikt moet worden."
        ),
    )
    toelichting_inwoner = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Uitleg over dit subdoeltype, bedoeld voor de inwoner."),
    )
    toelichting_medewerker = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Uitleg over dit subdoeltype, bedoeld voor de medewerker."),
    )
    facetten = models.JSONField(
        _("facetten"),
        default=list,
        blank=True,
        help_text=_("URN's naar de facetten die bij dit subdoeltype horen."),
    )

    class Meta:
        verbose_name = _("Subdoeltype")
        verbose_name_plural = _("Subdoeltypen")

    def __str__(self):
        return self.naam

    def clean(self):
        super().clean()

        validate_jsonschema(
            instance=self.facetten,
            label="facetten",
            schema=URN_SCHEMA,
        )
