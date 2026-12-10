# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Website route /customer-notice (ADR-040).

The portal session is the logged-in user with a Portal User row on a Customer.
Guest is redirected before any database read. This module reads
frappe.session.user and does not assign it.
"""

import frappe

from autods.service.customer_notice_rules import visible_customer_notices

no_cache = 1
sitemap = 0
no_sitemap = 1


def get_context(context):
	user = frappe.session.user
	if (user or "").strip() in ("", "Guest"):
		frappe.redirect("/login?redirect-to=/customer-notice")
	rows = frappe.db.get_all(
		"Portal User",
		filters={"user": user, "parenttype": "Customer"},
		fields=["user", "parent", "parenttype"],
	)
	preview = visible_customer_notices(user, rows, [], {}, {})
	context.message = preview["message"]
	context.notices = []
	context.title = "Customer Notices"
	if context.message:
		return
	notices = frappe.db.get_all(
		"Customer Notice",
		filters={"docstatus": 1},
		fields=["name", "docstatus", "service_appointment", "sales_invoice"],
	)
	appointment_customers, invoice_customers = _linked_customers(notices)
	result = visible_customer_notices(user, rows, notices, appointment_customers, invoice_customers)
	context.message = result["message"]
	context.notices = result["notices"]


def _linked_customers(notices):
	appointment_customers = {}
	invoice_customers = {}
	for notice in notices:
		appointment = (notice.get("service_appointment") or "").strip()
		invoice = (notice.get("sales_invoice") or "").strip()
		if appointment and not invoice and appointment not in appointment_customers:
			appointment_customers[appointment] = frappe.db.get_value(
				"Service Appointment", appointment, "customer"
			)
		elif invoice and not appointment and invoice not in invoice_customers:
			invoice_customers[invoice] = frappe.db.get_value("Sales Invoice", invoice, "customer")
	return appointment_customers, invoice_customers
