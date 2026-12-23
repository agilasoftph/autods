# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal connection, match, catalog, and order rules.

This module does not import Frappe. Controllers load documents and pass values in.
"""

from urllib.error import HTTPError, URLError
from urllib.parse import urlparse

DRAFT = "Draft"
SUBMITTED = "Submitted"
PENDING = "Pending"
ACCEPTED = "Accepted"
REJECTED = "Rejected"
DECISIONS = ("Accepted", "Partial", "Rejected")
SECRET_MARK = "[redacted]"
RETRY_HTTP_STATUSES = (502, 503, 504)
REMOTE_ATTEMPTS = 3
REMOTE_BACKOFF_SECONDS = (0.4, 0.8)

# Principal app documents this dealer connection reads. Claim and delivery
# export stay on receive_export. A target quantity still arrives through receive.
PRINCIPAL_MAKE_DOCTYPE = "Make"
PRINCIPAL_MAKE_FIELDS = ("name", "code", "description")

MISSING_REMOTE_PULLS = {
	"order": "The Principal app has no order document.",
	"advisory": (
		"The Principal app document is Recall and Bulletin. "
		"AutoDS does not map Recall and Bulletin onto Principal Advisory."
	),
	"coverage": "The Principal app has no Principal Coverage Rule document.",
	"model": "The Principal app has no Vehicle Model document.",
	"variant": "The Principal app has no Vehicle Variant document.",
	"item": "The Principal app has no Item catalog document.",
	"target": (
		"The Principal app document is Principal Target Issue. "
		"AutoDS does not map Principal Target Issue onto a Principal Target pull."
	),
}


class PrincipalSyncError(Exception):
	"""A principal document or sync step cannot proceed as given."""


def clean(value):
	return " ".join(str(value or "").split())


def require_https_url(remote_url):
	text = clean(remote_url)
	parsed = urlparse(text)
	if parsed.scheme != "https" or not parsed.netloc or parsed.path not in ("", "/"):
		raise PrincipalSyncError("Remote URL must be an HTTPS site address.")
	if parsed.query or parsed.fragment or parsed.username or parsed.password:
		raise PrincipalSyncError("Remote URL must be an HTTPS site address.")
	return f"https://{parsed.netloc}"


def is_retryable_http_status(status):
	try:
		code = int(status)
	except (TypeError, ValueError):
		return False
	return code in RETRY_HTTP_STATUSES


def is_retryable_remote_error(exc):
	"""Retry timeouts, connection errors, and HTTP 502/503/504. Auth and validation stay failed."""
	if isinstance(exc, HTTPError):
		return is_retryable_http_status(exc.code)
	if isinstance(exc, TimeoutError):
		return True
	if isinstance(exc, URLError):
		return True
	if isinstance(exc, OSError):
		return True
	return False


def remote_backoff_seconds(attempt):
	index = max(int(attempt) - 1, 0)
	if index >= len(REMOTE_BACKOFF_SECONDS):
		return REMOTE_BACKOFF_SECONDS[-1]
	return REMOTE_BACKOFF_SECONDS[index]


def redact_secrets(text, secrets):
	message = str(text or "")
	for secret in secrets or ():
		token = str(secret or "")
		if token:
			message = message.replace(token, SECRET_MARK)
	return message


def enabled_connections(rows):
	ready = []
	for row in rows or ():
		if not row.get("enabled"):
			continue
		ready.append(row)
	return ready


def match_claim_connection(
	*,
	repair_order,
	repair_company,
	vehicle_make,
	vehicle_company,
	connections,
):
	if not clean(repair_order):
		raise PrincipalSyncError("Repair Order is required.")
	company = clean(repair_company)
	if not company:
		raise PrincipalSyncError("Repair Order has no company.")
	make = clean(vehicle_make)
	if not make:
		raise PrincipalSyncError("Vehicle Unit has no make.")
	unit_company = clean(vehicle_company)
	if unit_company and unit_company != company:
		raise PrincipalSyncError("Vehicle Unit company differs from the Repair Order company.")
	matches = [
		row
		for row in enabled_connections(connections)
		if clean(row.get("company")) == company and clean(row.get("vehicle_make")) == make
	]
	if not matches:
		raise PrincipalSyncError("No enabled Principal Connection matches this company and make.")
	if len(matches) > 1:
		raise PrincipalSyncError("More than one Principal Connection matches this company and make.")
	return matches[0]


def match_order_connection(*, company, vehicle_make, supplier, connections):
	company = clean(company)
	make = clean(vehicle_make)
	supplier = clean(supplier)
	if not company:
		raise PrincipalSyncError("Company is required.")
	if not make:
		raise PrincipalSyncError("Vehicle Make is required.")
	if not supplier:
		raise PrincipalSyncError("Supplier is required.")
	matches = [
		row
		for row in enabled_connections(connections)
		if clean(row.get("company")) == company
		and clean(row.get("vehicle_make")) == make
		and clean(row.get("supplier")) == supplier
	]
	if not matches:
		raise PrincipalSyncError("No enabled Principal Connection matches this company, make, and supplier.")
	if len(matches) > 1:
		raise PrincipalSyncError("More than one Principal Connection matches this order.")
	return matches[0]


def connect_ready(connection):
	if not connection or not connection.get("enabled"):
		raise PrincipalSyncError("The Principal Connection is not enabled.")
	if not clean(connection.get("company")):
		raise PrincipalSyncError("Company is required.")
	if not clean(connection.get("remote_company")):
		raise PrincipalSyncError("Remote Company is required.")
	require_https_url(connection.get("remote_url"))
	if not clean(connection.get("api_key")) or not clean(connection.get("api_secret")):
		raise PrincipalSyncError("API Key and API Secret are required.")
	return True


def sync_allowed(*, auto_sync, last_connect_ok):
	if not auto_sync:
		raise PrincipalSyncError("Auto sync is off.")
	if not last_connect_ok:
		raise PrincipalSyncError("Connect has not succeeded.")
	return True


def reuse_remote_name(remote_name):
	return clean(remote_name)


def cancel_after_sync_message(remote_name, kind):
	if clean(remote_name):
		return f"The remote {kind} still stands."
	return ""


def accept_decision(value):
	text = clean(value)
	if text not in DECISIONS:
		raise PrincipalSyncError("Principal Decision must be Accepted, Partial, or Rejected.")
	return text


def catalog_accept_kind(kind, role_kinds):
	text = clean(kind)
	if text not in role_kinds:
		raise PrincipalSyncError("This catalog row is not for this desk.")
	return text


def next_catalog_status(existing_statuses):
	statuses = [clean(status) for status in existing_statuses or ()]
	if PENDING in statuses:
		return "update"
	return "insert"


def purchase_rate(item_price):
	if item_price in (None, ""):
		return None
	return item_price


def order_item_ready(item, quantity):
	if not clean(item):
		raise PrincipalSyncError("Item is required.")
	try:
		qty = int(quantity)
	except (TypeError, ValueError):
		raise PrincipalSyncError("Quantity must be greater than zero.")
	if qty <= 0:
		raise PrincipalSyncError("Quantity must be greater than zero.")
	return qty


def draft_target_action(*, draft_name, submitted_name):
	if clean(draft_name):
		return "update", clean(draft_name)
	return "insert", None


def stop_missing_remote_document(kind):
	message = MISSING_REMOTE_PULLS.get(clean(kind))
	if not message:
		raise PrincipalSyncError("The Principal app document for this pull is not named.")
	raise PrincipalSyncError(message)
