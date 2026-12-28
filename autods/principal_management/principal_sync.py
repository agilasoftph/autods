# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Dealer-side sync with the principal ERPNext. Money and stock stay local."""

from __future__ import annotations

import frappe

from autods.principal_management.principal_export_rules import require_dealer_identity
from autods.principal_management.principal_remote import (
	list_remote,
	logged_user,
	remote_company_exists,
)
from autods.principal_management.principal_sync_rules import (
	PRINCIPAL_MAKE_DOCTYPE,
	PRINCIPAL_MAKE_FIELDS,
	PrincipalSyncError,
	connect_ready,
	match_claim_connection,
	match_order_connection,
	next_catalog_status,
	redact_secrets,
	stop_missing_remote_document,
	sync_allowed,
)


def _settings():
	return frappe.get_single("Principal Settings")


def connection_rows():
	rows = []
	settings = _settings()
	for row in settings.get("connections") or []:
		rows.append(
			{
				"name": row.name,
				"company": row.company,
				"vehicle_make": row.vehicle_make,
				"supplier": row.supplier,
				"remote_url": row.remote_url,
				"remote_company": row.remote_company,
				"api_key": row.get_password("api_key") if row.api_key else "",
				"api_secret": row.get_password("api_secret") if row.api_secret else "",
				"remote_claim_doctype": row.remote_claim_doctype,
				"remote_order_doctype": row.remote_order_doctype,
				"remote_advisory_doctype": row.remote_advisory_doctype,
				"enabled": row.enabled,
				"last_connect_ok": row.last_connect_ok,
			}
		)
	return rows


