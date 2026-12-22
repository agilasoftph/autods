# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Least-privilege AutoDS export rows for the principal app.

This module does not import Frappe. The principal contract accepts only the
fields named here. Customer contact, plate, cost, and ledger lines stay off.
"""

from autods.principal_management.principal_sync_rules import PrincipalSyncError, clean

DELIVERY_FIELDS = (
	"name",
	"docstatus",
	"posting_date",
	"chassis_number",
	"vehicle_unit",
	"make",
)
CLAIM_FIELDS = (
	"name",
	"docstatus",
	"repair_order",
	"vehicle_unit",
	"vehicle_chassis_number",
	"failure_date",
	"odometer",
	"coverage",
	"campaign",
	"failed_part_return",
)
RECEIVE_EXPORT_METHOD = "autods_principal.principal.integration.receive_export"
PING_METHOD = "autods_principal.principal.integration.ping"
EXPORT_METHOD = "autods.principal_management.principal_export.get_export"
INBOUND_METHOD = "autods.principal_management.principal_inbound.receive"
DECISIONS = ("Accepted", "Partial", "Rejected")


def require_site_identifier(value):
	text = clean(value)
	if not text:
		raise PrincipalSyncError("Site Identifier is required.")
	return text


def require_dealer_code(value):
	text = clean(value)
	if not text:
		raise PrincipalSyncError("Dealer Code is required.")
	return text


def delivery_row(*, name, docstatus, posting_date, chassis_number, vehicle_unit, make):
	chassis = clean(chassis_number) or clean(vehicle_unit)
	if not clean(name):
		raise PrincipalSyncError("Vehicle Delivery Note name is required.")
	if not chassis:
		raise PrincipalSyncError("Chassis is required.")
	if not clean(make):
		raise PrincipalSyncError("Vehicle Make is required.")
	if not clean(posting_date):
		raise PrincipalSyncError("Posting Date is required.")
	return {
		"name": clean(name),
		"docstatus": _docstatus(docstatus),
		"posting_date": str(posting_date)[:10],
		"chassis_number": chassis,
		"vehicle_unit": clean(vehicle_unit),
		"make": clean(make),
	}


def claim_row(
	*,
	name,
	docstatus,
	repair_order,
	vehicle_unit,
	vehicle_chassis_number,
	failure_date,
	odometer,
	coverage,
	campaign,
	failed_part_return,
):
	chassis = clean(vehicle_chassis_number) or clean(vehicle_unit)
	if not clean(name):
		raise PrincipalSyncError("Warranty Claim name is required.")
	if not clean(repair_order):
		raise PrincipalSyncError("Repair Order is required.")
	if not chassis:
		raise PrincipalSyncError("Chassis is required.")
	if not clean(failure_date):
		raise PrincipalSyncError("Failure Date is required.")
	return {
		"name": clean(name),
		"docstatus": _docstatus(docstatus),
		"repair_order": clean(repair_order),
		"vehicle_unit": clean(vehicle_unit),
		"vehicle_chassis_number": chassis,
		"failure_date": str(failure_date)[:10],
		"odometer": _odometer(odometer),
		"coverage": clean(coverage),
		"campaign": clean(campaign),
		"failed_part_return": 1 if failed_part_return else 0,
	}


def export_payload(*, site_identifier, dealer, deliveries, claims, allow_empty=False):
	site = require_site_identifier(site_identifier)
	dealer = require_dealer_code(dealer)
	delivery_rows = list(deliveries or ())
	claim_rows = list(claims or ())
	if not delivery_rows and not claim_rows and not allow_empty:
		raise PrincipalSyncError("The AutoDS export has no deliveries or claims.")
	return {
		"site_identifier": site,
		"dealer": dealer,
		"deliveries": delivery_rows,
		"claims": claim_rows,
	}


def inbound_decision(*, dealer_document_reference, decision):
	name = clean(dealer_document_reference)
	if not name:
		raise PrincipalSyncError("Warranty Claim name is required.")
	text = clean(decision)
	if text not in DECISIONS:
		raise PrincipalSyncError("Principal Decision must be Accepted, Partial, or Rejected.")
	return {"kind": "decision", "dealer_document_reference": name, "decision": text}


def inbound_target(*, vehicle_make, quantity):
	make = clean(vehicle_make)
	if not make:
		raise PrincipalSyncError("Vehicle Make is required.")
	if quantity in (None, ""):
		raise PrincipalSyncError("Quantity is required.")
	try:
		qty = int(quantity)
	except (TypeError, ValueError) as exc:
		raise PrincipalSyncError("Quantity must be a whole number of zero or more.") from exc
	if qty < 0:
		raise PrincipalSyncError("Quantity must be a whole number of zero or more.")
	return {"kind": "target", "vehicle_make": make, "quantity": qty}


def _docstatus(value):
	try:
		status = int(value)
	except (TypeError, ValueError) as exc:
		raise PrincipalSyncError("Docstatus must be submitted or cancelled.") from exc
	if status not in (1, 2):
		raise PrincipalSyncError("Only a submitted or cancelled document is a network fact.")
	return status


def _odometer(value):
	if value in (None, ""):
		return ""
	text = clean(value)
	if text.isdigit():
		return text
	raise PrincipalSyncError("Odometer must be a whole number of zero or more.")
