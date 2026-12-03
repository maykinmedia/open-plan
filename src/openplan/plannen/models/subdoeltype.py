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
        help_text=_("Doeltype-koppelingen waarbinnen dit subdoeltype valt."),
    )
    naam = models.CharField(
        max_length=255,
        unique=True,
        help_text=_("Naam van het subdoeltype."),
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
        help_text=_("Status van het subdoeltype."),
    )
    gewenst_resultaat = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Gewenst resultaat van het subdoeltype."),
    )
    toelichting_inwoner = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Toelichting inwoner van het subdoeltype."),
    )
    toelichting_medewerker = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Toelichting medewerker van het subdoeltype."),
    )
    facetten = models.JSONField(
        _("facetten"),
        default=list,
        blank=True,
        help_text=_("Lijst met URN's naar facetten."),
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
