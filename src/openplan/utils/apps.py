from django.apps import AppConfig

from rest_framework.serializers import ModelSerializer
from vng_api_common.fields import URNField
from vng_api_common.serializers import URNField as URNSerializerField


class UtilsConfig(AppConfig):
    name = "openplan.utils"

    def ready(self):
        field_mapping = ModelSerializer.serializer_field_mapping
        field_mapping[URNField] = URNSerializerField
