import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from openplan.plannen.enums.status import Typestatus


class Evaluatietype(models.Model):
    uuid = models.UUIDField(
        primary_key=True,
        editable=False,
        default=uuid.uuid4,
        help_text=_("Unieke resource identifier (UUID4)."),
    )
    configuraties = models.ManyToManyField(
        "plannen.Configuratie",
        blank=True,
        related_name="evaluatietypen",
        help_text=_("De configuraties waarin dit evaluatietype gebruikt kan worden."),
    )
    naam = models.CharField(
        max_length=255,
        unique=True,
        help_text=_(
            "Unieke naam van het evaluatietype, bijvoorbeeld 'Tussenevaluatie'."
        ),
    )
    omschrijving = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Omschrijving van het evaluatietype."),
    )
    status = models.CharField(
        max_length=20,
        choices=Typestatus.choices,
        default=Typestatus.ACTIEF,
        help_text=_(
            "Status van het evaluatietype. Alleen een actief evaluatietype kan "
            "aan een nieuwe evaluatie gekoppeld worden; bestaande evaluaties "
            "houden hun evaluatietype."
        ),
    )
    toelichting_inwoner = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Uitleg over dit evaluatietype, bedoeld voor de inwoner."),
    )
    toelichting_medewerker = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Uitleg over dit evaluatietype, bedoeld voor de medewerker."),
    )

    class Meta:
        verbose_name = _("Evaluatietype")
        verbose_name_plural = _("Evaluatietypen")

    def __str__(self):
        return self.naam
