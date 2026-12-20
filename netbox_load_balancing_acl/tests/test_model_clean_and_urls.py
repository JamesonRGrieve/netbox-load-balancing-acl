# SPDX-License-Identifier: AGPL-3.0-or-later
"""Validation branches of LBRoutingRule.clean and the str of the backend tuning satellite (real DB, no mocks)."""

from django.core.exceptions import ValidationError
from django.test import TestCase

from netbox_load_balancing_acl.choices import LBRoutingActionTypeChoices, LBRoutingMatchTypeChoices
from netbox_load_balancing_acl.models import LBRoutingRule

from .test_models import make_listener, make_pool


class LBRoutingRuleCleanTest(TestCase):
    def test_use_backend_with_a_pool_still_needs_a_match_type(self) -> None:
        rule = LBRoutingRule(
            listener=make_listener("clean-fe1"),
            action_type=LBRoutingActionTypeChoices.USE_BACKEND,
            target_pool=make_pool("clean-pool"),
            pattern="x.example.com",
            order=1,
        )
        with self.assertRaises(ValidationError) as ctx:
            rule.clean()
        self.assertEqual(list(ctx.exception.message_dict), ["match_type"])

    def test_set_path_needs_a_target_path(self) -> None:
        rule = LBRoutingRule(
            listener=make_listener("clean-fe2"),
            action_type=LBRoutingActionTypeChoices.SET_PATH_REQUEST,
            match_type=LBRoutingMatchTypeChoices.HOST,
            pattern="git.example.com",
            order=2,
        )
        with self.assertRaises(ValidationError) as ctx:
            rule.clean()
        self.assertEqual(list(ctx.exception.message_dict), ["set_path"])

    def test_set_path_needs_a_match_type(self) -> None:
        rule = LBRoutingRule(
            listener=make_listener("clean-fe3"),
            action_type=LBRoutingActionTypeChoices.SET_PATH_REQUEST,
            set_path="/home",
            order=3,
        )
        with self.assertRaises(ValidationError) as ctx:
            rule.clean()
        self.assertEqual(list(ctx.exception.message_dict), ["match_type"])


class TuningStrTest(TestCase):
    def test_backend_tuning_str(self) -> None:
        tuning = make_pool("str-pool").tuning
        self.assertEqual(str(tuning), f"{tuning.pool}: retries={tuning.retries}")
