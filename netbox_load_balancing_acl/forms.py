# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from django import forms
from netbox.forms import NetBoxModelFilterSetForm, NetBoxModelForm
from netbox_load_balancing.models import Listener, Member, MemberAssignment, Pool
from netbox_pki.models import PkiCertificate
from netbox_services.orm import all_of
from utilities.forms.fields import (
    DynamicModelChoiceField,
    DynamicModelMultipleChoiceField,
    TagFilterField,
)
from utilities.forms.rendering import FieldSet

from .choices import LBRoutingActionTypeChoices, LBRoutingMatchTypeChoices
from .models import LBAcl, LBListenerCertificate, LBMemberHA, LBRoutingRule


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
