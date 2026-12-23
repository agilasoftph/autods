# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Integration rules tests. This file does not import Frappe."""

import unittest

from autods_principal.principal.integration_rules import (
	PrincipalIntegrationError,
	build_duplicate_key,
	clean,
	normalize_chassis,
	validate_claim_row,
	validate_decision,
	validate_delivery_row,
	validate_export_payload,
	validate_target_quantity,
)


class TestIntegrationRules(unittest.TestCase):
	def test_clean_normalizes_whitespace(self):
		self.assertEqual(clean("  hello   world  "), "hello world")
		self.assertEqual(clean(None), "")
		self.assertEqual(clean(""), "")
		self.assertEqual(clean(123), "123")

	def test_normalize_chassis(self):
		self.assertEqual(normalize_chassis("ABC-123-DEF"), "ABC123DEF")
		self.assertEqual(normalize_chassis("abc 123 def"), "ABC123DEF")
		self.assertEqual(normalize_chassis("  abc-123  "), "ABC123")

	def test_validate_export_payload(self):
		valid = {
			"site_identifier": "north.example",
			"dealer": "D-001",
			"deliveries": [],
			"claims": [],
		}
		self.assertTrue(validate_export_payload(valid))
		with self.assertRaises(PrincipalIntegrationError):
			validate_export_payload(None)
		with self.assertRaises(PrincipalIntegrationError):
			validate_export_payload({})
		with self.assertRaises(PrincipalIntegrationError):
			validate_export_payload(
				{"site_identifier": "", "dealer": "D-001", "deliveries": [], "claims": []}
			)
		with self.assertRaises(PrincipalIntegrationError):
			validate_export_payload(
				{
					"site_identifier": "north.example",
					"dealer": "D-001",
					"deliveries": "not a list",
					"claims": [],
				}
			)

	def test_validate_delivery_row(self):
		valid = {
			"name": "VDN-001",
			"docstatus": 1,
			"posting_date": "2026-01-15",
			"chassis_number": "CHS123",
			"vehicle_unit": "CHS123",
			"make": "TOY",
		}
		self.assertTrue(validate_delivery_row(valid))
		invalid_draft = valid.copy()
		invalid_draft["docstatus"] = 0
		with self.assertRaises(PrincipalIntegrationError):
			validate_delivery_row(invalid_draft)
		missing_chassis = valid.copy()
		missing_chassis["chassis_number"] = ""
		with self.assertRaises(PrincipalIntegrationError):
			validate_delivery_row(missing_chassis)

	def test_validate_claim_row(self):
		valid = {
			"name": "WC-001",
			"docstatus": 1,
			"repair_order": "RO-001",
			"vehicle_unit": "CHS123",
			"vehicle_chassis_number": "CHS123",
			"failure_date": "2026-01-10",
			"odometer": "50000",
			"coverage": "Standard",
			"campaign": "",
			"failed_part_return": 0,
		}
		self.assertTrue(validate_claim_row(valid))
		cancelled = valid.copy()
		cancelled["docstatus"] = 2
		self.assertTrue(validate_claim_row(cancelled))
		invalid_draft = valid.copy()
		invalid_draft["docstatus"] = 0
		with self.assertRaises(PrincipalIntegrationError):
			validate_claim_row(invalid_draft)

	def test_validate_decision(self):
		self.assertEqual(validate_decision("Accepted"), "Accepted")
		self.assertEqual(validate_decision("Partial"), "Partial")
		self.assertEqual(validate_decision("Rejected"), "Rejected")
		self.assertEqual(validate_decision("  Accepted  "), "Accepted")
		with self.assertRaises(PrincipalIntegrationError):
			validate_decision("Maybe")
		with self.assertRaises(PrincipalIntegrationError):
			validate_decision("")

	def test_validate_target_quantity(self):
		self.assertEqual(validate_target_quantity(10), 10)
		self.assertEqual(validate_target_quantity(0), 0)
		self.assertEqual(validate_target_quantity("5"), 5)
		with self.assertRaises(PrincipalIntegrationError):
			validate_target_quantity(None)
		with self.assertRaises(PrincipalIntegrationError):
			validate_target_quantity("")
		with self.assertRaises(PrincipalIntegrationError):
			validate_target_quantity(-1)
		with self.assertRaises(PrincipalIntegrationError):
			validate_target_quantity("abc")

	def test_build_duplicate_key(self):
		key = build_duplicate_key(
			doctype="Vehicle Delivery Note",
			name="VDN-001",
			site_identifier="north.example",
			dealer="D-001",
		)
		self.assertEqual(key, "Vehicle Delivery Note:VDN-001:north.example:D-001")
		key2 = build_duplicate_key(
			doctype="Warranty Claim",
			name="WC-001",
			site_identifier="south.example",
			dealer="D-002",
		)
		self.assertNotEqual(key, key2)


if __name__ == "__main__":
	unittest.main()
