# SPDX-License-Identifier: AGPL-3.0-or-later
"""REST API CRUD tests against a real DB + real API client (no mocks).

Composes the explicit CRUD mixins (not the GraphQL-inclusive APIViewTestCase) since the plugin
ships no GraphQL type yet. Each created rule needs a fresh listener so the (listener, order)
uniqueness constraint never trips inside the create batch; pools are real Pool rows."""

from __future__ import annotations

import unittest
from typing import TYPE_CHECKING, Any, ClassVar

from django.contrib.contenttypes.models import ContentType
from ipam.models import IPAddress
from netbox_load_balancing.models import (
    LBService,
    Listener,
    Member,
    MemberAssignment,
    Pool,
)
from netbox_pki.models import PkiCertificateAuthority
from utilities.testing import APIViewTestCases

from netbox_load_balancing_acl.models import LBAcl, LBFrontendTuning, LBMemberHA, LBRoutingRule

if TYPE_CHECKING:
    from django.db.models import Model


def _listener(name: str) -> Listener:
    service = LBService.objects.create(name=f"svc-{name}", reference=f"ref-{name}")
    return Listener.objects.create(name=name, service=service, port=443)


def _assignment(pool: Pool, name: str, address: str) -> MemberAssignment:
    ip = IPAddress.objects.create(address=address)
    member = Member.objects.create(name=name, reference=f"ref-{name}", ip_address=ip)
    return MemberAssignment.objects.create(
        assigned_object_type=ContentType.objects.get_for_model(pool),
        assigned_object_id=pool.pk,
        member=member,
    )


class _CRUD(
    APIViewTestCases.GetObjectViewTestCase,
    APIViewTestCases.ListObjectsViewTestCase,
    APIViewTestCases.CreateObjectViewTestCase,
    APIViewTestCases.UpdateObjectViewTestCase,
    APIViewTestCases.DeleteObjectViewTestCase,
):
    # Plugin API views register under `plugins-api:<app_label>-api`; without this the test
    # base reverses `<app_label>-api:…` → NoReverseMatch. See utilities/testing/api.py.
    view_namespace: ClassVar[str] = "plugins-api:netbox_load_balancing_acl"

    @classmethod
    def setUpClass(cls) -> None:
        # The loader also collects this abstract base; skip it (it has no model).
        if cls is _CRUD:
            raise unittest.SkipTest("abstract API test base")
        super().setUpClass()


class LBRoutingRuleSetPathAPITest(_CRUD):
    """A root-scope set-path row made before 0015 (an OMG stub) must read back unchanged apart from the two new
    keys at their defaults; an all-scope row round-trips both fields."""

    create_data: ClassVar[list[dict[str, Any]]]

    # Its own query-count key: it lists the same model as another API test with other rows (NetBox 4.7).
    query_count_model_label: ClassVar[str] = "lbroutingrule-setpath"
    model: type[Model] = LBRoutingRule
    brief_fields: ClassVar[Any] = ["action_type", "display", "id", "listener", "order", "url"]
    bulk_update_data: ClassVar[Any] = {"set_path": "/moved"}

    @classmethod
    def setUpTestData(cls) -> None:
        existing = [_listener(f"sp{i}") for i in range(3)]
        LBRoutingRule.objects.bulk_create(
            [
                LBRoutingRule(
                    listener=lst,
                    action_type="http-request_set-path",
                    match_type="host",
                    pattern=f"stub{i}.example",
                    set_path=f"/stub-{i}-home",
                )
                for i, lst in enumerate(existing)
            ]
        )
        fresh = [_listener(f"spn{i}") for i in range(3)]
        cls.create_data = [
            {
                "listener": fresh[0].pk,
                "action_type": "http-request_set-path",
                "match_type": "host",
                "pattern": "a.example",
                "set_path": "/a-home",
                "order": 10,
            },
            {
                "listener": fresh[1].pk,
                "action_type": "http-request_set-path",
                "match_type": "host",
                "pattern": "git.org.example",
                "set_path": "/Org%[path]",
                "path_scope": "all",
                "exclude_paths": ["/Org", "/api", "/assets"],
                "order": 20,
            },
            {
                "listener": fresh[2].pk,
                "action_type": "http-request_set-path",
                "match_type": "host",
                "pattern": "git.two.example",
                "set_path": "/Two%[path]",
                "path_scope": "all",
                "order": 30,
            },
        ]

    def test_pre_0015_root_row_reads_with_defaults(self) -> None:
        self.add_permissions("netbox_load_balancing_acl.view_lbroutingrule")
        stub = LBRoutingRule.objects.get(pattern="stub0.example")
        data = self.client.get(self._get_detail_url(stub), **self.header).json()
        self.assertEqual(
            {k: data[k] for k in ("action_type", "match_type", "pattern", "set_path", "path_scope", "exclude_paths")},
            {
                "action_type": "http-request_set-path",
                "match_type": "host",
                "pattern": "stub0.example",
                "set_path": "/stub-0-home",
                "path_scope": "root",
                "exclude_paths": [],
            },
        )


