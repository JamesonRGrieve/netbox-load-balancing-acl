# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from netbox.plugins import PluginMenu, PluginMenuButton, PluginMenuItem

from .menuperms import guarded

_routing = PluginMenuItem(
    link="plugins:netbox_load_balancing_acl:lbroutingrule_list",
    link_text="Routing Rules",
    buttons=[PluginMenuButton("plugins:netbox_load_balancing_acl:lbroutingrule_add", "Add", "mdi mdi-plus-thick")],
)

_acls = PluginMenuItem(
    link="plugins:netbox_load_balancing_acl:lbacl_list",
    link_text="ACLs",
    buttons=[PluginMenuButton("plugins:netbox_load_balancing_acl:lbacl_add", "Add", "mdi mdi-plus-thick")],
)

_certs = PluginMenuItem(
    link="plugins:netbox_load_balancing_acl:lblistenercertificate_list",
    link_text="Listener Certificates",
    buttons=[
        PluginMenuButton(
            "plugins:netbox_load_balancing_acl:lblistenercertificate_add",
            "Add",
            "mdi mdi-plus-thick",
        )
    ],
)

_member_ha = PluginMenuItem(
    link="plugins:netbox_load_balancing_acl:lbmemberha_list",
    link_text="Member HA",
    buttons=[PluginMenuButton("plugins:netbox_load_balancing_acl:lbmemberha_add", "Add", "mdi mdi-plus-thick")],
)

_frontend_tuning = PluginMenuItem(
    link="plugins:netbox_load_balancing_acl:lbfrontendtuning_list",
    link_text="Frontend Tuning",
    buttons=[PluginMenuButton("plugins:netbox_load_balancing_acl:lbfrontendtuning_add", "Add", "mdi mdi-plus-thick")],
)

_backend_tuning = PluginMenuItem(
    link="plugins:netbox_load_balancing_acl:lbbackendtuning_list",
    link_text="Backend Tuning",
    buttons=[PluginMenuButton("plugins:netbox_load_balancing_acl:lbbackendtuning_add", "Add", "mdi mdi-plus-thick")],
)

_health_check_tuning = PluginMenuItem(
    link="plugins:netbox_load_balancing_acl:lbhealthchecktuning_list",
    link_text="Health Check Tuning",
    buttons=[
        PluginMenuButton("plugins:netbox_load_balancing_acl:lbhealthchecktuning_add", "Add", "mdi mdi-plus-thick")
    ],
)

menu: PluginMenu = PluginMenu(
    label="Load Balancing ACL",
    groups=(
        ("Routing", (_routing, _acls, _certs)),
        ("High Availability", (_member_ha,)),
        ("Tuning", (_frontend_tuning, _backend_tuning, _health_check_tuning)),
    ),
    icon_class="mdi mdi-call-split",
)
menu = guarded(menu)
