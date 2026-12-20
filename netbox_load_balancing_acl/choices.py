# SPDX-License-Identifier: AGPL-3.0-or-later
"""Choice sets for the LB ACL routing model. Values match the HAProxy ACL/action keywords."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, ClassVar

from utilities.choices import ChoiceSet


class LBRoutingMatchTypeChoices(ChoiceSet):
    """How a routing rule matches incoming traffic — the HAProxy ACL criterion.

    The generic tokens (host/sni/path_prefix) carry the OPNsense os-haproxy vocabulary;
    the host_* variants carry the pfSense pkg-haproxy ACL expressions verbatim, so an
    adopted pfSense frontend round-trips the exact `expression` it stores.
    """

    HOST = "host"
    SNI = "sni"
    PATH_PREFIX = "path_prefix"
    # pfSense pkg-haproxy host ACL expression variants
    HOST_STARTS_WITH = "host_starts_with"
    HOST_CONTAINS = "host_contains"
    HOST_MATCHES = "host_matches"
    CHOICES: ClassVar[Sequence[tuple[Any, ...]]] = (
        (HOST, "Host header (hdr(host))", "blue"),
        (SNI, "TLS SNI (req.ssl_sni)", "purple"),
        (PATH_PREFIX, "Path prefix (path_beg)", "green"),
        (HOST_STARTS_WITH, "Host starts with", "cyan"),
        (HOST_CONTAINS, "Host contains", "teal"),
        (HOST_MATCHES, "Host matches (exact)", "indigo"),
    )


class LBRoutingActionTypeChoices(ChoiceSet):
    """The HAProxy frontend action this rule expresses.

    A frontend's action list is more than host-routing: besides ``use_backend`` (route
    matched traffic to a pool), real frontends carry unconditional header rewrites and a
    scheme/redirect. Modeling each action type natively lets an adopted pfSense frontend
    reproduce its full ``a_actionitems`` array at 0-diff instead of clobbering the
    non-routing actions.

    ``default_backend`` is the frontend's catch-all: the pool that serves any request
    matching no ``use_backend`` rule (HAProxy ``default_backend`` / pfSense
    ``backend_serverpool``). It carries only a ``target_pool`` — no ACL/match — and the
    tofu bridge renders it as the frontend default rather than an ordered action.
    """

    USE_BACKEND = "use_backend"
    DEFAULT_BACKEND = "default_backend"
    SET_HEADER_REQUEST = "http-request_set-header"
    SET_HEADER_RESPONSE = "http-response_set-header"
    REDIRECT = "http-request_redirect"
    SET_PATH_REQUEST = "http-request_set-path"
    RETURN_REQUEST = "http-request_return"
    CHOICES: ClassVar[Sequence[tuple[Any, ...]]] = (
        (USE_BACKEND, "Route to backend pool (use_backend)", "blue"),
        (DEFAULT_BACKEND, "Default backend (catch-all)", "green"),
        (SET_HEADER_REQUEST, "Set request header", "orange"),
        (SET_HEADER_RESPONSE, "Set response header", "yellow"),
        (REDIRECT, "HTTP redirect", "red"),
        (SET_PATH_REQUEST, "Rewrite request path (set-path)", "indigo"),
        (RETURN_REQUEST, "Answer from the edge (http-request return)", "purple"),
    )


class LBRoutingPathScopeChoices(ChoiceSet):
    """Which request paths a set-path action rewrites.

    ``root`` fires only on ``/`` (the adapter's shared ``<fe>_spath_root`` ACL; every rule made
    before 0015). ``all`` fires on every path not in ``exclude_paths``, so ``set_path`` carries an
    HAProxy fmt such as ``/Org%[path]`` (a vanity host prefixing an org path)."""

    ROOT = "root"
    ALL = "all"
    CHOICES: ClassVar[Sequence[tuple[Any, ...]]] = (
        (ROOT, "Root path only", "blue"),
        (ALL, "Every path", "orange"),
    )


class LBClientAuthVerifyChoices(ChoiceSet):
    """How a frontend verifies client certificates (HAProxy `verify`; OPNsense `ssl_clientAuthVerify`).

    ``optional`` completes the handshake without a certificate, so a frontend that requires one at the HTTP layer
    pairs it with ``client_cert_exempt_hosts`` and deny rules. Blank leaves the device's setting unmanaged."""

    NONE = "none"
    OPTIONAL = "optional"
    REQUIRED = "required"
    CHOICES: ClassVar[Sequence[tuple[Any, ...]]] = (
        (NONE, "None", "gray"),
        (OPTIONAL, "Optional", "orange"),
        (REQUIRED, "Required", "green"),
    )
