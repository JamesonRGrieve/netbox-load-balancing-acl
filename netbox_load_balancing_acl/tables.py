# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import django_tables2 as tables
from netbox.tables import NetBoxTable, columns

from .models import (
    LBAcl,
    LBBackendTuning,
    LBFrontendTuning,
    LBHealthCheckTuning,
    LBListenerCertificate,
    LBMemberHA,
    LBRoutingRule,
)

if TYPE_CHECKING:
    from django.db.models import Model

# An empty list shows the table's dash, like a missing value.
NO_ITEMS = (None, "", list[str]())


class LBRoutingRuleTable(NetBoxTable):
    listener: tables.Column = tables.Column(linkify=True)
    target_pool: tables.Column = tables.Column(linkify=True)
    action_type: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    match_type: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    path_scope: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_load_balancing_acl:lbroutingrule_list")
    exclude_paths: columns.ArrayColumn = columns.ArrayColumn(empty_values=NO_ITEMS)

    class Meta(NetBoxTable.Meta):
        model: type[Model] = LBRoutingRule
        fields: Sequence[str] = (
            "pk",
            "id",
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
            "match_path",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = (
            "id",
            "listener",
            "order",
            "action_type",
            "match_type",
            "pattern",
            "target_pool",
        )


class LBAclTable(NetBoxTable):
    listener: tables.Column = tables.Column(linkify=True)
    name: tables.Column = tables.Column(linkify=True)
    match_type: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_load_balancing_acl:lbacl_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = LBAcl
        fields: Sequence[str] = (
            "pk",
            "id",
            "listener",
            "order",
            "name",
            "match_type",
            "pattern",
            "case_sensitive",
            "negate",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("listener", "order", "name", "match_type", "pattern", "negate")


class LBListenerCertificateTable(NetBoxTable):
    listener: tables.Column = tables.Column(linkify=True)
    ssl_certificate: tables.Column = tables.Column(linkify=True)
    certificate: tables.Column = tables.Column(linkify=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_load_balancing_acl:lblistenercertificate_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = LBListenerCertificate
        fields: Sequence[str] = (
            "pk",
            "id",
            "listener",
            "order",
            "ssl_certificate",
            "certificate",
            "description",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("listener", "order", "ssl_certificate", "description")


class LBMemberHATable(NetBoxTable):
    assignment: tables.Column = tables.Column(linkify=True)
    pool: tables.Column = tables.Column(accessor="assignment__assigned_object", linkify=True, orderable=False)
    member: tables.Column = tables.Column(accessor="assignment__member", linkify=True, orderable=False)
    backup: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_load_balancing_acl:lbmemberha_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = LBMemberHA
        fields: Sequence[str] = (
            "pk",
            "id",
            "assignment",
            "pool",
            "member",
            "backup",
            "description",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("id", "pool", "member", "backup", "description")


class LBFrontendTuningTable(NetBoxTable):
    listener: tables.Column = tables.Column(linkify=True)
    client_auth_verify: columns.ChoiceFieldColumn = columns.ChoiceFieldColumn()
    client_cert_exempt_hosts: columns.ArrayColumn = columns.ArrayColumn(empty_values=NO_ITEMS)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_load_balancing_acl:lbfrontendtuning_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = LBFrontendTuning
        fields: Sequence[str] = (
            "pk",
            "id",
            "listener",
            "timeout_client",
            "client_auth_verify",
            "client_cert_exempt_hosts",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = (
            "id",
            "listener",
            "timeout_client",
            "client_auth_verify",
            "client_cert_exempt_hosts",
        )


class LBBackendTuningTable(NetBoxTable):
    pool: tables.Column = tables.Column(linkify=True)
    redispatch: columns.BooleanColumn = columns.BooleanColumn()
    log_health_checks: columns.BooleanColumn = columns.BooleanColumn()
    fallback_nocheck: columns.BooleanColumn = columns.BooleanColumn()
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_load_balancing_acl:lbbackendtuning_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = LBBackendTuning
        fields: Sequence[str] = (
            "pk",
            "id",
            "pool",
            "retries",
            "redispatch",
            "retry_on",
            "log_health_checks",
            "http_check_path",
            "http_check_method",
            "fallback_nocheck",
            "timeout_server",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("id", "pool", "retries", "redispatch", "timeout_server", "fallback_nocheck")


class LBHealthCheckTuningTable(NetBoxTable):
    monitor: tables.Column = tables.Column(linkify=True)
    tags: columns.TagColumn = columns.TagColumn(url_name="plugins:netbox_load_balancing_acl:lbhealthchecktuning_list")

    class Meta(NetBoxTable.Meta):
        model: type[Model] = LBHealthCheckTuning
        fields: Sequence[str] = (
            "pk",
            "id",
            "monitor",
            "fall",
            "rise",
            "fast_interval",
            "down_interval",
            "http_method",
            "tags",
            "created",
            "last_updated",
        )
        default_columns: Sequence[str] = ("id", "monitor", "fall", "rise", "fast_interval", "down_interval")
