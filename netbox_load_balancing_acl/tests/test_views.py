# SPDX-License-Identifier: AGPL-3.0-or-later
"""UI view tests (list, add, detail, edit, delete) against real DB rows (no mocks)."""

from __future__ import annotations

from importlib import import_module
from typing import Any

from django.test import TestCase
from django.urls import reverse
from netbox_services.orm import manager

from netbox_load_balancing_acl.models import (
    LBAcl,
    LBBackendTuning,
    LBFrontendTuning,
    LBHealthCheckTuning,
    LBListenerCertificate,
    LBMemberHA,
    LBRoutingRule,
)


class LoadBalancingACLViewsTest(TestCase):
    user: Any
    objects: dict[str, Any]

    @classmethod
    def setUpTestData(cls) -> None:
        users_mod: Any = import_module("users.models")
        lb_mod: Any = import_module("netbox_load_balancing.models")
        ct_mod: Any = import_module("django.contrib.contenttypes.models")

        cls.user = users_mod.User.objects.create_superuser("lbacl-viewer", "lb@example.com", "pass")
        tm: Any = import_module("netbox_load_balancing_acl.tests.test_models")
        listener = tm.make_listener("view-fe")
        pool = tm.make_pool("view-pool")
        member = tm.make_member("view-m1", "192.0.2.60/32")
        pool_ct = ct_mod.ContentType.objects.get_for_model(pool)
        assign = manager(lb_mod.MemberAssignment).create(
            member=member, assigned_object_type=pool_ct, assigned_object_id=pool.pk
        )

        acl = manager(LBAcl).create(
            listener=listener, order=0, name="view-acl", match_type="host_matches", pattern="app.example.com"
        )
        rule = manager(LBRoutingRule).create(listener=listener, order=0, target_pool=pool)
        cert = manager(LBListenerCertificate).create(listener=listener, order=0, ssl_certificate="refid-view")
        ha = manager(LBMemberHA).create(assignment=assign)

        monitor = manager(lb_mod.HealthMonitor).create(name="view-monitor")

        cls.objects = {
            "lbacl": acl,
            "lbroutingrule": rule,
            "lblistenercertificate": cert,
            "lbmemberha": ha,
            # A pool and a listener each get their tuning row when they are created (signals.py).
            "lbfrontendtuning": manager(LBFrontendTuning).get(listener=listener),
            "lbbackendtuning": manager(LBBackendTuning).get(pool=pool),
            "lbhealthchecktuning": manager(LBHealthCheckTuning).create(monitor=monitor),
        }

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_all_crud_views_render(self) -> None:
        for name, obj in self.objects.items():
            for route, kwargs in (
                (f"plugins:netbox_load_balancing_acl:{name}_list", {}),
                (f"plugins:netbox_load_balancing_acl:{name}_add", {}),
                (f"plugins:netbox_load_balancing_acl:{name}", {"pk": obj.pk}),
                (f"plugins:netbox_load_balancing_acl:{name}_edit", {"pk": obj.pk}),
                (f"plugins:netbox_load_balancing_acl:{name}_delete", {"pk": obj.pk}),
            ):
                with self.subTest(route=route):
                    resp = self.client.get(reverse(route, kwargs=kwargs))
                    expected = (200, 302) if route.endswith("_delete") else (200,)
                    self.assertIn(resp.status_code, expected)

    def test_tuning_links_open_their_page(self) -> None:
        for name in ("lbfrontendtuning", "lbbackendtuning", "lbhealthchecktuning"):
            with self.subTest(model=name):
                obj = self.objects[name]
                self.assertEqual(self.client.get(obj.get_absolute_url()).status_code, 200)
                listing = self.client.get(reverse(f"plugins:netbox_load_balancing_acl:{name}_list"))
                self.assertContains(listing, obj.get_absolute_url())

    def test_tuning_edits_are_saved(self) -> None:
        frontend, backend = self.objects["lbfrontendtuning"], self.objects["lbbackendtuning"]
        health = self.objects["lbhealthchecktuning"]
        timeout = backend.timeout_server
        cases: tuple[tuple[str, dict[str, Any], str, Any], ...] = (
            (
                "lbfrontendtuning",
                {
                    "listener": frontend.listener_id,
                    "timeout_client": timeout + 5,
                    "client_cert_exempt_hosts": "health.example.com",
                },
                "client_cert_exempt_hosts",
                ["health.example.com"],
            ),
            (
                "lbbackendtuning",
                {"pool": backend.pool_id, "retries": 5, "timeout_server": timeout, "http_check_path": "/up"},
                "retries",
                5,
            ),
            ("lbhealthchecktuning", {"monitor": health.monitor_id, "fall": 4, "rise": 1}, "fall", 4),
        )
        for name, data, field, expected in cases:
            with self.subTest(model=name):
                obj = self.objects[name]
                url = reverse(f"plugins:netbox_load_balancing_acl:{name}_edit", kwargs={"pk": obj.pk})
                self.assertRedirects(self.client.post(url, data), obj.get_absolute_url())
                obj.refresh_from_db()
                self.assertEqual(getattr(obj, field), expected)
