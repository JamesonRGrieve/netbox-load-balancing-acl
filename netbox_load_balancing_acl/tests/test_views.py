# SPDX-License-Identifier: AGPL-3.0-or-later
"""UI view tests (list, add, detail, edit, delete) against real DB rows (no mocks)."""

from __future__ import annotations

from importlib import import_module
from typing import Any

from netbox_services.orm import manager

from netbox_load_balancing_acl.models import LBAcl, LBListenerCertificate, LBMemberHA, LBRoutingRule


_django_test: Any = import_module("django.test")
_django_urls: Any = import_module("django.urls")
_TestCase: Any = _django_test.TestCase
_reverse: Any = _django_urls.reverse


class LoadBalancingACLViewsTest(_TestCase):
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

        cls.objects = {
            "lbacl": acl,
            "lbroutingrule": rule,
            "lblistenercertificate": cert,
            "lbmemberha": ha,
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
                    resp = self.client.get(_reverse(route, kwargs=kwargs))
                    expected = (200, 302) if route.endswith("_delete") else (200,)
                    self.assertIn(resp.status_code, expected)
