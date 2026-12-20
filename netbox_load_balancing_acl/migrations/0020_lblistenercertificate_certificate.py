# SPDX-License-Identifier: AGPL-3.0-or-later
"""N2 (card 593): a listener certificate links the netbox-pki certificate its device refid holds."""

from __future__ import annotations

from typing import TYPE_CHECKING

import django.db.models.deletion
from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [
        ("netbox_load_balancing_acl", "0019_frontend_tuning_client_auth_verify"),
        ("netbox_pki", "0003_pkicertificate_dns_provider"),
    ]

    operations: list[Operation] = [
        migrations.AddField(
            model_name="lblistenercertificate",
            name="certificate",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="listener_bindings",
                to="netbox_pki.pkicertificate",
            ),
        ),
    ]
