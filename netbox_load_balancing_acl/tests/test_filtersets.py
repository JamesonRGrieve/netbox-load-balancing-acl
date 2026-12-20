# SPDX-License-Identifier: AGPL-3.0-or-later
"""FilterSet tests against a real DB (no mocks): listener / target-pool scoping + choice filters.
LBMemberHA additionally covers the pool filter, which traverses the assignment's generic FK."""

from __future__ import annotations

from django.contrib.contenttypes.models import ContentType
from django.db.models import QuerySet
from django.test import TestCase
from ipam.models import IPAddress
from netbox_load_balancing.models import (
    LBService,
    Listener,
    Member,
    MemberAssignment,
    Pool,
)
from netbox_pki.choices import CATypeChoices
from netbox_pki.models import PkiCertificateAuthority
from netbox_services.orm import manager

from netbox_load_balancing_acl.choices import LBRoutingMatchTypeChoices, LBRoutingPathScopeChoices
from netbox_load_balancing_acl.filtersets import (
    LBFrontendTuningFilterSet,
    LBMemberHAFilterSet,
    LBRoutingRuleFilterSet,
)
from netbox_load_balancing_acl.models import LBFrontendTuning, LBMemberHA, LBRoutingRule


def _listener(name: str) -> Listener:
    service = manager(LBService).create(name=f"svc-{name}", reference=f"ref-{name}")
    return manager(Listener).create(name=name, service=service, port=443)


def _assignment(pool: Pool, name: str, address: str) -> MemberAssignment:
    ip = manager(IPAddress).create(address=address)
    member = manager(Member).create(name=name, reference=f"ref-{name}", ip_address=ip)
    return manager(MemberAssignment).create(
        assigned_object_type=manager(ContentType).get_for_model(pool),
        assigned_object_id=pool.pk,
        member=member,
    )


class LBRoutingRuleFilterSetTest(TestCase):
    queryset: QuerySet[LBRoutingRule] = manager(LBRoutingRule).all()
    p1: Pool
    p2: Pool

    l1: Listener
    l2: Listener

    @classmethod
    def setUpTestData(cls) -> None:
        cls.l1 = _listener("fe1")
        cls.l2 = _listener("fe2")
        cls.p1 = manager(Pool).create(name="pool1")
        cls.p2 = manager(Pool).create(name="pool2")
        manager(LBRoutingRule).create(
            listener=cls.l1,
            match_type=LBRoutingMatchTypeChoices.HOST,
            pattern="erp.zephyrex.ca",
            target_pool=cls.p1,
            order=10,
        )
        manager(LBRoutingRule).create(
            listener=cls.l1,
            match_type=LBRoutingMatchTypeChoices.SNI,
            pattern="secure.zephyrex.ca",
            target_pool=cls.p2,
            order=20,
        )
        manager(LBRoutingRule).create(
            listener=cls.l2,
            match_type=LBRoutingMatchTypeChoices.PATH_PREFIX,
            pattern="/api",
            target_pool=cls.p1,
            order=10,
        )

    def test_listener_id(self) -> None:
        self.assertEqual(LBRoutingRuleFilterSet({"listener_id": [self.l1.pk]}, self.queryset).qs.count(), 2)

    def test_target_pool_id(self) -> None:
        self.assertEqual(LBRoutingRuleFilterSet({"target_pool_id": [self.p1.pk]}, self.queryset).qs.count(), 2)

    def test_match_type(self) -> None:
        self.assertEqual(
            LBRoutingRuleFilterSet({"match_type": [LBRoutingMatchTypeChoices.SNI]}, self.queryset).qs.count(),
            1,
        )

    def test_search_pattern_and_listener(self) -> None:
        self.assertEqual(LBRoutingRuleFilterSet({"q": "zephyrex"}, self.queryset).qs.count(), 2)
        self.assertEqual(LBRoutingRuleFilterSet({"q": "fe2"}, self.queryset).qs.count(), 1)

    def test_path_scope(self) -> None:
        manager(LBRoutingRule).create(
            listener=self.l2,
            action_type="http-request_set-path",
            match_type=LBRoutingMatchTypeChoices.HOST,
            pattern="git.org.example",
            set_path="/Org%[path]",
            path_scope=LBRoutingPathScopeChoices.ALL,
            exclude_paths=["/Org"],
            order=30,
        )
        qs = LBRoutingRuleFilterSet({"path_scope": [LBRoutingPathScopeChoices.ALL]}, self.queryset).qs
        self.assertEqual(list(qs.values_list("pattern", flat=True)), ["git.org.example"])
        self.assertEqual(
            LBRoutingRuleFilterSet({"path_scope": [LBRoutingPathScopeChoices.ROOT]}, self.queryset).qs.count(), 3
        )


