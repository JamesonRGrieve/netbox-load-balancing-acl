# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from collections.abc import Iterable

import django_filters
from django.db.models import Model, Q, QuerySet
from netbox.filtersets import NetBoxModelFilterSet
from netbox_load_balancing.models import HealthMonitor, Listener, Member, MemberAssignment, Pool
from netbox_pki.models import PkiCertificate, PkiCertificateAuthority
from netbox_services.orm import all_of

from .choices import LBRoutingActionTypeChoices, LBRoutingMatchTypeChoices, LBRoutingPathScopeChoices
from .models import (
    LBAcl,
    LBBackendTuning,
    LBFrontendTuning,
    LBHealthCheckTuning,
    LBListenerCertificate,
    LBMemberHA,
    LBRoutingRule,
)


# Explicit FK filters: django-filter does NOT derive `<fk>_id` from a bare FK in Meta.fields,
# so a bare `listener`/`target_pool` would be silently ignored. NetBox convention is `<fk>_id`.
class LBRoutingRuleFilterSet(NetBoxModelFilterSet):
    listener_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="listener", queryset=all_of(Listener), label="Listener (ID)"
    )
    target_pool_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="target_pool", queryset=all_of(Pool), label="Target pool (ID)"
    )
    action_type: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=LBRoutingActionTypeChoices
    )
    match_type: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=LBRoutingMatchTypeChoices
    )
    path_scope: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=LBRoutingPathScopeChoices
    )

    class Meta:
        model = LBRoutingRule
        fields: tuple[str, ...] = ("id", "order", "negate", "case_sensitive", "acl_name")

    def search(self, queryset: QuerySet[LBRoutingRule], name: str, value: str) -> QuerySet[LBRoutingRule]:
        return queryset.filter(
            Q(pattern__icontains=value)
            | Q(listener__name__icontains=value)
            | Q(acl_name__icontains=value)
            | Q(header_name__icontains=value)
        )


class LBAclFilterSet(NetBoxModelFilterSet):
    listener_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="listener", queryset=all_of(Listener), label="Listener (ID)"
    )
    match_type: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=LBRoutingMatchTypeChoices
    )

    class Meta:
        model = LBAcl
        fields: tuple[str, ...] = ("id", "order", "name", "negate", "case_sensitive")

    def search(self, queryset: QuerySet[LBAcl], name: str, value: str) -> QuerySet[LBAcl]:
        return queryset.filter(
            Q(name__icontains=value) | Q(pattern__icontains=value) | Q(listener__name__icontains=value)
        )


class LBListenerCertificateFilterSet(NetBoxModelFilterSet):
    listener_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="listener", queryset=all_of(Listener), label="Listener (ID)"
    )
    certificate_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="certificate", queryset=all_of(PkiCertificate), label="Certificate (ID)"
    )

    class Meta:
        model = LBListenerCertificate
        fields: tuple[str, ...] = ("id", "order", "ssl_certificate")

    def search(
        self, queryset: QuerySet[LBListenerCertificate], name: str, value: str
    ) -> QuerySet[LBListenerCertificate]:
        return queryset.filter(
            Q(ssl_certificate__icontains=value) | Q(description__icontains=value) | Q(listener__name__icontains=value)
        )


class LBMemberHAFilterSet(NetBoxModelFilterSet):
    assignment_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="assignment",
        queryset=all_of(MemberAssignment),
        label="Member assignment (ID)",
    )
    member_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="assignment__member", queryset=all_of(Member), label="Member (ID)"
    )
    # The pool is the generic target of the assignment, so it needs an explicit traversal of
    # (assigned_object_type, assigned_object_id) rather than a plain FK filter.
    pool_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        queryset=all_of(Pool), method="filter_pool", label="Pool (ID)"
    )

    class Meta:
        model = LBMemberHA
        fields: tuple[str, ...] = ("id", "backup")

    def filter_pool(self, queryset: QuerySet[LBMemberHA], name: str, value: Iterable[Model]) -> QuerySet[LBMemberHA]:
        if not value:
            return queryset
        return queryset.filter(
            assignment__assigned_object_type__app_label="netbox_load_balancing",
            assignment__assigned_object_type__model="pool",
            assignment__assigned_object_id__in=[pool.pk for pool in value],
        )

    def search(self, queryset: QuerySet[LBMemberHA], name: str, value: str) -> QuerySet[LBMemberHA]:
        return queryset.filter(Q(assignment__member__name__icontains=value) | Q(description__icontains=value))


class LBHealthCheckTuningFilterSet(NetBoxModelFilterSet):
    monitor_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="monitor", queryset=all_of(HealthMonitor), label="Health monitor (ID)"
    )

    class Meta:
        model = LBHealthCheckTuning
        fields: tuple[str, ...] = ("id", "fall", "rise", "http_method")

    def search(self, queryset: QuerySet[LBHealthCheckTuning], name: str, value: str) -> QuerySet[LBHealthCheckTuning]:
        return queryset.filter(Q(monitor__name__icontains=value))


class LBBackendTuningFilterSet(NetBoxModelFilterSet):
    pool_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="pool", queryset=all_of(Pool), label="Pool (ID)"
    )

    class Meta:
        model = LBBackendTuning
        fields: tuple[str, ...] = ("id", "retries", "redispatch", "log_health_checks")

    def search(self, queryset: QuerySet[LBBackendTuning], name: str, value: str) -> QuerySet[LBBackendTuning]:
        return queryset.filter(Q(pool__name__icontains=value))


class LBFrontendTuningFilterSet(NetBoxModelFilterSet):
    listener_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="listener", queryset=all_of(Listener), label="Listener (ID)"
    )
    client_auth_ca_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="client_auth_cas", queryset=all_of(PkiCertificateAuthority), label="Client-auth CA (ID)"
    )
    client_cert_exempt_host: django_filters.CharFilter = django_filters.CharFilter(
        method="filter_exempt_host", label="Client-certificate exempt host"
    )

    class Meta:
        model = LBFrontendTuning
        fields: tuple[str, ...] = ("id", "client_auth_verify")

    def filter_exempt_host(
        self, queryset: QuerySet[LBFrontendTuning], name: str, value: str
    ) -> QuerySet[LBFrontendTuning]:
        return queryset.filter(client_cert_exempt_hosts__contains=[value.lower()]) if value else queryset

    def search(self, queryset: QuerySet[LBFrontendTuning], name: str, value: str) -> QuerySet[LBFrontendTuning]:
        return queryset.filter(Q(listener__name__icontains=value))