class LBRoutingRuleAPITest(_CRUD):
    create_data: ClassVar[list[dict[str, Any]]]

    model: type[Model] = LBRoutingRule
    brief_fields: ClassVar[Any] = ["action_type", "display", "id", "listener", "order", "url"]
    bulk_update_data: ClassVar[Any] = {"negate": True}

    @classmethod
    def setUpTestData(cls) -> None:
        pool = Pool.objects.create(name="api-pool")
        existing = [_listener(f"ex{i}") for i in range(3)]
        LBRoutingRule.objects.bulk_create(
            [
                LBRoutingRule(listener=lst, match_type="host", pattern=f"ex{i}.example", target_pool=pool)
                for i, lst in enumerate(existing)
            ]
        )
        fresh = [_listener(f"new{i}") for i in range(5)]
        cls.create_data = [
            # use_backend with a pfSense host match-variant
            {
                "listener": fresh[0].pk,
                "action_type": "use_backend",
                "acl_name": "acl_erp",
                "match_type": "host_matches",
                "pattern": "erp.zephyrex.ca",
                "target_pool": pool.pk,
                "order": 10,
            },
            {
                "listener": fresh[1].pk,
                "action_type": "use_backend",
                "match_type": "sni",
                "pattern": "secure.zephyrex.ca",
                "target_pool": pool.pk,
                "order": 20,
                "negate": True,
            },
            # set-header request (no acl / no pool)
            {
                "listener": fresh[2].pk,
                "action_type": "http-request_set-header",
                "header_name": "X-Forwarded-Proto",
                "header_value": "https",
                "order": 30,
            },
            # set-header response
            {
                "listener": fresh[3].pk,
                "action_type": "http-response_set-header",
                "header_name": "Server",
                "header_value": "nginx",
                "order": 40,
            },
            # redirect (no acl / no pool)
            {
                "listener": fresh[4].pk,
                "action_type": "http-request_redirect",
                "redirect_rule": "scheme https code 301",
                "order": 50,
            },
        ]


class LBAclAPITest(_CRUD):
    create_data: ClassVar[list[dict[str, Any]]]

    model: type[Model] = LBAcl
    brief_fields: ClassVar[Any] = ["display", "id", "listener", "name", "order", "url"]
    bulk_update_data: ClassVar[Any] = {"negate": True}

    @classmethod
    def setUpTestData(cls) -> None:
        existing = [_listener(f"acl-ex{i}") for i in range(3)]
        LBAcl.objects.bulk_create(
            [
                LBAcl(listener=lst, order=0, name=f"acl_ex{i}", match_type="host_matches", pattern=f"ex{i}.com")
                for i, lst in enumerate(existing)
            ]
        )
        fresh = [_listener(f"acl-new{i}") for i in range(3)]
        cls.create_data = [
            {
                "listener": fresh[0].pk,
                "order": 0,
                "name": "acl_mail",
                "match_type": "host_starts_with",
                "pattern": "mail.",
            },
            # duplicate name on a different listener+order is fine
            {
                "listener": fresh[1].pk,
                "order": 0,
                "name": "acl_mail",
                "match_type": "host_contains",
                "pattern": "mail2",
            },
            {
                "listener": fresh[2].pk,
                "order": 1,
                "name": "acl_path",
                "match_type": "host_matches",
                "pattern": "x.com",
                "negate": True,
            },
        ]


class LBMemberHAAPITest(_CRUD):
    create_data: ClassVar[list[dict[str, Any]]]

    model: type[Model] = LBMemberHA
    brief_fields: ClassVar[Any] = ["assignment", "backup", "display", "id", "url"]
    bulk_update_data: ClassVar[Any] = {"backup": False}

    @classmethod
    def setUpTestData(cls) -> None:
        pool = Pool.objects.create(name="ha-api-pool")
        LBMemberHA.objects.bulk_create(
            [LBMemberHA(assignment=_assignment(pool, f"ex{i}", f"198.18.0.{i + 1}/24")) for i in range(3)]
        )
        # A one-to-one per assignment, so every created object needs its own assignment.
        cls.create_data = [
            {"assignment": _assignment(pool, "new0", "198.18.0.20/24").pk, "backup": True},
            {
                "assignment": _assignment(pool, "new1", "198.18.0.21/24").pk,
                "backup": True,
                "description": "house mirror",
            },
            {"assignment": _assignment(pool, "new2", "198.18.0.22/24").pk, "backup": False},
        ]


class LBFrontendTuningAPITest(_CRUD):
    create_data: ClassVar[list[dict[str, Any]]]

    model: type[Model] = LBFrontendTuning
    brief_fields: ClassVar[Any] = ["display", "id", "listener", "url"]
    bulk_update_data: ClassVar[Any] = {"custom_options": "option redispatch"}

    @classmethod
    def setUpTestData(cls) -> None:
        cas = [
            PkiCertificateAuthority.objects.create(name=f"ca{i}", ca_type="external", trust_refid=f"6a9ac549cc8d{i}")
            for i in range(2)
        ]
        # Creating a listener auto-creates its tuning row (signals.py), so these three exist.
        for i in range(3):
            _listener(f"ft-ex{i}")
        # A one-to-one per listener, so every created object needs its own listener — and one
        # with no tuning row yet, so drop the auto-created rows to exercise the API CREATE path.
        new = [_listener(f"ft-new{i}") for i in range(3)]
        LBFrontendTuning.objects.filter(listener__in=new).delete()
        cls.create_data = [
            {"listener": new[0].pk, "custom_options": "option redispatch"},
            {"listener": new[1].pk, "client_auth_cas": [cas[0].pk, cas[1].pk]},
            {
                "listener": new[2].pk,
                "client_auth_cas": [cas[1].pk],
                "timeout_client": 120,
                "client_cert_exempt_hosts": ["canary.example.com"],
                "client_auth_verify": "optional",
            },
        ]
