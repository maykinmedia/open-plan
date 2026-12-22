from django.db import transaction
from django.db.models import Prefetch
from django.utils.translation import gettext_lazy as _

import structlog
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from openplan.plannen.models import (
    Configuratie,
    DoeltypeConfiguratie,
    PositietypeConfiguratie,
    SubdoelType,
)
from openplan.utils.mixins import ProtectedDestroyMixin

from ..filtersets.configuratie import ConfiguratieFilter
from ..serializers.configuratie import ConfiguratieSerializer, SjabloonSerializer

logger = structlog.stdlib.get_logger(__name__)


@extend_schema(tags=["Configuratie"])
@extend_schema_view(
    list=extend_schema(
        summary="Alle configuraties opvragen.",
        description="Deze lijst kan gefilterd worden met query-string parameters.",
    ),
    retrieve=extend_schema(
        summary="Een specifieke configuratie opvragen.",
        description="Een specifieke configuratie opvragen via UUID.",
    ),
    create=extend_schema(
        summary="Nieuwe configuratie aanmaken.",
        description="Voeg een nieuwe configuratie toe aan het systeem.",
    ),
    update=extend_schema(
        summary="Configuratie volledig bijwerken.",
        description="Werk alle gegevens van een configuratie bij.",
    ),
    partial_update=extend_schema(
        summary="Configuratie gedeeltelijk bijwerken.",
        description="Werk enkele gegevens van een configuratie bij.",
    ),
    destroy=extend_schema(
        summary="Configuratie verwijderen.",
        description=(
            "Verwijder een specifieke configuratie, inclusief de inrichting "
            "(welke doeltypen en subdoeltypen bij welke positietypen horen). "
            "De positietypen, doeltypen en subdoeltypen zelf blijven bestaan."
        ),
    ),
)
class ConfiguratieViewSet(ProtectedDestroyMixin, viewsets.ModelViewSet):
    queryset = Configuratie.objects.select_related("domein").order_by("naam")
    serializer_class = ConfiguratieSerializer
    filterset_class = ConfiguratieFilter
    lookup_field = "uuid"
    permission_classes = (IsAuthenticated,)

    @transaction.atomic
    def perform_create(self, serializer):
        super().perform_create(serializer)
        configuratie = serializer.instance
        logger.info(
            "configuratie_created",
            uuid=str(configuratie.uuid),
        )

    @transaction.atomic
    def perform_update(self, serializer):
        super().perform_update(serializer)
        configuratie = serializer.instance
        logger.info(
            "configuratie_updated",
            uuid=str(configuratie.uuid),
        )

    @transaction.atomic
    def perform_destroy(self, instance):
        super().perform_destroy(instance)
        logger.info(
            "configuratie_deleted",
            uuid=str(instance.uuid),
        )

    @extend_schema(
        summary="Positietypen van een configuratie opvragen.",
        description=(
            "Alle positietypen in deze configuratie, elk met hun doeltypen en "
            "subdoeltypen. Alleen lezen: welke doeltypen en subdoeltypen bij "
            "welk positietype horen, wordt ingericht in de beheeromgeving (admin)."
        ),
        responses=SjabloonSerializer(many=True),
    )
    @action(
        detail=True,
        methods=["get"],
        url_path="positietypen",
        filterset_class=None,
    )
    def positietypen(self, request, uuid=None):
        configuratie = self.get_object()
        return Response(SjabloonSerializer(_sjablonen(configuratie), many=True).data)

    @extend_schema(
        summary="Eén positietype in een configuratie opvragen.",
        description="Het positietype met zijn doeltypen en subdoeltypen.",
        parameters=[
            OpenApiParameter(
                "positietype_uuid",
                OpenApiTypes.UUID,
                OpenApiParameter.PATH,
                description=_("UUID van het positietype."),
            )
        ],
        responses=SjabloonSerializer,
    )
    @action(
        detail=True,
        methods=["get"],
        url_path=r"positietypen/(?P<positietype_uuid>[^/.]+)",
    )
    def positietype(self, request, uuid=None, positietype_uuid=None):
        configuratie = self.get_object()
        sjabloon = get_object_or_404(
            _sjablonen(configuratie), positietype__uuid=positietype_uuid
        )
        return Response(SjabloonSerializer(sjabloon).data)


def _sjablonen(configuratie):
    """De sjablonen van een configuratie, met doeltypen en subdoeltypen, gesorteerd."""
    return (
        PositietypeConfiguratie.objects.filter(configuratie=configuratie)
        .select_related("positietype")
        .prefetch_related(
            Prefetch(
                "doeltype_koppelingen",
                queryset=DoeltypeConfiguratie.objects.select_related(
                    "doeltype"
                ).order_by("doeltype__naam"),
            ),
            Prefetch(
                "doeltype_koppelingen__subdoeltypen",
                queryset=SubdoelType.objects.order_by("naam"),
            ),
        )
        .order_by("positietype__naam")
    )
