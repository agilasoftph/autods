# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Accept a principal decision or target quantity from the principal app."""

from __future__ import annotations

import frappe

from autods.principal_management.principal_export_rules import (
	inbound_decision,
	inbound_target,
	require_dealer_identity,
)
from autods.principal_management.principal_sync import write_log
from autods.principal_management.principal_sync_rules import PrincipalSyncError, draft_target_action


@frappe.whitelist()
def receive(kind=None, dealer_document_reference=None, decision=None, vehicle_make=None, quantity=None):
	if frappe.session.user == "Guest":
		frappe.throw("Sign in to write a principal update.")
	settings = frappe.get_single("Principal Settings")
	try:
		require_dealer_identity(
			site_identifier=settings.site_identifier,
			dealer_code=settings.dealer_code,
			integration_enabled=settings.integration_enabled,
			connections=settings.connections,
			auto_sync=settings.auto_sync,
		)
	except PrincipalSyncError as exc:
		frappe.throw(str(exc))
	try:
		if kind == "decision":
			payload = inbound_decision(
				dealer_document_reference=dealer_document_reference,
				decision=decision,
			)
			return _write_decision(payload)
		if kind == "target":
			payload = inbound_target(vehicle_make=vehicle_make, quantity=quantity)
			return _write_target(payload)
		raise PrincipalSyncError("Principal update must be a decision or a target.")
	except PrincipalSyncError as exc:
		write_log(
			direction="In",
			document_type="Principal Settings",
			local_name=dealer_document_reference or vehicle_make or "",
			remote_name="",
			outcome="Failed",
			message=str(exc),
		)
		frappe.throw(str(exc))


def _write_decision(payload):
	claim_name = payload["dealer_document_reference"]
	if not frappe.db.exists("Warranty Claim", claim_name):
		raise PrincipalSyncError("Warranty Claim was not found.")
	claim = frappe.get_doc("Warranty Claim", claim_name)
	if not frappe.has_permission("Repair Order", "write", claim.repair_order):
		frappe.throw("This user cannot write the Repair Order decision.")
	frappe.db.set_value(
		"Repair Order",
		claim.repair_order,
		"principal_decision",
		payload["decision"],
		update_modified=False,
	)
	write_log(
		direction="In",
		document_type="Warranty Claim",
		local_name=claim_name,
		remote_name="",
		outcome="Success",
		message="Decision written.",
	)
	return payload["decision"]


def _write_target(payload):
	if not frappe.has_permission("Principal Target", "write"):
		frappe.throw("This user cannot write Principal Target.")
	make = payload["vehicle_make"]
	draft = frappe.db.get_value("Principal Target", {"vehicle_make": make, "docstatus": 0}, "name")
	submitted = frappe.db.get_value("Principal Target", {"vehicle_make": make, "docstatus": 1}, "name")
	action, name = draft_target_action(draft_name=draft, submitted_name=submitted)
	if action == "update":
		frappe.db.set_value("Principal Target", name, "quantity", payload["quantity"])
	else:
		doc = frappe.new_doc("Principal Target")
		doc.vehicle_make = make
		doc.quantity = payload["quantity"]
		doc.insert()
		name = doc.name
	write_log(
		direction="In",
		document_type="Principal Target",
		local_name=name,
		remote_name="",
		outcome="Success",
		message="Target quantity written.",
	)
	return name
