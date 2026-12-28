# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Publish submitted deliveries and claims for the principal app."""

from __future__ import annotations

import frappe

from autods.principal_management.principal_export_rules import (
	REASON_DRAFT,
	RECEIVE_EXPORT_METHOD,
	PrincipalSyncError,
	claim_row,
	classify_export_error,
	delivery_row,
	diagnostic_record,
	enabled_scope_pairs,
	export_payload,
	require_dealer_code,
	require_site_identifier,
	resolve_claim_vehicle,
	scope_mismatch,
)
from autods.principal_management.principal_remote import remote_request
from autods.principal_management.principal_sync import connection_rows, write_log
from autods.principal_management.principal_sync_rules import clean, enabled_connections, sync_allowed


def _settings():
	return frappe.get_single("Principal Settings")


def _site_and_dealer():
	settings = _settings()
	return require_site_identifier(settings.site_identifier), require_dealer_code(settings.dealer_code)


def _enabled_pairs():
	return enabled_scope_pairs(connection_rows())


def _unit_facts(vehicle_unit):
	if not vehicle_unit:
		return {}
	return (
		frappe.db.get_value(
			"Vehicle Unit",
			vehicle_unit,
			["code", "chassis_number", "make", "company", "vehicle_delivery_note"],
			as_dict=True,
		)
		or {}
	)


def _delivery_facts(delivery_note):
	if not delivery_note:
		return {}
	return (
		frappe.db.get_value(
			"Vehicle Delivery Note",
			delivery_note,
			["name", "vehicle_unit", "make"],
			as_dict=True,
		)
		or {}
	)


def collect_delivery(name):
	if not frappe.db.exists("Vehicle Delivery Note", name):
		raise PrincipalSyncError("Vehicle Delivery Note was not found.")
	doc = frappe.get_doc("Vehicle Delivery Note", name)
	unit = _unit_facts(doc.vehicle_unit)
	make = doc.make or unit.get("make")
	return (
		delivery_row(
			name=doc.name,
			docstatus=doc.docstatus,
			posting_date=doc.posting_date,
			chassis_number=doc.chassis_number or unit.get("chassis_number") or unit.get("code"),
			vehicle_unit=doc.vehicle_unit,
			make=make,
		),
		doc.company,
		make,
	)


def _claim_facts(name):
	if not frappe.db.exists("Warranty Claim", name):
		raise PrincipalSyncError("Warranty Claim was not found.")
	doc = frappe.get_doc("Warranty Claim", name)
	if not doc.repair_order:
		raise PrincipalSyncError("Repair Order is required.")
	if not frappe.db.exists("Repair Order", doc.repair_order):
		raise PrincipalSyncError("Repair Order was not found.")
	repair = frappe.get_doc("Repair Order", doc.repair_order)
	unit = _unit_facts(doc.vehicle_unit)
	repair_unit = _unit_facts(repair.vehicle_unit) if repair.vehicle_unit != doc.vehicle_unit else unit
	delivery = _delivery_facts(unit.get("vehicle_delivery_note") or repair_unit.get("vehicle_delivery_note"))
	vehicle = resolve_claim_vehicle(
		claim_vehicle_unit=doc.vehicle_unit,
		repair_vehicle_unit=repair.vehicle_unit,
		unit_found=bool(unit),
		unit_make=unit.get("make"),
		unit_company=unit.get("company"),
		unit_chassis=unit.get("chassis_number"),
		unit_code=unit.get("code"),
		repair_unit_found=bool(repair_unit),
		repair_unit_make=repair_unit.get("make"),
		repair_unit_company=repair_unit.get("company"),
		repair_unit_chassis=repair_unit.get("chassis_number"),
		repair_unit_code=repair_unit.get("code"),
		delivery_name=delivery.get("name"),
		delivery_vehicle_unit=delivery.get("vehicle_unit"),
		delivery_make=delivery.get("make"),
	)
	company = repair.company
	unit_company = vehicle.get("company")
	if unit_company and company and unit_company != company:
		raise PrincipalSyncError("Vehicle Unit company differs from the Repair Order company.")
	return doc, repair, vehicle, company, vehicle.get("make")


