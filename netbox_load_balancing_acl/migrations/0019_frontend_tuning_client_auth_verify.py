# SPDX-License-Identifier: AGPL-3.0-or-later
# LBFrontendTuning.client_auth_verify: the typed home of the listener custom field ssl_client_auth_verify (N1, card
# 593). Schema only; values are copied by an API script. Hand-authored. Verify with makemigrations --check --dry-run.
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("netbox_load_balancing_acl", "0018_frontend_tuning_client_cert_exempt_hosts"),
    ]

    operations = [
        migrations.AddField(
            model_name="lbfrontendtuning",
            name="client_auth_verify",
            field=models.CharField(blank=True, default="", max_length=8),
        ),
    ]
