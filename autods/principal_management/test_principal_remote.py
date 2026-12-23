# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal HTTPS client retries. This file does not import Frappe."""

import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from autods.principal_management.principal_remote import remote_request
from autods.principal_management.principal_sync_rules import PrincipalSyncError

CONNECTION = {
	"remote_url": "https://principal.example",
	"api_key": "key-secret",
	"api_secret": "api-secret-value",
}


class _Response:
	def __init__(self, payload):
		self._payload = json.dumps(payload).encode("utf-8")

	def read(self):
		return self._payload

	def __enter__(self):
		return self

	def __exit__(self, exc_type, exc, tb):
		return False


class _Opener:
	def __init__(self, outcomes):
		self.outcomes = list(outcomes)
		self.calls = 0

	def open(self, request, timeout=30):
		self.calls += 1
		outcome = self.outcomes.pop(0)
		if isinstance(outcome, Exception):
			raise outcome
		return _Response(outcome)


class TestPrincipalRemote(unittest.TestCase):
	def test_retries_transient_http_then_succeeds(self):
		busy = HTTPError(
			"https://principal.example/api/method/ping",
			503,
			"busy",
			hdrs=None,
			fp=io.BytesIO(b"busy"),
		)
		opener = _Opener([busy, {"message": {"ok": 1}}])
		slept = []
		with patch("autods.principal_management.principal_remote.build_opener", return_value=opener):
			data = remote_request(
				CONNECTION,
				"GET",
				"/api/method/ping",
				sleeper=slept.append,
			)
		self.assertEqual(data["message"]["ok"], 1)
		self.assertEqual(opener.calls, 2)
		self.assertEqual(slept, [0.4])

	def test_does_not_retry_auth_or_validation(self):
		denied = HTTPError(
			"https://principal.example/api/method/ping",
			401,
			"no",
			hdrs=None,
			fp=io.BytesIO(b"token api-secret-value rejected"),
		)
		opener = _Opener([denied])
		with patch("autods.principal_management.principal_remote.build_opener", return_value=opener):
			with self.assertRaises(PrincipalSyncError) as caught:
				remote_request(CONNECTION, "GET", "/api/method/ping", sleeper=lambda _delay: None)
		self.assertEqual(opener.calls, 1)
		self.assertNotIn("api-secret-value", str(caught.exception))
		self.assertIn("[redacted]", str(caught.exception))

		invalid = HTTPError(
			"https://principal.example/api/method/receive",
			417,
			"bad",
			hdrs=None,
			fp=io.BytesIO(b"validation failed"),
		)
		opener = _Opener([invalid])
		with patch("autods.principal_management.principal_remote.build_opener", return_value=opener):
			with self.assertRaises(PrincipalSyncError):
				remote_request(CONNECTION, "POST", "/api/method/receive", {"a": 1}, sleeper=lambda _delay: None)
		self.assertEqual(opener.calls, 1)

	def test_retries_connection_error_and_redacts_secret(self):
		opener = _Opener(
			[
				URLError("timed out api-secret-value"),
				URLError("timed out api-secret-value"),
				URLError("timed out api-secret-value"),
			]
		)
		with patch("autods.principal_management.principal_remote.build_opener", return_value=opener):
			with self.assertRaises(PrincipalSyncError) as caught:
				remote_request(CONNECTION, "GET", "/api/method/ping", sleeper=lambda _delay: None)
		self.assertEqual(opener.calls, 3)
		self.assertNotIn("api-secret-value", str(caught.exception))
		self.assertIn("[redacted]", str(caught.exception))
