# SPDX-License-Identifier: AGPL-3.0-or-later
"""LB ACL routing model. One ``LBRoutingRule`` is one HAProxy frontend *action* on a
``netbox_load_balancing.Listener`` (the frontend). A ``use_backend`` action carries an
inline match condition (the HAProxy ACL) and routes to a ``netbox_load_balancing.Pool``
(the backend mounted at the upstream ``pools`` API, NOT ``VirtualIPPool`` which is the
frontend VIP at ``virtual-pools``). Non-routing actions (request/response header rewrites,
scheme redirects) carry no ACL/pool — modeling them natively lets an adopted frontend
reproduce its whole action array at 0-diff instead of dropping the non-routing actions."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from django.contrib.postgres.fields import ArrayField
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.urls import reverse
from netbox.models import NetBoxModel

from .choices import (
    LBClientAuthVerifyChoices,
    LBRoutingActionTypeChoices,
    LBRoutingMatchTypeChoices,
    LBRoutingPathScopeChoices,
)

if TYPE_CHECKING:
    from netbox_pki.models import PkiCertificate

# Cloudflare's proxy read timeout is fixed (100 s, non-Enterprise). Every edge request timeout
# defaults to 1 s past it and may not be set at or below it, so Cloudflare is always the party
# that gives up on a slow request — never the edge (operator directive 2026-10-08).
CLOUDFLARE_ORIGIN_TIMEOUT_SECONDS = 100
EDGE_REQUEST_TIMEOUT_SECONDS = CLOUDFLARE_ORIGIN_TIMEOUT_SECONDS + 1

# A lower-case DNS hostname (RFC 1123 labels, at least two of them): what an HAProxy `hdr(host)`
# match compares against.
HOSTNAME_MAX_LENGTH = 253
hostname_validator: RegexValidator = RegexValidator(
    r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$",
    "Enter a lower-case hostname, e.g. canary.example.com.",
)


class LBRoutingRule(NetBoxModel):
    """One HAProxy frontend action (use_backend host-route, header rewrite, or redirect)."""

    listener: models.ForeignKey[Any] = models.ForeignKey(
        "netbox_load_balancing.Listener",
        on_delete=models.CASCADE,
        related_name="routing_rules",
        help_text="The listener (frontend) this action lives on.",
    )
    listener_id: int
    order: models.PositiveIntegerField[int] = models.PositiveIntegerField(
        default=100, help_text="Evaluation order; lower is matched first."
    )
    action_type: models.CharField[str] = models.CharField(
        max_length=32,
        choices=LBRoutingActionTypeChoices,
        default=LBRoutingActionTypeChoices.USE_BACKEND,
        help_text="The HAProxy frontend action this rule expresses.",
    )

    # ── use_backend: the inline match condition (HAProxy ACL) + target pool ──
    acl_name: models.CharField[str] = models.CharField(
        max_length=64,
        blank=True,
        help_text="The HAProxy ACL name (use_backend). Stored verbatim — pfSense names "
        "are historical (e.g. acl_mail, proxmox_acl) and must round-trip exactly.",
    )
    match_type: models.CharField[str] = models.CharField(max_length=16, choices=LBRoutingMatchTypeChoices, blank=True)
    pattern: models.CharField[str] = models.CharField(
        max_length=255,
        blank=True,
        help_text="Match value, e.g. mail. (host_starts_with) or erp.zephyrex.ca (host).",
    )
    case_sensitive: models.BooleanField[bool] = models.BooleanField(
        default=False, help_text="ACL case sensitivity (HAProxy casesensitive)."
    )
    negate: models.BooleanField[bool] = models.BooleanField(
        default=False,
        help_text="Invert the match (matches when the pattern does NOT apply).",
    )
    if TYPE_CHECKING:
        target_pool_id: int | None

    target_pool: models.ForeignKey[Any | None] = models.ForeignKey(
        "netbox_load_balancing.Pool",
        on_delete=models.PROTECT,
        related_name="routing_rules",
        null=True,
        blank=True,
        help_text="Backend pool for a use_backend action (upstream `pools`).",
    )

    # ── set-header (request/response): header name + value ──
    header_name: models.CharField[str] = models.CharField(
        max_length=128, blank=True, help_text="Header name for a set-header action."
    )
    header_value: models.CharField[str] = models.CharField(
        max_length=255, blank=True, help_text="Header value (HAProxy fmt) for set-header."
    )

    # ── redirect: the HAProxy redirect rule ──
    redirect_rule: models.CharField[str] = models.CharField(
        max_length=255,
        blank=True,
        help_text='HAProxy redirect rule for a redirect action, e.g. "scheme https code 301".',
    )

    # ── set-path: transparently rewrite the request URI path ──
    set_path: models.CharField[str] = models.CharField(
        max_length=255,
        blank=True,
        help_text='Target request path for a set-path action, e.g. "/zephyrex-ca-home". '
        "Transparently rewrites the URI path (no browser redirect); pair with a match "
        "(match_type/pattern) so only the intended host is rewritten.",
    )
    path_scope: models.CharField[str] = models.CharField(
        max_length=8,
        choices=LBRoutingPathScopeChoices,
        default=LBRoutingPathScopeChoices.ROOT,
        help_text="Which paths a set-path action rewrites: root (only /) or all (set_path must carry %[path]).",
    )
    exclude_paths: ArrayField[list[str]] = ArrayField(
        models.CharField(max_length=128),
        default=list,
        blank=True,
        help_text="Path prefixes an all-paths set-path leaves untouched (HAProxy !path_beg), e.g. /api, /assets.",
    )

    # ── http-request return: the edge answers itself (status, content type, body) ──
    return_status: models.PositiveSmallIntegerField[int] = models.PositiveSmallIntegerField(
        default=200, help_text="HTTP status of an http-request return action."
    )
    return_content_type: models.CharField[str] = models.CharField(
        max_length=128, blank=True, help_text='Content-Type of an http-request return action, e.g. "text/plain".'
    )
    return_body: models.TextField[str] = models.TextField(
        blank=True,
        help_text="Body of an http-request return action (e.g. an MTA-STS policy). Rendered as one quoted "
        "HAProxy string: newlines become \\n, so keep it small.",
    )
    match_path: models.CharField[str] = models.CharField(
        max_length=128,
        blank=True,
        help_text="Path prefix a return or use_backend action also requires (HAProxy path_beg, ANDed with the "
        'match), e.g. "/robots.txt" so a dev host answers only that path at the edge, or "/linphone/" so one '
        "host routes each path to its own pool.",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["listener", "order"]
        verbose_name = "LB Routing Rule"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(fields=["listener", "order"], name="lb_acl_routing_rule_listener_order"),
        )

    def __str__(self) -> str:
        if self.action_type == LBRoutingActionTypeChoices.USE_BACKEND:
            path = f" path {self.match_path}" if self.match_path else ""
            return f"{self.listener}: {self.match_type} {self.pattern}{path} → {self.target_pool}"
        if self.action_type == LBRoutingActionTypeChoices.DEFAULT_BACKEND:
            return f"{self.listener}: default_backend → {self.target_pool}"
        if self.action_type == LBRoutingActionTypeChoices.REDIRECT:
            return f"{self.listener}: redirect {self.redirect_rule}"
        if self.action_type == LBRoutingActionTypeChoices.SET_PATH_REQUEST:
            scope = " (all paths)" if self.path_scope == LBRoutingPathScopeChoices.ALL else ""
            return f"{self.listener}: set-path {self.set_path} if {self.match_type} {self.pattern}{scope}"
        if self.action_type == LBRoutingActionTypeChoices.RETURN_REQUEST:
            path = f" path {self.match_path}" if self.match_path else ""
            return f"{self.listener}: return {self.return_status} if {self.match_type} {self.pattern}{path}"
        return f"{self.listener}: {self.action_type} {self.header_name}={self.header_value}"

    def clean(self) -> None:
        super().clean()
        if self.action_type != LBRoutingActionTypeChoices.SET_PATH_REQUEST and (
            self.path_scope != LBRoutingPathScopeChoices.ROOT or self.exclude_paths
        ):
            raise ValidationError({"path_scope": "Only a set-path action scopes or excludes paths."})
        if self.match_path and self.action_type not in (
            LBRoutingActionTypeChoices.RETURN_REQUEST,
            LBRoutingActionTypeChoices.USE_BACKEND,
        ):
            raise ValidationError({"match_path": "Only a return or use_backend action matches a path."})
        if self.match_path and not self.match_path.startswith("/"):
            raise ValidationError({"match_path": 'A path starts with "/".'})
        if self.action_type == LBRoutingActionTypeChoices.USE_BACKEND:
            if not self.target_pool_id:
                raise ValidationError({"target_pool": "Required for a use_backend action."})
            if not self.match_type:
                raise ValidationError({"match_type": "Required for a use_backend action."})
        elif self.action_type == LBRoutingActionTypeChoices.DEFAULT_BACKEND:
            # Catch-all: only the target pool matters; no ACL/match is used.
            if not self.target_pool_id:
                raise ValidationError({"target_pool": "Required for a default_backend action."})
        elif self.action_type == LBRoutingActionTypeChoices.REDIRECT:
            if not self.redirect_rule:
                raise ValidationError({"redirect_rule": "Required for a redirect action."})
        elif self.action_type == LBRoutingActionTypeChoices.SET_PATH_REQUEST:
            if not self.set_path:
                raise ValidationError({"set_path": "Required for a set-path action."})
            if not self.match_type:
                raise ValidationError(
                    {"match_type": "Required for a set-path action (scope the rewrite to a host/path)."}
                )
            self._clean_path_scope()
        elif self.action_type == LBRoutingActionTypeChoices.RETURN_REQUEST:
            if not self.match_type:
                raise ValidationError({"match_type": "Required for a return action (scope the answer to a host/path)."})
            if not self.return_content_type or not self.return_body:
                raise ValidationError({"return_body": "A return action needs a content type and a body."})
            if not 100 <= self.return_status <= 599:
                raise ValidationError({"return_status": "Must be an HTTP status (100-599)."})
        else:  # set-header request/response
            if not self.header_name:
                raise ValidationError({"header_name": "Required for a set-header action."})

    def _clean_path_scope(self):
        if self.path_scope == LBRoutingPathScopeChoices.ALL and "%[path]" not in self.set_path:
            raise ValidationError(
                {"set_path": "An all-paths rewrite must carry %[path], or every URL collapses to one page."}
            )
        if self.exclude_paths and self.path_scope != LBRoutingPathScopeChoices.ALL:
            raise ValidationError({"exclude_paths": "Only a path_scope=all rewrite excludes paths."})
        # HAProxy path_beg values are space-separated: whitespace inside an entry would split it silently.
        if any(not p.startswith("/") or any(c.isspace() for c in p) for p in self.exclude_paths):
            raise ValidationError(
                {"exclude_paths": "Each entry is a path prefix starting with / and holding no whitespace."}
            )
        if len(set(self.exclude_paths)) != len(self.exclude_paths):
            raise ValidationError({"exclude_paths": "Entries must be unique."})

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_load_balancing_acl:lbroutingrule", args=[self.pk])

    def get_match_type_color(self) -> str | None:
        return LBRoutingMatchTypeChoices.colors.get(self.match_type)

    def get_action_type_color(self) -> str | None:
        return LBRoutingActionTypeChoices.colors.get(self.action_type)


class LBAcl(NetBoxModel):
    """One HAProxy frontend ACL condition (a ``ha_acls`` entry), as a first-class ordered
    object on a ``netbox_load_balancing.Listener``.

    Modeled separately from ``LBRoutingRule`` (the actions) because the device's ``ha_acls``
    array and ``a_actionitems`` array are independent, and an ACL is NOT uniquely named:
    pfSense allows two ACLs with the same name but different expressions (e.g. an OR of
    host_contains + host_matches for the same domain). The action references an ACL by name,
    so a duplicate name simply ORs the conditions. Reproducing the live array byte-for-byte
    (for 0-diff adoption) therefore requires per-position ACL objects, which this provides."""

    listener: models.ForeignKey[Any] = models.ForeignKey(
        "netbox_load_balancing.Listener",
        on_delete=models.CASCADE,
        related_name="acls",
        help_text="The listener (frontend) this ACL lives on.",
    )
    order: models.PositiveIntegerField[int] = models.PositiveIntegerField(
        default=100, help_text="Position in the frontend's ha_acls array (the device id)."
    )
    name: models.CharField[str] = models.CharField(
        max_length=64,
        help_text="HAProxy ACL name (NOT unique — duplicates OR their conditions).",
    )
    match_type: models.CharField[str] = models.CharField(max_length=16, choices=LBRoutingMatchTypeChoices)
    pattern: models.CharField[str] = models.CharField(max_length=255, help_text="Match value (host/SNI/path).")
    case_sensitive: models.BooleanField[bool] = models.BooleanField(default=False)
    negate: models.BooleanField[bool] = models.BooleanField(
        default=False, help_text="Invert the match (HAProxy `not`)."
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["listener", "order"]
        verbose_name = "LB ACL"
        verbose_name_plural = "LB ACLs"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(fields=["listener", "order"], name="lb_acl_listener_order"),
        )

    def __str__(self) -> str:
        return f"{self.listener}[{self.order}]: {self.name} {self.match_type} {self.pattern}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_load_balancing_acl:lbacl", args=[self.pk])

    def get_match_type_color(self) -> str | None:
        return LBRoutingMatchTypeChoices.colors.get(self.match_type)


class LBListenerCertificate(NetBoxModel):
    """One SNI/TLS certificate bound to a ``netbox_load_balancing.Listener`` (the frontend),
    as a first-class ordered object.

    Reproduces the device's frontend certificate array position-for-position — pfSense
    ``ha_certificates`` (``[{ssl_certificate: <refid>}, ...]``) and OPNsense
    ``ssl_certificates`` (a comma-joined refid list). Modeling it natively (rather than
    leaving the frontend's cert set live-managed) is what lets an adopted frontend's SNI
    certs render at 0-diff AND lets a new Cloudflare/ACME cert be APPENDED to the frontend
    through the pipeline. ``ssl_certificate`` is the device cert-store refid: opaque and
    device-assigned (ACME issuance yields the refid, which is recorded here to bind it).
    ``certificate`` links the netbox-pki certificate the refid holds (N2, card 593)."""

    listener: models.ForeignKey[Any] = models.ForeignKey(
        "netbox_load_balancing.Listener",
        on_delete=models.CASCADE,
        related_name="certificates",
        help_text="The listener (frontend) this certificate is bound to.",
    )
    order: models.PositiveIntegerField[int] = models.PositiveIntegerField(
        default=100,
        help_text="Position in the frontend's ha_certificates / ssl_certificates array.",
    )
    ssl_certificate: models.CharField[str] = models.CharField(
        max_length=64,
        help_text="Device cert-store refid (pfSense/OPNsense-assigned, opaque). An "
        "ACME-issued cert's refid is recorded here to bind it onto the frontend.",
    )
    description: models.CharField[str] = models.CharField(
        max_length=200,
        blank=True,
        help_text="Human note — e.g. the FQDN this cert covers (not sent to the device).",
    )
    certificate: models.ForeignKey[PkiCertificate | None] = models.ForeignKey(
        "netbox_pki.PkiCertificate",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="listener_bindings",
        help_text="The netbox-pki certificate this refid holds (N2): pki owns certificate intent.",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["listener", "order"]
        verbose_name = "LB Listener Certificate"
        verbose_name_plural = "LB Listener Certificates"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(fields=["listener", "order"], name="lb_listener_cert_listener_order"),
        )

    def __str__(self) -> str:
        return f"{self.listener}[{self.order}]: {self.ssl_certificate}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_load_balancing_acl:lblistenercertificate", args=[self.pk])


class LBMemberHA(NetBoxModel):
    """The HA role of one member *within one backend pool* — the HAProxy ``backup`` keyword.

    The role belongs to the **membership**, not the member: ``backup`` is an attribute of a
    ``server`` line inside a ``backend``, and the same ``netbox_load_balancing.Member`` may be
    assigned to more than one pool. The upstream through-model ``MemberAssignment`` (which
    already carries ``weight`` and ``disabled``) is therefore the correct grain, and this is a
    satellite one-to-one on it rather than a field on ``Member`` — the third-party base plugin
    is not modified.

    Absence of a row means **active**, which is the device default. A row exists to declare a
    standby: the device emits ``backup`` on that server, so it takes traffic only once every
    non-backup member of the pool fails its health check. This is the failover primitive behind
    a client site's house mirror being registered in the primary's ingress pool.

    ``MemberAssignment`` also attaches members to a ``HealthMonitor``; ``backup`` is meaningless
    there, so ``clean()`` constrains the assignment to a ``Pool``."""

    if TYPE_CHECKING:
        assignment_id: int

    assignment: models.OneToOneField[Any] = models.OneToOneField(
        "netbox_load_balancing.MemberAssignment",
        on_delete=models.CASCADE,
        related_name="ha",
        help_text="The pool↔member assignment (the HAProxy server line) this role applies to.",
    )
    backup: models.BooleanField[bool] = models.BooleanField(
        default=True,
        help_text="Serve only when every non-backup member of the pool is down (HAProxy "
        "`backup`). A member with no LBMemberHA row is active.",
    )
    ssl_client_cert: models.CharField[str] = models.CharField(
        max_length=200,
        blank=True,
        default="",
        help_text="OPNsense trust-store refid of the client certificate this server presents "
        "for mTLS to an authenticated origin (HAProxy `crt` — e.g. the omg-edge→house "
        "Receiver Authenticated-Origin-Pull failover forward, CLOUDFLARE_LB.md §2133). "
        "Blank = present no client cert (unchanged behaviour).",
    )
    ssl_verify: models.BooleanField[bool] = models.BooleanField(
        default=True,
        help_text="Verify the backend server's TLS certificate (HAProxy `verify required` vs "
        "`verify none`). Only consulted when this server presents a client cert / is ssl; "
        "the device emits it alongside sslClientCertificate.",
    )
    member_port: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(65535)],
        help_text="Override the backend port for THIS server only (HAProxy `<ip>:<port>`). The "
        "netbox-load-balancing base plugin has a single Pool.member_port for every member; a "
        "standby that forwards to a different port than the pool's primaries sets it here — e.g. "
        "the §2133 omg-edge→house Receiver mTLS failover, where the primary WordPress members are "
        ":80 but the house-edge backup must reach the mTLS Receiver on :443. Null = use the pool's "
        "member_port (unchanged behaviour).",
    )
    description: models.CharField[str] = models.CharField(
        max_length=200,
        blank=True,
        help_text="Human note — e.g. what this standby is a mirror of (not sent to the device).",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["assignment"]
        verbose_name = "LB Member HA"
        verbose_name_plural = "LB Member HA"

    def __str__(self) -> str:
        return f"{self.assignment}: {'backup' if self.backup else 'active'}"

    def clean(self) -> None:
        super().clean()
        # Compare the content type rather than importing Pool: the limit_choices_to upstream is
        # itself expressed on (app_label, model), and a model-module import of a sibling plugin
        # runs before the app registry is populated.
        if self.assignment_id and self.assignment.assigned_object_type.model != "pool":
            raise ValidationError({"assignment": "The assignment must be to a Pool (a backend), not a health monitor."})

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_load_balancing_acl:lbmemberha", args=[self.pk])

    @property
    def member(self) -> Any:
        return self.assignment.member

    @property
    def pool(self) -> Any:
        return self.assignment.assigned_object


class LBHealthCheckTuning(NetBoxModel):
    """Satellite on ``netbox_load_balancing.HealthMonitor`` for HAProxy health-check
    timing parameters that the upstream base plugin does not model.

    These control how quickly a server is marked DOWN on failure and how quickly it
    recovers — the difference between a 10ms blip causing a 30s outage and being
    invisible."""

    monitor: models.OneToOneField[Any] = models.OneToOneField(
        "netbox_load_balancing.HealthMonitor",
        on_delete=models.CASCADE,
        related_name="tuning",
        help_text="The health monitor this tuning applies to.",
    )
    fall: models.PositiveIntegerField[int] = models.PositiveIntegerField(
        default=3,
        help_text="Consecutive failed checks to mark server DOWN (HAProxy `fall`).",
    )
    rise: models.PositiveIntegerField[int] = models.PositiveIntegerField(
        default=2,
        help_text="Consecutive successful checks to mark server UP (HAProxy `rise`).",
    )
    fast_interval: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Check interval (ms) during transitional state (HAProxy `fastinter`). "
        "Null = use the normal interval.",
    )
    down_interval: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Check interval (ms) while server is DOWN (HAProxy `downinter`). Null = use the normal interval.",
    )
    http_method: models.CharField[str] = models.CharField(
        max_length=16,
        blank=True,
        default="",
        help_text="HTTP method for health checks (GET, HEAD, OPTIONS). Empty = platform default.",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["monitor"]
        verbose_name = "LB Health Check Tuning"
        verbose_name_plural = "LB Health Check Tuning"

    def __str__(self) -> str:
        return f"{self.monitor}: fall={self.fall} rise={self.rise}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_load_balancing_acl:lbhealthchecktuning", args=[self.pk])


class LBBackendTuning(NetBoxModel):
    """Satellite on ``netbox_load_balancing.Pool`` (the backend) for retry, redispatch,
    custom pass-thru options, and health-check logging that the upstream base plugin
    does not model.

    ``custom_options`` is the HAProxy backend pass-thru: raw config lines injected after
    the generated config. Use for ``default-server`` overrides, ``option redispatch``,
    ``retry-on``, and any setting not covered by typed fields."""

    pool: models.OneToOneField[Any] = models.OneToOneField(
        "netbox_load_balancing.Pool",
        on_delete=models.CASCADE,
        related_name="tuning",
        help_text="The pool (backend) this tuning applies to.",
    )
    retries: models.PositiveIntegerField[int] = models.PositiveIntegerField(
        default=3,
        help_text="Number of retries on connection failure (HAProxy `retries`).",
    )
    redispatch: models.BooleanField[bool] = models.BooleanField(
        default=False,
        help_text="Re-dispatch failed request to another server (HAProxy `option redispatch`).",
    )
    retry_on: models.CharField[str] = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Conditions to retry on (HAProxy `retry-on`), e.g. "
        "'conn-failure empty-response response-timeout 0rtt-rejected'.",
    )
    log_health_checks: models.BooleanField[bool] = models.BooleanField(
        default=False,
        help_text="Log every health-check state transition (HAProxy `option log-health-checks`).",
    )
    http_check_path: models.CharField[str] = models.CharField(
        max_length=255,
        blank=True,
        default="/",
        help_text="URI path for HTTP health checks (HAProxy `http-check send uri`).",
    )
    http_check_method: models.CharField[str] = models.CharField(
        max_length=16,
        blank=True,
        default="",
        help_text="HTTP method for backend health checks (GET, HEAD, OPTIONS). Empty = platform default.",
    )
    custom_options: models.TextField[str] = models.TextField(
        blank=True,
        default="",
        help_text="Raw HAProxy config lines injected into the backend (pass-thru). "
        "One line per option, e.g. 'default-server inter 5000 fall 5 rise 1'.",
    )
    fallback_nocheck: models.BooleanField[bool] = models.BooleanField(
        default=False,
        help_text="Auto-generate a no-health-check clone backend + nbsrv() frontend ACL "
        "so traffic is attempted even when all servers are down (never 503).",
    )
    timeout_server: models.PositiveIntegerField[int] = models.PositiveIntegerField(
        default=EDGE_REQUEST_TIMEOUT_SECONDS,
        validators=[MinValueValidator(EDGE_REQUEST_TIMEOUT_SECONDS)],
        help_text="Seconds to wait for a backend response (HAProxy `timeout server`). Must exceed "
        "Cloudflare's fixed origin timeout so the edge never cuts a request first.",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["pool"]
        verbose_name = "LB Backend Tuning"
        verbose_name_plural = "LB Backend Tuning"

    def __str__(self) -> str:
        return f"{self.pool}: retries={self.retries}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_load_balancing_acl:lbbackendtuning", args=[self.pk])


class LBFrontendTuning(NetBoxModel):
    """Satellite on ``netbox_load_balancing.Listener`` (the frontend) for custom
    pass-thru options that the upstream base plugin does not model.

    ``custom_options`` is the HAProxy frontend pass-thru: raw config lines injected
    after the generated config. Use for ``nbsrv()`` ACLs, ``use_backend`` fallbacks,
    and any setting not covered by typed fields or routing rules."""

    listener: models.OneToOneField[Any] = models.OneToOneField(
        "netbox_load_balancing.Listener",
        on_delete=models.CASCADE,
        related_name="tuning",
        help_text="The listener (frontend) this tuning applies to.",
    )
    custom_options: models.TextField[str] = models.TextField(
        blank=True,
        default="",
        help_text="Raw HAProxy config lines injected into the frontend (pass-thru). One line per option.",
    )
    client_auth_cas: models.ManyToManyField[Any, Any] = models.ManyToManyField(
        "netbox_pki.PkiCertificateAuthority",
        blank=True,
        related_name="lb_frontend_tunings",
        help_text="CAs the frontend trusts for client-certificate (mTLS) auth, referenced on the "
        "device by each CA's trust_refid. Empty = the frontend's CA list stays live-managed. "
        "The verification policy is client_auth_verify.",
    )
    timeout_client: models.PositiveIntegerField[int] = models.PositiveIntegerField(
        default=EDGE_REQUEST_TIMEOUT_SECONDS,
        validators=[MinValueValidator(EDGE_REQUEST_TIMEOUT_SECONDS)],
        help_text="Seconds a client connection may stay inactive (HAProxy `timeout client`). Must "
        "exceed Cloudflare's fixed origin timeout so the edge never cuts a request first.",
    )
    client_cert_exempt_hosts: ArrayField[list[str]] = ArrayField(
        models.CharField(max_length=HOSTNAME_MAX_LENGTH, validators=[hostname_validator]),
        default=list,
        blank=True,
        help_text="Hosts the frontend lets through without a client certificate where it enforces "
        "one at the HTTP layer (e.g. a health-check host a CDN monitor probes). Empty = no exemption.",
    )
    client_auth_verify: models.CharField[str] = models.CharField(
        max_length=8,
        choices=LBClientAuthVerifyChoices,
        blank=True,
        default="",
        help_text="Client-certificate verification (mTLS, Cloudflare origin pull). Empty = the device's "
        "setting stays unmanaged. Typed home of the retired ssl_client_auth_verify custom field.",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["listener"]
        verbose_name = "LB Frontend Tuning"
        verbose_name_plural = "LB Frontend Tuning"

    def __str__(self) -> str:
        return f"{self.listener}: custom_options={'yes' if self.custom_options else 'no'}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_load_balancing_acl:lbfrontendtuning", args=[self.pk])
