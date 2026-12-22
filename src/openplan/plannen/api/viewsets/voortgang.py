from django.db import transaction

import structlog
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from openplan.plannen.models.voortgang import Voortgang

from ..serializers.voortgang import VoortgangSerializer

logger = structlog.stdlib.get_logger(__name__)


@extend_schema(tags=["Voortgang"])
@extend_schema_view(
    list=extend_schema(
        summary="Alle voortgangen opvragen.",
        description="Deze lijst kan gefilterd worden met query-string parameters.",
    ),
    retrieve=extend_schema(
        summary="Een specifieke voortgang opvragen.",
        description="Een specifiek voortgang opvragen via UUID.",
    ),
    create=extend_schema(
        summary="Nieuwe voortgang aanmaken.",
        description="Voeg een nieuwe voortgang toe aan het systeem.",
    ),
    update=extend_schema(
        summary="Voortgang volledig bijwerken.",
        description="Werk alle gegevens van een voortgang bij.",
    ),
    partial_update=extend_schema(
        summary="Voortgang gedeeltelijk bijwerken.",
        description="Werk enkele gegevens van een voortgang bij.",
    ),
    destroy=extend_schema(
        summary="Voortgang verwijderen.",
        description="Verwijder een specifiek voortgang.",
    ),
)
class VoortgangViewSet(viewsets.ModelViewSet):
    queryset = Voortgang.objects.all()
    serializer_class = VoortgangSerializer
    lookup_field = "uuid"
    permission_classes = (IsAuthenticated,)

    @transaction.atomic
    def perform_create(self, serializer):
        super().perform_create(serializer)
        voortgang = serializer.instance
        logger.info(
            "voortgang_created",
            uuid=str(voortgang.uuid),
        )

    @transaction.atomic
    def perform_update(self, serializer):
        super().perform_update(serializer)
        voortgang = serializer.instance
        logger.info(
            "voortgang_updated",
            uuid=str(voortgang.uuid),
        )

    @transaction.atomic
    def perform_destroy(self, instance):
        super().perform_destroy(instance)
        logger.info(
            "voortgang_deleted",
            uuid=str(instance.uuid),
        )
