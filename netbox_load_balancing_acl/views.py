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


class LBFrontendTuningView(GenericDetailView):
    queryset: QuerySet[models.LBFrontendTuning] = models.LBFrontendTuning.objects.all()


class LBFrontendTuningListView(generic.ObjectListView):
    queryset: QuerySet[models.LBFrontendTuning] = models.LBFrontendTuning.objects.all()
    table = tables.LBFrontendTuningTable
    filterset = filtersets.LBFrontendTuningFilterSet
    filterset_form = forms.LBFrontendTuningFilterForm


class LBFrontendTuningEditView(generic.ObjectEditView):
    queryset: QuerySet[models.LBFrontendTuning] = models.LBFrontendTuning.objects.all()
    form = forms.LBFrontendTuningForm


class LBFrontendTuningDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.LBFrontendTuning] = models.LBFrontendTuning.objects.all()


class LBFrontendTuningBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.LBFrontendTuning] = models.LBFrontendTuning.objects.all()
    table = tables.LBFrontendTuningTable


class LBBackendTuningView(GenericDetailView):
    queryset: QuerySet[models.LBBackendTuning] = models.LBBackendTuning.objects.all()


class LBBackendTuningListView(generic.ObjectListView):
    queryset: QuerySet[models.LBBackendTuning] = models.LBBackendTuning.objects.all()
    table = tables.LBBackendTuningTable
    filterset = filtersets.LBBackendTuningFilterSet
    filterset_form = forms.LBBackendTuningFilterForm


class LBBackendTuningEditView(generic.ObjectEditView):
    queryset: QuerySet[models.LBBackendTuning] = models.LBBackendTuning.objects.all()
    form = forms.LBBackendTuningForm


class LBBackendTuningDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.LBBackendTuning] = models.LBBackendTuning.objects.all()


class LBBackendTuningBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.LBBackendTuning] = models.LBBackendTuning.objects.all()
    table = tables.LBBackendTuningTable


class LBHealthCheckTuningView(GenericDetailView):
    queryset: QuerySet[models.LBHealthCheckTuning] = models.LBHealthCheckTuning.objects.all()


class LBHealthCheckTuningListView(generic.ObjectListView):
    queryset: QuerySet[models.LBHealthCheckTuning] = models.LBHealthCheckTuning.objects.all()
    table = tables.LBHealthCheckTuningTable
    filterset = filtersets.LBHealthCheckTuningFilterSet
    filterset_form = forms.LBHealthCheckTuningFilterForm


class LBHealthCheckTuningEditView(generic.ObjectEditView):
    queryset: QuerySet[models.LBHealthCheckTuning] = models.LBHealthCheckTuning.objects.all()
    form = forms.LBHealthCheckTuningForm


class LBHealthCheckTuningDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.LBHealthCheckTuning] = models.LBHealthCheckTuning.objects.all()


class LBHealthCheckTuningBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.LBHealthCheckTuning] = models.LBHealthCheckTuning.objects.all()
    table = tables.LBHealthCheckTuningTable
