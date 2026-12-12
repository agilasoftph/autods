# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Website route /appointment-request (ADR-058).

The portal session is the logged-in user with a Portal User row on a Customer.
Guest and a blank user are redirected before any database read. This module
reads frappe.session.user and does not assign it. A request inserts one draft
Service Appointment for a customer this login already has. It does not submit.
"""

import frappe

from autods.service.appointment_request_rules import (
	appointment_request,
	portal_customers,
	visible_appointment_requests,
)

no_cache = 1
sitemap = 0
no_sitemap = 1


def get_context(context):
	context.title = "Appointment Request"
	context.message = ""
	context.show_form = False
	context.created = ""
	context.customers = []
	context.appointments = []
	user = frappe.session.user
	if (user or "").strip() in ("", "Guest"):
		frappe.redirect("/login?redirect-to=/appointment-request")
	rows = frappe.db.get_all(
		"Portal User",
		filters={"user": user, "parenttype": "Customer"},
		fields=["user", "parent", "parenttype"],
	)
	posted = None
	if frappe.request.method == "POST":
		posted = {
			"customer": frappe.form_dict.get("customer"),
			"appointment_date": frappe.form_dict.get("appointment_date"),
			"appointment_start_time": frappe.form_dict.get("appointment_start_time"),
			"appointment_end_time": frappe.form_dict.get("appointment_end_time"),
			"subject": frappe.form_dict.get("subject"),
		}
	decision = appointment_request(user, rows, posted)
	context.message = decision["message"]
	context.show_form = decision["show_form"]
	context.customers = portal_customers(user, rows) if context.show_form else []
	if decision["appointment"]:
		doc = frappe.get_doc(decision["appointment"])
		doc.insert(ignore_permissions=True)
		context.created = doc.name
	if not context.show_form:
		return
	customers = context.customers
	if not customers:
		return
	appointments = frappe.db.get_all(
		"Service Appointment",
		filters={"customer": ["in", customers]},
		fields=["name", "customer", "appointment_date", "status", "docstatus"],
	)
	listed = visible_appointment_requests(user, rows, appointments)
	context.appointments = listed["appointments"]
	if not context.message and not context.created:
		context.message = listed["message"]
