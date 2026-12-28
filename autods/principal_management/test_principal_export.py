# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal export and inbound rules. This file does not import Frappe."""

import unittest
from pathlib import Path

from autods.principal_management.principal_export_rules import (
	CLAIM_FIELDS,
	DEALER_CODE_REQUIRED,
	DELIVERY_FIELDS,
	EXPORT_METHOD,
	INBOUND_METHOD,
	PING_METHOD,
	REASON_CONFLICT,
	REASON_DRAFT,
	REASON_MISSING_FIELD,
	REASON_OUTSIDE_COMPANY,
	REASON_OUTSIDE_MAKE,
	REASON_UNRESOLVED_MAKE,
	RECEIVE_EXPORT_METHOD,
	SITE_IDENTIFIER_REQUIRED,
	claim_row,
	classify_export_error,
	delivery_row,
	diagnostic_record,
	enabled_scope_pairs,
	export_payload,
	inbound_decision,
	inbound_target,
	integration_is_active,
	require_dealer_identity,
	resolve_claim_vehicle,
	scope_mismatch,
)
from autods.principal_management.principal_sync_rules import PrincipalSyncError

APP = Path(__file__).resolve().parents[1]
MODULE = Path(__file__).resolve().parent


class TestPrincipalExportRules(unittest.TestCase):
	def test_delivery_and_claim_rows_match_the_principal_contract(self):
		delivery = delivery_row(
			name="VDN-1",
			docstatus=1,
			posting_date="2026-02-01",
			chassis_number="CHS1",
			vehicle_unit="CHS1",
			make="TOY",
		)
		self.assertEqual(tuple(delivery), DELIVERY_FIELDS)
		claim = claim_row(
			name="WC-1",
			docstatus=1,
			repair_order="RO-1",
			vehicle_unit="CHS1",
			vehicle_chassis_number="",
			failure_date="2026-03-01",
			odometer="1200",
			coverage="Standard",
			campaign="",
			failed_part_return=0,
		)
		self.assertEqual(tuple(claim), CLAIM_FIELDS)
		self.assertEqual(claim["vehicle_chassis_number"], "CHS1")
		payload = export_payload(
			site_identifier="north.example",
			dealer="D-1",
			deliveries=[delivery],
			claims=[claim],
		)
		self.assertEqual(payload["site_identifier"], "north.example")
		self.assertEqual(payload["dealer"], "D-1")
		text = str(payload).lower()
		for word in ("customer", "plate", "amount", "grand_total"):
			self.assertNotIn(word, text)

	def test_export_rejects_blank_site_draft_and_bad_odometer(self):
		with self.assertRaises(PrincipalSyncError):
			export_payload(site_identifier="", dealer="D-1", deliveries=[{"name": "VDN-1"}], claims=[])
		empty = export_payload(
			site_identifier="north.example",
			dealer="D-1",
			deliveries=[],
			claims=[],
			allow_empty=True,
		)
		self.assertEqual(empty["deliveries"], [])
		self.assertEqual(empty["claims"], [])
		with self.assertRaises(PrincipalSyncError):
			delivery_row(
				name="VDN-1",
				docstatus=0,
				posting_date="2026-02-01",
				chassis_number="CHS1",
				vehicle_unit="CHS1",
				make="TOY",
			)
		with self.assertRaises(PrincipalSyncError):
			claim_row(
				name="WC-1",
				docstatus=1,
				repair_order="RO-1",
				vehicle_unit="CHS1",
				vehicle_chassis_number="CHS1",
				failure_date="2026-03-01",
				odometer="12.5",
				coverage="",
				campaign="",
				failed_part_return=0,
			)

	def test_inbound_decision_and_target(self):
		self.assertEqual(
			inbound_decision(dealer_document_reference="WC-1", decision="Partial")["decision"],
			"Partial",
		)
		with self.assertRaises(PrincipalSyncError):
			inbound_decision(dealer_document_reference="WC-1", decision="Maybe")
		self.assertEqual(inbound_target(vehicle_make="TOY", quantity=4)["quantity"], 4)
		with self.assertRaises(PrincipalSyncError):
			inbound_target(vehicle_make="TOY", quantity=-1)

	def test_api_methods_and_hooks_are_wired(self):
		export = (MODULE / "principal_export.py").read_text(encoding="utf-8")
		inbound = (MODULE / "principal_inbound.py").read_text(encoding="utf-8")
		rules = (MODULE / "principal_export_rules.py").read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertIn(EXPORT_METHOD.split(".")[-1], export)
		self.assertIn("RECEIVE_EXPORT_METHOD", export)
		self.assertIn(RECEIVE_EXPORT_METHOD, rules)
		self.assertIn(PING_METHOD, rules)
		self.assertIn("@frappe.whitelist()", export)
		self.assertIn("@frappe.whitelist()", inbound)
		self.assertIn(INBOUND_METHOD.split(".")[-1], inbound)
		claim = (APP / "service/doctype/warranty_claim/warranty_claim.py").read_text(encoding="utf-8")
		self.assertIn("notify_claim", claim)
		self.assertNotIn("sync_claim", claim)
		delivery = (APP / "vehicle_sales/doctype/vehicle_delivery_note/vehicle_delivery_note.py").read_text(
			encoding="utf-8"
		)
		self.assertIn("notify_delivery", delivery)
		settings = (MODULE / "doctype/principal_settings/principal_settings.json").read_text(encoding="utf-8")
		self.assertIn("site_identifier", settings)
		self.assertIn("dealer_code", settings)
		self.assertIn("brand", settings)
		self.assertIn("integration_enabled", settings)
		self.assertNotIn(
			"if self.connections:",
			(MODULE / "doctype/principal_settings/principal_settings.py").read_text(encoding="utf-8"),
		)
		self.assertIn(
			"require_dealer_identity",
			(MODULE / "doctype/principal_settings/principal_settings.py").read_text(encoding="utf-8"),
		)
		sync = (MODULE / "principal_sync.py").read_text(encoding="utf-8")
		self.assertIn("PING_METHOD", sync)
		self.assertIn("require_dealer_identity", sync)
		inbound = (MODULE / "principal_inbound.py").read_text(encoding="utf-8")
		self.assertIn("require_dealer_identity", inbound)
		export = (MODULE / "principal_export.py").read_text(encoding="utf-8")
		self.assertIn("def get_export_diagnostics()", export)
		self.assertIn('frappe.only_for("System Manager")', export)
		self.assertNotIn(
			"auto_sync",
			(MODULE / "principal_export.py")
			.read_text(encoding="utf-8")
			.split("def get_export")[1]
			.split("def get_export_diagnostics")[0],
		)


