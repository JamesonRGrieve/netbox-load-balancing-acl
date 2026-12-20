# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from django import forms
from netbox.forms import NetBoxModelFilterSetForm, NetBoxModelForm
from netbox_load_balancing.models import HealthMonitor, Listener, Member, MemberAssignment, Pool
from netbox_pki.models import PkiCertificate, PkiCertificateAuthority
from netbox_services.orm import all_of
from utilities.forms.fields import (
    DynamicModelChoiceField,
    DynamicModelMultipleChoiceField,
    TagFilterField,
)
from utilities.forms.rendering import FieldSet

from .choices import LBClientAuthVerifyChoices, LBRoutingActionTypeChoices, LBRoutingMatchTypeChoices
from .models import (
    LBAcl,
    LBBackendTuning,
    LBFrontendTuning,
    LBHealthCheckTuning,
    LBListenerCertificate,
    LBMemberHA,
    LBRoutingRule,
)


class LBRoutingRuleForm(NetBoxModelForm):
    listener: DynamicModelChoiceField = DynamicModelChoiceField(queryset=all_of(Listener))
    # Optional: only a use_backend action targets a pool.
    target_pool: DynamicModelChoiceField = DynamicModelChoiceField(queryset=all_of(Pool), required=False)

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("listener", "order", "action_type", name="Action"),
        FieldSet("acl_name", "match_type", "pattern", "case_sensitive", "negate", name="Match (use_backend)"),
        FieldSet("target_pool", name="Backend (use_backend)"),
        FieldSet("header_name", "header_value", name="Header (set-header)"),
        FieldSet("redirect_rule", name="Redirect"),
        FieldSet("set_path", "path_scope", "exclude_paths", name="Rewrite (set-path)"),
        FieldSet(
            "match_path", "return_status", "return_content_type", "return_body", name="Answer (http-request return)"
        ),
    )

    class Meta:
        model = LBRoutingRule
        fields: tuple[str, ...] = (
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
        )


class LBRoutingRuleFilterForm(NetBoxModelFilterSetForm):
    model = LBRoutingRule
    listener_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=all_of(Listener), required=False, label="Listener"
    )
    target_pool_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=all_of(Pool), required=False, label="Target pool"
    )
    action_type: forms.MultipleChoiceField = forms.MultipleChoiceField(
        choices=LBRoutingActionTypeChoices, required=False
    )
    match_type: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=LBRoutingMatchTypeChoices, required=False)
    negate: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(LBRoutingRule)


class LBAclForm(NetBoxModelForm):
    listener: DynamicModelChoiceField = DynamicModelChoiceField(queryset=all_of(Listener))

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("listener", "order", name="ACL"),
        FieldSet("name", "match_type", "pattern", "case_sensitive", "negate", name="Match"),
    )

    class Meta:
        model = LBAcl
        fields: tuple[str, ...] = (
            "listener",
            "order",
            "name",
            "match_type",
            "pattern",
            "case_sensitive",
            "negate",
            "tags",
        )


class LBAclFilterForm(NetBoxModelFilterSetForm):
    model = LBAcl
    listener_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=all_of(Listener), required=False, label="Listener"
    )
    match_type: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=LBRoutingMatchTypeChoices, required=False)
    negate: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(LBAcl)


class LBListenerCertificateForm(NetBoxModelForm):
    listener: DynamicModelChoiceField = DynamicModelChoiceField(queryset=all_of(Listener))
    certificate: DynamicModelChoiceField = DynamicModelChoiceField(queryset=all_of(PkiCertificate), required=False)

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("listener", "order", name="Binding"),
        FieldSet("ssl_certificate", "certificate", "description", name="Certificate"),
    )

    class Meta:
        model = LBListenerCertificate
        fields: tuple[str, ...] = ("listener", "order", "ssl_certificate", "certificate", "description", "tags")


class LBListenerCertificateFilterForm(NetBoxModelFilterSetForm):
    model = LBListenerCertificate
    listener_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=all_of(Listener), required=False, label="Listener"
    )
    certificate_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=all_of(PkiCertificate), required=False, label="Certificate"
    )
    tag: TagFilterField = TagFilterField(LBListenerCertificate)


