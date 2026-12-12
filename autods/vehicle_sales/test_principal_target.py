# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal Target follows ADR-041 and ADR-042.

This file reads the DocType JSON and the controller source, and it imports
``principal_target_rules``, which does not import Frappe. A bench that has
already loaded Frappe is left alone.
"""

import json
import unittest
from pathlib import Path

from autods.vehicle_sales.principal_target_rules import (
	DRAFT,
	SUBMITTED,
	PrincipalTargetError,
	evaluate_principal_target,
)

VEHICLE_SALES = Path(__file__).resolve().parent
APP = VEHICLE_SALES.parent
TARGET_JSON = VEHICLE_SALES / "doctype" / "principal_target" / "principal_target.json"
TARGET_PY = VEHICLE_SALES / "doctype" / "principal_target" / "principal_target.py"
RULES_PY = VEHICLE_SALES / "principal_target_rules.py"
MODULES_TXT = APP / "modules.txt"
WORKSPACE = VEHICLE_SALES / "workspace" / "vehicle_sales" / "vehicle_sales.json"

MONEY_WORDS = (
	"GL Entry",
	"Journal Entry",
	"Payment Entry",
	"Vehicle Cost Ledger",
	"grand_total",
	"insert(",
	"sendmail",
	"enqueue",
)

FORBIDDEN_FIELDS = (
	"target_quantity",
	"incentive",
	"holdback",
	"amount",
	"code",
	"description",
	"vehicle_unit",
	"plate_no",
)


def _meta():
	return json.loads(TARGET_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _target(**overrides):
	values = {
		"vehicle_make": "MAKE-1",
		"make_found": True,
		"quantity": None,
		"sales_invoice": None,
		"invoice_found": False,
		"invoice_docstatus": None,
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_principal_target(**values)


class TestPrincipalTargetDocument(unittest.TestCase):
	def test_doctype_names_a_make_and_an_optional_invoice(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Principal Target")
		self.assertEqual(meta["module"], "Vehicle Sales")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(meta.get("track_changes"), 1)
		self.assertEqual(_field(meta, "naming_series")["options"], "PT-.YYYY.-")
		make = _field(meta, "vehicle_make")
		self.assertEqual(make["options"], "Vehicle Make")
		self.assertEqual(make["reqd"], 1)
		invoice = _field(meta, "sales_invoice")
		self.assertEqual(invoice["options"], "Sales Invoice")
		self.assertFalse(invoice.get("reqd"))
		status = _field(meta, "status")
		self.assertEqual(status["options"], "Draft\nSubmitted")
		self.assertEqual(status.get("default"), "Draft")
		self.assertEqual(status.get("read_only"), 1)
		self.assertEqual(status.get("no_copy"), 1)
		self.assertFalse(status.get("allow_on_submit"))
		links = {field["options"] for field in meta["fields"] if field["fieldtype"] == "Link"}
		self.assertEqual(links, {"Vehicle Make", "Sales Invoice"})
		self.assertNotIn("Currency", {field["fieldtype"] for field in meta["fields"]})
		self.assertNotIn("Table", {field["fieldtype"] for field in meta["fields"]})

	def test_quantity_is_a_count_and_incentive_and_holdback_are_not_fields(self):
		meta = _meta()
		quantity = _field(meta, "quantity")
		self.assertEqual(quantity["fieldtype"], "Int")
		self.assertEqual(quantity["label"], "Quantity")
		self.assertEqual(quantity.get("non_negative"), 1)
		self.assertFalse(quantity.get("reqd"))
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		for forbidden in FORBIDDEN_FIELDS:
			self.assertNotIn(forbidden, fieldnames)
		self.assertNotIn("Currency", {field["fieldtype"] for field in meta["fields"]})
		source = TARGET_PY.read_text(encoding="utf-8")
		rules = RULES_PY.read_text(encoding="utf-8")
		for word in MONEY_WORDS:
			self.assertNotIn(word, source)
		self.assertIn("evaluate_principal_target", source)
		self.assertIn('db_set("status"', source)
		self.assertNotIn("session", source)
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)

	def test_permissions_are_system_manager_and_sales_user(self):
		rows = _meta()["permissions"]
		self.assertEqual([row["role"] for row in rows], ["System Manager", "Sales User"])
		for row in rows:
			self.assertEqual(row["submit"], 1)
			self.assertEqual(row["cancel"], 1)
			self.assertEqual(row["create"], 1)
		by_role = {row["role"]: row for row in rows}
		self.assertEqual(by_role["System Manager"]["delete"], 1)
		self.assertFalse(by_role["Sales User"].get("delete"))

	def test_no_new_module_or_workspace_shortcut(self):
		modules = [
			line.strip() for line in MODULES_TXT.read_text(encoding="utf-8").splitlines() if line.strip()
		]
		self.assertEqual(
			modules,
			["AutoDS", "Vehicle Sales", "Service", "Spareparts", "Sales and Pricing", "Principal Management"],
		)
		workspace = WORKSPACE.read_text(encoding="utf-8")
		self.assertNotIn("Principal Target", workspace)
		self.assertFalse((APP / "desktop_icon" / "principal_target.json").exists())


class TestPrincipalTargetRules(unittest.TestCase):
	def test_make_without_an_invoice_stays_draft(self):
		self.assertEqual(_target(), DRAFT)

	def test_blank_status_returns_draft(self):
		self.assertEqual(_target(status=""), DRAFT)
		self.assertEqual(_target(status=None), DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(PrincipalTargetError):
			_target(status=SUBMITTED)

	def test_submitting_returns_submitted(self):
		self.assertEqual(_target(submitting=True), SUBMITTED)

	def test_submitted_docstatus_returns_submitted(self):
		self.assertEqual(_target(docstatus=1), SUBMITTED)

	def test_cancelled_docstatus_returns_draft(self):
		self.assertEqual(_target(docstatus=2, status=SUBMITTED), DRAFT)

	def test_missing_make_raises(self):
		for vehicle_make in ("", "  ", None):
			with self.assertRaises(PrincipalTargetError) as raised:
				_target(vehicle_make=vehicle_make, make_found=False)
			self.assertEqual(str(raised.exception), "Vehicle Make is required.")

	def test_unknown_make_raises(self):
		with self.assertRaises(PrincipalTargetError) as raised:
			_target(make_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Make was not found.")

	def test_open_invoice_passes(self):
		for invoice_docstatus in (0, 1):
			self.assertEqual(
				_target(sales_invoice="SINV-1", invoice_found=True, invoice_docstatus=invoice_docstatus),
				DRAFT,
			)

	def test_whitespace_invoice_is_blank(self):
		self.assertEqual(_target(sales_invoice="  "), DRAFT)

	def test_missing_invoice_raises(self):
		with self.assertRaises(PrincipalTargetError) as raised:
			_target(sales_invoice="SINV-1", invoice_found=False)
		self.assertEqual(str(raised.exception), "Sales Invoice was not found.")

	def test_cancelled_invoice_raises(self):
		with self.assertRaises(PrincipalTargetError) as raised:
			_target(sales_invoice="SINV-1", invoice_found=True, invoice_docstatus=2)
		self.assertEqual(str(raised.exception), "Sales Invoice is cancelled.")

	def test_blank_or_zero_quantity_is_allowed(self):
		self.assertEqual(_target(quantity=None), DRAFT)
		self.assertEqual(_target(quantity=""), DRAFT)
		self.assertEqual(_target(quantity=0), DRAFT)
		self.assertEqual(_target(quantity=12, submitting=True), SUBMITTED)

	def test_quantity_must_be_a_whole_number_of_zero_or_more(self):
		for quantity in (-1, True, False, 1.5, "12", "  "):
			with self.assertRaises(PrincipalTargetError) as raised:
				_target(quantity=quantity)
			self.assertEqual(str(raised.exception), "Quantity must be a whole number of zero or more.")
