# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING

from netbox.views import generic

from . import filtersets, forms, models, tables
from .detail import GenericDetailView

if TYPE_CHECKING:
    from django.db.models import QuerySet


class LBRoutingRuleView(GenericDetailView):
    queryset: QuerySet[models.LBRoutingRule] = models.LBRoutingRule.objects.all()


class LBRoutingRuleListView(generic.ObjectListView):
    queryset: QuerySet[models.LBRoutingRule] = models.LBRoutingRule.objects.all()
    table = tables.LBRoutingRuleTable
    filterset = filtersets.LBRoutingRuleFilterSet
    filterset_form = forms.LBRoutingRuleFilterForm


class LBRoutingRuleEditView(generic.ObjectEditView):
    queryset: QuerySet[models.LBRoutingRule] = models.LBRoutingRule.objects.all()
    form = forms.LBRoutingRuleForm


class LBRoutingRuleDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.LBRoutingRule] = models.LBRoutingRule.objects.all()


class LBRoutingRuleBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.LBRoutingRule] = models.LBRoutingRule.objects.all()
    table = tables.LBRoutingRuleTable


class LBAclView(GenericDetailView):
    queryset: QuerySet[models.LBAcl] = models.LBAcl.objects.all()


class LBAclListView(generic.ObjectListView):
    queryset: QuerySet[models.LBAcl] = models.LBAcl.objects.all()
    table = tables.LBAclTable
    filterset = filtersets.LBAclFilterSet
    filterset_form = forms.LBAclFilterForm


class LBAclEditView(generic.ObjectEditView):
    queryset: QuerySet[models.LBAcl] = models.LBAcl.objects.all()
    form = forms.LBAclForm


class LBAclDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.LBAcl] = models.LBAcl.objects.all()


class LBAclBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.LBAcl] = models.LBAcl.objects.all()
    table = tables.LBAclTable


class LBListenerCertificateView(GenericDetailView):
    queryset: QuerySet[models.LBListenerCertificate] = models.LBListenerCertificate.objects.all()


class LBListenerCertificateListView(generic.ObjectListView):
    queryset: QuerySet[models.LBListenerCertificate] = models.LBListenerCertificate.objects.all()
    table = tables.LBListenerCertificateTable
    filterset = filtersets.LBListenerCertificateFilterSet
    filterset_form = forms.LBListenerCertificateFilterForm


class LBListenerCertificateEditView(generic.ObjectEditView):
    queryset: QuerySet[models.LBListenerCertificate] = models.LBListenerCertificate.objects.all()
    form = forms.LBListenerCertificateForm


class LBListenerCertificateDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.LBListenerCertificate] = models.LBListenerCertificate.objects.all()


class LBListenerCertificateBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.LBListenerCertificate] = models.LBListenerCertificate.objects.all()
    table = tables.LBListenerCertificateTable


class LBMemberHAView(GenericDetailView):
    queryset: QuerySet[models.LBMemberHA] = models.LBMemberHA.objects.all()


class LBMemberHAListView(generic.ObjectListView):
    queryset: QuerySet[models.LBMemberHA] = models.LBMemberHA.objects.all()
    table = tables.LBMemberHATable
    filterset = filtersets.LBMemberHAFilterSet
    filterset_form = forms.LBMemberHAFilterForm


class LBMemberHAEditView(generic.ObjectEditView):
    queryset: QuerySet[models.LBMemberHA] = models.LBMemberHA.objects.all()
    form = forms.LBMemberHAForm


class LBMemberHADeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.LBMemberHA] = models.LBMemberHA.objects.all()


class LBMemberHABulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.LBMemberHA] = models.LBMemberHA.objects.all()
    table = tables.LBMemberHATable
