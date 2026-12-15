# netbox-load-balancing-acl — Agent Operating Guide

Adapted from `../netbox-data-link`'s `CLAUDE.md` (same engineering + test discipline),
re-targeted from switch L2 features to **load-balancer routing ACLs**.

`netbox-load-balancing-acl` is an **AGPL-3.0** NetBox 4.6 Django plugin that adds the **one
routing primitive** the third-party `netbox_load_balancing` plugin is missing: **host / SNI /
path → backend-pool routing rules** (HAProxy ACLs). `netbox_load_balancing` models the listener
(frontend) and the backend `Pool` but cannot express "traffic matching
`erp.zephyrex.ca` routes to pool X"; that intent used to fall back to unstructured
`config_context`. This plugin makes the ACL a real, choice-validated, REST/GraphQL-exposed row.

It **depends on `netbox_load_balancing`** (declared via `required_plugins`), and its single
model FKs that plugin's `Listener` and `Pool` models. (NB: the backend is `Pool` — upstream API
mount `pools`, 1-per-backend — NOT `VirtualIPPool`, which is the frontend VIP at `virtual-pools`.)

---

## Key Directives / Rules

### DO, ALWAYS:
- If functionality won't work without a parameter, make it a **required positional** parameter —
  never an optional one with an inline presence check.
- Any time you modify a source file, ensure its accompanying test under
  `netbox_load_balancing_acl/tests/` contains **comprehensive tests for the change WITHOUT
  MOCKS**, so `manage.py test netbox_load_balancing_acl` discovers them, and update any `.md` in
  the same directory that references the changed code.
- Write concise code (avoid obvious comments; use one-liners where possible).
- Critically analyze requirements and ask all necessary clarifying questions before implementing
  or refactoring.
- Phrase documentation for yourself (AI) and for autistic/ADHD humans: a clear architectural
  summary you could reconstruct the code from with 95% accuracy, with minimal snippets — **not**
  usage examples (the browsable REST/GraphQL schema is the usage reference).

### DO NOT, EVER, UNDER ANY CIRCUMSTANCE:
- Make assumptions, or answer with "is likely", "probably", or "might be".
- Use frame-local or thread-local state instead of passing data via parameters.
- Skip a failing test instead of fixing the root cause.
- Fix broken functionality while keeping the broken path as a fallback.
- Re-implement existing functionality in a second location to bypass the original.
- Use bandaid fixes instead of fixing the core functionality.
- **Mock the database, the ORM, the NetBox API test client, or any integration path.** Tests run
  against a **real test database** via NetBox's Django test framework — use real model instances
  (including real `netbox_load_balancing` `LBService`/`Listener`/`Pool`) and real API
  requests. Only pure utility functions may use mocks for isolation.

### Python / Django Guidelines:
- Import children of `datetime`: `from datetime import date` — **never** `import datetime` then
  `datetime.date`.
- Imports are package-relative inside `netbox_load_balancing_acl` (`from .models import
  LBRoutingRule`), never `from netbox_load_balancing_acl.models import ...`. Imports of the
  upstream plugin use its real package path (`from netbox_load_balancing.models import Listener`).
- Models inherit `netbox.models.NetBoxModel` (custom fields, tags, journaling, change logging,
  GraphQL — for free).
- **SPDX header on every source file**: `# SPDX-License-Identifier: AGPL-3.0-or-later`.

### Documentation Guidelines:
- Markdown docs are concise: reconstruct-the-code-with-95%-accuracy architectural summaries with
  minimal snippets, not usage tutorials.

---

## Architecture (NetBox 4.6 plugin)

| File | Responsibility |
|------|----------------|
| `__init__.py` | `PluginConfig` — name `netbox_load_balancing_acl`, `base_url='lb-acl'`, `required_plugins = ("netbox_load_balancing", "netbox_pki", "netbox_services")` (pki: `LBListenerCertificate.certificate`; services: typed ORM access through `netbox_services.orm`, card 593), min/max NetBox version |
| `choices.py` | `LBRoutingMatchTypeChoices`: host / sni / path_prefix |
| `models.py` | The single `LBRoutingRule` model (see §Model) |
| `migrations/` | hand-authored (NetBox disables `makemigrations` in prod); verify with `makemigrations --check --dry-run` on an ephemeral NetBox |
| `api/serializers.py`, `api/views.py`, `api/urls.py` | REST API (`NetBoxModelViewSet`) — endpoint `/api/plugins/lb-acl/routing-rules/` |
| `filtersets.py` | `NetBoxModelFilterSet`: filter by `listener_id`, `target_pool_id`, `match_type` |
| `tables.py`, `forms.py`, `navigation.py`, `views.py`, `urls.py` | UI layer |
| `graphql/` | GraphQL types (none shipped yet — `NetBoxModel` still exposes auto GraphQL) |

