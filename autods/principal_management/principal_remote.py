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
	REMOTE_ATTEMPTS,
	PrincipalSyncError,
	is_retryable_remote_error,
	redact_secrets,
	remote_backoff_seconds,
	require_https_url,
)


class _NoRedirect(HTTPRedirectHandler):
	def redirect_request(self, req, fp, code, msg, headers, newurl):
		raise PrincipalSyncError("Remote URL redirected to another address.")


def _secrets(connection):
	return (connection.get("api_key"), connection.get("api_secret"))


def _raise_remote_error(connection, exc):
	if isinstance(exc, PrincipalSyncError):
		raise PrincipalSyncError(redact_secrets(str(exc), _secrets(connection))) from None
	if isinstance(exc, HTTPError):
		detail = exc.read().decode("utf-8", errors="replace") if exc.fp else str(exc)
		raise PrincipalSyncError(redact_secrets(detail or str(exc), _secrets(connection))) from None
	raise PrincipalSyncError(redact_secrets(str(exc), _secrets(connection))) from None


def remote_request(connection, method, path, payload=None, *, sleeper=None, attempts=None):
	base = require_https_url(connection.get("remote_url"))
	url = base + path
	body = None if payload is None else json.dumps(payload).encode("utf-8")
	token = f"{connection.get('api_key')}:{connection.get('api_secret')}"
	tries = REMOTE_ATTEMPTS if attempts is None else int(attempts)
	wait = sleeper or time.sleep
	last_error = None
	for attempt in range(1, tries + 1):
		request = Request(url, data=body, method=method)
		request.add_header("Authorization", f"token {token}")
		request.add_header("Accept", "application/json")
		if body is not None:
			request.add_header("Content-Type", "application/json")
		opener = build_opener(_NoRedirect)
		try:
			with opener.open(request, timeout=30) as response:
				raw = response.read().decode("utf-8") or "{}"
				return json.loads(raw)
		except PrincipalSyncError as exc:
			_raise_remote_error(connection, exc)
		except HTTPError as exc:
			last_error = exc
			if attempt < tries and is_retryable_remote_error(exc):
				if exc.fp:
					exc.read()
				wait(remote_backoff_seconds(attempt))
				continue
			_raise_remote_error(connection, exc)
		except (URLError, TimeoutError, OSError) as exc:
			last_error = exc
			if attempt < tries and is_retryable_remote_error(exc):
				wait(remote_backoff_seconds(attempt))
				continue
			_raise_remote_error(connection, exc)
		except json.JSONDecodeError as exc:
			_raise_remote_error(connection, exc)
	_raise_remote_error(connection, last_error or PrincipalSyncError("Remote request failed."))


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