CONNECTIONS = [
	{"company": "Dealer Co", "vehicle_make": "MAZDA", "enabled": 1},
	{"company": "Dealer Co", "vehicle_make": "ADS-AUTODS", "enabled": 1},
]


class TestPrincipalSettingsIdentity(unittest.TestCase):
	def test_identity_optional_when_site_does_not_participate(self):
		self.assertFalse(integration_is_active(integration_enabled=0, connections=(), auto_sync=0))
		self.assertEqual(
			require_dealer_identity(
				site_identifier="",
				dealer_code="",
				integration_enabled=0,
				connections=(),
				auto_sync=0,
			),
			("", ""),
		)

	def test_identity_required_when_integration_enabled_without_connections(self):
		self.assertTrue(integration_is_active(integration_enabled=1, connections=(), auto_sync=0))
		with self.assertRaises(PrincipalSyncError) as missing_site:
			require_dealer_identity(
				site_identifier="",
				dealer_code="D-1",
				integration_enabled=1,
				connections=(),
				auto_sync=0,
			)
		self.assertEqual(str(missing_site.exception), SITE_IDENTIFIER_REQUIRED)
		with self.assertRaises(PrincipalSyncError) as missing_dealer:
			require_dealer_identity(
				site_identifier="dealer.example",
				dealer_code="",
				integration_enabled=1,
				connections=(),
				auto_sync=0,
			)
		self.assertEqual(str(missing_dealer.exception), DEALER_CODE_REQUIRED)

	def test_identity_required_when_a_connection_exists(self):
		with self.assertRaises(PrincipalSyncError):
			require_dealer_identity(
				site_identifier="",
				dealer_code="",
				integration_enabled=0,
				connections=[{"company": "Dealer Co"}],
				auto_sync=0,
			)

	def test_auto_sync_is_not_the_only_integration_flag(self):
		self.assertTrue(integration_is_active(integration_enabled=1, connections=(), auto_sync=0))
		site, dealer = require_dealer_identity(
			site_identifier="dealer.example",
			dealer_code="D-1",
			integration_enabled=1,
			connections=CONNECTIONS,
			auto_sync=0,
		)
		self.assertEqual(site, "dealer.example")
		self.assertEqual(dealer, "D-1")

	def test_partial_identity_is_rejected_even_when_inactive(self):
		with self.assertRaises(PrincipalSyncError):
			require_dealer_identity(
				site_identifier="dealer.example",
				dealer_code="",
				integration_enabled=0,
				connections=(),
				auto_sync=0,
			)


