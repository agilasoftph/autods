# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""HTTPS calls to the principal ERPNext. Redirects to another host are refused."""

from __future__ import annotations

import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

from autods.principal_management.principal_sync_rules import (
	PrincipalSyncError,
	redact_secrets,
	require_https_url,
)

DEFAULT_TIMEOUT = 30
MAX_RETRIES = 3
RETRY_DELAYS = (1, 2, 4)
RETRYABLE_STATUS_CODES = (408, 429, 500, 502, 503, 504)


class _NoRedirect(HTTPRedirectHandler):
	def redirect_request(self, req, fp, code, msg, headers, newurl):
		raise PrincipalSyncError("Remote URL redirected to another address.")


def _secrets(connection):
	return (connection.get("api_key"), connection.get("api_secret"))


def _is_retryable(exc):
	"""Check if an error is retryable."""
	if isinstance(exc, HTTPError) and exc.code in RETRYABLE_STATUS_CODES:
		return True
	if isinstance(exc, (URLError, TimeoutError)):
		return True
	return False


def remote_request(connection, method, path, payload=None, retries=MAX_RETRIES):
	"""Make an HTTP request to the remote principal site with retry logic.

	Args:
		connection: The principal connection configuration
		method: HTTP method (GET, POST, PUT)
		path: URL path
		payload: Optional request body
		retries: Number of retry attempts for transient failures

	Returns:
		Parsed JSON response

	Raises:
		PrincipalSyncError: On permanent failures or after all retries exhausted
	"""
	base = require_https_url(connection.get("remote_url"))
	url = base + path
	body = None if payload is None else json.dumps(payload).encode("utf-8")
	token = f"{connection.get('api_key')}:{connection.get('api_secret')}"
	opener = build_opener(_NoRedirect)
	last_error = None
	for attempt in range(retries + 1):
		request = Request(url, data=body, method=method)
		request.add_header("Authorization", f"token {token}")
		request.add_header("Accept", "application/json")
		if body is not None:
			request.add_header("Content-Type", "application/json")
		try:
			with opener.open(request, timeout=DEFAULT_TIMEOUT) as response:
				raw = response.read().decode("utf-8") or "{}"
				return json.loads(raw)
		except PrincipalSyncError:
			raise
		except HTTPError as exc:
			if _is_retryable(exc) and attempt < retries:
				last_error = exc
				time.sleep(RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)])
				continue
			detail = exc.read().decode("utf-8", errors="replace") if exc.fp else str(exc)
			raise PrincipalSyncError(redact_secrets(detail or str(exc), _secrets(connection))) from None
		except (URLError, TimeoutError) as exc:
			if _is_retryable(exc) and attempt < retries:
				last_error = exc
				time.sleep(RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)])
				continue
			raise PrincipalSyncError(redact_secrets(str(exc), _secrets(connection))) from None
		except json.JSONDecodeError as exc:
			raise PrincipalSyncError(redact_secrets(str(exc), _secrets(connection))) from None
	if last_error:
		raise PrincipalSyncError(
			redact_secrets(f"Request failed after {retries} retries: {last_error}", _secrets(connection))
		) from None


def logged_user(connection):
	data = remote_request(connection, "GET", "/api/method/frappe.auth.get_logged_user")
	return (data or {}).get("message")


def remote_company_exists(connection):
	company = quote(str(connection.get("remote_company") or ""), safe="")
	try:
		remote_request(connection, "GET", f"/api/resource/Company/{company}")
		return True
	except PrincipalSyncError:
		return False


def upsert_remote(connection, doctype, remote_name, payload):
	encoded_type = quote(doctype, safe="")
	if remote_name:
		encoded_name = quote(remote_name, safe="")
		data = remote_request(
			connection,
			"PUT",
			f"/api/resource/{encoded_type}/{encoded_name}",
			payload,
		)
		return ((data or {}).get("data") or {}).get("name") or remote_name
	data = remote_request(connection, "POST", f"/api/resource/{encoded_type}", payload)
	name = ((data or {}).get("data") or {}).get("name")
	if not name:
		raise PrincipalSyncError("Remote site did not return a name.")
	return name


def list_remote(connection, doctype, fields):
	encoded_type = quote(doctype, safe="")
	field_arg = quote(json.dumps(fields), safe="")
	data = remote_request(
		connection,
		"GET",
		f"/api/resource/{encoded_type}?fields={field_arg}&limit_page_length=500",
	)
	return (data or {}).get("data") or []
