# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Publish submitted deliveries and claims for the principal app."""

from __future__ import annotations

import frappe

from autods.principal_management.principal_export_rules import (
	RECEIVE_EXPORT_METHOD,
	PrincipalSyncError,
	claim_export_rows,
	claim_row,
	delivery_row,
	export_payload,
	require_accepted_receive,
	require_dealer_code,
	require_site_identifier,
)
from autods.principal_management.principal_remote import remote_request
from autods.principal_management.principal_sync import connection_rows, write_log
from autods.principal_management.principal_sync_rules import enabled_connections, sync_allowed


def _settings():
	return frappe.get_single("Principal Settings")


def _site_and_dealer():
	settings = _settings()
	return require_site_identifier(settings.site_identifier), require_dealer_code(settings.dealer_code)


def _enabled_pairs():
	pairs = set()
	for row in enabled_connections(connection_rows()):
		pairs.add((row.get("company"), row.get("vehicle_make")))
	return pairs


def _unit_facts(vehicle_unit):
	if not vehicle_unit:
		return {}
	return (
		frappe.db.get_value(
			"Vehicle Unit",
			vehicle_unit,
			["code", "chassis_number", "make", "company"],
			as_dict=True,
		)
		or {}
	)


def collect_delivery(name):
	doc = frappe.get_doc("Vehicle Delivery Note", name)
	unit = _unit_facts(doc.vehicle_unit)
	return (
		delivery_row(
			name=doc.name,
			docstatus=doc.docstatus,
			posting_date=doc.posting_date,
			chassis_number=doc.chassis_number or unit.get("chassis_number") or unit.get("code"),
			vehicle_unit=doc.vehicle_unit,
			make=doc.make or unit.get("make"),
		),
		doc.company,
		doc.make or unit.get("make"),
	)


def collect_claim(name):
	doc = frappe.get_doc("Warranty Claim", name)
	unit = _unit_facts(doc.vehicle_unit)
	repair = frappe.get_doc("Repair Order", doc.repair_order)
	return (
		claim_row(
			name=doc.name,
			docstatus=doc.docstatus,
			repair_order=doc.repair_order,
			vehicle_unit=doc.vehicle_unit,
			vehicle_chassis_number=unit.get("chassis_number") or unit.get("code") or doc.vehicle_unit,
			failure_date=repair.failure_date,
			odometer=repair.odometer,
			coverage=repair.coverage,
			campaign=repair.campaign,
			failed_part_return=repair.failed_part_return,
		),
		repair.company,
		unit.get("make"),
	)


def build_export():
	site, dealer = _site_and_dealer()
	pairs = _enabled_pairs()
	deliveries = []
	claims = []
	for name in frappe.get_all("Vehicle Delivery Note", filters={"docstatus": ["in", [1, 2]]}, pluck="name"):
		try:
			row, company, make = collect_delivery(name)
		except PrincipalSyncError:
			continue
		if (company, make) in pairs:
			deliveries.append(row)
	for name in frappe.get_all("Warranty Claim", filters={"docstatus": ["in", [1, 2]]}, pluck="name"):
		try:
			row, company, make = collect_claim(name)
		except PrincipalSyncError:
			continue
		if (company, make) in pairs:
			claims.append(row)
	return export_payload(
		site_identifier=site,
		dealer=dealer,
		deliveries=deliveries,
		claims=claims,
		allow_empty=True,
	)


def _connection_for(company, make):
	matches = [
		row
		for row in enabled_connections(connection_rows())
		if row.get("company") == company and row.get("vehicle_make") == make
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
		response = remote_request(
			connection,
			"POST",
			f"/api/method/{RECEIVE_EXPORT_METHOD}",
			payload,
		)
		require_accepted_receive(response)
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


def _submitted_deliveries_for_claim(claim):
	rows = []
	for delivery_name in frappe.get_all("Vehicle Delivery Note", filters={"docstatus": 1}, pluck="name"):
		try:
			row, _company, _make = collect_delivery(delivery_name)
		except PrincipalSyncError:
			continue
		rows.append(row)
	deliveries, _claims = claim_export_rows(claim=claim, deliveries=rows)
	return deliveries


def notify_claim(name):
	try:
		row, company, make = collect_claim(name)
		if not _connection_for(company, make):
			return
		notify_principal(deliveries=_submitted_deliveries_for_claim(row), claims=[row])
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
