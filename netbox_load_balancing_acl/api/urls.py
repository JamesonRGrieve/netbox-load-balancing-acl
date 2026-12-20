# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from netbox.api.routers import NetBoxRouter

from . import views

app_name = "netbox_load_balancing_acl"

router: NetBoxRouter = NetBoxRouter()
router.register("routing-rules", views.LBRoutingRuleViewSet)
router.register("acls", views.LBAclViewSet)
router.register("listener-certificates", views.LBListenerCertificateViewSet)
router.register("member-ha", views.LBMemberHAViewSet)
router.register("health-check-tuning", views.LBHealthCheckTuningViewSet)
router.register("backend-tuning", views.LBBackendTuningViewSet)
router.register("frontend-tuning", views.LBFrontendTuningViewSet)

urlpatterns = router.urls
