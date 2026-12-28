# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Least-privilege AutoDS export rows for the principal app.

This module does not import Frappe. The principal contract accepts only the
fields named here. Customer contact, plate, cost, and ledger lines stay off.
"""

from autods.principal_management.principal_sync_rules import PrincipalSyncError, clean, enabled_connections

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

REASON_EXPORTED = "exported"
REASON_DRAFT = "draft"
REASON_OUTSIDE_COMPANY = "outside_company_scope"
REASON_OUTSIDE_MAKE = "outside_make_scope"
REASON_MISSING_LINK = "missing_linked_record"
REASON_MISSING_FIELD = "missing_mandatory_field"
REASON_INVALID = "invalid_export_data"
REASON_UNRESOLVED_MAKE = "unresolved_vehicle_make"
REASON_CONFLICT = "conflicting_vehicle_identity"

SITE_IDENTIFIER_REQUIRED = (
	"Site Identifier is required when Principal integration is enabled, "
	"a Principal Connection exists, or Auto Sync is on. "
	"Enter the dealer site name stored on the principal Network Dealer."
)
DEALER_CODE_REQUIRED = (
	"Dealer Code is required when Principal integration is enabled, "
	"a Principal Connection exists, or Auto Sync is on. "
	"Enter the Network Dealer code on the principal site."
)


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


def integration_is_active(*, integration_enabled=0, connections=(), auto_sync=0):
	"""Return True when this site participates in a Principal network.

	Auto Sync is not the integration flag. Pull-based export stays available
	while Auto Sync is off. Existing connection rows still count as active so
	saved configurations keep their identity requirement.
	"""
	if integration_enabled:
		return True
	if connections:
		return True
	if auto_sync:
		return True
	return False


def require_dealer_identity(
	*,
	site_identifier,
	dealer_code,
	integration_enabled=0,
	connections=(),
	auto_sync=0,
):
	"""Require Site Identifier and Dealer Code when integration is active.

	A site that does not participate may leave both blank. Filling either
	field requires the other, so a partial identity cannot be saved.
	"""
	site = clean(site_identifier)
	dealer = clean(dealer_code)
	active = integration_is_active(
		integration_enabled=integration_enabled,
		connections=connections,
		auto_sync=auto_sync,
	)
	if not active and not site and not dealer:
		return "", ""
	if not site:
		raise PrincipalSyncError(SITE_IDENTIFIER_REQUIRED if active else "Site Identifier is required.")
	if not dealer:
		raise PrincipalSyncError(DEALER_CODE_REQUIRED if active else "Dealer Code is required.")
	return site, dealer


def enabled_scope_pairs(connections):
	pairs = set()
	for row in enabled_connections(connections):
		company = clean(row.get("company"))
		make = clean(row.get("vehicle_make"))
		if company and make:
			pairs.add((company, make))
	return pairs


def scope_mismatch(company, make, pairs):
	company = clean(company)
	make = clean(make)
	if (company, make) in pairs:
		return None
	companies = {pair[0] for pair in pairs}
	if company not in companies:
		return {
			"category": REASON_OUTSIDE_COMPANY,
			"reason": "Company is outside the enabled Principal Connection scope.",
		}
	return {
		"category": REASON_OUTSIDE_MAKE,
		"reason": "Vehicle Make is outside the enabled Principal Connection scope for this company.",
	}


def resolve_claim_vehicle(
	*,
	claim_vehicle_unit,
	repair_vehicle_unit,
	unit_found,
	unit_make,
	unit_company,
	unit_chassis,
	unit_code,
	repair_unit_found=False,
	repair_unit_make="",
	repair_unit_company="",
	repair_unit_chassis="",
	repair_unit_code="",
	delivery_name="",
	delivery_vehicle_unit="",
	delivery_make="",
):
	"""Resolve the claim vehicle without inventing a make.

	The claim Vehicle Unit is authoritative when present. The Repair Order
	must name the same unit. A blank unit make may fall back to the same
	unit on the Repair Order, or to the Vehicle Delivery Note named on that
	unit, only when those records refer to the same vehicle.
	"""
	claim_unit = clean(claim_vehicle_unit)
	repair_unit = clean(repair_vehicle_unit)
	if claim_unit and repair_unit and claim_unit != repair_unit:
		raise PrincipalSyncError("Warranty Claim and Repair Order name different vehicles.")
	vehicle_unit = claim_unit or repair_unit
	if not vehicle_unit:
		raise PrincipalSyncError("Vehicle Unit is required.")
	if claim_unit and not unit_found:
		raise PrincipalSyncError("Vehicle Unit was not found.")
	if repair_unit and repair_unit != claim_unit and not repair_unit_found:
		raise PrincipalSyncError("Repair Order Vehicle Unit was not found.")

	makes = []
	companies = []
	_collect_vehicle_fact(makes, unit_make)
	_collect_vehicle_fact(companies, unit_company)
	if repair_unit and repair_unit == vehicle_unit:
		_collect_vehicle_fact(makes, repair_unit_make)
		_collect_vehicle_fact(companies, repair_unit_company)
	delivery_unit = clean(delivery_vehicle_unit)
	if clean(delivery_name):
		if delivery_unit and delivery_unit != vehicle_unit:
			raise PrincipalSyncError("Vehicle Delivery Note names a different vehicle.")
		if delivery_unit == vehicle_unit:
			_collect_vehicle_fact(makes, delivery_make)

	make = _one_fact(makes, "Vehicle Make conflicts across linked vehicle records.")
	if not make:
		raise PrincipalSyncError("Vehicle Make cannot be resolved.")
	company = _one_fact(companies, "Vehicle company conflicts across linked vehicle records.")
	chassis = (
		clean(unit_chassis)
		or clean(unit_code)
		or clean(repair_unit_chassis)
		or clean(repair_unit_code)
		or vehicle_unit
	)
	return {
		"vehicle_unit": vehicle_unit,
		"make": make,
		"company": company,
		"chassis": chassis,
	}


def classify_export_error(exc):
	message = str(exc)
	if message in (
		"Vehicle Unit is required.",
		"Vehicle Unit was not found.",
		"Repair Order is required.",
		"Repair Order was not found.",
		"Repair Order Vehicle Unit was not found.",
		"Warranty Claim was not found.",
		"Vehicle Delivery Note was not found.",
	):
		return REASON_MISSING_LINK, message
	if message in (
		"Vehicle Make cannot be resolved.",
		"Vehicle Make is required.",
		"Vehicle Unit has no make.",
	):
		return REASON_UNRESOLVED_MAKE, message
	if "conflicts" in message or "different vehicle" in message or "differs" in message:
		return REASON_CONFLICT, message
	if message.endswith(" is required.") or message in (
		"Chassis is required.",
		"Failure Date is required.",
		"Posting Date is required.",
		"Repair Order has no company.",
	):
		return REASON_MISSING_FIELD, _mandatory_remediation(message)
	return REASON_INVALID, message


def diagnostic_record(
	*,
	document_type,
	name,
	docstatus,
	eligible,
	company="",
	vehicle_make="",
	category="",
	reason="",
):
	return {
		"document_type": document_type,
		"name": clean(name),
		"docstatus": docstatus,
		"eligible": 1 if eligible else 0,
		"company": clean(company),
		"vehicle_make": clean(vehicle_make),
		"category": category or (REASON_EXPORTED if eligible else ""),
		"reason": reason or ("Exported." if eligible else ""),
	}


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


def _collect_vehicle_fact(bucket, value):
	text = clean(value)
	if text and text not in bucket:
		bucket.append(text)


def _one_fact(values, conflict_message):
	if len(values) > 1:
		raise PrincipalSyncError(conflict_message)
	if not values:
		return ""
	return values[0]


def _mandatory_remediation(message):
	if message == "Failure Date is required.":
		return (
			"Failure Date is required. Set Failure Date on the linked Repair Order. "
			"The principal site rejects a claim with a blank Failure Date."
		)
	if message == "Chassis is required.":
		return "Chassis is required. Set Chassis Number or Code on the linked Vehicle Unit."
	if message == "Repair Order has no company.":
		return "Repair Order has no company. Set Company on the linked Repair Order."
	return message
