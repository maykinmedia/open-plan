from django.utils.translation import gettext_lazy as _

from rest_framework import serializers
from vng_api_common.serializers import URNField


class URNSerializer(serializers.Serializer):
    urn = URNField(
        required=True,
        help_text=_("URN naar de gerelateerde resource."),
    )
