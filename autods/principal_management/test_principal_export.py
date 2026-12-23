# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal export and inbound rules. This file does not import Frappe."""

import unittest
from pathlib import Path

from autods.principal_management.principal_export_rules import (
	CLAIM_FIELDS,
	DELIVERY_FIELDS,
	EXPORT_METHOD,
	INBOUND_METHOD,
	PING_METHOD,
	RECEIVE_EXPORT_METHOD,
	claim_export_rows,
	claim_row,
	connect_requires_remote_company,
	delivery_row,
	export_payload,
	inbound_decision,
	inbound_target,
	require_accepted_receive,
	require_site_identifier,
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
		self.assertIn("require_accepted_receive", export)
		self.assertIn("claim_export_rows", export)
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
		sync = (MODULE / "principal_sync.py").read_text(encoding="utf-8")
		self.assertIn("PING_METHOD", sync)
		self.assertIn("connect_requires_remote_company", sync)

	def test_site_identifier_is_a_hostname(self):
		self.assertEqual(require_site_identifier("Dealer.Example"), "dealer.example")
		self.assertEqual(require_site_identifier(" dealer.example "), "dealer.example")
		for value in (
			"",
			"https://dealer.example",
			"http://dealer.example",
			"dealer.example:443",
			"dealer.example/path",
			"dealer.example/api",
		):
			with self.assertRaises(PrincipalSyncError):
				require_site_identifier(value)

	def test_connect_skips_company_when_principal_ping_identifies_the_app(self):
		principal_ping = {"message": {"ok": 1, "app": "autods_principal"}}
		self.assertFalse(connect_requires_remote_company(principal_ping))
		self.assertFalse(connect_requires_remote_company({"ok": 1, "app": "autods_principal"}))
		erpnext_ping = {"message": {"ok": 1}}
		self.assertTrue(connect_requires_remote_company(erpnext_ping))
		with self.assertRaises(PrincipalSyncError):
			connect_requires_remote_company({"message": {"ok": 0, "app": "autods_principal"}})
		with self.assertRaises(PrincipalSyncError):
			connect_requires_remote_company({"message": ""})

	def test_rejected_receive_is_not_success(self):
		accepted = {"message": {"accepted": 1, "rejected": 0, "exceptions": []}}
		self.assertEqual(require_accepted_receive(accepted)["rejected"], 0)
		rejected = {
			"message": {
				"accepted": 0,
				"rejected": 1,
				"exceptions": [
					{
						"row_number": 1,
						"reason": "On AutoDS claim has no accepted retail delivery.",
						"raw_line": "WC-1",
					}
				],
			}
		}
		with self.assertRaises(PrincipalSyncError) as caught:
			require_accepted_receive(rejected)
		self.assertIn("Principal rejected the export.", str(caught.exception))
		self.assertIn("On AutoDS claim has no accepted retail delivery.", str(caught.exception))

	def test_claim_payload_includes_matching_submitted_delivery(self):
		delivery = delivery_row(
			name="VDN-1",
			docstatus=1,
			posting_date="2026-02-01",
			chassis_number="CHS1",
			vehicle_unit="CHS1",
			make="TOY",
		)
		other = delivery_row(
			name="VDN-2",
			docstatus=1,
			posting_date="2026-02-02",
			chassis_number="CHS2",
			vehicle_unit="CHS2",
			make="TOY",
		)
		cancelled = delivery_row(
			name="VDN-3",
			docstatus=2,
			posting_date="2026-02-03",
			chassis_number="CHS1",
			vehicle_unit="CHS1",
			make="TOY",
		)
		claim = claim_row(
			name="WC-1",
			docstatus=1,
			repair_order="RO-1",
			vehicle_unit="CHS1",
			vehicle_chassis_number="CHS1",
			failure_date="2026-03-01",
			odometer="1200",
			coverage="Standard",
			campaign="",
			failed_part_return=0,
		)
		deliveries, claims = claim_export_rows(
			claim=claim,
			deliveries=[delivery, other, cancelled],
		)
		self.assertEqual([row["name"] for row in deliveries], ["VDN-1"])
		self.assertEqual(claims[0]["name"], "WC-1")
		self.assertEqual(deliveries[0]["name"], "VDN-1")
		alone, only_claim = claim_export_rows(claim=claim, deliveries=[other, cancelled])
		self.assertEqual(alone, [])
		self.assertEqual(only_claim[0]["name"], "WC-1")
		payload = export_payload(
			site_identifier="dealer.example",
			dealer="D-1",
			deliveries=deliveries,
			claims=claims,
		)
		self.assertEqual(payload["deliveries"][0]["name"], "VDN-1")
		self.assertEqual(payload["claims"][0]["name"], "WC-1")
