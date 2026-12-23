# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal sync rules. This file does not import Frappe."""

import json
import unittest
from pathlib import Path

from urllib.error import HTTPError, URLError

from autods.principal_management.principal_sync_rules import (
	PrincipalSyncError,
	accept_decision,
	cancel_after_sync_message,
	draft_target_action,
	is_retryable_http_status,
	is_retryable_remote_error,
	match_claim_connection,
	match_order_connection,
	next_catalog_status,
	purchase_rate,
	redact_secrets,
	remote_backoff_seconds,
	require_https_url,
	reuse_remote_name,
	stop_missing_remote_document,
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
		self.assertTrue(is_retryable_http_status(502))
		self.assertTrue(is_retryable_http_status(503))
		self.assertTrue(is_retryable_http_status(504))
		self.assertFalse(is_retryable_http_status(401))
		self.assertFalse(is_retryable_http_status(403))
		self.assertFalse(is_retryable_http_status(417))
		self.assertTrue(is_retryable_remote_error(TimeoutError("timed out")))
		self.assertTrue(is_retryable_remote_error(URLError("connection refused")))
		self.assertTrue(
			is_retryable_remote_error(HTTPError("https://principal.example", 503, "busy", hdrs=None, fp=None))
		)
		self.assertFalse(
			is_retryable_remote_error(HTTPError("https://principal.example", 401, "no", hdrs=None, fp=None))
		)
		self.assertFalse(
			is_retryable_remote_error(HTTPError("https://principal.example", 417, "bad", hdrs=None, fp=None))
		)
		self.assertEqual(remote_backoff_seconds(1), 0.4)
		self.assertEqual(remote_backoff_seconds(2), 0.8)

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
		with self.assertRaises(PrincipalSyncError) as order_stop:
			stop_missing_remote_document("order")
		self.assertEqual(str(order_stop.exception), "The Principal app has no order document.")
		with self.assertRaises(PrincipalSyncError) as advisory_stop:
			stop_missing_remote_document("advisory")
		self.assertIn("Recall and Bulletin", str(advisory_stop.exception))
		self.assertIn("does not map", str(advisory_stop.exception))
		with self.assertRaises(PrincipalSyncError) as coverage_stop:
			stop_missing_remote_document("coverage")
		self.assertEqual(str(coverage_stop.exception), "The Principal app has no Principal Coverage Rule document.")
		with self.assertRaises(PrincipalSyncError) as model_stop:
			stop_missing_remote_document("model")
		self.assertEqual(str(model_stop.exception), "The Principal app has no Vehicle Model document.")
		with self.assertRaises(PrincipalSyncError) as variant_stop:
			stop_missing_remote_document("variant")
		self.assertEqual(str(variant_stop.exception), "The Principal app has no Vehicle Variant document.")
		with self.assertRaises(PrincipalSyncError) as item_stop:
			stop_missing_remote_document("item")
		self.assertEqual(str(item_stop.exception), "The Principal app has no Item catalog document.")
		with self.assertRaises(PrincipalSyncError) as target_stop:
			stop_missing_remote_document("target")
		self.assertIn("Principal Target Issue", str(target_stop.exception))
		self.assertIn("does not map", str(target_stop.exception))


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
		self.assertIn("connect_requires_remote_company", sync)
		self.assertIn("PRINCIPAL_MAKE_DOCTYPE", sync)
		remote = (MODULE / "principal_remote.py").read_text(encoding="utf-8")
		self.assertIn("is_retryable_remote_error", remote)
		self.assertIn("redact_secrets", remote)
		self.assertIn("_NoRedirect", remote)
		self.assertIn("Read Principal Make.", sync)
		self.assertNotIn('"Vehicle Make"', sync)
		self.assertNotIn('"Vehicle Model"', sync)
		self.assertNotIn('"Vehicle Variant"', sync)
		self.assertNotIn('"Principal Coverage Rule"', sync)
		self.assertNotIn('"Principal Target"', sync)
		self.assertIn('stop_missing_remote_document("order")', sync)
		self.assertIn('stop_missing_remote_document("advisory")', sync)
		self.assertIn('stop_missing_remote_document("coverage")', sync)
		self.assertIn('stop_missing_remote_document("model")', sync)
		self.assertIn('stop_missing_remote_document("variant")', sync)
		self.assertIn('stop_missing_remote_document("item")', sync)
		self.assertIn('stop_missing_remote_document("target")', sync)
		self.assertNotIn("upsert_remote", sync)
		rules = (MODULE / "principal_sync_rules.py").read_text(encoding="utf-8")
		self.assertIn('PRINCIPAL_MAKE_DOCTYPE = "Make"', rules)
		self.assertIn("Recall and Bulletin", rules)
		self.assertIn("Principal Target Issue", rules)
		notice = (APP / "public/js/principal_notice.js").read_text(encoding="utf-8")
		self.assertIn("autods-sa-head", notice)
		self.assertIn("autods-jc-dash", notice)
