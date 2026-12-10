from django.urls import include, path

from drf_spectacular.views import (
    SpectacularRedocView,
)
from vng_api_common import routers

from ...utils.views import SpectacularJSONAPIView, SpectacularYAMLAPIView
from .schema import custom_settings
from .viewsets.configuratie import ConfiguratieViewSet
from .viewsets.doel import DoelViewSet
from .viewsets.doeltype import DoelTypeViewSet
from .viewsets.domein import DomeinViewSet
from .viewsets.evaluatie import EvaluatieViewSet
from .viewsets.evaluatietype import EvaluatietypeViewSet
from .viewsets.plan import PlanViewSet
from .viewsets.positie import PositieViewSet
from .viewsets.positietype import PositietypeViewSet
from .viewsets.subdoel import SubdoelViewSet
from .viewsets.subdoeltype import SubdoelTypeViewSet
from .viewsets.subject import SubjectViewSet
from .viewsets.voortgang import VoortgangViewSet

app_name = "plannen"

router = routers.DefaultRouter()

router.register("evaluatie", EvaluatieViewSet)
router.register("evaluatietype", EvaluatietypeViewSet)
router.register("plan", PlanViewSet)
router.register("doel", DoelViewSet)
router.register("doeltype", DoelTypeViewSet)
router.register("subject", SubjectViewSet)
router.register("domein", DomeinViewSet)
router.register("configuratie", ConfiguratieViewSet)
router.register("positie", PositieViewSet)
router.register("positietype", PositietypeViewSet)
router.register("subdoel", SubdoelViewSet)
router.register("subdoeltype", SubdoelTypeViewSet)
router.register("voortgang", VoortgangViewSet)

urlpatterns = [
    path("", include(router.urls)),
    path("", router.APIRootView.as_view(), name="root"),
    path(
        "openapi.json",
        SpectacularJSONAPIView.as_view(
            urlconf="openplan.plannen.api.urls",
            custom_settings=custom_settings,
        ),
        name="schema-json-plannen",
    ),
    path(
        "openapi.yaml",
        SpectacularYAMLAPIView.as_view(
            urlconf="openplan.plannen.api.urls",
            custom_settings=custom_settings,
        ),
        name="schema-yaml-plannen",
    ),
    path(
        "schema/",
        SpectacularRedocView.as_view(
            url_name="plannen:schema-yaml-plannen",
        ),
        name="schema-redoc-plannen",
    ),
]
