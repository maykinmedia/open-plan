import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from openplan.plannen.enums.status import Typestatus

from .validators import validate_immutable_field


class Configuratie(models.Model):
    uuid = models.UUIDField(
        primary_key=True,
        editable=False,
        default=uuid.uuid4,
        help_text=_("Unieke resource identifier (UUID4)."),
    )
    domein = models.ForeignKey(
        "plannen.Domein",
        on_delete=models.CASCADE,
        related_name="configuraties",
        help_text=_(
            "Het domein waarvoor deze configuratie geldt, bijvoorbeeld Werk of "
            "Inkomen. Kan niet meer gewijzigd worden zodra er positietypen aan "
            "de configuratie gekoppeld zijn."
        ),
    )
    naam = models.CharField(
        max_length=255,
        unique=True,
        help_text=_("Unieke naam van de configuratie, bijvoorbeeld 'Werk 2026'."),
    )
    omschrijving = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_(
            "Toelichting op de configuratie, bijvoorbeeld waarvoor deze versie geldt."
        ),
    )
    status = models.CharField(
        max_length=20,
        choices=Typestatus.choices,
        default=Typestatus.ACTIEF,
        help_text=_("Status van de configuratie."),
    )

    class Meta:
        verbose_name = _("Configuratie")
        verbose_name_plural = _("Configuraties")

    def __str__(self):
        return self.naam

    def clean(self):
        super().clean()

        self._controleer_domein_ongewijzigd()

    def _controleer_domein_ongewijzigd(self):
        if self._state.adding or not self.positietypen.exists():
            return
        validate_immutable_field(
            self,
            "domein",
            _(
                "Het domein kan niet gewijzigd worden, deze configuratie is "
                "gekoppeld aan een positietypen."
            ),
        )
