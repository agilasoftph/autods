# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Website route /repair-history (ADR-055).

The portal session is the logged-in user with a Portal User row on a Customer.
Guest and a blank user are redirected before any database read. This module
reads frappe.session.user and does not assign it.
"""

import frappe

from autods.service.repair_history_rules import (
	portal_customers,
	qualifying_repair_type_codes,
	visible_repair_history,
)

no_cache = 1
sitemap = 0
no_sitemap = 1


def get_context(context):
	context.title = "Repair History"
	context.message = ""
	context.orders = []
	user = frappe.session.user
	if (user or "").strip() in ("", "Guest"):
		frappe.redirect("/login?redirect-to=/repair-history")
	rows = frappe.db.get_all(
		"Portal User",
		filters={"user": user, "parenttype": "Customer"},
		fields=["user", "parent", "parenttype"],
	)
	preview = visible_repair_history(user, rows, None, {})
	context.message = preview["message"]
	context.orders = preview["orders"]
	if context.message:
		return
	customers = portal_customers(user, rows)
	if not customers:
		return
	orders = frappe.db.get_all(
		"Repair Order",
		filters={
			"customer": ["in", customers],
			"docstatus": 1,
			"status": ["in", ["Draft", "Submitted", "Completed"]],
		},
		fields=["name", "docstatus", "status", "customer", "repair_date", "repair_type"],
	)
	codes = qualifying_repair_type_codes(user, rows, orders)
	descriptions = {}
	if codes:
		for type_row in frappe.db.get_all(
			"Repair Type",
			filters={"name": ["in", codes]},
			fields=["name", "description"],
		):
			code = (type_row.get("name") or "").strip()
			if code:
				descriptions[code] = type_row.get("description")
	result = visible_repair_history(user, rows, orders, descriptions)
	context.message = result["message"]
	context.orders = result["orders"]
