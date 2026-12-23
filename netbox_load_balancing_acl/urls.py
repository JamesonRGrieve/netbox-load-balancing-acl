# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from django.urls import URLPattern, path
from netbox.views.generic import ObjectChangeLogView, ObjectJournalView

from . import models, views
from .bulk import bulk_for_lists

urlpatterns: list[URLPattern] = [
    path("routing-rules/", views.LBRoutingRuleListView.as_view(), name="lbroutingrule_list"),
    path("routing-rules/add/", views.LBRoutingRuleEditView.as_view(), name="lbroutingrule_add"),
    path(
        "routing-rules/delete/",
        views.LBRoutingRuleBulkDeleteView.as_view(),
        name="lbroutingrule_bulk_delete",
    ),
    path("routing-rules/<int:pk>/", views.LBRoutingRuleView.as_view(), name="lbroutingrule"),
    path(
        "routing-rules/<int:pk>/edit/",
        views.LBRoutingRuleEditView.as_view(),
        name="lbroutingrule_edit",
    ),
    path(
        "routing-rules/<int:pk>/delete/",
        views.LBRoutingRuleDeleteView.as_view(),
        name="lbroutingrule_delete",
    ),
    path(
        "routing-rules/<int:pk>/changelog/",
        ObjectChangeLogView.as_view(),
        name="lbroutingrule_changelog",
        kwargs={"model": models.LBRoutingRule},
    ),
    path(
        "routing-rules/<int:pk>/journal/",
        ObjectJournalView.as_view(),
        name="lbroutingrule_journal",
        kwargs={"model": models.LBRoutingRule},
    ),
    path("acls/", views.LBAclListView.as_view(), name="lbacl_list"),
    path("acls/add/", views.LBAclEditView.as_view(), name="lbacl_add"),
    path("acls/delete/", views.LBAclBulkDeleteView.as_view(), name="lbacl_bulk_delete"),
    path("acls/<int:pk>/", views.LBAclView.as_view(), name="lbacl"),
    path("acls/<int:pk>/edit/", views.LBAclEditView.as_view(), name="lbacl_edit"),
    path("acls/<int:pk>/delete/", views.LBAclDeleteView.as_view(), name="lbacl_delete"),
    path(
        "acls/<int:pk>/changelog/",
        ObjectChangeLogView.as_view(),
        name="lbacl_changelog",
        kwargs={"model": models.LBAcl},
    ),
    path(
        "acls/<int:pk>/journal/",
        ObjectJournalView.as_view(),
        name="lbacl_journal",
        kwargs={"model": models.LBAcl},
    ),
    path("listener-certificates/", views.LBListenerCertificateListView.as_view(), name="lblistenercertificate_list"),
    path("listener-certificates/add/", views.LBListenerCertificateEditView.as_view(), name="lblistenercertificate_add"),
    path(
        "listener-certificates/delete/",
        views.LBListenerCertificateBulkDeleteView.as_view(),
        name="lblistenercertificate_bulk_delete",
    ),
    path("listener-certificates/<int:pk>/", views.LBListenerCertificateView.as_view(), name="lblistenercertificate"),
    path(
        "listener-certificates/<int:pk>/edit/",
        views.LBListenerCertificateEditView.as_view(),
        name="lblistenercertificate_edit",
    ),
    path(
        "listener-certificates/<int:pk>/delete/",
        views.LBListenerCertificateDeleteView.as_view(),
        name="lblistenercertificate_delete",
    ),
    path(
        "listener-certificates/<int:pk>/changelog/",
        ObjectChangeLogView.as_view(),
        name="lblistenercertificate_changelog",
        kwargs={"model": models.LBListenerCertificate},
    ),
    path(
        "listener-certificates/<int:pk>/journal/",
        ObjectJournalView.as_view(),
        name="lblistenercertificate_journal",
        kwargs={"model": models.LBListenerCertificate},
    ),
    path("member-ha/", views.LBMemberHAListView.as_view(), name="lbmemberha_list"),
    path("member-ha/add/", views.LBMemberHAEditView.as_view(), name="lbmemberha_add"),
    path(
        "member-ha/delete/",
        views.LBMemberHABulkDeleteView.as_view(),
        name="lbmemberha_bulk_delete",
    ),
    path("member-ha/<int:pk>/", views.LBMemberHAView.as_view(), name="lbmemberha"),
    path("member-ha/<int:pk>/edit/", views.LBMemberHAEditView.as_view(), name="lbmemberha_edit"),
    path(
        "member-ha/<int:pk>/delete/",
        views.LBMemberHADeleteView.as_view(),
        name="lbmemberha_delete",
    ),
    path(
        "member-ha/<int:pk>/changelog/",
        ObjectChangeLogView.as_view(),
        name="lbmemberha_changelog",
        kwargs={"model": models.LBMemberHA},
    ),
    path(
        "member-ha/<int:pk>/journal/",
        ObjectJournalView.as_view(),
        name="lbmemberha_journal",
        kwargs={"model": models.LBMemberHA},
    ),
    # frontend-tuning
    path("frontend-tuning/", views.LBFrontendTuningListView.as_view(), name="lbfrontendtuning_list"),
    path("frontend-tuning/add/", views.LBFrontendTuningEditView.as_view(), name="lbfrontendtuning_add"),
    path(
        "frontend-tuning/delete/", views.LBFrontendTuningBulkDeleteView.as_view(), name="lbfrontendtuning_bulk_delete"
    ),
    path("frontend-tuning/<int:pk>/", views.LBFrontendTuningView.as_view(), name="lbfrontendtuning"),
    path("frontend-tuning/<int:pk>/edit/", views.LBFrontendTuningEditView.as_view(), name="lbfrontendtuning_edit"),
    path(
        "frontend-tuning/<int:pk>/delete/", views.LBFrontendTuningDeleteView.as_view(), name="lbfrontendtuning_delete"
    ),
    path(
        "frontend-tuning/<int:pk>/changelog/",
        ObjectChangeLogView.as_view(),
        name="lbfrontendtuning_changelog",
        kwargs={"model": models.LBFrontendTuning},
    ),
    path(
        "frontend-tuning/<int:pk>/journal/",
        ObjectJournalView.as_view(),
        name="lbfrontendtuning_journal",
        kwargs={"model": models.LBFrontendTuning},
    ),
    # backend-tuning
    path("backend-tuning/", views.LBBackendTuningListView.as_view(), name="lbbackendtuning_list"),
    path("backend-tuning/add/", views.LBBackendTuningEditView.as_view(), name="lbbackendtuning_add"),
    path("backend-tuning/delete/", views.LBBackendTuningBulkDeleteView.as_view(), name="lbbackendtuning_bulk_delete"),
    path("backend-tuning/<int:pk>/", views.LBBackendTuningView.as_view(), name="lbbackendtuning"),
    path("backend-tuning/<int:pk>/edit/", views.LBBackendTuningEditView.as_view(), name="lbbackendtuning_edit"),
    path("backend-tuning/<int:pk>/delete/", views.LBBackendTuningDeleteView.as_view(), name="lbbackendtuning_delete"),
    path(
        "backend-tuning/<int:pk>/changelog/",
        ObjectChangeLogView.as_view(),
        name="lbbackendtuning_changelog",
        kwargs={"model": models.LBBackendTuning},
    ),
    path(
        "backend-tuning/<int:pk>/journal/",
        ObjectJournalView.as_view(),
        name="lbbackendtuning_journal",
        kwargs={"model": models.LBBackendTuning},
    ),
    # health-check-tuning
    path("health-check-tuning/", views.LBHealthCheckTuningListView.as_view(), name="lbhealthchecktuning_list"),
    path("health-check-tuning/add/", views.LBHealthCheckTuningEditView.as_view(), name="lbhealthchecktuning_add"),
    path(
        "health-check-tuning/delete/",
        views.LBHealthCheckTuningBulkDeleteView.as_view(),
        name="lbhealthchecktuning_bulk_delete",
    ),
    path("health-check-tuning/<int:pk>/", views.LBHealthCheckTuningView.as_view(), name="lbhealthchecktuning"),
    path(
        "health-check-tuning/<int:pk>/edit/",
        views.LBHealthCheckTuningEditView.as_view(),
        name="lbhealthchecktuning_edit",
    ),
    path(
        "health-check-tuning/<int:pk>/delete/",
        views.LBHealthCheckTuningDeleteView.as_view(),
        name="lbhealthchecktuning_delete",
    ),
    path(
        "health-check-tuning/<int:pk>/changelog/",
        ObjectChangeLogView.as_view(),
        name="lbhealthchecktuning_changelog",
        kwargs={"model": models.LBHealthCheckTuning},
    ),
    path(
        "health-check-tuning/<int:pk>/journal/",
        ObjectJournalView.as_view(),
        name="lbhealthchecktuning_journal",
        kwargs={"model": models.LBHealthCheckTuning},
    ),
]
urlpatterns += bulk_for_lists(urlpatterns)