def collect_claim(name):
	doc, repair, vehicle, company, make = _claim_facts(name)
	return (
		claim_row(
			name=doc.name,
			docstatus=doc.docstatus,
			repair_order=doc.repair_order,
			vehicle_unit=vehicle.get("vehicle_unit"),
			vehicle_chassis_number=vehicle.get("chassis"),
			failure_date=repair.failure_date,
			odometer=repair.odometer,
			coverage=repair.coverage,
			campaign=repair.campaign,
			failed_part_return=repair.failed_part_return,
		),
		company,
		make,
	)


def _evaluate_claim(name):
	company = ""
	make = ""
	docstatus = _stored_docstatus("Warranty Claim", name)
	try:
		doc, repair, vehicle, company, make = _claim_facts(name)
		docstatus = doc.docstatus
		row = claim_row(
			name=doc.name,
			docstatus=doc.docstatus,
			repair_order=doc.repair_order,
			vehicle_unit=vehicle.get("vehicle_unit"),
			vehicle_chassis_number=vehicle.get("chassis"),
			failure_date=repair.failure_date,
			odometer=repair.odometer,
			coverage=repair.coverage,
			campaign=repair.campaign,
			failed_part_return=repair.failed_part_return,
		)
	except PrincipalSyncError as exc:
		category, reason = classify_export_error(exc)
		return None, diagnostic_record(
			document_type="Warranty Claim",
			name=name,
			docstatus=docstatus,
			eligible=False,
			company=company,
			vehicle_make=make,
			category=category,
			reason=reason,
		)
	mismatch = scope_mismatch(company, make, _enabled_pairs())
	if mismatch:
		return None, diagnostic_record(
			document_type="Warranty Claim",
			name=name,
			docstatus=docstatus,
			eligible=False,
			company=company,
			vehicle_make=make,
			category=mismatch["category"],
			reason=mismatch["reason"],
		)
	return row, diagnostic_record(
		document_type="Warranty Claim",
		name=name,
		docstatus=docstatus,
		eligible=True,
		company=company,
		vehicle_make=make,
	)


def _evaluate_document(document_type, name, collector):
	company = ""
	make = ""
	try:
		row, company, make = collector(name)
	except PrincipalSyncError as exc:
		category, reason = classify_export_error(exc)
		return None, diagnostic_record(
			document_type=document_type,
			name=name,
			docstatus=_stored_docstatus(document_type, name),
			eligible=False,
			company=company,
			vehicle_make=make,
			category=category,
			reason=reason,
		)
	mismatch = scope_mismatch(company, make, _enabled_pairs())
	if mismatch:
		return None, diagnostic_record(
			document_type=document_type,
			name=name,
			docstatus=row.get("docstatus"),
			eligible=False,
			company=company,
			vehicle_make=make,
			category=mismatch["category"],
			reason=mismatch["reason"],
		)
	return row, diagnostic_record(
		document_type=document_type,
		name=name,
		docstatus=row.get("docstatus"),
		eligible=True,
		company=company,
		vehicle_make=make,
	)


def _stored_docstatus(document_type, name):
	return frappe.db.get_value(document_type, name, "docstatus")


def _draft_diagnostics(document_type):
	rows = []
	for name in frappe.get_all(document_type, filters={"docstatus": 0}, pluck="name"):
		rows.append(
			diagnostic_record(
				document_type=document_type,
				name=name,
				docstatus=0,
				eligible=False,
				category=REASON_DRAFT,
				reason="Draft documents are excluded from the principal export.",
			)
		)
	return rows


def _export_documents(*, include_drafts=False):
	deliveries = []
	claims = []
	delivery_notes = []
	claim_notes = []
	for name in frappe.get_all("Vehicle Delivery Note", filters={"docstatus": ["in", [1, 2]]}, pluck="name"):
		row, note = _evaluate_document("Vehicle Delivery Note", name, collect_delivery)
		delivery_notes.append(note)
		if row:
			deliveries.append(row)
	for name in frappe.get_all("Warranty Claim", filters={"docstatus": ["in", [1, 2]]}, pluck="name"):
		row, note = _evaluate_claim(name)
		claim_notes.append(note)
		if row:
			claims.append(row)
	if include_drafts:
		delivery_notes.extend(_draft_diagnostics("Vehicle Delivery Note"))
		claim_notes.extend(_draft_diagnostics("Warranty Claim"))
	return deliveries, claims, delivery_notes, claim_notes


