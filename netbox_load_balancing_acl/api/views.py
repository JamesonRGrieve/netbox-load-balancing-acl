# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING

from netbox.api.viewsets import NetBoxModelViewSet

from .. import filtersets
from ..models import (
    LBAcl,
    LBBackendTuning,
    LBFrontendTuning,
    LBHealthCheckTuning,
    LBListenerCertificate,
    LBMemberHA,
    LBRoutingRule,
)
from .serializers import (
    LBAclSerializer,
    LBBackendTuningSerializer,
    LBFrontendTuningSerializer,
    LBHealthCheckTuningSerializer,
    LBListenerCertificateSerializer,
    LBMemberHASerializer,
    LBRoutingRuleSerializer,
)

if TYPE_CHECKING:
    from django.db.models import QuerySet
    from rest_framework.serializers import BaseSerializer


class LBRoutingRuleViewSet(NetBoxModelViewSet):
    queryset: QuerySet[LBRoutingRule] = LBRoutingRule.objects.prefetch_related("listener", "target_pool", "tags")
    serializer_class: type[BaseSerializer] | None = LBRoutingRuleSerializer
    filterset_class = filtersets.LBRoutingRuleFilterSet


class LBAclViewSet(NetBoxModelViewSet):
    queryset: QuerySet[LBAcl] = LBAcl.objects.prefetch_related("listener", "tags")
    serializer_class: type[BaseSerializer] | None = LBAclSerializer
    filterset_class = filtersets.LBAclFilterSet


class LBListenerCertificateViewSet(NetBoxModelViewSet):
    queryset: QuerySet[LBListenerCertificate] = LBListenerCertificate.objects.prefetch_related("listener", "tags")
    serializer_class: type[BaseSerializer] | None = LBListenerCertificateSerializer
    filterset_class = filtersets.LBListenerCertificateFilterSet


class LBMemberHAViewSet(NetBoxModelViewSet):
    queryset: QuerySet[LBMemberHA] = LBMemberHA.objects.prefetch_related(
        "assignment__member", "assignment__assigned_object_type", "tags"
    )
    serializer_class: type[BaseSerializer] | None = LBMemberHASerializer
    filterset_class = filtersets.LBMemberHAFilterSet


class LBHealthCheckTuningViewSet(NetBoxModelViewSet):
    queryset: QuerySet[LBHealthCheckTuning] = LBHealthCheckTuning.objects.prefetch_related("monitor", "tags")
    serializer_class: type[BaseSerializer] | None = LBHealthCheckTuningSerializer
    filterset_class = filtersets.LBHealthCheckTuningFilterSet


class LBBackendTuningViewSet(NetBoxModelViewSet):
    queryset: QuerySet[LBBackendTuning] = LBBackendTuning.objects.prefetch_related("pool", "tags")
    serializer_class: type[BaseSerializer] | None = LBBackendTuningSerializer
    filterset_class = filtersets.LBBackendTuningFilterSet


class LBFrontendTuningViewSet(NetBoxModelViewSet):
    queryset: QuerySet[LBFrontendTuning] = LBFrontendTuning.objects.prefetch_related(
        "listener", "client_auth_cas", "tags"
    )
    serializer_class: type[BaseSerializer] | None = LBFrontendTuningSerializer
    filterset_class = filtersets.LBFrontendTuningFilterSet