### Model — the routing-ACL SoT
- **LBRoutingRule** (`NetBoxModel`):
  - `listener` → FK `netbox_load_balancing.Listener`, `on_delete=CASCADE` — the frontend the ACL
    lives on.
  - `match_type` — `host` / `sni` / `path_prefix`.
  - `pattern` — the match value (`erp.zephyrex.ca`, `/api`).
  - `target_pool` → FK `netbox_load_balancing.Pool`, `on_delete=PROTECT` — backend server pool
    matching traffic routes to (the upstream `pools` mount; NOT `VirtualIPPool`, the frontend VIP
    at `virtual-pools` — the original FK conflated the two).
  - `order` — evaluation order (lower first).
  - `negate` — invert the match.
  - `return_status` / `return_content_type` / `return_body` — the answer of an `http-request_return`
    action (`clean()`: a match, a content type, a body, status 100-599).
  - `path_scope` (`root`/`all`, default `root`) / `exclude_paths` (ArrayField of path prefixes) — a
    set-path's reach (`clean()`: `all` needs `%[path]` in `set_path`; excludes need `all`, start with `/`,
    no whitespace, unique; other actions keep the defaults). Migration 0015.
  - `UniqueConstraint(listener, order)` — one rule per evaluation slot per listener.

- **LBListenerCertificate.certificate** (N2, card 593): optional PROTECT FK to the netbox-pki `PkiCertificate` the
  device refid in `ssl_certificate` holds (pki owns certificate intent; netbox_ssl retires). Filter `certificate_id`;
  migration 0020.
- **LBFrontendTuning** (1:1 `Listener`, auto-created by `signals.py`): `custom_options`, `client_auth_cas` (M2M `netbox_pki.PkiCertificateAuthority`), `timeout_client`, `client_cert_exempt_hosts`, `client_auth_verify` (`none`/`optional`/`required`, blank = the device's setting stays unmanaged; typed home of the retired listener custom field `ssl_client_auth_verify`, migration 0019). `client_cert_exempt_hosts` is the typed home of the listener custom field `aop_exempt_host`.

`listener` CASCADEs (drop the frontend, its ACLs go); `target_pool` is PROTECT (a referenced pool
cannot be deleted out from under a rule). The migration depends on `netbox_load_balancing`'s
latest migration so both target tables exist before `LBRoutingRule` is created.

---

## Testing (NO MOCKS — real DB, NetBox test framework)

- Tests live in `netbox_load_balancing_acl/tests/` (inside the package, so `manage.py test
  netbox_load_balancing_acl` discovers them and they ship with the plugin), one module per source
  module (`test_models.py`, `test_api.py`, `test_filtersets.py`).
- Build real upstream objects: an `LBService` (needs `name` + `reference`) backs a `Listener`
  (needs `name`, `service`, `port`); a `Pool` needs only `name`. A routing rule needs a
  fresh listener per `order` value to respect the `(listener, order)` constraint.
- Use NetBox's base classes from `utilities.testing`: `APIViewTestCases.APIViewTestCase` (composed
  CRUD mixins).
- **Test isolation**: Django wraps each test in a transaction against a per-run test database with
  automatic teardown.
- **Never skip a failing test** — fix the root cause; repair deficiencies starting with the
  lowest-hanging fruit.
- **Run**: `python /opt/netbox/app/netbox/manage.py test netbox_load_balancing_acl --keepdb -v2`
  (or `pytest` with `pytest-django` + `DJANGO_SETTINGS_MODULE=netbox.settings`).
- **Coverage bar**: the model, serializer, filterset, and view all have tests — including the
  uniqueness constraint, CASCADE from the listener, and PROTECT on the target pool.

---

## Licensing
- **AGPL-3.0-or-later**, SPDX header in every file (SOP → *Code Quality and Testing*).

## Gate and ratchets

Never run lint, type checks or tests on the desktop. The gate runs on a build runner under a Chief of Staff GO, on an
ephemeral NetBox at prod's release with every SI 186 plugin loaded (SOP *Testing a NetBox Plugin on a Build Runner*),
in two tiers; the slow tier runs only once the fast tier is green at that SHA.

- **Fast:** `tools/test_ratchet.py`, `ruff format --check` (zero diff, hard), then the measured metrics: `ruff check`,
  `basedpyright --strict` (app and tests counted apart), `--verifytypes` (needs `netbox_load_balancing_acl/py.typed`), `vulture
  --min-confidence 80` and `tools/ratchet.py scan`; then `tools/ratchet.py check fast`.
- **Slow:** `makemigrations netbox_load_balancing_acl --check --dry-run`, the suite under coverage (`[tool.coverage]` in
  `pyproject.toml`), then `tools/ratchet.py check slow` and `final`.

`.ratchet-baseline.json` holds every metric; a metric may improve and never regress. The gate never writes the
baseline: a seed or an improvement fails the run with the whole baseline printed between `RATCHET_BASELINE_BEGIN` and
`RATCHET_BASELINE_END`, and that block is committed as the new baseline. `tools/ratchet.py` and `tools/test_ratchet.py`
are byte-identical copies of netbox-host's reference (checked by md5); change them there first.