def write_log(*, direction, document_type, local_name, remote_name, outcome, message, secrets=()):
	doc = frappe.get_doc(
		{
			"doctype": "Principal Sync Log",
			"direction": direction,
			"document_type": document_type,
			"local_name": local_name,
			"remote_name": remote_name,
			"outcome": outcome,
			"message": redact_secrets(message, secrets),
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def _connection_by_name(name):
	for row in connection_rows():
		if row["name"] == name:
			return row
	raise PrincipalSyncError("Principal Connection was not found.")


@frappe.whitelist()
def connect(connection_name):
	frappe.only_for("System Manager")
	settings = _settings()
	target = None
	for row in settings.connections:
		if row.name == connection_name:
			target = row
			break
	if not target:
		frappe.throw("Principal Connection was not found.")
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
	payload = {
		"company": target.company,
		"remote_company": target.remote_company,
		"remote_url": target.remote_url,
		"api_key": target.get_password("api_key") if target.api_key else "",
		"api_secret": target.get_password("api_secret") if target.api_secret else "",
		"enabled": target.enabled,
	}
	secrets = (payload["api_key"], payload["api_secret"])
	try:
		connect_ready(payload)
		user = logged_user(payload)
		if not user:
			raise PrincipalSyncError("Remote login failed.")
		if not remote_company_exists(payload):
			raise PrincipalSyncError("Remote Company was not found.")
		from autods.principal_management.principal_export_rules import PING_METHOD
		from autods.principal_management.principal_remote import remote_request

		remote_request(payload, "GET", f"/api/method/{PING_METHOD}")
		target.last_connect_ok = 1
		target.last_connect_message = "Connected."
		settings.save()
		write_log(
			direction="Connect",
			document_type="Principal Connection",
			local_name=target.name,
			remote_name=user,
			outcome="Success",
			message="Connected.",
			secrets=secrets,
		)
		return "Connected."
	except PrincipalSyncError as exc:
		message = redact_secrets(str(exc), secrets)
		target.last_connect_ok = 0
		target.last_connect_message = message
		settings.save()
		write_log(
			direction="Connect",
			document_type="Principal Connection",
			local_name=target.name,
			remote_name="",
			outcome="Failed",
			message=message,
			secrets=secrets,
		)
		frappe.throw(message)


def _claim_connection(claim):
	repair_company = frappe.db.get_value("Repair Order", claim.repair_order, "company")
	vehicle_unit = claim.vehicle_unit
	if not vehicle_unit and claim.repair_order:
		vehicle_unit = frappe.db.get_value("Repair Order", claim.repair_order, "vehicle_unit")
	vehicle_make = frappe.db.get_value("Vehicle Unit", vehicle_unit, "make") if vehicle_unit else ""
	vehicle_company = frappe.db.get_value("Vehicle Unit", vehicle_unit, "company") if vehicle_unit else ""
	if not vehicle_make and vehicle_unit:
		delivery_note = frappe.db.get_value("Vehicle Unit", vehicle_unit, "vehicle_delivery_note")
		if delivery_note:
			delivery_unit = frappe.db.get_value("Vehicle Delivery Note", delivery_note, "vehicle_unit")
			if delivery_unit == vehicle_unit:
				vehicle_make = frappe.db.get_value("Vehicle Delivery Note", delivery_note, "make")
	return match_claim_connection(
		repair_order=claim.repair_order,
		repair_company=repair_company,
		vehicle_make=vehicle_make,
		vehicle_company=vehicle_company,
		connections=connection_rows(),
	)


def preview_claim_connection(repair_order, vehicle_unit):
	try:
		repair_company = frappe.db.get_value("Repair Order", repair_order, "company") if repair_order else ""
		vehicle_make = frappe.db.get_value("Vehicle Unit", vehicle_unit, "make") if vehicle_unit else ""
		vehicle_company = frappe.db.get_value("Vehicle Unit", vehicle_unit, "company") if vehicle_unit else ""
		row = match_claim_connection(
			repair_order=repair_order,
			repair_company=repair_company,
			vehicle_make=vehicle_make,
			vehicle_company=vehicle_company,
			connections=connection_rows(),
		)
		if not row.get("last_connect_ok"):
			return "Connect has not succeeded."
		return f"Connection {row.get('company')} / {row.get('vehicle_make')} / {row.get('supplier')}"
	except PrincipalSyncError as exc:
		return str(exc)


def preview_order_connection(company, vehicle_make, supplier):
	try:
		row = match_order_connection(
			company=company,
			vehicle_make=vehicle_make,
			supplier=supplier,
			connections=connection_rows(),
		)
		if not row.get("last_connect_ok"):
			return "Connect has not succeeded."
		return f"Connection {row.get('company')} / {row.get('vehicle_make')} / {row.get('supplier')}"
	except PrincipalSyncError as exc:
		return str(exc)


def sync_claim(claim_name):
	from autods.principal_management.principal_export import notify_claim

	notify_claim(claim_name)


def sync_order(order_name):
	order = frappe.get_doc("Principal Order", order_name)
	if order.docstatus != 1:
		return
	connection = match_order_connection(
		company=order.company,
		vehicle_make=order.vehicle_make,
		supplier=order.supplier,
		connections=connection_rows(),
	)
	settings = _settings()
	sync_allowed(auto_sync=settings.auto_sync, last_connect_ok=connection.get("last_connect_ok"))
	stop_missing_remote_document("order")


def _pull_advisories(connection):
	stop_missing_remote_document("advisory")


def _stage_catalog_row(*, kind, code, description, vehicle_make=None, vehicle_model=None, remote_name=None):
	if not code:
		return
	statuses = frappe.get_all(
		"Principal Catalog Row",
		filters={"kind": kind, "code": code},
		pluck="status",
	)
	action = next_catalog_status(statuses)
	if action == "update":
		name = frappe.db.get_value("Principal Catalog Row", {"kind": kind, "code": code, "status": "Pending"})
		doc = frappe.get_doc("Principal Catalog Row", name)
	else:
		doc = frappe.new_doc("Principal Catalog Row")
		doc.kind = kind
		doc.code = code
	doc.description = description
	doc.vehicle_make = vehicle_make
	doc.vehicle_model = vehicle_model
	doc.remote_name = remote_name or code
	doc.status = "Pending"
	doc.save(ignore_permissions=True)


def _pull_catalog(connection):
	for remote in list_remote(connection, PRINCIPAL_MAKE_DOCTYPE, list(PRINCIPAL_MAKE_FIELDS)):
		_stage_catalog_row(
			kind="Make",
			code=remote.get("code") or remote.get("name"),
			description=remote.get("description"),
			remote_name=remote.get("name"),
		)


def _pull_models(connection):
	stop_missing_remote_document("model")


def _pull_variants(connection):
	stop_missing_remote_document("variant")


def _pull_items(connection):
	stop_missing_remote_document("item")


def _pull_coverage(connection):
	stop_missing_remote_document("coverage")


def _pull_targets(connection):
	stop_missing_remote_document("target")


def run_auto_sync():
	if not frappe.db.exists("DocType", "Principal Settings"):
		return
	settings = _settings()
	if not settings.auto_sync:
		return
	from autods.principal_management.principal_export import build_export, notify_principal

	try:
		payload = build_export()
	except PrincipalSyncError as exc:
		write_log(
			direction="Out",
			document_type="Principal Settings",
			local_name="",
			remote_name="",
			outcome="Failed",
			message=str(exc),
		)
		payload = None
	if payload and (payload.get("deliveries") or payload.get("claims")):
		try:
			notify_principal(deliveries=payload.get("deliveries") or (), claims=payload.get("claims") or ())
		except PrincipalSyncError as exc:
			write_log(
				direction="Out",
				document_type="Principal Settings",
				local_name=payload.get("dealer") or "",
				remote_name=payload.get("site_identifier") or "",
				outcome="Failed",
				message=str(exc),
			)
	for order in frappe.get_all("Principal Order", filters={"docstatus": 1}, pluck="name"):
		try:
			sync_order(order)
		except PrincipalSyncError as exc:
			write_log(
				direction="Out",
				document_type="Principal Order",
				local_name=order,
				remote_name="",
				outcome="Failed",
				message=str(exc),
			)
	for connection in connection_rows():
		if not connection.get("enabled") or not connection.get("last_connect_ok"):
			continue
		try:
			_pull_catalog(connection)
			write_log(
				direction="In",
				document_type="Principal Connection",
				local_name=connection.get("name"),
				remote_name="",
				outcome="Success",
				message="Read Principal Make.",
				secrets=(connection.get("api_key"), connection.get("api_secret")),
			)
		except PrincipalSyncError as exc:
			write_log(
				direction="In",
				document_type="Principal Connection",
				local_name=connection.get("name"),
				remote_name="",
				outcome="Failed",
				message=str(exc),
				secrets=(connection.get("api_key"), connection.get("api_secret")),
			)
		for pull in (
			_pull_models,
			_pull_variants,
			_pull_items,
			_pull_coverage,
			_pull_advisories,
			_pull_targets,
		):
			try:
				pull(connection)
			except PrincipalSyncError as exc:
				write_log(
					direction="In",
					document_type="Principal Connection",
					local_name=connection.get("name"),
					remote_name="",
					outcome="Failed",
					message=str(exc),
					secrets=(connection.get("api_key"), connection.get("api_secret")),
				)