class LBMemberHAFilterSetTest(TestCase):
    queryset: QuerySet[LBMemberHA] = manager(LBMemberHA).all()
    tolley: Pool
    parker: Pool

    tolley_mirror: MemberAssignment

    @classmethod
    def setUpTestData(cls) -> None:
        cls.tolley = manager(Pool).create(name="wp_tolley_pool")
        cls.parker = manager(Pool).create(name="wp_parker_pool")
        tolley_primary = _assignment(cls.tolley, "tolley-wordpress", "203.0.113.6/25")
        cls.tolley_mirror = _assignment(cls.tolley, "tolley-mirror", "198.18.0.6/24")
        parker_mirror = _assignment(cls.parker, "parker-mirror", "198.18.0.19/24")

        manager(LBMemberHA).create(assignment=tolley_primary, backup=False)
        manager(LBMemberHA).create(assignment=cls.tolley_mirror, backup=True, description="house mirror")
        manager(LBMemberHA).create(assignment=parker_mirror, backup=True)

    def test_pool_id(self) -> None:
        self.assertEqual(LBMemberHAFilterSet({"pool_id": [self.tolley.pk]}, self.queryset).qs.count(), 2)
        self.assertEqual(LBMemberHAFilterSet({"pool_id": [self.parker.pk]}, self.queryset).qs.count(), 1)

    def test_member_id(self) -> None:
        self.assertEqual(
            LBMemberHAFilterSet({"member_id": [self.tolley_mirror.member.pk]}, self.queryset).qs.count(),
            1,
        )

    def test_backup(self) -> None:
        self.assertEqual(LBMemberHAFilterSet({"backup": True}, self.queryset).qs.count(), 2)
        self.assertEqual(LBMemberHAFilterSet({"backup": False}, self.queryset).qs.count(), 1)

    def test_search_member_name_and_description(self) -> None:
        self.assertEqual(LBMemberHAFilterSet({"q": "parker"}, self.queryset).qs.count(), 1)
        self.assertEqual(LBMemberHAFilterSet({"q": "house mirror"}, self.queryset).qs.count(), 1)


class LBFrontendTuningFilterSetTest(TestCase):
    queryset: QuerySet[LBFrontendTuning] = manager(LBFrontendTuning).all()
    failover: PkiCertificateAuthority
    receiver: LBFrontendTuning

    @classmethod
    def setUpTestData(cls) -> None:
        cls.failover = manager(PkiCertificateAuthority).create(
            name="omg-edge-failover CA 2026", ca_type=CATypeChoices.SELF_SIGNED, trust_refid="0e2133fa11ca0"
        )
        # Listeners get their tuning row on creation (signals.py).
        cls.receiver = _listener("https").tuning
        cls.receiver.client_auth_cas.add(cls.failover)
        _listener("http")

    def test_client_auth_ca_id(self) -> None:
        qs = LBFrontendTuningFilterSet({"client_auth_ca_id": [self.failover.pk]}, self.queryset).qs
        self.assertEqual(list(qs), [self.receiver])

    def test_client_auth_verify(self) -> None:
        self.receiver.client_auth_verify = "optional"
        self.receiver.save()
        qs = LBFrontendTuningFilterSet({"client_auth_verify": "optional"}, self.queryset).qs
        self.assertEqual(list(qs), [self.receiver])

    def test_client_cert_exempt_host(self) -> None:
        self.receiver.client_cert_exempt_hosts = ["canary.example.com"]
        self.receiver.save()
        fs = LBFrontendTuningFilterSet
        self.assertEqual(list(fs({"client_cert_exempt_host": "canary.example.com"}, self.queryset).qs), [self.receiver])
        self.assertEqual(list(fs({"client_cert_exempt_host": "CANARY.example.com"}, self.queryset).qs), [self.receiver])
        self.assertFalse(fs({"client_cert_exempt_host": "other.example.com"}, self.queryset).qs.exists())
        self.assertEqual(fs({"client_cert_exempt_host": ""}, self.queryset).qs.count(), 2)