def build_export():
	site, dealer = _site_and_dealer()
	deliveries, claims, _delivery_notes, _claim_notes = _export_documents()
	return export_payload(
		site_identifier=site,
		dealer=dealer,
		deliveries=deliveries,
		claims=claims,
		allow_empty=True,
	)


def build_export_diagnostics():
	site, dealer = _site_and_dealer()
	deliveries, claims, delivery_notes, claim_notes = _export_documents(include_drafts=True)
	exported = [row for row in delivery_notes + claim_notes if row.get("eligible")]
	skipped = [row for row in delivery_notes + claim_notes if not row.get("eligible")]
	return {
		"site_identifier": site,
		"dealer": dealer,
		"exported_delivery_count": len(deliveries),
		"exported_claim_count": len(claims),
		"skipped_delivery_count": len([row for row in delivery_notes if not row.get("eligible")]),
		"skipped_claim_count": len([row for row in claim_notes if not row.get("eligible")]),
		"exported_count": len(exported),
		"skipped_count": len(skipped),
		"deliveries": delivery_notes,
		"claims": claim_notes,
	}


def _connection_for(company, make):
	matches = [
		row
		for row in enabled_connections(connection_rows())
		if clean(row.get("company")) == clean(company) and clean(row.get("vehicle_make")) == clean(make)
	]
	if len(matches) != 1:
		return None
	return matches[0]


def notify_principal(*, deliveries=(), claims=()):
	settings = _settings()
	if not settings.auto_sync:
		return
	site, dealer = _site_and_dealer()
	groups = {}
	for row in deliveries or ():
		_built, company, make = collect_delivery(row["name"])
		groups.setdefault((company, make), {"deliveries": [], "claims": []})["deliveries"].append(row)
	for row in claims or ():
		_built, company, make = collect_claim(row["name"])
		groups.setdefault((company, make), {"deliveries": [], "claims": []})["claims"].append(row)
	if not groups:
		raise PrincipalSyncError("The AutoDS export has no deliveries or claims.")
	for (company, make), grouped in groups.items():
		connection = _connection_for(company, make)
		if not connection:
			raise PrincipalSyncError("No enabled Principal Connection matches this company and make.")
		sync_allowed(auto_sync=settings.auto_sync, last_connect_ok=connection.get("last_connect_ok"))
		payload = export_payload(
			site_identifier=site,
			dealer=dealer,
			deliveries=grouped["deliveries"],
			claims=grouped["claims"],
		)
		remote_request(
			connection,
			"POST",
			f"/api/method/{RECEIVE_EXPORT_METHOD}",
			payload,
		)
		write_log(
			direction="Out",
			document_type="Principal Settings",
			local_name=dealer,
			remote_name=site,
			outcome="Success",
			message="Export sent.",
			secrets=(connection.get("api_key"), connection.get("api_secret")),
		)


def notify_delivery(name):
	try:
		row, company, make = collect_delivery(name)
		if not _connection_for(company, make):
			return
		notify_principal(deliveries=[row])
	except Exception as exc:
		write_log(
			direction="Out",
			document_type="Vehicle Delivery Note",
			local_name=name,
			remote_name="",
			outcome="Failed",
			message=str(exc),
		)


def notify_claim(name):
	try:
		row, company, make = collect_claim(name)
		if not _connection_for(company, make):
			return
		notify_principal(claims=[row])
	except Exception as exc:
		write_log(
			direction="Out",
			document_type="Warranty Claim",
			local_name=name,
			remote_name="",
			outcome="Failed",
			message=str(exc),
		)


@frappe.whitelist()
def get_export():
	if frappe.session.user == "Guest":
		frappe.throw("Sign in to read the principal export.")
	if not frappe.has_permission("Vehicle Delivery Note", "read") or not frappe.has_permission(
		"Warranty Claim", "read"
	):
		frappe.throw("This user cannot read the principal export.")
	try:
		return build_export()
	except PrincipalSyncError as exc:
		frappe.throw(str(exc))


@frappe.whitelist()
def get_export_diagnostics():
	frappe.only_for("System Manager")
	if not frappe.has_permission("Vehicle Delivery Note", "read") or not frappe.has_permission(
		"Warranty Claim", "read"
	):
		frappe.throw("This user cannot read the principal export.")
	try:
		return build_export_diagnostics()
	except PrincipalSyncError as exc:
		frappe.throw(str(exc))
