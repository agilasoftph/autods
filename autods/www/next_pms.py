# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Website route /next-pms (ADR-059).

The portal session is the logged-in user with a Portal User row on a Customer.
Guest and a blank user are redirected before any database read. This module
reads frappe.session.user and does not assign it.
"""

import frappe

from autods.service.next_pms_rules import (
	NOT_A_PORTAL_USER,
	portal_customers,
	visible_next_pms,
)

no_cache = 1
sitemap = 0
no_sitemap = 1


def get_context(context):
	context.title = "Next PMS"
	context.message = ""
	user = frappe.session.user
	if (user or "").strip() in ("", "Guest"):
		frappe.redirect("/login?redirect-to=/next-pms")
	rows = frappe.db.get_all(
		"Portal User",
		filters={"user": user, "parenttype": "Customer"},
		fields=["user", "parent", "parenttype"],
	)
	preview = visible_next_pms(user, rows, None, None)
	if preview["message"] == NOT_A_PORTAL_USER:
		context.message = preview["message"]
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
		fields=["name", "docstatus", "status", "customer", "next_pms_date"],
	)
	result = visible_next_pms(user, rows, orders, frappe.utils.today())
	context.message = result["message"] or result["line"]
