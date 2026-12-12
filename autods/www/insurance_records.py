# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Website route /insurance-records (ADR-057).

The portal session is the logged-in user with a Portal User row on a Customer.
Guest and a blank user are redirected before any database read. This module
reads frappe.session.user and does not assign it.
"""

import frappe

from autods.service.insurance_records_rules import portal_customers, visible_insurance_records

no_cache = 1
sitemap = 0
no_sitemap = 1


def get_context(context):
	context.title = "Insurance Records"
	context.message = ""
	context.orders = []
	user = frappe.session.user
	if (user or "").strip() in ("", "Guest"):
		frappe.redirect("/login?redirect-to=/insurance-records")
	rows = frappe.db.get_all(
		"Portal User",
		filters={"user": user, "parenttype": "Customer"},
		fields=["user", "parent", "parenttype"],
	)
	preview = visible_insurance_records(user, rows, None)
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
		fields=[
			"name",
			"docstatus",
			"status",
			"customer",
			"insurance_claim_no",
			"insurance",
			"insurance_company",
		],
	)
	result = visible_insurance_records(user, rows, orders)
	context.message = result["message"]
	context.orders = result["orders"]
