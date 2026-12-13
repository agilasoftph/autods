# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Website route /customer-portal (ADR-061).

The portal session is the logged-in user with a Portal User row on a Customer.
Guest and a blank user are redirected before any database read. This module
reads frappe.session.user and does not assign it.
"""

import frappe

from autods.service.customer_portal_rules import (
	NOT_A_PORTAL_USER,
	portal_customers,
	portal_repair_order_names,
	referenced_unit_names,
	visible_customer_portal,
)

no_cache = 1
sitemap = 0
no_sitemap = 1

_UNIT_FIELDS = [
	"name",
	"customer",
	"make",
	"model",
	"variant",
	"year_model",
	"color",
	"status",
]


def get_context(context):
	context.title = "Customer Portal"
	context.message = ""
	context.vehicles_message = ""
	context.vehicles = []
	context.counts = []
	context.details = []
	context.cards = []
	user = frappe.session.user
	if (user or "").strip() in ("", "Guest"):
		frappe.redirect("/login?redirect-to=/customer-portal")
	rows = frappe.db.get_all(
		"Portal User",
		filters={"user": user, "parenttype": "Customer"},
		fields=["user", "parent", "parenttype"],
	)
	preview = visible_customer_portal(
		user,
		rows,
		None,
		None,
		None,
		None,
		None,
		None,
		None,
		None,
	)
	if preview["message"] == NOT_A_PORTAL_USER:
		context.message = preview["message"]
		return
	customers = portal_customers(user, rows)
	if not customers:
		return
	units = frappe.db.get_all(
		"Vehicle Unit",
		filters={"customer": ["in", customers]},
		fields=_UNIT_FIELDS,
	)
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
			"vehicle_unit",
			"next_pms_date",
			"insurance_claim_no",
			"insurance",
			"insurance_company",
		],
	)
	appointments = frappe.db.get_all(
		"Service Appointment",
		filters={"customer": ["in", customers]},
		fields=["name", "customer", "vehicle_unit", "docstatus", "status"],
	)
	extra = referenced_unit_names(user, rows, units, orders, appointments)
	if extra:
		units = list(units) + frappe.db.get_all(
			"Vehicle Unit",
			filters={"name": ["in", extra]},
			fields=_UNIT_FIELDS,
		)
	order_names = portal_repair_order_names(user, rows, orders)
	if order_names:
		claims = frappe.db.get_all(
			"Warranty Claim",
			filters={
				"repair_order": ["in", order_names],
				"docstatus": 1,
				"status": "Submitted",
			},
			fields=["name", "docstatus", "status", "repair_order"],
		)
	else:
		claims = []
	notices = frappe.db.get_all(
		"Customer Notice",
		filters={"docstatus": 1},
		fields=["name", "docstatus", "service_appointment", "sales_invoice"],
	)
	appointment_customers, invoice_customers = _linked_customers(notices)
	result = visible_customer_portal(
		user,
		rows,
		units,
		orders,
		appointments,
		claims,
		notices,
		appointment_customers,
		invoice_customers,
		frappe.utils.today(),
	)
	context.message = result["message"]
	context.vehicles_message = result["vehicles_message"]
	context.vehicles = result["vehicles"]
	context.counts = result["counts"]
	context.details = result["details"]
	context.cards = result["cards"]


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
