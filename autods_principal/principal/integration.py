# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal site integration endpoints.

The principal site receives exports from dealer sites and can send decisions
and targets back. This module provides the API endpoints that dealer sites
call when syncing.

Endpoints:
- ping: Connection validation
- receive_export: Receive deliveries and claims from dealers
"""

import frappe
from frappe import _
from frappe.utils import now_datetime

from autods_principal.principal.integration_rules import (
	PrincipalIntegrationError,
	build_duplicate_key,
	clean,
	normalize_chassis,
	validate_claim_row,
	validate_decision,
	validate_delivery_row,
	validate_export_payload,
	validate_target_quantity,
)


def _write_sync_log(*, direction, document_type, local_name, remote_name, outcome, message, dealer=""):
	"""Write a Principal Sync Log record."""
	if not frappe.db.exists("DocType", "Principal Sync Log"):
		return None
	doc = frappe.get_doc(
		{
			"doctype": "Principal Sync Log",
			"direction": direction,
			"document_type": document_type,
			"local_name": local_name,
			"remote_name": remote_name,
			"outcome": outcome,
			"message": message[:500] if message else "",
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def _get_or_create_network_dealer(site_identifier, dealer_code):
	"""Get or create a Network Dealer record for the exporting site."""
	if not frappe.db.exists("DocType", "Network Dealer"):
		return None
	existing = frappe.db.get_value(
		"Network Dealer",
		{"site_identifier": site_identifier, "dealer_code": dealer_code},
		"name",
	)
	if existing:
		return existing
	doc = frappe.get_doc(
		{
			"doctype": "Network Dealer",
			"site_identifier": site_identifier,
			"dealer_code": dealer_code,
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def _stage_delivery(row, site_identifier, dealer_code, network_dealer):
	"""Stage a delivery record from the dealer export."""
	if not frappe.db.exists("DocType", "Network Delivery"):
		return None
	dup_key = build_duplicate_key(
		doctype="Vehicle Delivery Note",
		name=row["name"],
		site_identifier=site_identifier,
		dealer=dealer_code,
	)
	existing = frappe.db.get_value(
		"Network Delivery",
		{"duplicate_key": dup_key},
		"name",
	)
	if existing:
		doc = frappe.get_doc("Network Delivery", existing)
		doc.docstatus_at_source = row["docstatus"]
		doc.last_received_on = now_datetime()
		doc.save(ignore_permissions=True)
		return doc.name
	doc = frappe.get_doc(
		{
			"doctype": "Network Delivery",
			"duplicate_key": dup_key,
			"network_dealer": network_dealer,
			"dealer_document_name": row["name"],
			"chassis_number": normalize_chassis(row.get("chassis_number")),
			"vehicle_unit": clean(row.get("vehicle_unit")),
			"make": clean(row.get("make")),
			"posting_date": str(row.get("posting_date"))[:10],
			"docstatus_at_source": row["docstatus"],
			"last_received_on": now_datetime(),
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def _stage_claim(row, site_identifier, dealer_code, network_dealer):
	"""Stage a warranty claim record from the dealer export."""
	if not frappe.db.exists("DocType", "Network Warranty Claim"):
		return None
	dup_key = build_duplicate_key(
		doctype="Warranty Claim",
		name=row["name"],
		site_identifier=site_identifier,
		dealer=dealer_code,
	)
	existing = frappe.db.get_value(
		"Network Warranty Claim",
		{"duplicate_key": dup_key},
		"name",
	)
	if existing:
		doc = frappe.get_doc("Network Warranty Claim", existing)
		doc.docstatus_at_source = row["docstatus"]
		doc.last_received_on = now_datetime()
		doc.save(ignore_permissions=True)
		return doc.name
	doc = frappe.get_doc(
		{
			"doctype": "Network Warranty Claim",
			"duplicate_key": dup_key,
			"network_dealer": network_dealer,
			"dealer_document_name": row["name"],
			"chassis_number": normalize_chassis(row.get("vehicle_chassis_number")),
			"repair_order": clean(row.get("repair_order")),
			"failure_date": str(row.get("failure_date"))[:10],
			"odometer": clean(row.get("odometer")),
			"coverage": clean(row.get("coverage")),
			"campaign": clean(row.get("campaign")),
			"failed_part_return": 1 if row.get("failed_part_return") else 0,
			"docstatus_at_source": row["docstatus"],
			"last_received_on": now_datetime(),
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


@frappe.whitelist(allow_guest=False)
def ping():
	"""Connection validation endpoint.

	Returns the principal site identifier when successful.
	Requires authentication (allow_guest=False).
	"""
	if frappe.session.user == "Guest":
		frappe.throw(_("Sign in to access the principal site."))
	site_name = frappe.conf.get("site_name") or frappe.local.site
	return {"status": "ok", "site": site_name, "timestamp": str(now_datetime())}


@frappe.whitelist(allow_guest=False)
def receive_export(
	site_identifier=None,
	dealer=None,
	deliveries=None,
	claims=None,
):
	"""Receive a dealer export containing deliveries and claims.

	This endpoint receives the export payload from a dealer site's auto-sync
	or on-submit webhook. It stages the records for processing.

	Args:
		site_identifier: The dealer site name
		dealer: The dealer code
		deliveries: List of delivery records
		claims: List of warranty claim records

	Returns:
		dict: Summary of processed records
	"""
	if frappe.session.user == "Guest":
		frappe.throw(_("Sign in to submit dealer exports."))
	payload = {
		"site_identifier": site_identifier,
		"dealer": dealer,
		"deliveries": deliveries or [],
		"claims": claims or [],
	}
	try:
		validate_export_payload(payload)
	except PrincipalIntegrationError as exc:
		_write_sync_log(
			direction="In",
			document_type="Export",
			local_name="",
			remote_name=clean(site_identifier) or "",
			outcome="Failed",
			message=str(exc),
			dealer=clean(dealer) or "",
		)
		frappe.throw(_(str(exc)))

	site_id = clean(site_identifier)
	dealer_code = clean(dealer)
	network_dealer = None
	try:
		network_dealer = _get_or_create_network_dealer(site_id, dealer_code)
	except Exception:
		pass

	delivery_count = 0
	claim_count = 0
	errors = []

	for row in payload.get("deliveries") or []:
		try:
			validate_delivery_row(row)
			_stage_delivery(row, site_id, dealer_code, network_dealer)
			delivery_count += 1
		except PrincipalIntegrationError as exc:
			errors.append(f"Delivery {row.get('name')}: {exc}")
		except Exception as exc:
			errors.append(f"Delivery {row.get('name')}: {exc}")

	for row in payload.get("claims") or []:
		try:
			validate_claim_row(row)
			_stage_claim(row, site_id, dealer_code, network_dealer)
			claim_count += 1
		except PrincipalIntegrationError as exc:
			errors.append(f"Claim {row.get('name')}: {exc}")
		except Exception as exc:
			errors.append(f"Claim {row.get('name')}: {exc}")

	outcome = "Success" if not errors else "Partial"
	message = f"Received {delivery_count} deliveries, {claim_count} claims."
	if errors:
		message += f" Errors: {len(errors)}."
	_write_sync_log(
		direction="In",
		document_type="Export",
		local_name=network_dealer or "",
		remote_name=site_id,
		outcome=outcome,
		message=message,
		dealer=dealer_code,
	)
	return {
		"status": outcome.lower(),
		"deliveries_received": delivery_count,
		"claims_received": claim_count,
		"errors": errors[:10] if errors else [],
	}