class LBMemberHAForm(NetBoxModelForm):
    # MemberAssignment.Meta upstream declares no ordering, so its list endpoint raises
    # QuerySetNotOrdered as soon as it is paginated — which is exactly what the dynamic select
    # does. Requesting an explicit ordering makes the picker work without patching the base plugin.
    assignment: DynamicModelChoiceField = DynamicModelChoiceField(
        queryset=all_of(MemberAssignment),
        query_params={"ordering": "id"},
        label="Member assignment",
    )

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("assignment", "backup", "description", name="HA role"),
        FieldSet("ssl_client_cert", "ssl_verify", "member_port", name="Backend mTLS (authenticated origin)"),
    )

    class Meta:
        model = LBMemberHA
        fields: tuple[str, ...] = (
            "assignment",
            "backup",
            "ssl_client_cert",
            "ssl_verify",
            "member_port",
            "description",
            "tags",
        )


class LBMemberHAFilterForm(NetBoxModelFilterSetForm):
    model = LBMemberHA
    pool_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=all_of(Pool), required=False, label="Pool"
    )
    member_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=all_of(Member), required=False, label="Member"
    )
    backup: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(LBMemberHA)


class LBFrontendTuningForm(NetBoxModelForm):
    listener: DynamicModelChoiceField = DynamicModelChoiceField(queryset=all_of(Listener))
    client_auth_cas: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=all_of(PkiCertificateAuthority), required=False, label="Client-auth CAs"
    )

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("listener", "timeout_client", name="Frontend"),
        FieldSet(
            "client_auth_verify", "client_auth_cas", "client_cert_exempt_hosts", name="Client certificates (mTLS)"
        ),
        FieldSet("custom_options", name="Pass-through"),
    )

    class Meta:
        model = LBFrontendTuning
        fields: tuple[str, ...] = (
            "listener",
            "timeout_client",
            "client_auth_verify",
            "client_auth_cas",
            "client_cert_exempt_hosts",
            "custom_options",
            "tags",
        )


class LBFrontendTuningFilterForm(NetBoxModelFilterSetForm):
    model = LBFrontendTuning
    listener_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=all_of(Listener), required=False, label="Listener"
    )
    client_auth_ca_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=all_of(PkiCertificateAuthority), required=False, label="Client-auth CA"
    )
    client_auth_verify: forms.MultipleChoiceField = forms.MultipleChoiceField(
        choices=LBClientAuthVerifyChoices, required=False
    )
    client_cert_exempt_host: forms.CharField = forms.CharField(required=False, label="Client-certificate exempt host")
    tag: TagFilterField = TagFilterField(LBFrontendTuning)


class LBBackendTuningForm(NetBoxModelForm):
    pool: DynamicModelChoiceField = DynamicModelChoiceField(queryset=all_of(Pool))

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("pool", "timeout_server", name="Backend"),
        FieldSet("retries", "redispatch", "retry_on", name="Retries"),
        FieldSet("http_check_method", "http_check_path", "log_health_checks", "fallback_nocheck", name="Health checks"),
        FieldSet("custom_options", name="Pass-through"),
    )

    class Meta:
        model = LBBackendTuning
        fields: tuple[str, ...] = (
            "pool",
            "retries",
            "redispatch",
            "retry_on",
            "log_health_checks",
            "http_check_path",
            "http_check_method",
            "fallback_nocheck",
            "timeout_server",
            "custom_options",
            "tags",
        )


class LBBackendTuningFilterForm(NetBoxModelFilterSetForm):
    model = LBBackendTuning
    pool_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=all_of(Pool), required=False, label="Pool"
    )
    redispatch: forms.NullBooleanField = forms.NullBooleanField(required=False)
    log_health_checks: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(LBBackendTuning)


class LBHealthCheckTuningForm(NetBoxModelForm):
    monitor: DynamicModelChoiceField = DynamicModelChoiceField(queryset=all_of(HealthMonitor), label="Health monitor")

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("monitor", "http_method", name="Health monitor"),
        FieldSet("fall", "rise", "fast_interval", "down_interval", name="Timing"),
    )

    class Meta:
        model = LBHealthCheckTuning
        fields: tuple[str, ...] = ("monitor", "fall", "rise", "fast_interval", "down_interval", "http_method", "tags")


class LBHealthCheckTuningFilterForm(NetBoxModelFilterSetForm):
    model = LBHealthCheckTuning
    monitor_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=all_of(HealthMonitor), required=False, label="Health monitor"
    )
    tag: TagFilterField = TagFilterField(LBHealthCheckTuning)