class TestWarrantyClaimExportEligibility(unittest.TestCase):
	def test_complete_mazda_claim_is_exportable(self):
		vehicle = resolve_claim_vehicle(
			claim_vehicle_unit="CHS-MAZDA",
			repair_vehicle_unit="CHS-MAZDA",
			unit_found=True,
			unit_make="MAZDA",
			unit_company="Dealer Co",
			unit_chassis="CHS-MAZDA",
			unit_code="CHS-MAZDA",
		)
		row = claim_row(
			name="WC-MAZDA",
			docstatus=1,
			repair_order="RO-1",
			vehicle_unit=vehicle["vehicle_unit"],
			vehicle_chassis_number=vehicle["chassis"],
			failure_date="2026-03-01",
			odometer="12000",
			coverage="Standard",
			campaign="",
			failed_part_return=0,
		)
		self.assertEqual(tuple(row), CLAIM_FIELDS)
		self.assertIsNone(scope_mismatch("Dealer Co", vehicle["make"], enabled_scope_pairs(CONNECTIONS)))

	def test_blank_failure_date_is_rejected_with_remediation(self):
		with self.assertRaises(PrincipalSyncError) as raised:
			claim_row(
				name="WC-MAZDA",
				docstatus=1,
				repair_order="RO-1",
				vehicle_unit="CHS-MAZDA",
				vehicle_chassis_number="CHS-MAZDA",
				failure_date="",
				odometer="12000",
				coverage="",
				campaign="",
				failed_part_return=0,
			)
		category, reason = classify_export_error(raised.exception)
		self.assertEqual(category, REASON_MISSING_FIELD)
		self.assertIn("Set Failure Date on the linked Repair Order", reason)

	def test_missing_make_is_not_exported(self):
		with self.assertRaises(PrincipalSyncError) as raised:
			resolve_claim_vehicle(
				claim_vehicle_unit="CHS-NONE",
				repair_vehicle_unit="CHS-NONE",
				unit_found=True,
				unit_make="",
				unit_company="Dealer Co",
				unit_chassis="CHS-NONE",
				unit_code="CHS-NONE",
			)
		category, reason = classify_export_error(raised.exception)
		self.assertEqual(category, REASON_UNRESOLVED_MAKE)
		self.assertEqual(reason, "Vehicle Make cannot be resolved.")

	def test_delivery_make_fallback_requires_the_same_vehicle(self):
		vehicle = resolve_claim_vehicle(
			claim_vehicle_unit="CHS-MAZDA",
			repair_vehicle_unit="CHS-MAZDA",
			unit_found=True,
			unit_make="",
			unit_company="Dealer Co",
			unit_chassis="CHS-MAZDA",
			unit_code="CHS-MAZDA",
			delivery_name="VDN-1",
			delivery_vehicle_unit="CHS-MAZDA",
			delivery_make="MAZDA",
		)
		self.assertEqual(vehicle["make"], "MAZDA")
		with self.assertRaises(PrincipalSyncError) as raised:
			resolve_claim_vehicle(
				claim_vehicle_unit="CHS-MAZDA",
				repair_vehicle_unit="CHS-MAZDA",
				unit_found=True,
				unit_make="",
				unit_company="Dealer Co",
				unit_chassis="CHS-MAZDA",
				unit_code="CHS-MAZDA",
				delivery_name="VDN-2",
				delivery_vehicle_unit="CHS-OTHER",
				delivery_make="MAZDA",
			)
		category, _reason = classify_export_error(raised.exception)
		self.assertEqual(category, REASON_CONFLICT)

	def test_conflicting_claim_and_repair_units_are_rejected(self):
		with self.assertRaises(PrincipalSyncError) as raised:
			resolve_claim_vehicle(
				claim_vehicle_unit="CHS-MAZDA",
				repair_vehicle_unit="CHS-OTHER",
				unit_found=True,
				unit_make="MAZDA",
				unit_company="Dealer Co",
				unit_chassis="CHS-MAZDA",
				unit_code="CHS-MAZDA",
			)
		category, _reason = classify_export_error(raised.exception)
		self.assertEqual(category, REASON_CONFLICT)

	def test_scope_mismatch_distinguishes_company_and_make(self):
		pairs = enabled_scope_pairs(CONNECTIONS)
		company = scope_mismatch("Other Co", "MAZDA", pairs)
		make = scope_mismatch("Dealer Co", "HONDA", pairs)
		self.assertEqual(company["category"], REASON_OUTSIDE_COMPANY)
		self.assertEqual(make["category"], REASON_OUTSIDE_MAKE)
		cleaned = enabled_scope_pairs([{"company": " Dealer Co ", "vehicle_make": " MAZDA ", "enabled": 1}])
		self.assertIsNone(scope_mismatch("Dealer Co", "MAZDA", cleaned))

	def test_diagnostics_omit_sensitive_fields(self):
		row = diagnostic_record(
			document_type="Warranty Claim",
			name="WC-MAZDA",
			docstatus=1,
			eligible=False,
			company="Dealer Co",
			vehicle_make="MAZDA",
			category=REASON_MISSING_FIELD,
			reason="Failure Date is required.",
		)
		text = str(row).lower()
		for word in ("customer", "plate", "amount", "cost", "api_key", "api_secret"):
			self.assertNotIn(word, text)
		self.assertEqual(row["name"], "WC-MAZDA")
		self.assertEqual(REASON_DRAFT, "draft")


class TestVehicleDeliveryNoteExport(unittest.TestCase):
	def test_submitted_mazda_delivery_matches_enabled_scope(self):
		row = delivery_row(
			name="VDN-MAZDA",
			docstatus=1,
			posting_date="2026-02-01",
			chassis_number="CHS-MAZDA",
			vehicle_unit="CHS-MAZDA",
			make="MAZDA",
		)
		self.assertEqual(tuple(row), DELIVERY_FIELDS)
		self.assertIsNone(scope_mismatch("Dealer Co", "MAZDA", enabled_scope_pairs(CONNECTIONS)))
		self.assertEqual(
			scope_mismatch("Dealer Co", "HONDA", enabled_scope_pairs(CONNECTIONS))["category"],
			REASON_OUTSIDE_MAKE,
		)
