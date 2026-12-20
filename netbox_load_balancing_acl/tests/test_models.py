# SPDX-License-Identifier: AGPL-3.0-or-later
"""Model tests against a real DB (no mocks): creation, str/url/color, the (listener, order)
uniqueness constraint, CASCADE from the listener, and PROTECT on the target pool. Real
netbox_load_balancing Listener + Pool instances back every routing rule.

LBMemberHA is exercised against real Member / Pool / MemberAssignment rows — the HA role hangs
off the assignment (the server line), so the tests assert the one-to-one, the CASCADE from the
assignment, and that clean() refuses a health-monitor assignment."""

from __future__ import annotations

import importlib
from typing import Any

from django.apps import apps as django_apps
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import ProtectedError
from django.db.utils import IntegrityError
from django.test import TestCase
from ipam.models import IPAddress
from netbox_load_balancing.models import (
    HealthMonitor,
    LBService,
    Listener,
    Member,
    MemberAssignment,
    Pool,
)
from netbox_pki.choices import CATypeChoices
from netbox_pki.models import PkiCertificate, PkiCertificateAuthority
from netbox_services.orm import manager

from netbox_load_balancing_acl.choices import (
    LBRoutingActionTypeChoices,
    LBRoutingMatchTypeChoices,
    LBRoutingPathScopeChoices,
)
from netbox_load_balancing_acl.models import (
    CLOUDFLARE_ORIGIN_TIMEOUT_SECONDS,
    EDGE_REQUEST_TIMEOUT_SECONDS,
    LBAcl,
    LBBackendTuning,
    LBFrontendTuning,
    LBHealthCheckTuning,
    LBListenerCertificate,
    LBMemberHA,
    LBRoutingRule,
)


def make_listener(name: str = "fe") -> Listener:
    service = manager(LBService).create(name=f"svc-{name}", reference=f"ref-{name}")
    return manager(Listener).create(name=name, service=service, port=443)


def make_pool(name: str = "pool") -> Pool:
    return manager(Pool).create(name=name)


def make_member(name: str, address: str) -> Member:
    ip = manager(IPAddress).create(address=address)
    return manager(Member).create(name=name, reference=f"ref-{name}", ip_address=ip)


def make_assignment(target: Pool | Listener, member: Member) -> MemberAssignment:
    return manager(MemberAssignment).create(
        assigned_object_type=manager(ContentType).get_for_model(target),
        assigned_object_id=target.pk,
        member=member,
    )


