# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal site integration rules.

This module does not import Frappe. Controllers load documents and pass values in.
The principal site receives dealer exports and sends decisions and targets.
"""


class PrincipalIntegrationError(Exception):
	"""A principal integration step cannot proceed as given."""


DECISIONS = ("Accepted", "Partial", "Rejected")
REQUIRED_EXPORT_KEYS = ("site_identifier", "dealer", "deliveries", "claims")
REQUIRED_DELIVERY_KEYS = ("name", "docstatus", "posting_date", "chassis_number", "make")
REQUIRED_CLAIM_KEYS = ("name", "docstatus", "repair_order", "vehicle_chassis_number", "failure_date")


def clean(value):
	return " ".join(str(value or "").split())


def validate_export_payload(payload):
	"""Validate the incoming export payload from a dealer site."""
	if not payload or not isinstance(payload, dict):
		raise PrincipalIntegrationError("Export payload must be a non-empty object.")
	for key in REQUIRED_EXPORT_KEYS:
		if key not in payload:
			raise PrincipalIntegrationError(f"Export payload missing required key: {key}")
	if not clean(payload.get("site_identifier")):
		raise PrincipalIntegrationError("Site Identifier is required.")
	if not clean(payload.get("dealer")):
		raise PrincipalIntegrationError("Dealer Code is required.")
	deliveries = payload.get("deliveries")
	claims = payload.get("claims")
	if not isinstance(deliveries, list):
		raise PrincipalIntegrationError("Deliveries must be a list.")
	if not isinstance(claims, list):
		raise PrincipalIntegrationError("Claims must be a list.")
	return True


def validate_delivery_row(row):
	"""Validate a single delivery row from an export."""
	if not row or not isinstance(row, dict):
		raise PrincipalIntegrationError("Delivery row must be a non-empty object.")
	for key in REQUIRED_DELIVERY_KEYS:
		if not clean(row.get(key)) and key != "docstatus":
			raise PrincipalIntegrationError(f"Delivery row missing required key: {key}")
	docstatus = row.get("docstatus")
	if docstatus not in (1, 2):
		raise PrincipalIntegrationError("Delivery docstatus must be submitted (1) or cancelled (2).")
	return True


def validate_claim_row(row):
	"""Validate a single claim row from an export."""
	if not row or not isinstance(row, dict):
		raise PrincipalIntegrationError("Claim row must be a non-empty object.")
	for key in REQUIRED_CLAIM_KEYS:
		if not clean(row.get(key)) and key != "docstatus":
			raise PrincipalIntegrationError(f"Claim row missing required key: {key}")
	docstatus = row.get("docstatus")
	if docstatus not in (1, 2):
		raise PrincipalIntegrationError("Claim docstatus must be submitted (1) or cancelled (2).")
	return True


def validate_decision(decision):
	"""Validate a principal decision value."""
	text = clean(decision)
	if text not in DECISIONS:
		raise PrincipalIntegrationError("Decision must be Accepted, Partial, or Rejected.")
	return text


def validate_target_quantity(quantity):
	"""Validate a target quantity value."""
	if quantity in (None, ""):
		raise PrincipalIntegrationError("Quantity is required.")
	try:
		qty = int(quantity)
	except (TypeError, ValueError) as exc:
		raise PrincipalIntegrationError("Quantity must be a whole number of zero or more.") from exc
	if qty < 0:
		raise PrincipalIntegrationError("Quantity must be a whole number of zero or more.")
	return qty


def build_duplicate_key(*, doctype, name, site_identifier, dealer):
	"""Build a unique key for duplicate detection."""
	return f"{doctype}:{name}:{site_identifier}:{dealer}"


def normalize_chassis(value):
	"""Normalize a chassis number for comparison."""
	return clean(value).upper().replace("-", "").replace(" ", "")
