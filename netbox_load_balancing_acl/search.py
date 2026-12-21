# SPDX-License-Identifier: AGPL-3.0-or-later
"""Global search: NetBox's search box finds these records by name first, then by their other text."""

from __future__ import annotations

from netbox.search import SearchIndex

from .models import LBAcl, LBListenerCertificate, LBMemberHA, LBRoutingRule


class LBAclIndex(SearchIndex):
    model = LBAcl
    fields: tuple[tuple[str, int], ...] = (("name", 100), ("pattern", 300))
    display_attrs: tuple[str, ...] = ()


class LBListenerCertificateIndex(SearchIndex):
    model = LBListenerCertificate
    fields: tuple[tuple[str, int], ...] = (("description", 500),)
    display_attrs: tuple[str, ...] = ("description",)


class LBMemberHAIndex(SearchIndex):
    model = LBMemberHA
    fields: tuple[tuple[str, int], ...] = (("description", 500),)
    display_attrs: tuple[str, ...] = ("description",)


class LBRoutingRuleIndex(SearchIndex):
    model = LBRoutingRule
    fields: tuple[tuple[str, int], ...] = (("acl_name", 100), ("pattern", 300))
    display_attrs: tuple[str, ...] = ()


indexes: tuple[type[SearchIndex], ...] = (
    LBAclIndex,
    LBListenerCertificateIndex,
    LBMemberHAIndex,
    LBRoutingRuleIndex,
)
