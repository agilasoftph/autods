# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal sync rules. This file does not import Frappe."""

import json
import unittest
from pathlib import Path

from autods.principal_management.principal_sync_rules import (
	PrincipalSyncError,
	accept_decision,
	cancel_after_sync_message,
	draft_target_action,
	match_claim_connection,
	match_order_connection,
	next_catalog_status,
	purchase_rate,
	redact_secrets,
	require_https_url,
	reuse_remote_name,
	sync_allowed,
)

APP = Path(__file__).resolve().parents[1]
MODULE = Path(__file__).resolve().parent


def _load(path):
	return json.loads(path.read_text(encoding="utf-8"))


CONNECTIONS = [
	{
		"company": "Dealer Co",
		"vehicle_make": "MAKE",
		"supplier": "SUP-1",
		"enabled": 1,
		"last_connect_ok": 1,
	},
	{
		"company": "Dealer Co",
		"vehicle_make": "MAKE",
		"supplier": "SUP-2",
		"enabled": 1,
		"last_connect_ok": 1,
	},
]


class TestPrincipalSyncRules(unittest.TestCase):
	def test_https_url_and_secret_redaction(self):
		self.assertEqual(require_https_url("https://principal.example"), "https://principal.example")
		with self.assertRaises(PrincipalSyncError):
			require_https_url("http://principal.example")
		self.assertEqual(redact_secrets("token abc", ["abc"]), "token [redacted]")

	def test_claim_match_uses_repair_company_and_make(self):
		row = match_claim_connection(
			repair_order="RO-1",
			repair_company="Dealer Co",
			vehicle_make="MAKE",
			vehicle_company="",
			connections=CONNECTIONS[:1],
		)
		self.assertEqual(row["supplier"], "SUP-1")
		with self.assertRaises(PrincipalSyncError):
			match_claim_connection(
				repair_order="RO-1",
				repair_company="",
				vehicle_make="MAKE",
				vehicle_company="",
				connections=CONNECTIONS[:1],
			)
		with self.assertRaises(PrincipalSyncError):
			match_claim_connection(
				repair_order="RO-1",
				repair_company="Dealer Co",
				vehicle_make="",
				vehicle_company="",
				connections=CONNECTIONS[:1],
			)
		with self.assertRaises(PrincipalSyncError):
			match_claim_connection(
				repair_order="RO-1",
				repair_company="Dealer Co",
				vehicle_make="MAKE",
				vehicle_company="Other Co",
				connections=CONNECTIONS[:1],
			)
		with self.assertRaises(PrincipalSyncError):
			match_claim_connection(
				repair_order="RO-1",
				repair_company="Dealer Co",
				vehicle_make="MAKE",
				vehicle_company="",
				connections=CONNECTIONS,
			)

	def test_order_match_includes_supplier(self):
		row = match_order_connection(
			company="Dealer Co",
			vehicle_make="MAKE",
			supplier="SUP-2",
			connections=CONNECTIONS,
		)
		self.assertEqual(row["supplier"], "SUP-2")

	def test_sync_reuse_cancel_catalog_and_rate(self):
		with self.assertRaises(PrincipalSyncError):
			sync_allowed(auto_sync=0, last_connect_ok=1)
		with self.assertRaises(PrincipalSyncError):
			sync_allowed(auto_sync=1, last_connect_ok=0)
		self.assertTrue(sync_allowed(auto_sync=1, last_connect_ok=1))
		self.assertEqual(reuse_remote_name(" REM-1 "), "REM-1")
		self.assertEqual(cancel_after_sync_message("REM-1", "claim"), "The remote claim still stands.")
		self.assertEqual(cancel_after_sync_message("", "claim"), "")
		self.assertEqual(accept_decision("Partial"), "Partial")
		with self.assertRaises(PrincipalSyncError):
			accept_decision("Maybe")
		self.assertEqual(next_catalog_status(["Rejected"]), "insert")
		self.assertEqual(next_catalog_status(["Pending"]), "update")
		self.assertIsNone(purchase_rate(None))
		self.assertEqual(purchase_rate(12), 12)
		self.assertEqual(draft_target_action(draft_name="PT-1", submitted_name="PT-2"), ("update", "PT-1"))
		self.assertEqual(draft_target_action(draft_name="", submitted_name="PT-2"), ("insert", None))


class TestPrincipalSyncDocuments(unittest.TestCase):
	def test_new_doctypes_have_no_currency(self):
		for folder in (
			"principal_order",
			"principal_advisory",
			"principal_coverage_rule",
			"principal_catalog_row",
			"principal_sync_log",
			"principal_connection",
		):
			meta = _load(MODULE / "doctype" / folder / f"{folder}.json")
			self.assertEqual(meta["module"], "Principal Management")
			self.assertNotIn("Currency", {field["fieldtype"] for field in meta["fields"]})
			text = json.dumps(meta).lower()
			self.assertNotIn("base_price", text)
		settings = _load(MODULE / "doctype/principal_settings/principal_settings.json")
		fields = {row["fieldname"]: row for row in settings["fields"]}
		self.assertEqual(fields["brand"]["fieldname"], "brand")
		self.assertEqual(fields["connections"]["options"], "Principal Connection")
		connection = _load(MODULE / "doctype/principal_connection/principal_connection.json")
		types = {row["fieldname"]: row["fieldtype"] for row in connection["fields"]}
		self.assertEqual(types["api_key"], "Password")
		self.assertEqual(types["api_secret"], "Password")

	def test_controllers_do_not_post_ledgers(self):
		banned = ("GL Entry", "Stock Ledger Entry", "insert into")
		for path in MODULE.rglob("*.py"):
			if path.name.startswith("test_"):
				continue
			source = path.read_text(encoding="utf-8")
			for word in banned:
				self.assertNotIn(word, source)
		rules = (MODULE / "principal_sync_rules.py").read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		order = (MODULE / "doctype/principal_order/principal_order.py").read_text(encoding="utf-8")
		self.assertIn("make_purchase_order", order)
		self.assertIn("purchase_rate", order)
		advisory = (MODULE / "doctype/principal_advisory/principal_advisory.py").read_text(encoding="utf-8")
		self.assertIn("autods_recall_blank_company", advisory)
		self.assertIn('repair.company = ""', advisory)
		hooks = (APP / "hooks.py").read_text(encoding="utf-8")
		self.assertIn("autods.principal_management.principal_sync.run_auto_sync", hooks)
		repair = (APP / "service/doctype/repair_order/repair_order.py").read_text(encoding="utf-8")
		self.assertIn("autods_recall_blank_company", repair)
		sync = (MODULE / "principal_sync.py").read_text(encoding="utf-8")
		export = (MODULE / "principal_export.py").read_text(encoding="utf-8")
		self.assertIn('["code", "chassis_number", "make", "company"]', export)
		self.assertIn("notify_principal", sync)
		self.assertIn("Vehicle Make", sync)
		self.assertIn("Principal Coverage Rule", sync)
		notice = (APP / "public/js/principal_notice.js").read_text(encoding="utf-8")
		self.assertIn("autods-sa-head", notice)
		self.assertIn("autods-jc-dash", notice)