class LBRoutingRuleModelTest(TestCase):
    listener: Listener
    pool: Pool

    @classmethod
    def setUpTestData(cls) -> None:
        cls.listener = make_listener("fe1")
        cls.pool = make_pool("pool1")

    def test_create_str_url_color_defaults(self) -> None:
        r = manager(LBRoutingRule).create(
            listener=self.listener,
            match_type=LBRoutingMatchTypeChoices.HOST,
            pattern="erp.zephyrex.ca",
            target_pool=self.pool,
        )
        self.assertIn("erp.zephyrex.ca", str(r))
        self.assertIn("/plugins/lb-acl/routing-rules/", r.get_absolute_url())
        self.assertEqual(r.order, 100)
        self.assertFalse(r.negate)
        self.assertEqual(r.get_match_type_color(), "blue")

    def test_unique_listener_order(self) -> None:
        manager(LBRoutingRule).create(
            listener=self.listener,
            match_type=LBRoutingMatchTypeChoices.HOST,
            pattern="a.example",
            target_pool=self.pool,
            order=10,
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            manager(LBRoutingRule).create(
                listener=self.listener,
                match_type=LBRoutingMatchTypeChoices.SNI,
                pattern="b.example",
                target_pool=self.pool,
                order=10,
            )

    def test_same_order_distinct_listeners_allowed(self) -> None:
        other = make_listener("fe2")
        manager(LBRoutingRule).create(
            listener=self.listener,
            match_type=LBRoutingMatchTypeChoices.HOST,
            pattern="a.example",
            target_pool=self.pool,
            order=5,
        )
        r2 = manager(LBRoutingRule).create(
            listener=other,
            match_type=LBRoutingMatchTypeChoices.HOST,
            pattern="a.example",
            target_pool=self.pool,
            order=5,
        )
        self.assertEqual(r2.order, 5)

    def test_cascade_from_listener(self) -> None:
        r = manager(LBRoutingRule).create(
            listener=self.listener,
            match_type=LBRoutingMatchTypeChoices.PATH_PREFIX,
            pattern="/api",
            target_pool=self.pool,
        )
        pk = r.pk
        self.listener.delete()
        self.assertFalse(manager(LBRoutingRule).filter(pk=pk).exists())

    def test_protect_target_pool(self) -> None:
        protected_pool = make_pool("protected")
        manager(LBRoutingRule).create(
            listener=self.listener,
            match_type=LBRoutingMatchTypeChoices.HOST,
            pattern="keep.example",
            target_pool=protected_pool,
        )
        with self.assertRaises(ProtectedError), transaction.atomic():
            protected_pool.delete()

    # ── action-type generalization (header / redirect / match-variants) ──

    def test_use_backend_is_default_action(self) -> None:
        r = manager(LBRoutingRule).create(
            listener=self.listener,
            match_type=LBRoutingMatchTypeChoices.HOST_MATCHES,
            pattern="erp.zephyrex.ca",
            target_pool=self.pool,
        )
        self.assertEqual(r.action_type, LBRoutingActionTypeChoices.USE_BACKEND)
        self.assertEqual(r.get_match_type_color(), "indigo")  # host_matches
        self.assertEqual(r.get_action_type_color(), "blue")

    def test_header_action_no_pool(self) -> None:
        r = manager(LBRoutingRule).create(
            listener=self.listener,
            action_type=LBRoutingActionTypeChoices.SET_HEADER_REQUEST,
            header_name="X-Forwarded-Proto",
            header_value="https",
            order=11,
        )
        r.full_clean()  # must not raise (no pool / no match required)
        self.assertIsNone(r.target_pool)
        self.assertIn("X-Forwarded-Proto", str(r))

    def test_redirect_action_no_pool(self) -> None:
        r = manager(LBRoutingRule).create(
            listener=self.listener,
            action_type=LBRoutingActionTypeChoices.REDIRECT,
            redirect_rule="scheme https code 301",
            order=12,
        )
        r.full_clean()
        self.assertIn("redirect", str(r))

    def test_clean_use_backend_requires_pool_and_match(self) -> None:
        r = LBRoutingRule(
            listener=self.listener,
            action_type=LBRoutingActionTypeChoices.USE_BACKEND,
            pattern="x.example",
            order=13,
        )  # no target_pool
        with self.assertRaises(ValidationError):
            r.clean()

    def test_clean_redirect_requires_rule(self) -> None:
        r = LBRoutingRule(
            listener=self.listener,
            action_type=LBRoutingActionTypeChoices.REDIRECT,
            order=14,
        )
        with self.assertRaises(ValidationError):
            r.clean()

    def test_clean_return_requires_match_type_and_body(self) -> None:
        r = LBRoutingRule(
            listener=self.listener,
            action_type=LBRoutingActionTypeChoices.RETURN_REQUEST,
            order=15,
            return_content_type="text/plain",
            return_body="version: STSv1\n",
        )
        with self.assertRaises(ValidationError):
            r.clean()  # no match_type
        r.match_type, r.pattern = "host", "mta-sts.example.com"
        r.return_body = ""
        with self.assertRaises(ValidationError):
            r.clean()  # no body
        r.return_body = "version: STSv1\nmode: testing\n"
        r.return_status = 999
        with self.assertRaises(ValidationError):
            r.clean()  # not an HTTP status
        r.return_status = 200
        r.clean()
        r.save()
        self.assertIn("return 200 if host mta-sts.example.com", str(r))

    def _return_rule(self, **kw: Any) -> LBRoutingRule:
        return LBRoutingRule(
            listener=self.listener,
            action_type=LBRoutingActionTypeChoices.RETURN_REQUEST,
            order=17,
            match_type="host",
            pattern="dev.example.com",
            return_content_type="text/plain",
            return_body="User-agent: *\nDisallow: /\n",
            **kw,
        )

    def test_return_match_path_round_trips(self) -> None:
        r = self._return_rule(match_path="/robots.txt")
        r.clean()
        r.save()
        r.refresh_from_db()
        self.assertEqual(r.match_path, "/robots.txt")
        self.assertEqual(str(r), f"{self.listener}: return 200 if host dev.example.com path /robots.txt")

    def test_return_without_match_path_keeps_host_only(self) -> None:
        r = self._return_rule()
        r.clean()
        self.assertEqual((r.match_path, str(r)), ("", f"{self.listener}: return 200 if host dev.example.com"))

    def test_clean_match_path_must_be_absolute(self) -> None:
        with self.assertRaises(ValidationError):
            self._return_rule(match_path="robots.txt").clean()

    def test_clean_match_path_only_on_return(self) -> None:
        with self.assertRaises(ValidationError):
            self._set_path_rule(set_path="/home", match_path="/robots.txt").clean()

    def test_use_backend_match_path_round_trips(self) -> None:
        r = LBRoutingRule(
            listener=self.listener,
            action_type=LBRoutingActionTypeChoices.USE_BACKEND,
            order=18,
            match_type="host",
            pattern="prov.example.com",
            target_pool=self.pool,
            match_path="/linphone/",
        )
        r.clean()
        r.save()
        r.refresh_from_db()
        self.assertEqual(r.match_path, "/linphone/")
        self.assertEqual(str(r), f"{self.listener}: host prov.example.com path /linphone/ → {self.pool}")

    def test_clean_use_backend_match_path_must_be_absolute(self) -> None:
        with self.assertRaises(ValidationError):
            LBRoutingRule(
                listener=self.listener,
                action_type=LBRoutingActionTypeChoices.USE_BACKEND,
                order=19,
                match_type="host",
                pattern="prov.example.com",
                target_pool=self.pool,
                match_path="linphone/",
            ).clean()

    def _set_path_rule(self, **kw: Any) -> LBRoutingRule:
        return LBRoutingRule(
            listener=self.listener,
            action_type=LBRoutingActionTypeChoices.SET_PATH_REQUEST,
            order=16,
            match_type="host",
            pattern="git.example.com",
            **kw,
        )

    def test_set_path_defaults_to_root_scope(self) -> None:
        r = self._set_path_rule(set_path="/home")
        r.clean()
        r.save()
        r.refresh_from_db()
        self.assertEqual((r.path_scope, r.exclude_paths), (LBRoutingPathScopeChoices.ROOT, []))
        self.assertEqual(str(r), f"{self.listener}: set-path /home if host git.example.com")

    def test_set_path_all_scope_with_excludes(self) -> None:
        r = self._set_path_rule(
            set_path="/Org%[path]",
            path_scope=LBRoutingPathScopeChoices.ALL,
            exclude_paths=["/Org", "/api", "/assets", "/user"],
        )
        r.clean()
        r.save()
        r.refresh_from_db()
        self.assertEqual(r.exclude_paths, ["/Org", "/api", "/assets", "/user"])
        self.assertTrue(str(r).endswith("(all paths)"))

    def test_clean_all_scope_requires_path_fmt(self) -> None:
        with self.assertRaises(ValidationError):
            self._set_path_rule(set_path="/Org", path_scope=LBRoutingPathScopeChoices.ALL).clean()

    def test_clean_excludes_require_all_scope(self) -> None:
        with self.assertRaises(ValidationError):
            self._set_path_rule(set_path="/home", exclude_paths=["/api"]).clean()

    def test_clean_rejects_bad_exclude_entries(self) -> None:
        for bad in (["api"], ["/a b"], ["/a\tb"], ["/api", "/api"]):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                self._set_path_rule(
                    set_path="/Org%[path]", path_scope=LBRoutingPathScopeChoices.ALL, exclude_paths=bad
                ).clean()

    def test_clean_scope_fields_only_on_set_path(self) -> None:
        for kw in ({"path_scope": LBRoutingPathScopeChoices.ALL}, {"exclude_paths": ["/api"]}):
            r = LBRoutingRule(
                listener=self.listener, match_type="host", pattern="x.example", target_pool=self.pool, order=17, **kw
            )
            with self.subTest(kw=kw), self.assertRaises(ValidationError):
                r.clean()

    def test_clean_set_header_requires_name(self) -> None:
        r = LBRoutingRule(
            listener=self.listener,
            action_type=LBRoutingActionTypeChoices.SET_HEADER_RESPONSE,
            header_value="nginx",
            order=15,
        )
        with self.assertRaises(ValidationError):
            r.clean()

    def test_default_backend_action(self) -> None:
        r = manager(LBRoutingRule).create(
            listener=self.listener,
            action_type=LBRoutingActionTypeChoices.DEFAULT_BACKEND,
            target_pool=self.pool,
            order=16,
        )
        r.full_clean()  # no match_type / acl_name / pattern required
        self.assertEqual(r.action_type, LBRoutingActionTypeChoices.DEFAULT_BACKEND)
        self.assertEqual(r.get_action_type_color(), "green")
        self.assertIn("default_backend", str(r))
        self.assertEqual(r.target_pool, self.pool)

    def test_clean_default_backend_requires_pool(self) -> None:
        r = LBRoutingRule(
            listener=self.listener,
            action_type=LBRoutingActionTypeChoices.DEFAULT_BACKEND,
            order=17,
        )  # no target_pool
        with self.assertRaises(ValidationError):
            r.clean()


class LBAclModelTest(TestCase):
    listener: Listener

    @classmethod
    def setUpTestData(cls) -> None:
        cls.listener = make_listener("fe-acl")

    def test_create_and_str(self) -> None:
        a = manager(LBAcl).create(
            listener=self.listener,
            order=0,
            name="acl_mail",
            match_type=LBRoutingMatchTypeChoices.HOST_STARTS_WITH,
            pattern="mail.",
        )
        self.assertIn("acl_mail", str(a))
        self.assertIn("/plugins/lb-acl/acls/", a.get_absolute_url())
        self.assertEqual(a.get_match_type_color(), "cyan")

    def test_duplicate_names_allowed(self) -> None:
        # pfSense permits two ACLs with the same name (OR of conditions) — distinct order.
        manager(LBAcl).create(
            listener=self.listener,
            order=0,
            name="acl_wp_bighearts",
            match_type=LBRoutingMatchTypeChoices.HOST_CONTAINS,
            pattern="x.com",
        )
        a2 = manager(LBAcl).create(
            listener=self.listener,
            order=1,
            name="acl_wp_bighearts",
            match_type=LBRoutingMatchTypeChoices.HOST_MATCHES,
            pattern="x.com",
        )
        self.assertEqual(manager(LBAcl).filter(name="acl_wp_bighearts").count(), 2)
        self.assertEqual(a2.order, 1)

    def test_unique_listener_order(self) -> None:
        manager(LBAcl).create(
            listener=self.listener, order=5, name="a", match_type=LBRoutingMatchTypeChoices.HOST_MATCHES, pattern="a"
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            manager(LBAcl).create(
                listener=self.listener,
                order=5,
                name="b",
                match_type=LBRoutingMatchTypeChoices.HOST_MATCHES,
                pattern="b",
            )


class LBMemberHAModelTest(TestCase):
    pool: Pool
    primary: Member
    mirror: Member
    primary_assignment: MemberAssignment
    mirror_assignment: MemberAssignment

    @classmethod
    def setUpTestData(cls) -> None:
        cls.pool = make_pool("wp_tolley_pool")
        cls.primary = make_member("wp_tolley_pool-wordpress", "203.0.113.6/25")
        cls.mirror = make_member("wp_tolley_pool-mirror", "198.18.0.6/24")
        cls.primary_assignment = make_assignment(cls.pool, cls.primary)
        cls.mirror_assignment = make_assignment(cls.pool, cls.mirror)

    def test_defaults_to_backup(self) -> None:
        ha = manager(LBMemberHA).create(assignment=self.mirror_assignment)
        ha.full_clean()
        self.assertTrue(ha.backup)
        self.assertIn("backup", str(ha))
        self.assertIn("/plugins/lb-acl/member-ha/", ha.get_absolute_url())

    def test_member_and_pool_properties(self) -> None:
        ha = manager(LBMemberHA).create(assignment=self.mirror_assignment)
        self.assertEqual(ha.member, self.mirror)
        self.assertEqual(ha.pool, self.pool)

    def test_explicit_active_role(self) -> None:
        ha = manager(LBMemberHA).create(assignment=self.primary_assignment, backup=False)
        ha.full_clean()
        self.assertIn("active", str(ha))

    def test_one_role_per_assignment(self) -> None:
        manager(LBMemberHA).create(assignment=self.mirror_assignment)
        with self.assertRaises(IntegrityError), transaction.atomic():
            manager(LBMemberHA).create(assignment=self.mirror_assignment, backup=False)

    def test_cascade_from_assignment(self) -> None:
        ha = manager(LBMemberHA).create(assignment=self.mirror_assignment)
        pk = ha.pk
        self.mirror_assignment.delete()
        self.assertFalse(manager(LBMemberHA).filter(pk=pk).exists())

    def test_clean_rejects_health_monitor_assignment(self) -> None:
        monitor = manager(HealthMonitor).create(name="wp-http-check")
        ha = LBMemberHA(assignment=make_assignment(monitor, self.mirror))
        with self.assertRaises(ValidationError):
            ha.clean()

    def test_member_port_defaults_null(self) -> None:
        # Absent override => fall back to the pool's member_port (unchanged behaviour).
        ha = manager(LBMemberHA).create(assignment=self.mirror_assignment)
        ha.full_clean()
        self.assertIsNone(ha.member_port)

    def test_member_port_override_accepted(self) -> None:
        # §2133: the house-edge backup forwards to the mTLS Receiver on :443 while the
        # pool's primary WordPress members stay :80.
        ha = manager(LBMemberHA).create(assignment=self.mirror_assignment, member_port=443)
        ha.full_clean()
        self.assertEqual(manager(LBMemberHA).get(pk=ha.pk).member_port, 443)

    def test_member_port_out_of_range_rejected(self) -> None:
        ha = LBMemberHA(assignment=self.mirror_assignment, member_port=70000)
        with self.assertRaises(ValidationError):
            ha.full_clean()


class LBFrontendTuningClientAuthModelTest(TestCase):
    """The §2133 house Receiver: its frontend trusts the Cloudflare origin-pull CAs plus the
    omg-edge-failover CA, referenced on the device by each CA's trust_refid."""

    failover: Any

    cf: Any

    @classmethod
    def setUpTestData(cls) -> None:
        cls.cf = manager(PkiCertificateAuthority).create(
            name="cf-origin-pull", ca_type=CATypeChoices.EXTERNAL, trust_refid="6a9ac549cc8d0"
        )
        cls.failover = manager(PkiCertificateAuthority).create(
            name="omg-edge-failover CA 2026", ca_type=CATypeChoices.SELF_SIGNED, trust_refid="0e2133fa11ca0"
        )

    def test_client_auth_cas_default_empty(self) -> None:
        tuning = make_listener("plain").tuning
        tuning.full_clean()
        self.assertFalse(tuning.client_auth_cas.exists())

    def test_client_auth_cas_saved(self) -> None:
        tuning = make_listener("receiver").tuning
        tuning.client_auth_cas.set([self.cf, self.failover])
        tuning.full_clean()
        stored = manager(LBFrontendTuning).get(pk=tuning.pk)
        self.assertEqual(
            sorted(stored.client_auth_cas.values_list("trust_refid", flat=True)), ["0e2133fa11ca0", "6a9ac549cc8d0"]
        )

    def test_deleting_ca_drops_only_the_link(self) -> None:
        tuning = make_listener("drop").tuning
        tuning.client_auth_cas.set([self.cf, self.failover])
        self.failover.delete()
        self.assertEqual(list(manager(LBFrontendTuning).get(pk=tuning.pk).client_auth_cas.all()), [self.cf])

    def test_reverse_accessor_from_ca(self) -> None:
        tuning = make_listener("rev").tuning
        tuning.client_auth_cas.add(self.cf)
        self.assertEqual(list(self.cf.lb_frontend_tunings.all()), [tuning])


class LBFrontendTuningClientCertExemptHostsTest(TestCase):
    """Hosts an mTLS frontend lets through without a client certificate (issue #1)."""

    def test_defaults_empty(self) -> None:
        tuning = make_listener("plain-exempt").tuning
        tuning.full_clean()
        self.assertEqual(tuning.client_cert_exempt_hosts, [])

    def test_hosts_saved_in_order(self) -> None:
        tuning = make_listener("receiver-exempt").tuning
        tuning.client_cert_exempt_hosts = ["canary.example.com", "health.example.net"]
        tuning.full_clean()
        tuning.save()
        self.assertEqual(
            manager(LBFrontendTuning).get(pk=tuning.pk).client_cert_exempt_hosts,
            ["canary.example.com", "health.example.net"],
        )

    def test_invalid_hosts_rejected(self) -> None:
        tuning = make_listener("bad-exempt").tuning
        bad_hosts = [
            "Canary.example.com",
            "localhost",
            "-a.example.com",
            "a..example.com",
            "a.example.com.",
            "has space.example.com",
            "x" * 64 + ".example.com",
        ]
        for bad in bad_hosts:
            tuning.client_cert_exempt_hosts = [bad]
            with self.subTest(host=bad), self.assertRaises(ValidationError):
                tuning.full_clean()


class LBFrontendTuningClientAuthVerifyTest(TestCase):
    """The frontend's client-certificate verification, typed home of the ssl_client_auth_verify custom field."""

    def test_defaults_blank_so_the_device_setting_stays_unmanaged(self) -> None:
        tuning = make_listener("verify-blank").tuning
        tuning.full_clean()
        self.assertEqual(tuning.client_auth_verify, "")

    def test_each_mode_saves(self) -> None:
        tuning = make_listener("verify-modes").tuning
        for mode in ("none", "optional", "required"):
            with self.subTest(mode=mode):
                tuning.client_auth_verify = mode
                tuning.full_clean()
                tuning.save()
                self.assertEqual(manager(LBFrontendTuning).get(pk=tuning.pk).client_auth_verify, mode)

    def test_unknown_mode_rejected(self) -> None:
        tuning = make_listener("verify-bad").tuning
        tuning.client_auth_verify = "sometimes"
        with self.assertRaises(ValidationError):
            tuning.full_clean()


class EdgeRequestTimeoutTest(TestCase):
    """Edge timeouts are NetBox intent with a default 1 s past Cloudflare's fixed origin timeout:
    every pool/listener gets a tuning row automatically, and nothing may be set at or below
    Cloudflare's timeout (the edge must never cut a request first)."""

    def test_new_pool_gets_backend_tuning_with_default(self) -> None:
        tuning = manager(LBBackendTuning).get(pool=make_pool("auto-pool"))
        self.assertEqual(tuning.timeout_server, CLOUDFLARE_ORIGIN_TIMEOUT_SECONDS + 1)
        self.assertEqual(tuning.timeout_server, EDGE_REQUEST_TIMEOUT_SECONDS)

    def test_new_listener_gets_frontend_tuning_with_default(self) -> None:
        tuning = manager(LBFrontendTuning).get(listener=make_listener("auto-fe"))
        self.assertEqual(tuning.timeout_client, EDGE_REQUEST_TIMEOUT_SECONDS)

    def test_timeouts_at_or_below_cloudflare_rejected(self) -> None:
        backend = make_pool("bad-pool").tuning
        backend.timeout_server = CLOUDFLARE_ORIGIN_TIMEOUT_SECONDS
        with self.assertRaises(ValidationError):
            backend.full_clean()
        frontend = make_listener("bad-fe").tuning
        frontend.timeout_client = 30
        with self.assertRaises(ValidationError):
            frontend.full_clean()

    def test_longer_override_allowed(self) -> None:
        backend = make_pool("slow-pool").tuning
        backend.timeout_server = 300
        backend.full_clean()
        backend.save()
        self.assertEqual(manager(LBBackendTuning).get(pk=backend.pk).timeout_server, 300)

    def test_saving_existing_pool_does_not_duplicate_tuning(self) -> None:
        pool = make_pool("resave")
        pool.description = "edited"
        pool.save()
        self.assertEqual(manager(LBBackendTuning).filter(pool=pool).count(), 1)

    def test_backfill_creates_rows_only_where_missing(self) -> None:
        # Pools/listeners that predate the signal (rows removed here to simulate them) are
        # backfilled by migration 0013 with the default; existing rows are left untouched.
        untuned_pool = make_pool("legacy-pool")
        untuned_fe = make_listener("legacy-fe")
        manager(LBBackendTuning).filter(pool=untuned_pool).delete()
        manager(LBFrontendTuning).filter(listener=untuned_fe).delete()
        kept = make_pool("kept-pool").tuning
        kept.timeout_server = 200
        kept.save()
        migration = importlib.import_module("netbox_load_balancing_acl.migrations.0013_edge_request_timeouts")
        migration.backfill_tuning_rows(django_apps, None)
        self.assertEqual(manager(LBBackendTuning).get(pool=untuned_pool).timeout_server, EDGE_REQUEST_TIMEOUT_SECONDS)
        self.assertEqual(
            manager(LBFrontendTuning).get(listener=untuned_fe).timeout_client, EDGE_REQUEST_TIMEOUT_SECONDS
        )
        self.assertEqual(manager(LBBackendTuning).get(pk=kept.pk).timeout_server, 200)
        self.assertEqual(manager(LBBackendTuning).filter(pool=untuned_pool).count(), 1)


class LBListenerCertificateCertificateTest(TestCase):
    """N2: a listener certificate links the netbox-pki certificate its refid holds; pki keeps it from deletion."""

    def test_link_round_trips_and_protects_the_certificate(self) -> None:
        ca = manager(PkiCertificateAuthority).create(name="le-n2", ca_type=CATypeChoices.EXTERNAL)
        cert = manager(PkiCertificate).create(common_name="n2.example.com", ca=ca, key_ref="prod/example/pki/n2/key")
        binding = manager(LBListenerCertificate).create(
            listener=make_listener("n2"), order=0, ssl_certificate="6aa9d1f6cda55", certificate=cert
        )
        self.assertEqual(list(cert.listener_bindings.all()), [binding])
        with self.assertRaises(ProtectedError):
            cert.delete()

    def test_link_is_optional(self) -> None:
        binding = manager(LBListenerCertificate).create(listener=make_listener("n2b"), order=0, ssl_certificate="x1")
        self.assertIsNone(binding.certificate)


class LBHealthCheckTuningModelTest(TestCase):
    """Health-check timing satellite on netbox_load_balancing.HealthMonitor."""

    def test_create_defaults_str_and_url(self) -> None:
        monitor = manager(HealthMonitor).create(name="hc-defaults")
        tuning = manager(LBHealthCheckTuning).create(monitor=monitor)
        self.assertEqual(tuning.fall, 3)
        self.assertEqual(tuning.rise, 2)
        self.assertIsNone(tuning.fast_interval)
        self.assertIsNone(tuning.down_interval)
        self.assertEqual(tuning.http_method, "")
        self.assertEqual(str(tuning), f"{monitor}: fall=3 rise=2")

    def test_custom_timings_and_one_to_one_constraint(self) -> None:
        monitor = manager(HealthMonitor).create(name="hc-custom")
        tuning = manager(LBHealthCheckTuning).create(
            monitor=monitor, fall=5, rise=3, fast_interval=1000, down_interval=5000, http_method="HEAD"
        )
        tuning.full_clean()
        self.assertEqual(tuning.http_method, "HEAD")
        tx: Any = transaction
        with self.assertRaises(IntegrityError), tx.atomic():
            manager(LBHealthCheckTuning).create(monitor=monitor)

    def test_cascades_when_monitor_deleted(self) -> None:
        monitor = manager(HealthMonitor).create(name="hc-cascade")
        manager(LBHealthCheckTuning).create(monitor=monitor)
        monitor.delete()
        self.assertFalse(manager(LBHealthCheckTuning).exists())
