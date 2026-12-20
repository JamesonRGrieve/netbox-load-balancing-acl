# SPDX-License-Identifier: AGPL-3.0-or-later
"""The tuning-row signals only act on a newly created, non-raw (non-fixture) save; ready() is repeatable."""

from django.apps import apps as django_apps
from django.test import TestCase
from netbox_load_balancing.models import Listener, MemberAssignment, Pool
from netbox_services.orm import manager

from netbox_load_balancing_acl.models import LBBackendTuning, LBFrontendTuning
from netbox_load_balancing_acl.signals import ensure_backend_tuning, ensure_frontend_tuning

from .test_models import make_listener, make_pool


class TuningSignalTest(TestCase):
    def test_backend_tuning_not_created_for_an_existing_pool(self) -> None:
        pool = make_pool("sig-pool")
        manager(LBBackendTuning).filter(pool=pool).delete()
        ensure_backend_tuning(Pool, pool, created=False)
        self.assertFalse(manager(LBBackendTuning).filter(pool=pool).exists())

    def test_backend_tuning_not_created_for_a_raw_save(self) -> None:
        pool = make_pool("sig-raw-pool")
        manager(LBBackendTuning).filter(pool=pool).delete()
        ensure_backend_tuning(Pool, pool, created=True, raw=True)
        self.assertFalse(manager(LBBackendTuning).filter(pool=pool).exists())

    def test_frontend_tuning_not_created_for_an_existing_listener(self) -> None:
        listener = make_listener("sig-fe")
        manager(LBFrontendTuning).filter(listener=listener).delete()
        ensure_frontend_tuning(Listener, listener, created=False)
        self.assertFalse(manager(LBFrontendTuning).filter(listener=listener).exists())

    def test_frontend_tuning_created_for_a_new_listener(self) -> None:
        listener = make_listener("sig-new-fe")
        manager(LBFrontendTuning).filter(listener=listener).delete()
        ensure_frontend_tuning(Listener, listener, created=True)
        self.assertTrue(manager(LBFrontendTuning).filter(listener=listener).exists())


class ReadyTest(TestCase):
    def test_ready_twice_keeps_the_upstream_assignment_ordering(self) -> None:
        config = django_apps.get_app_config("netbox_load_balancing_acl")
        config.ready()
        config.ready()
        self.assertTrue(MemberAssignment._meta.ordering)
