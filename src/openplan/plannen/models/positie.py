import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from ..enums.status import RedenWijziging
from .validators import (
    bepaal_domein_id,
    nummer_validatie,
    validate_een_positie_per_domein,
    validate_immutable_field,
    validate_newly_linked_type_active,
)


class Positie(models.Model):
    uuid = models.UUIDField(
        primary_key=True,
        editable=False,
        default=uuid.uuid4,
        help_text=_("Unieke resource identifier (UUID4)."),
    )
    subject = models.ForeignKey(
        "plannen.Subject",
        on_delete=models.CASCADE,
        related_name="posities",
        help_text=_(
            "Het subject waartoe de positie behoort. Kan na aanmaken niet meer "
            "gewijzigd worden."
        ),
    )
    positietype = models.ForeignKey(
        "plannen.PositieType",
        on_delete=models.PROTECT,
        related_name="posities",
        help_text=_(
            "Het type van de positie. Moet actief zijn op het moment van koppelen "
            "en mag alleen gewijzigd worden naar een positietype in hetzelfde domein."
        ),
    )
    domein = models.ForeignKey(
        "plannen.Domein",
        on_delete=models.PROTECT,
        related_name="+",
        editable=False,
        help_text=_(
            "Het domein van de positie. Volgt uit het positietype bij aanmaken en "
            "verandert daarna niet."
        ),
    )
    algoritme = models.CharField(
        max_length=20,
        blank=True,
        validators=[nummer_validatie],
        help_text=_("Algoritme van de positie."),
    )
    naam = models.CharField(
        max_length=255,
        help_text=_("Naam van de positie. Uniek binnen het subject."),
    )
    omschrijving = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Omschrijving van de positie."),
    )
    gewijzigd_op = models.DateTimeField(
        auto_now=True,
        help_text=_("Datum en tijd waarop de positie voor het laatst is gewijzigd."),
    )
    reden_wijziging = models.CharField(
        max_length=30,
        choices=RedenWijziging.choices,
        default=RedenWijziging.REGISTREREN,
        help_text=_("Reden van de laatste wijziging van de positie."),
    )
    toelichting_reden = models.TextField(
        blank=True,
        max_length=1000,
        help_text=_("Toelichting op de reden van de laatste wijziging."),
    )

    class Meta:
        verbose_name = _("Positie")
        verbose_name_plural = _("Posities")
        constraints = [
            models.UniqueConstraint(
                fields=["subject", "naam"],
                name="uniek_positie_naam_per_subject",
                violation_error_message=_(
                    "Dit subject heeft al een positie met deze naam."
                ),
            ),
            models.UniqueConstraint(
                fields=["subject", "domein"],
                name="max_een_positie_per_subject_per_domein",
                violation_error_message=_(
                    "Dit subject heeft al een positie in dit domein."
                ),
            ),
        ]

    def __str__(self):
        return self.naam

    def clean(self):
        super().clean()

        validate_immutable_field(
            self,
            "subject",
            _("Het subject kan niet worden gewijzigd. Maak een nieuwe positie aan."),
        )

        if not self.positietype_id or self.positietype_id == (
            Positie.objects.filter(pk=self.pk)
            .values_list("positietype_id", flat=True)
            .first()
        ):
            return

        self.domein_id = bepaal_domein_id(
            self.positietype,
            huidig_domein_id=None if self._state.adding else self.domein_id,
        )

        validate_een_positie_per_domein(self.subject_id, self.domein_id, self.pk)
        validate_newly_linked_type_active(self, "positietype")
