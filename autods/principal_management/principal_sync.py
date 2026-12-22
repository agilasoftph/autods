# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Dealer-side sync with the principal ERPNext. Money and stock stay local."""

from __future__ import annotations

import frappe
from frappe.utils import now_datetime

from autods.principal_management.principal_remote import (
	list_remote,
	logged_user,
	remote_company_exists,
	upsert_remote,
)
from autods.principal_management.principal_sync_rules import (
	PrincipalSyncError,
	accept_decision,
	connect_ready,
	draft_target_action,
	match_claim_connection,
	match_order_connection,
	next_catalog_status,
	redact_secrets,
	reuse_remote_name,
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
	vehicle_make = frappe.db.get_value("Vehicle Unit", claim.vehicle_unit, "make")
	vehicle_company = frappe.db.get_value("Vehicle Unit", claim.vehicle_unit, "company")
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
	claim = frappe.get_doc("Warranty Claim", claim_name)
	if claim.docstatus != 1:
		return
	connection = _claim_connection(claim)
	settings = _settings()
	sync_allowed(auto_sync=settings.auto_sync, last_connect_ok=connection.get("last_connect_ok"))
	doctype = connection.get("remote_claim_doctype")
	if not doctype:
		raise PrincipalSyncError("Remote Claim DocType is required.")
	repair = frappe.get_doc("Repair Order", claim.repair_order)
	chassis = frappe.db.get_value("Vehicle Unit", claim.vehicle_unit, "code") or claim.vehicle_unit
	payload = {
		"local_name": claim.name,
		"vehicle_unit": claim.vehicle_unit,
		"chassis": chassis,
		"repair_order": claim.repair_order,
		"failure_date": repair.failure_date,
		"coverage": repair.coverage,
		"campaign": repair.campaign,
		"failed_part_return": repair.failed_part_return,
	}
	remote_name = upsert_remote(connection, doctype, reuse_remote_name(claim.remote_name), payload)
	claim.db_set("remote_name", remote_name)
	claim.db_set("last_synced_on", now_datetime())
	write_log(
		direction="Out",
		document_type="Warranty Claim",
		local_name=claim.name,
		remote_name=remote_name,
		outcome="Success",
		message="Claim sent.",
		secrets=(connection.get("api_key"), connection.get("api_secret")),
	)
	decision = None
	try:
		from urllib.parse import quote

		from autods.principal_management.principal_remote import remote_request

		data = remote_request(
			connection,
			"GET",
			f"/api/resource/{quote(doctype, safe='')}/{quote(remote_name, safe='')}",
		)
		decision = ((data or {}).get("data") or {}).get("principal_decision")
	except PrincipalSyncError:
		decision = None
	if decision:
		repair.db_set("principal_decision", accept_decision(decision), update_modified=False)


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
	doctype = connection.get("remote_order_doctype")
	if not doctype:
		raise PrincipalSyncError("Remote Order DocType is required.")
	payload = {
		"local_name": order.name,
		"company": connection.get("remote_company"),
		"order_kind": order.order_kind,
		"vehicle_make": order.vehicle_make,
		"items": [
			{
				"item": row.item,
				"vehicle_model": row.vehicle_model,
				"vehicle_variant": row.vehicle_variant,
				"quantity": row.quantity,
			}
			for row in order.items
		],
	}
	remote_name = upsert_remote(connection, doctype, reuse_remote_name(order.remote_name), payload)
	order.db_set("remote_name", remote_name)
	write_log(
		direction="Out",
		document_type="Principal Order",
		local_name=order.name,
		remote_name=remote_name,
		outcome="Success",
		message="Order sent.",
		secrets=(connection.get("api_key"), connection.get("api_secret")),
	)
	from urllib.parse import quote

	from autods.principal_management.principal_remote import remote_request

	data = remote_request(
		connection,
		"GET",
		f"/api/resource/{quote(doctype, safe='')}/{quote(remote_name, safe='')}",
	)
	remote = (data or {}).get("data") or {}
	if remote.get("status"):
		order.db_set("remote_status", remote.get("status"))
	if remote.get("allocated_quantity") not in (None, ""):
		order.db_set("allocated_quantity", remote.get("allocated_quantity"))


def _remote_doc(connection, doctype, name):
	from urllib.parse import quote

	from autods.principal_management.principal_remote import remote_request

	data = remote_request(
		connection,
		"GET",
		f"/api/resource/{quote(doctype, safe='')}/{quote(name, safe='')}",
	)
	return (data or {}).get("data") or {}


def _pull_advisories(connection):
	doctype = connection.get("remote_advisory_doctype")
	if not doctype:
		return
	for remote in list_remote(
		connection, doctype, ["name", "advisory_type", "notice_code", "title", "message", "vehicle_make"]
	):
		notice = remote.get("notice_code") or remote.get("name")
		existing = frappe.db.get_value(
			"Principal Advisory",
			{"notice_code": notice, "docstatus": 0},
			"name",
		)
		if existing:
			doc = frappe.get_doc("Principal Advisory", existing)
		else:
			doc = frappe.new_doc("Principal Advisory")
		doc.advisory_type = remote.get("advisory_type") or "Bulletin"
		doc.vehicle_make = remote.get("vehicle_make") or connection.get("vehicle_make")
		doc.notice_code = notice
		doc.title = remote.get("title")
		doc.message = remote.get("message")
		doc.remote_name = remote.get("name")
		detail = {}
		try:
			detail = _remote_doc(connection, doctype, remote.get("name"))
		except PrincipalSyncError:
			detail = remote
		doc.set("units", [])
		for unit in detail.get("units") or []:
			doc.append(
				"units",
				{
					"vehicle_unit": unit.get("vehicle_unit"),
					"vin": unit.get("vin") or unit.get("code"),
				},
			)
		doc.save(ignore_permissions=True)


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


def _pull_listed(connection, doctype, fields):
	try:
		return list_remote(connection, doctype, fields)
	except PrincipalSyncError:
		return []


def _pull_catalog(connection):
	for remote in _pull_listed(connection, "Vehicle Make", ["name", "code", "description"]):
		_stage_catalog_row(
			kind="Make",
			code=remote.get("code") or remote.get("name"),
			description=remote.get("description"),
			remote_name=remote.get("name"),
		)
	for remote in _pull_listed(connection, "Vehicle Model", ["name", "code", "description", "make"]):
		_stage_catalog_row(
			kind="Model",
			code=remote.get("code") or remote.get("name"),
			description=remote.get("description"),
			vehicle_make=remote.get("make"),
			remote_name=remote.get("name"),
		)
	for remote in _pull_listed(
		connection, "Vehicle Variant", ["name", "variant_code", "variant_name", "model"]
	):
		_stage_catalog_row(
			kind="Variant",
			code=remote.get("variant_code") or remote.get("name"),
			description=remote.get("variant_name"),
			vehicle_model=remote.get("model"),
			remote_name=remote.get("name"),
		)
	for remote in _pull_listed(connection, "Item", ["name", "item_name"]):
		_stage_catalog_row(
			kind="Item",
			code=remote.get("name"),
			description=remote.get("item_name"),
			remote_name=remote.get("name"),
		)


def _pull_coverage(connection):
	for remote in _pull_listed(
		connection,
		"Principal Coverage Rule",
		["name", "vehicle_make", "vehicle_model", "coverage", "months", "distance"],
	):
		make = remote.get("vehicle_make") or connection.get("vehicle_make")
		existing = frappe.db.get_value(
			"Principal Coverage Rule",
			{"vehicle_make": make, "coverage": remote.get("coverage"), "docstatus": 0},
			"name",
		)
		if existing:
			doc = frappe.get_doc("Principal Coverage Rule", existing)
		else:
			doc = frappe.new_doc("Principal Coverage Rule")
		doc.vehicle_make = make
		doc.vehicle_model = remote.get("vehicle_model")
		doc.coverage = remote.get("coverage")
		doc.months = remote.get("months")
		doc.distance = remote.get("distance")
		doc.remote_name = remote.get("name")
		if doc.vehicle_make and doc.coverage:
			doc.save(ignore_permissions=True)


def _pull_targets(connection):
	make = connection.get("vehicle_make")
	draft = frappe.db.get_value("Principal Target", {"vehicle_make": make, "docstatus": 0}, "name")
	submitted = frappe.db.get_value("Principal Target", {"vehicle_make": make, "docstatus": 1}, "name")
	action, name = draft_target_action(draft_name=draft, submitted_name=submitted)
	quantity = None
	try:
		rows = list_remote(connection, "Principal Target", ["name", "vehicle_make", "quantity"])
		for row in rows:
			if row.get("vehicle_make") == make and row.get("quantity") not in (None, ""):
				quantity = row.get("quantity")
				break
	except PrincipalSyncError:
		return
	if quantity in (None, ""):
		return
	if action == "update":
		frappe.db.set_value("Principal Target", name, "quantity", quantity)
		return
	doc = frappe.new_doc("Principal Target")
	doc.vehicle_make = make
	doc.quantity = quantity
	doc.insert(ignore_permissions=True)


def run_auto_sync():
	if not frappe.db.exists("DocType", "Principal Settings"):
		return
	settings = _settings()
	if not settings.auto_sync:
		return
	for claim in frappe.get_all("Warranty Claim", filters={"docstatus": 1}, pluck="name"):
		try:
			sync_claim(claim)
		except PrincipalSyncError as exc:
			write_log(
				direction="Out",
				document_type="Warranty Claim",
				local_name=claim,
				remote_name="",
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
			_pull_advisories(connection)
			_pull_catalog(connection)
			_pull_coverage(connection)
			_pull_targets(connection)
			write_log(
				direction="In",
				document_type="Principal Connection",
				local_name=connection.get("name"),
				remote_name="",
				outcome="Success",
				message="Pulled principal records.",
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
