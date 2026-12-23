import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from ..enums.status import Typestatus
from .validators import validate_positie_type_not_self


class PositieType(models.Model):
    uuid = models.UUIDField(
        primary_key=True,
        editable=False,
        default=uuid.uuid4,
        help_text=_("Unieke resource identifier (UUID4)."),
    )
    configuraties = models.ManyToManyField(
        "plannen.Configuratie",
        through="plannen.PositietypeConfiguratie",
        blank=True,
        related_name="positietypen",
        help_text=_(
            "De configuraties waarin dit positietype zit. Alle configuraties "
            "moeten bij hetzelfde domein horen. Wordt ingericht in de "
            "beheeromgeving (admin)."
        ),
    )
    naam = models.CharField(
        max_length=255,
        unique=True,
        help_text=_("Unieke naam van het positietype, bijvoorbeeld 'Werkzoekend'."),
    )
    omschrijving = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Omschrijving van het positietype."),
    )
    status = models.CharField(
        max_length=20,
        choices=Typestatus.choices,
        default=Typestatus.ACTIEF,
        help_text=_(
            "Status van het positietype. Alleen een actief positietype kan aan "
            "een positie gekoppeld worden; bestaande posities houden hun "
            "positietype."
        ),
    )
    startpositie = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Beschrijving van de situatie van de inwoner aan het begin."),
    )
    eindpositie = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Beschrijving van de situatie die de inwoner wil bereiken."),
    )
    toelichting_inwoner = models.TextField(
        blank=True,
        help_text=_("Uitleg over dit positietype, bedoeld voor de inwoner."),
    )
    toelichting_medewerker = models.TextField(
        blank=True,
        help_text=_("Uitleg over dit positietype, bedoeld voor de medewerker."),
    )
    doelpositie = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        help_text=_(
            "Het positietype dat met de uitvoering van het plan bereikt moet "
            "worden (optioneel)."
        ),
    )

    class Meta:
        verbose_name = _("Positietype")
        verbose_name_plural = _("Positietypen")

    def __str__(self):
        return self.naam

    def clean(self):
        super().clean()

        validate_positie_type_not_self(self)
