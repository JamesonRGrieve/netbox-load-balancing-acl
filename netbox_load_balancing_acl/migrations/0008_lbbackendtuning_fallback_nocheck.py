# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING

from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):

    dependencies: list[tuple[str, str]] = [
        ("netbox_load_balancing_acl", "0007_haproxy_tuning_satellites"),
    ]

    operations: list[Operation] = [
        migrations.AddField(
            model_name="lbbackendtuning",
            name="fallback_nocheck",
            field=models.BooleanField(
                default=False,
                help_text="Auto-generate a no-health-check clone backend + nbsrv() frontend ACL "
                "so traffic is attempted even when all servers are down (never 503).",
            ),
        ),
    ]
