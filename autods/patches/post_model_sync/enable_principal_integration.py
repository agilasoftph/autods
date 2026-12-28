# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Turn on Principal Integration Enabled for sites that already participate."""

import frappe


def execute():
	if not frappe.db.exists("DocType", "Principal Settings"):
		return
	if not frappe.get_meta("Principal Settings").has_field("integration_enabled"):
		return
	settings = frappe.get_single("Principal Settings")
	if settings.integration_enabled:
		return
	has_connections = bool(settings.get("connections"))
	has_identity = bool((settings.site_identifier or "").strip() and (settings.dealer_code or "").strip())
	if has_connections or has_identity or settings.auto_sync:
		frappe.db.set_single_value("Principal Settings", "integration_enabled", 1)
