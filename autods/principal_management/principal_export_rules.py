# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Least-privilege AutoDS export rows for the principal app.

This module does not import Frappe. The principal contract accepts only the
fields named here. Customer contact, plate, cost, and ledger lines stay off.
"""

import ipaddress
import re
from urllib.parse import urlparse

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
PRINCIPAL_APP = "autods_principal"
HOST_LABEL = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def frappe_message(response):
	if isinstance(response, dict) and "message" in response:
		return response.get("message")
	return response


def require_site_identifier(value):
	text = clean(value)
	if not text:
		raise PrincipalSyncError("Site Identifier is required.")
	return require_site_hostname(text)


def require_site_hostname(value):
	"""Return a lowercase hostname. Reject a URL, port, path, or blank."""
	text = clean(value)
	if not text:
		raise PrincipalSyncError("Site Identifier is required.")
	lowered = text.lower()
	if "://" in lowered or lowered.startswith("http:") or lowered.startswith("https:"):
		raise PrincipalSyncError("Site Identifier must be a hostname, not a URL.")
	if any(mark in text for mark in ("/", "?", "#", "@", "\\", " ")):
		raise PrincipalSyncError("Site Identifier must be a hostname with no path.")
	if ":" in text:
		raise PrincipalSyncError("Site Identifier must be a hostname with no port.")
	parsed = urlparse("//" + text)
	if parsed.username or parsed.password or parsed.port or parsed.path or parsed.query or parsed.fragment:
		raise PrincipalSyncError("Site Identifier must be a hostname with no path or port.")
	host = (parsed.hostname or "").rstrip(".").lower()
	if not host:
		raise PrincipalSyncError("Site Identifier must be a hostname.")
	try:
		ipaddress.ip_address(host)
	except ValueError:
		pass
	else:
		raise PrincipalSyncError("Site Identifier must be a hostname.")
	labels = host.split(".")
	if len(host) > 253 or any(not HOST_LABEL.match(label) for label in labels):
		raise PrincipalSyncError("Site Identifier must be a hostname.")
	return host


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


def require_successful_ping(response):
	message = frappe_message(response)
	if message in (None, "", False, 0):
		raise PrincipalSyncError("Principal ping failed.")
	if isinstance(message, dict) and "ok" in message and not message.get("ok"):
		raise PrincipalSyncError("Principal ping failed.")
	return message


def principal_app_identified(response):
	message = frappe_message(response)
	return isinstance(message, dict) and clean(message.get("app")) == PRINCIPAL_APP


def connect_requires_remote_company(ping_response):
	"""Principal app sites have no Company DocType. Older ERPNext sites still do."""
	require_successful_ping(ping_response)
	return not principal_app_identified(ping_response)


def rejected_receive_reasons(message):
	reasons = []
	for item in (message or {}).get("exceptions") or ():
		if isinstance(item, dict):
			reason = clean(item.get("reason")) or clean(item.get("raw_line"))
		else:
			reason = clean(item)
		if reason:
			reasons.append(reason)
	return reasons


def require_accepted_receive(response):
	"""HTTP 200 is not success when the principal rejected a row."""
	message = frappe_message(response)
	if not isinstance(message, dict):
		return message
	try:
		rejected = int(message.get("rejected") or 0)
	except (TypeError, ValueError):
		rejected = 0
	if rejected <= 0:
		return message
	reasons = rejected_receive_reasons(message)
	detail = "; ".join(reasons) if reasons else f"{rejected} row(s) rejected."
	raise PrincipalSyncError(f"Principal rejected the export. {detail}")


def matching_submitted_deliveries(claim, deliveries):
	chassis = clean((claim or {}).get("vehicle_chassis_number"))
	unit = clean((claim or {}).get("vehicle_unit"))
	matched = []
	for row in deliveries or ():
		if int(row.get("docstatus") or 0) != 1:
			continue
		row_chassis = clean(row.get("chassis_number"))
		row_unit = clean(row.get("vehicle_unit"))
		if chassis and row_chassis == chassis:
			matched.append(row)
		elif unit and row_unit == unit:
			matched.append(row)
	return matched


def claim_export_rows(*, claim, deliveries):
	"""Send the matching submitted delivery with the claim when that delivery exists."""
	return matching_submitted_deliveries(claim, deliveries), [claim]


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
