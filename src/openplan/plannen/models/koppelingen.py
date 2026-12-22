import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from openplan.plannen.models.validators import validate_configuraties_zelfde_domein


class PositietypeConfiguratie(models.Model):
    uuid = models.UUIDField(
        primary_key=True,
        editable=False,
        default=uuid.uuid4,
        help_text=_("Unieke resource identifier (UUID4)."),
    )
    positietype = models.ForeignKey(
        "plannen.PositieType",
        on_delete=models.PROTECT,
        related_name="configuratie_koppelingen",
        help_text=_("Het positietype."),
    )
    configuratie = models.ForeignKey(
        "plannen.Configuratie",
        on_delete=models.CASCADE,
        related_name="positietype_koppelingen",
        help_text=_("De configuratie."),
    )

    class Meta:
        verbose_name = _("Positietype-configuratie koppeling")
        verbose_name_plural = _("Positietype-configuratie koppelingen")
        constraints = [
            models.UniqueConstraint(
                fields=["positietype", "configuratie"],
                name="uniek_positietype_configuratie",
            )
        ]

    def __str__(self):
        return f"Configuratie: {self.configuratie}, Positietype: {self.positietype}"

    def clean(self):
        super().clean()
        if not (self.positietype_id and self.configuratie_id):
            return
        bestaande_domeinen = (
            PositietypeConfiguratie.objects.filter(positietype_id=self.positietype_id)
            .exclude(pk=self.pk)
            .values_list("configuratie__domein_id", flat=True)
        )
        validate_configuraties_zelfde_domein(
            self.positietype, [*bestaande_domeinen, self.configuratie.domein_id]
        )


class DoeltypeConfiguratie(models.Model):
    uuid = models.UUIDField(
        primary_key=True,
        editable=False,
        default=uuid.uuid4,
        help_text=_("Unieke resource identifier (UUID4)."),
    )
    positietype_configuratie = models.ForeignKey(
        PositietypeConfiguratie,
        on_delete=models.CASCADE,
        related_name="doeltype_koppelingen",
        help_text=_("De positietype-configuratie koppeling."),
    )
    doeltype = models.ForeignKey(
        "plannen.DoelType",
        on_delete=models.PROTECT,
        related_name="sjabloon_koppelingen",
        help_text=_("Het doeltype."),
    )

    class Meta:
        verbose_name = _("Doeltype-koppeling")
        verbose_name_plural = _("Doeltype-koppelingen")
        ordering = ["positietype_configuratie"]
        constraints = [
            models.UniqueConstraint(
                fields=["positietype_configuratie", "doeltype"],
                name="uniek_positietypeconfiguratie_doeltype",
            )
        ]

    def __str__(self):
        return f"{self.positietype_configuratie} Doeltype: {self.doeltype}"


class SubdoeltypeConfiguratie(models.Model):
    uuid = models.UUIDField(
        primary_key=True,
        editable=False,
        default=uuid.uuid4,
        help_text=_("Unieke resource identifier (UUID4)."),
    )
    doeltype_configuratie = models.ForeignKey(
        DoeltypeConfiguratie,
        on_delete=models.CASCADE,
        related_name="subdoeltype_koppelingen",
        help_text=_("De doeltype-koppeling."),
    )
    subdoeltype = models.ForeignKey(
        "plannen.SubdoelType",
        on_delete=models.PROTECT,
        related_name="sjabloon_koppelingen",
        help_text=_("Het subdoeltype."),
    )

    class Meta:
        verbose_name = _("Subdoeltype-koppeling")
        verbose_name_plural = _("Subdoeltype-koppelingen")
        ordering = ["doeltype_configuratie"]
        constraints = [
            models.UniqueConstraint(
                fields=["doeltype_configuratie", "subdoeltype"],
                name="uniek_doeltypeconfiguratie_subdoeltype",
            )
        ]

    def __str__(self):
        return f"{self.doeltype_configuratie} Subdoeltype: {self.subdoeltype}"
