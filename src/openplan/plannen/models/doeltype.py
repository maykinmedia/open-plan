import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from ..enums.status import Typestatus


class DoelType(models.Model):
    uuid = models.UUIDField(
        primary_key=True,
        editable=False,
        default=uuid.uuid4,
        help_text=_("Unieke resource identifier (UUID4)."),
    )
    configuraties = models.ManyToManyField(
        "plannen.PositietypeConfiguratie",
        through="plannen.DoeltypeConfiguratie",
        blank=True,
        related_name="doeltypen",
        help_text=_(
            "De positietypen, per configuratie, waarbij dit doeltype gekozen "
            "kan worden. Wordt ingericht in de beheeromgeving (admin)."
        ),
    )
    naam = models.CharField(
        max_length=255,
        unique=True,
        help_text=_("Unieke naam van het doeltype, bijvoorbeeld 'Werk vinden'."),
    )
    omschrijving = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Omschrijving van het doeltype."),
    )
    status = models.CharField(
        max_length=20,
        choices=Typestatus.choices,
        default=Typestatus.ACTIEF,
        help_text=_(
            "Status van het doeltype. Alleen een actief doeltype kan aan een "
            "nieuw doel gekoppeld worden, bestaande doelen houden hun doeltype."
        ),
    )
    gewenst_resultaat = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Het resultaat dat met een doel van dit type bereikt moet worden."),
    )
    toelichting_inwoner = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Uitleg over dit doeltype, bedoeld voor de inwoner."),
    )
    toelichting_medewerker = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Uitleg over dit doeltype, bedoeld voor de medewerker."),
    )

    class Meta:
        verbose_name = _("Doeltype")
        verbose_name_plural = _("Doeltypen")

    def __str__(self):
        return self.naam
