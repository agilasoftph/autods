# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Website route /warranty-details (ADR-056).

The portal session is the logged-in user with a Portal User row on a Customer.
Guest and a blank user are redirected before any database read. This module
reads frappe.session.user and does not assign it. A Warranty Claim is shown
only when the Repair Order it names belongs to one of those customers.
"""

import frappe

from autods.service.warranty_details_rules import (
	portal_customers,
	portal_repair_order_names,
	visible_warranty_details,
)

no_cache = 1
sitemap = 0
no_sitemap = 1


def get_context(context):
	context.title = "Warranty Details"
	context.message = ""
	context.claims = []
	user = frappe.session.user
	if (user or "").strip() in ("", "Guest"):
		frappe.redirect("/login?redirect-to=/warranty-details")
	rows = frappe.db.get_all(
		"Portal User",
		filters={"user": user, "parenttype": "Customer"},
		fields=["user", "parent", "parenttype"],
	)
	preview = visible_warranty_details(user, rows, None, None)
	context.message = preview["message"]
	context.claims = preview["claims"]
	if context.message:
		return
	customers = portal_customers(user, rows)
	if not customers:
		return
	repair_orders = frappe.db.get_all(
		"Repair Order",
		filters={"customer": ["in", customers]},
		fields=["name", "customer", "failure_date", "coverage"],
	)
	order_names = portal_repair_order_names(user, rows, repair_orders)
	if not order_names:
		result = visible_warranty_details(user, rows, [], repair_orders)
		context.message = result["message"]
		context.claims = result["claims"]
		return
	claims = frappe.db.get_all(
		"Warranty Claim",
		filters={
			"repair_order": ["in", order_names],
			"docstatus": 1,
			"status": "Submitted",
		},
		fields=["name", "docstatus", "status", "repair_order"],
	)
	result = visible_warranty_details(user, rows, claims, repair_orders)
	context.message = result["message"]
	context.claims = result["claims"]
