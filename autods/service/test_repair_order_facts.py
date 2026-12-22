# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order warranty facts follow ADR-045.

This file reads the DocType JSON and the controller source, and it imports
``repair_order_rules``, which does not import Frappe. A bench that has already
loaded Frappe is left alone. Warranty Claim keeps its Service home.
"""

import json
import re
import unittest
from pathlib import Path

from autods.service.repair_order_rules import RepairOrderRulesError, check_repair_order_facts

SERVICE = Path(__file__).resolve().parent
REPAIR_JSON = SERVICE / "doctype" / "repair_order" / "repair_order.json"
REPAIR_PY = SERVICE / "doctype" / "repair_order" / "repair_order.py"
RULES_PY = SERVICE / "repair_order_rules.py"
CLAIM_JSON = SERVICE / "doctype" / "warranty_claim" / "warranty_claim.json"

STATUS_OPTIONS = "Draft\nSubmitted\nCompleted\nCancelled"
DECISIONS = ("Accepted", "Partial", "Rejected")
CLAIM_FIELDNAMES = (
	"naming_series",
	"vehicle_unit",
	"repair_order",
	"column_break_status",
	"status",
	"sales_invoice",
	"principal_decision",
	"company",
	"connection",
	"remote_name",
	"last_synced_on",
	"connections_tab",
)
CURRENCY_FIELDS = 38


def _meta():
	return json.loads(REPAIR_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _facts(**overrides):
	values = {
		"failure_date": None,
		"coverage": None,
		"campaign": None,
		"failed_part_return": 0,
		"principal_decision": None,
	}
	values.update(overrides)
	return check_repair_order_facts(**values)


class TestRepairOrderFacts(unittest.TestCase):
	def test_five_fields_and_allow_on_submit_only_on_principal_decision(self):
		meta = _meta()
		failure_date = _field(meta, "failure_date")
		self.assertEqual(failure_date["fieldtype"], "Date")
		self.assertEqual(failure_date["label"], "Failure Date")
		self.assertFalse(failure_date.get("reqd"))
		self.assertFalse(failure_date.get("allow_on_submit"))
		coverage = _field(meta, "coverage")
		self.assertEqual(coverage["fieldtype"], "Data")
		self.assertEqual(coverage["label"], "Coverage")
		self.assertFalse(coverage.get("reqd"))
		self.assertFalse(coverage.get("allow_on_submit"))
		campaign = _field(meta, "campaign")
		self.assertEqual(campaign["fieldtype"], "Data")
		self.assertEqual(campaign["label"], "Campaign")
		self.assertFalse(campaign.get("reqd"))
		self.assertFalse(campaign.get("allow_on_submit"))
		failed = _field(meta, "failed_part_return")
		self.assertEqual(failed["fieldtype"], "Check")
		self.assertEqual(failed["label"], "Failed Part Return")
		self.assertEqual(failed.get("default"), "0")
		self.assertFalse(failed.get("reqd"))
		self.assertFalse(failed.get("allow_on_submit"))
		decision = _field(meta, "principal_decision")
		self.assertEqual(decision["fieldtype"], "Select")
		self.assertEqual(decision["label"], "Principal Decision")
		self.assertEqual(decision["options"], "\nAccepted\nPartial\nRejected")
		self.assertEqual(decision.get("allow_on_submit"), 1)
		self.assertFalse(decision.get("reqd"))
		flagged = [field["fieldname"] for field in meta["fields"] if field.get("allow_on_submit")]
		self.assertEqual(flagged, ["principal_decision"])

	def test_status_options_and_permission_stay(self):
		meta = _meta()
		status = _field(meta, "status")
		self.assertEqual(status["options"], STATUS_OPTIONS)
		self.assertFalse(status.get("allow_on_submit"))
		self.assertEqual(
			[row["role"] for row in meta["permissions"]],
			["System Manager", "Service User", "Service Manager"],
		)

	def test_odometer_stays_data_and_no_currency_or_mileage_is_added(self):
		meta = _meta()
		self.assertEqual(_field(meta, "odometer")["fieldtype"], "Data")
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		self.assertNotIn("mileage", fieldnames)
		self.assertFalse(
			any(field["fieldname"] == "mileage" and field["fieldtype"] == "Int" for field in meta["fields"])
		)
		currency = [field["fieldname"] for field in meta["fields"] if field["fieldtype"] == "Currency"]
		self.assertEqual(len(currency), CURRENCY_FIELDS)
		for name in ("failure_date", "coverage", "campaign", "failed_part_return", "principal_decision"):
			self.assertNotIn(name, currency)

	def test_blank_and_the_three_decisions_save_and_a_foreign_decision_raises(self):
		for principal_decision in (None, ""):
			self.assertIsNone(_facts(principal_decision=principal_decision))
		for principal_decision in DECISIONS:
			self.assertIsNone(_facts(principal_decision=principal_decision))
		self.assertIsNone(_facts(principal_decision="Partial", failed_part_return=0))
		for principal_decision in ("Approved", "Declined", "accepted", 1):
			with self.assertRaises(RepairOrderRulesError):
				_facts(principal_decision=principal_decision)

	def test_controller_does_not_assign_status_from_the_decision(self):
		source = REPAIR_PY.read_text(encoding="utf-8")
		start = source.index("\tdef validate(self):")
		body = source[start:].split("\n\tdef ", 1)[0]
		self.assertIn("check_repair_order_facts(", body)
		self.assertNotIn("self.status", body)
		self.assertIsNone(re.search(r"self\.status\s*=\s*[^\n]*principal_decision", source))

	def test_warranty_claim_fieldnames_stay(self):
		claim = json.loads(CLAIM_JSON.read_text(encoding="utf-8"))
		self.assertEqual(tuple(field["fieldname"] for field in claim["fields"]), CLAIM_FIELDNAMES)

	def test_rules_do_not_import_frappe_or_insert(self):
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("from frappe", rules)
		self.assertNotIn("insert(", rules)
		self.assertNotIn("sys.modules", rules)
