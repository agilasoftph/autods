# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""End-to-end integration tests for Principal Management.

These tests validate the integration contract between the dealer (AutoDS) site
and the principal (AutoDS Principal) site. They test offline rule validation
and document the expected API behavior.

Frappe integration tests require a running site and are documented in
QUALITY_CONTROL_REGISTER.md.
"""

import json
import unittest
from pathlib import Path

from autods.principal_management.principal_export_rules import (
	CLAIM_FIELDS,
	DELIVERY_FIELDS,
	EXPORT_METHOD,
	INBOUND_METHOD,
	PING_METHOD,
	RECEIVE_EXPORT_METHOD,
	claim_row,
	delivery_row,
	export_payload,
	inbound_decision,
	inbound_target,
)
from autods.principal_management.principal_sync_rules import (
	PrincipalSyncError,
	connect_ready,
	draft_target_action,
	enabled_connections,
	match_claim_connection,
	match_order_connection,
	redact_secrets,
	require_https_url,
	sync_allowed,
)

APP = Path(__file__).resolve().parents[1]
MODULE = Path(__file__).resolve().parent


class TestExportContract(unittest.TestCase):
	"""Test the export payload contract between sites."""

	def test_delivery_row_has_exact_fields(self):
		row = delivery_row(
			name="VDN-001",
			docstatus=1,
			posting_date="2026-02-01",
			chassis_number="CHS123ABC",
			vehicle_unit="CHS123ABC",
			make="TOY",
		)
		self.assertEqual(tuple(row.keys()), DELIVERY_FIELDS)
		self.assertEqual(row["name"], "VDN-001")
		self.assertEqual(row["docstatus"], 1)
		self.assertEqual(row["posting_date"], "2026-02-01")
		self.assertEqual(row["chassis_number"], "CHS123ABC")
		self.assertEqual(row["make"], "TOY")

	def test_claim_row_has_exact_fields(self):
		row = claim_row(
			name="WC-001",
			docstatus=1,
			repair_order="RO-001",
			vehicle_unit="CHS123ABC",
			vehicle_chassis_number="CHS123ABC",
			failure_date="2026-03-01",
			odometer="50000",
			coverage="Standard",
			campaign="RC-2026-001",
			failed_part_return=1,
		)
		self.assertEqual(tuple(row.keys()), CLAIM_FIELDS)
		self.assertEqual(row["name"], "WC-001")
		self.assertEqual(row["repair_order"], "RO-001")
		self.assertEqual(row["vehicle_chassis_number"], "CHS123ABC")
		self.assertEqual(row["failed_part_return"], 1)

	def test_export_payload_structure(self):
		delivery = delivery_row(
			name="VDN-001",
			docstatus=1,
			posting_date="2026-02-01",
			chassis_number="CHS123",
			vehicle_unit="CHS123",
			make="TOY",
		)
		claim = claim_row(
			name="WC-001",
			docstatus=1,
			repair_order="RO-001",
			vehicle_unit="CHS123",
			vehicle_chassis_number="CHS123",
			failure_date="2026-03-01",
			odometer="1000",
			coverage="Standard",
			campaign="",
			failed_part_return=0,
		)
		payload = export_payload(
			site_identifier="north.dealer.example",
			dealer="D-001",
			deliveries=[delivery],
			claims=[claim],
		)
		self.assertIn("site_identifier", payload)
		self.assertIn("dealer", payload)
		self.assertIn("deliveries", payload)
		self.assertIn("claims", payload)
		self.assertEqual(len(payload["deliveries"]), 1)
		self.assertEqual(len(payload["claims"]), 1)

	def test_export_excludes_sensitive_data(self):
		delivery = delivery_row(
			name="VDN-001",
			docstatus=1,
			posting_date="2026-02-01",
			chassis_number="CHS123",
			vehicle_unit="CHS123",
			make="TOY",
		)
		payload = export_payload(
			site_identifier="north.dealer.example",
			dealer="D-001",
			deliveries=[delivery],
			claims=[],
		)
		text = json.dumps(payload).lower()
		for forbidden in ("customer", "plate", "amount", "grand_total", "cost", "price"):
			self.assertNotIn(forbidden, text)


class TestInboundContract(unittest.TestCase):
	"""Test the inbound message contract from principal to dealer."""

	def test_inbound_decision_validation(self):
		result = inbound_decision(dealer_document_reference="WC-001", decision="Accepted")
		self.assertEqual(result["kind"], "decision")
		self.assertEqual(result["dealer_document_reference"], "WC-001")
		self.assertEqual(result["decision"], "Accepted")
		result = inbound_decision(dealer_document_reference="WC-002", decision="Partial")
		self.assertEqual(result["decision"], "Partial")
		result = inbound_decision(dealer_document_reference="WC-003", decision="Rejected")
		self.assertEqual(result["decision"], "Rejected")

	def test_inbound_decision_rejects_invalid(self):
		with self.assertRaises(PrincipalSyncError):
			inbound_decision(dealer_document_reference="WC-001", decision="Maybe")
		with self.assertRaises(PrincipalSyncError):
			inbound_decision(dealer_document_reference="WC-001", decision="")
		with self.assertRaises(PrincipalSyncError):
			inbound_decision(dealer_document_reference="", decision="Accepted")

	def test_inbound_target_validation(self):
		result = inbound_target(vehicle_make="TOY", quantity=10)
		self.assertEqual(result["kind"], "target")
		self.assertEqual(result["vehicle_make"], "TOY")
		self.assertEqual(result["quantity"], 10)
		result = inbound_target(vehicle_make="HON", quantity=0)
		self.assertEqual(result["quantity"], 0)

	def test_inbound_target_rejects_invalid(self):
		with self.assertRaises(PrincipalSyncError):
			inbound_target(vehicle_make="TOY", quantity=None)
		with self.assertRaises(PrincipalSyncError):
			inbound_target(vehicle_make="TOY", quantity=-1)
		with self.assertRaises(PrincipalSyncError):
			inbound_target(vehicle_make="", quantity=10)


class TestConnectionMatching(unittest.TestCase):
	"""Test connection matching for multi-brand, multi-company scenarios."""

	def setUp(self):
		self.connections = [
			{
				"name": "CONN-1",
				"company": "Dealer North",
				"vehicle_make": "TOY",
				"supplier": "Toyota Philippines",
				"enabled": 1,
				"last_connect_ok": 1,
				"remote_url": "https://principal.example",
				"remote_company": "Principal Corp",
				"api_key": "key1",
				"api_secret": "secret1",
			},
			{
				"name": "CONN-2",
				"company": "Dealer North",
				"vehicle_make": "HON",
				"supplier": "Honda Philippines",
				"enabled": 1,
				"last_connect_ok": 1,
				"remote_url": "https://principal.example",
				"remote_company": "Principal Corp",
				"api_key": "key2",
				"api_secret": "secret2",
			},
			{
				"name": "CONN-3",
				"company": "Dealer South",
				"vehicle_make": "TOY",
				"supplier": "Toyota Philippines",
				"enabled": 0,
				"last_connect_ok": 0,
			},
		]

	def test_claim_matches_by_company_and_make(self):
		row = match_claim_connection(
			repair_order="RO-001",
			repair_company="Dealer North",
			vehicle_make="TOY",
			vehicle_company="",
			connections=self.connections,
		)
		self.assertEqual(row["name"], "CONN-1")
		self.assertEqual(row["supplier"], "Toyota Philippines")
		row = match_claim_connection(
			repair_order="RO-002",
			repair_company="Dealer North",
			vehicle_make="HON",
			vehicle_company="",
			connections=self.connections,
		)
		self.assertEqual(row["name"], "CONN-2")

	def test_claim_rejects_disabled_connection(self):
		with self.assertRaises(PrincipalSyncError):
			match_claim_connection(
				repair_order="RO-003",
				repair_company="Dealer South",
				vehicle_make="TOY",
				vehicle_company="",
				connections=self.connections,
			)

	def test_order_matches_by_company_make_supplier(self):
		row = match_order_connection(
			company="Dealer North",
			vehicle_make="TOY",
			supplier="Toyota Philippines",
			connections=self.connections,
		)
		self.assertEqual(row["name"], "CONN-1")

	def test_enabled_connections_filters_correctly(self):
		enabled = enabled_connections(self.connections)
		self.assertEqual(len(enabled), 2)
		names = [c["name"] for c in enabled]
		self.assertIn("CONN-1", names)
		self.assertIn("CONN-2", names)
		self.assertNotIn("CONN-3", names)


class TestSecurityRules(unittest.TestCase):
	"""Test security-related validation rules."""

	def test_https_required(self):
		self.assertEqual(require_https_url("https://principal.example"), "https://principal.example")
		self.assertEqual(require_https_url("https://principal.example/"), "https://principal.example")
		with self.assertRaises(PrincipalSyncError):
			require_https_url("http://principal.example")
		with self.assertRaises(PrincipalSyncError):
			require_https_url("https://principal.example/api/resource")
		with self.assertRaises(PrincipalSyncError):
			require_https_url("https://user:pass@principal.example")

	def test_secrets_redacted_in_messages(self):
		message = "Error with key ABC123 and secret XYZ789"
		redacted = redact_secrets(message, ["ABC123", "XYZ789"])
		self.assertNotIn("ABC123", redacted)
		self.assertNotIn("XYZ789", redacted)
		self.assertIn("[redacted]", redacted)

	def test_connect_requires_all_fields(self):
		valid = {
			"enabled": 1,
			"company": "Dealer Co",
			"remote_company": "Principal Co",
			"remote_url": "https://principal.example",
			"api_key": "key123",
			"api_secret": "secret456",
		}
		self.assertTrue(connect_ready(valid))
		disabled = dict(valid, enabled=0)
		with self.assertRaises(PrincipalSyncError):
			connect_ready(disabled)
		no_key = dict(valid, api_key="")
		with self.assertRaises(PrincipalSyncError):
			connect_ready(no_key)


class TestTargetWorkflow(unittest.TestCase):
	"""Test principal target quantity workflow."""

	def test_draft_target_update_or_insert(self):
		action, name = draft_target_action(draft_name="PT-001", submitted_name="PT-002")
		self.assertEqual(action, "update")
		self.assertEqual(name, "PT-001")
		action, name = draft_target_action(draft_name="", submitted_name="PT-002")
		self.assertEqual(action, "insert")
		self.assertIsNone(name)
		action, name = draft_target_action(draft_name="", submitted_name="")
		self.assertEqual(action, "insert")


class TestAPIEndpoints(unittest.TestCase):
	"""Test that API endpoints are correctly defined."""

	def test_method_names_match_expected_format(self):
		self.assertEqual(EXPORT_METHOD, "autods.principal_management.principal_export.get_export")
		self.assertEqual(INBOUND_METHOD, "autods.principal_management.principal_inbound.receive")
		self.assertEqual(PING_METHOD, "autods_principal.principal.integration.ping")
		self.assertEqual(RECEIVE_EXPORT_METHOD, "autods_principal.principal.integration.receive_export")

	def test_export_method_exists_in_code(self):
		export_code = (MODULE / "principal_export.py").read_text(encoding="utf-8")
		self.assertIn("def get_export()", export_code)
		self.assertIn("@frappe.whitelist()", export_code)

	def test_inbound_method_exists_in_code(self):
		inbound_code = (MODULE / "principal_inbound.py").read_text(encoding="utf-8")
		self.assertIn("def receive(", inbound_code)
		self.assertIn("@frappe.whitelist()", inbound_code)


class TestSyncWorkflow(unittest.TestCase):
	"""Test sync workflow rules."""

	def test_sync_requires_auto_sync_and_connect_ok(self):
		with self.assertRaises(PrincipalSyncError):
			sync_allowed(auto_sync=0, last_connect_ok=1)
		with self.assertRaises(PrincipalSyncError):
			sync_allowed(auto_sync=1, last_connect_ok=0)
		self.assertTrue(sync_allowed(auto_sync=1, last_connect_ok=1))

	def test_pull_export_does_not_require_auto_sync(self):
		export_code = (MODULE / "principal_export.py").read_text(encoding="utf-8")
		get_export = export_code.split("def get_export()")[1].split("def get_export_diagnostics")[0]
		self.assertNotIn("auto_sync", get_export)
		self.assertIn("allow_empty=True", export_code)
		self.assertIn("docstatus", export_code)

	def test_repeat_export_contract_stays_idempotent_in_payload_shape(self):
		delivery = delivery_row(
			name="VDN-001",
			docstatus=1,
			posting_date="2026-02-01",
			chassis_number="CHS123",
			vehicle_unit="CHS123",
			make="TOY",
		)
		first = export_payload(
			site_identifier="north.dealer.example",
			dealer="D-001",
			deliveries=[delivery],
			claims=[],
			allow_empty=True,
		)
		second = export_payload(
			site_identifier="north.dealer.example",
			dealer="D-001",
			deliveries=[delivery],
			claims=[],
			allow_empty=True,
		)
		self.assertEqual(first, second)
		self.assertEqual(set(first), {"site_identifier", "dealer", "deliveries", "claims"})


if __name__ == "__main__":
	unittest.main()
