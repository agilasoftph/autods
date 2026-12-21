# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read Principal Settings brand and write it onto the existing desk icon.

The Desktop Icon record stays named Principal Management, so migrate still
finds ``desktop_icon/principal_management.json``. The desk shows ``label``.
"""

from __future__ import annotations

import frappe
from frappe.desk.doctype.desktop_icon.desktop_icon import clear_every_users_desktop_icons

from autods.principal_management.principal_settings_rules import (
	DEFAULT_DESK_ICON_NAME,
	desk_icon_name,
)

ICON = DEFAULT_DESK_ICON_NAME


def read_desk_icon_name():
	"""Return the desk icon name from Principal Settings brand."""
	brand = None
	if frappe.db.exists("DocType", "Principal Settings"):
		brand = frappe.db.get_single_value("Principal Settings", "brand")
	return desk_icon_name(brand)


def apply_desk_icon_name():
	"""Set the existing Principal Management icon label to the brand."""
	if not frappe.db.exists("Desktop Icon", ICON):
		return read_desk_icon_name()
	name = read_desk_icon_name()
	current = frappe.db.get_value("Desktop Icon", ICON, "label")
	if current != name:
		frappe.db.set_value("Desktop Icon", ICON, "label", name, update_modified=False)
		clear_every_users_desktop_icons()
	return name
