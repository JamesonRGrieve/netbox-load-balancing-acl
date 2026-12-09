# SPDX-License-Identifier: AGPL-3.0-or-later
# LBFrontendTuning.client_cert_exempt_hosts: hosts a frontend lets through without a client
# certificate where it enforces one at the HTTP layer (issue #1).
# Hand-authored. Verify with makemigrations --check --dry-run.
import django.contrib.postgres.fields
import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("netbox_load_balancing_acl", "0017_routing_rule_match_path"),
    ]

    operations = [
        migrations.AddField(
            model_name="lbfrontendtuning",
            name="client_cert_exempt_hosts",
            field=django.contrib.postgres.fields.ArrayField(
                base_field=models.CharField(
                    max_length=253,
                    validators=[
                        django.core.validators.RegexValidator(
                            "^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$",
                            "Enter a lower-case hostname, e.g. canary.example.com.",
                        )
                    ],
                ),
                blank=True,
                default=list,
                size=None,
            ),
        ),
    ]
