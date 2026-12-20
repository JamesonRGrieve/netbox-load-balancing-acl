# SPDX-License-Identifier: AGPL-3.0-or-later
"""The ``q`` search of each FilterSet that has no other filter test, against a real DB (no mocks)."""

from django.test import TestCase
from netbox_load_balancing.models import HealthMonitor
from netbox_services.orm import manager

from netbox_load_balancing_acl.choices import LBRoutingMatchTypeChoices
from netbox_load_balancing_acl.filtersets import (
    LBAclFilterSet,
    LBBackendTuningFilterSet,
    LBFrontendTuningFilterSet,
    LBHealthCheckTuningFilterSet,
    LBListenerCertificateFilterSet,
)
from netbox_load_balancing_acl.models import (
    LBAcl,
    LBBackendTuning,
    LBFrontendTuning,
    LBHealthCheckTuning,
    LBListenerCertificate,
)

from .test_models import make_listener, make_pool


class LBAclSearchTest(TestCase):
    def test_search_matches_name_pattern_and_listener(self) -> None:
        fe = make_listener("acl-fe")
        other = make_listener("other-fe")
        a = manager(LBAcl).create(
            listener=fe, order=0, name="acl_mail", match_type=LBRoutingMatchTypeChoices.HOST, pattern="mail.example.com"
        )
        b = manager(LBAcl).create(
            listener=other,
            order=0,
            name="acl_web",
            match_type=LBRoutingMatchTypeChoices.HOST,
            pattern="www.example.com",
        )
        qs = manager(LBAcl).all()
        self.assertEqual(list(LBAclFilterSet({"q": "acl_mail"}, qs).qs), [a])
        self.assertEqual(list(LBAclFilterSet({"q": "www.example"}, qs).qs), [b])
        self.assertEqual(list(LBAclFilterSet({"q": "acl-fe"}, qs).qs), [a])


class LBListenerCertificateSearchTest(TestCase):
    def test_search_matches_refid_description_and_listener(self) -> None:
        fe = make_listener("cert-fe")
        other = make_listener("cert-other")
        a = manager(LBListenerCertificate).create(listener=fe, order=0, ssl_certificate="6aa9d1f6", description="wild")
        b = manager(LBListenerCertificate).create(listener=other, order=0, ssl_certificate="77bb02e1")
        qs = manager(LBListenerCertificate).all()
        self.assertEqual(list(LBListenerCertificateFilterSet({"q": "6aa9"}, qs).qs), [a])
        self.assertEqual(list(LBListenerCertificateFilterSet({"q": "wild"}, qs).qs), [a])
        self.assertEqual(list(LBListenerCertificateFilterSet({"q": "cert-other"}, qs).qs), [b])


class LBTuningSearchTest(TestCase):
    def test_health_check_tuning_search_matches_monitor_name(self) -> None:
        one = manager(LBHealthCheckTuning).create(monitor=manager(HealthMonitor).create(name="hc-alpha"))
        manager(LBHealthCheckTuning).create(monitor=manager(HealthMonitor).create(name="hc-beta"))
        qs = manager(LBHealthCheckTuning).all()
        self.assertEqual(list(LBHealthCheckTuningFilterSet({"q": "alpha"}, qs).qs), [one])

    def test_backend_tuning_search_matches_pool_name(self) -> None:
        # Every pool gets its tuning row on creation (signals.py).
        one = make_pool("pool-alpha").tuning
        make_pool("pool-beta")
        qs = manager(LBBackendTuning).all()
        self.assertEqual(list(LBBackendTuningFilterSet({"q": "alpha"}, qs).qs), [one])

    def test_frontend_tuning_search_matches_listener_name(self) -> None:
        one = make_listener("fe-alpha").tuning
        make_listener("fe-beta")
        qs = manager(LBFrontendTuning).all()
        self.assertEqual(list(LBFrontendTuningFilterSet({"q": "alpha"}, qs).qs), [one])
