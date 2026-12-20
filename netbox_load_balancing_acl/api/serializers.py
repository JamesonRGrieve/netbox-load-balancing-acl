# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import Any

from netbox.api.fields import SerializedPKRelatedField
from netbox.api.serializers import NetBoxModelSerializer
from netbox_load_balancing.api.serializers import (
    HealthMonitorSerializer,
    ListenerSerializer,
    MemberAssignmentSerializer,
    PoolSerializer,
)
from netbox_pki.api.serializers import PkiCertificateAuthoritySerializer, PkiCertificateSerializer
from netbox_pki.models import PkiCertificateAuthority
from rest_framework import serializers

from ..models import (
    LBAcl,
    LBBackendTuning,
    LBFrontendTuning,
    LBHealthCheckTuning,
    LBListenerCertificate,
    LBMemberHA,
    LBRoutingRule,
)


class LBAclSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_load_balancing_acl-api:lbacl-detail")
    listener: ListenerSerializer = ListenerSerializer(nested=True)

    class Meta:
        model = LBAcl
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "listener",
            "order",
            "name",
            "match_type",
            "pattern",
            "case_sensitive",
            "negate",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "listener", "order", "name")


class LBRoutingRuleSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_load_balancing_acl-api:lbroutingrule-detail"
    )
    listener: ListenerSerializer = ListenerSerializer(nested=True)
    target_pool: PoolSerializer = PoolSerializer(nested=True, required=False, allow_null=True)

    class Meta:
        model = LBRoutingRule
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "listener",
            "order",
            "action_type",
            "acl_name",
            "match_type",
            "pattern",
            "case_sensitive",
            "negate",
            "target_pool",
            "header_name",
            "header_value",
            "redirect_rule",
            "set_path",
            "path_scope",
            "exclude_paths",
            "return_status",
            "return_content_type",
            "return_body",
            "match_path",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "listener", "order", "action_type")


class LBListenerCertificateSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_load_balancing_acl-api:lblistenercertificate-detail"
    )
    listener: ListenerSerializer = ListenerSerializer(nested=True)
    certificate: PkiCertificateSerializer = PkiCertificateSerializer(nested=True, required=False, allow_null=True)

    class Meta:
        model = LBListenerCertificate
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "listener",
            "order",
            "ssl_certificate",
            "certificate",
            "description",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "listener", "order", "ssl_certificate")


class LBMemberHASerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_load_balancing_acl-api:lbmemberha-detail"
    )
    # The nested assignment carries both sides of the server line (member + assigned_object),
    # so no separate member/pool fields are needed to join this row to a backend.
    assignment: MemberAssignmentSerializer = MemberAssignmentSerializer(nested=True)

    class Meta:
        model = LBMemberHA
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "assignment",
            "backup",
            "ssl_client_cert",
            "ssl_verify",
            "member_port",
            "description",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "assignment", "backup")


class LBHealthCheckTuningSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_load_balancing_acl-api:lbhealthchecktuning-detail"
    )
    monitor: HealthMonitorSerializer = HealthMonitorSerializer(nested=True)

    class Meta:
        model = LBHealthCheckTuning
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "monitor",
            "fall",
            "rise",
            "fast_interval",
            "down_interval",
            "http_method",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "monitor", "fall", "rise")


class LBBackendTuningSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_load_balancing_acl-api:lbbackendtuning-detail"
    )
    pool: PoolSerializer = PoolSerializer(nested=True)

    class Meta:
        model = LBBackendTuning
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "pool",
            "retries",
            "redispatch",
            "retry_on",
            "log_health_checks",
            "http_check_path",
            "http_check_method",
            "custom_options",
            "fallback_nocheck",
            "timeout_server",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "pool", "retries")


class LBFrontendTuningSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(
        view_name="plugins-api:netbox_load_balancing_acl-api:lbfrontendtuning-detail"
    )
    listener: ListenerSerializer = ListenerSerializer(nested=True)
    client_auth_cas: Any = SerializedPKRelatedField(
        queryset=PkiCertificateAuthority.objects.all(),
        serializer=PkiCertificateAuthoritySerializer,
        nested=True,
        required=False,
        many=True,
    )

    class Meta:
        model = LBFrontendTuning
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "listener",
            "custom_options",
            "client_auth_cas",
            "timeout_client",
            "client_cert_exempt_hosts",
            "client_auth_verify",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "listener")
