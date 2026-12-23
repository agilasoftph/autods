# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Financing follows ADR-033, ADR-036, ADR-043, and ADR-154.

This file reads the DocType JSON and the controller source, and it imports
``financing_rules``, which does not import Frappe. A bench that has already
loaded Frappe is left alone.
"""

import json
import unittest
from pathlib import Path

from autods.vehicle_sales.financing_rules import (
	DECISIONS,
	DRAFT,
	SUBMITTED,
	FinancingError,
	evaluate_financing,
)

VEHICLE_SALES = Path(__file__).resolve().parent
FINANCING_JSON = VEHICLE_SALES / "doctype" / "financing" / "financing.json"
FINANCING_PY = VEHICLE_SALES / "doctype" / "financing" / "financing.py"
RULES_PY = VEHICLE_SALES / "financing_rules.py"

MONEY_WORDS = (
	"GL Entry",
	"Journal Entry",
	"Payment Entry",
	"Vehicle Cost Ledger",
	"grand_total",
	"insert(",
)

COPIED = (
	"vehicle_unit",
	"plate_no",
	"engine_number",
	"chassis_number",
	"code",
	"grand_total",
	"lender",
	"down_payment",
	"proceeds",
	"amortization",
	"term",
	"rate",
	"registration",
)


def _meta():
	return json.loads(FINANCING_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _financing(**overrides):
	values = {
		"vehicle_sales_order": "VSO-1",
		"order_found": True,
		"order_vehicle_unit": "UNIT-1",
		"financing_institution": "FI-1",
		"institution_found": True,
		"decision": None,
		"policy": None,
		"policy_found": False,
		"security_interest": None,
		"sales_invoice": None,
		"invoice_found": False,
		"invoice_docstatus": None,
		"invoice_vehicle_sales_order": None,
		"invoice_vehicle_unit": None,
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_financing(**values)


class TestFinancingDocument(unittest.TestCase):
	def test_doctype_links_the_order_and_an_optional_sales_invoice(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Financing")
		self.assertEqual(meta["module"], "Vehicle Sales")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(meta.get("track_changes"), 1)
		self.assertNotIn("Table", {field["fieldtype"] for field in meta["fields"]})
		order = _field(meta, "vehicle_sales_order")
		self.assertEqual(order["options"], "Vehicle Sales Order")
		self.assertEqual(order["reqd"], 1)
		invoice = _field(meta, "sales_invoice")
		self.assertEqual(invoice["options"], "Sales Invoice")
		self.assertFalse(invoice.get("reqd"))
		status = _field(meta, "status")
		self.assertEqual(status["options"], "Draft\nSubmitted")
		self.assertEqual(status.get("default"), "Draft")
		self.assertEqual(status.get("read_only"), 1)
		self.assertEqual(status.get("no_copy"), 1)
		self.assertFalse(status.get("allow_on_submit"))
		self.assertEqual(_field(meta, "naming_series")["options"], "FN-.YYYY.-")
		lender = _field(meta, "financing_institution")
		self.assertEqual(lender["options"], "Financing Institution")
		self.assertEqual(lender["fieldtype"], "Link")
		self.assertEqual(lender["reqd"], 1)
		decision = _field(meta, "decision")
		self.assertEqual(decision["fieldtype"], "Select")
		self.assertEqual(decision["options"], "\nApproval\nCondition\nDecline")
		self.assertFalse(decision.get("reqd"))
		self.assertFalse(decision.get("allow_on_submit"))
		policy = _field(meta, "policy")
		self.assertEqual(policy["fieldtype"], "Link")
		self.assertEqual(policy["options"], "Insurance")
		self.assertEqual(policy["label"], "Policy")
		self.assertFalse(policy.get("reqd"))
		security = _field(meta, "security_interest")
		self.assertEqual(security["fieldtype"], "Data")
		self.assertEqual(security["label"], "Security Interest")
		self.assertFalse(security.get("reqd"))
		self.assertFalse(security.get("allow_on_submit"))
		order = meta["field_order"]
		self.assertEqual(order[order.index("policy") + 1], "security_interest")

	def test_record_does_not_copy_identity_or_store_money(self):
		meta = _meta()
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		fieldtypes = {field["fieldtype"] for field in meta["fields"]}
		for copied in COPIED:
			self.assertNotIn(copied, fieldnames)
		self.assertNotIn("Currency", fieldtypes)
		for amount_name in (
			"premium",
			"approval_amount",
			"condition_amount",
			"decline_amount",
			"down_payment",
			"proceeds",
			"loan",
			"chattel_mortgage",
		):
			self.assertNotIn(amount_name, fieldnames)
		self.assertEqual(
			[field["fieldname"] for field in meta["fields"] if field.get("options") == "Sales Invoice"],
			["sales_invoice"],
		)
		source = FINANCING_PY.read_text(encoding="utf-8")
		for word in MONEY_WORDS:
			self.assertNotIn(word, source)
		self.assertIn("evaluate_financing", source)
		self.assertIn("financing_institution", source)
		self.assertIn("decision", source)
		self.assertIn("policy", source)
		self.assertIn("security_interest", source)
		self.assertIn('db_set("status"', source)
		self.assertNotIn("set_value", source)
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("sys.modules", rules)
		self.assertNotIn("import frappe", rules)

	def test_permission_is_sales_user_and_system_manager(self):
		meta = _meta()
		roles = [row["role"] for row in meta["permissions"]]
		self.assertEqual(roles, ["System Manager", "Sales User"])
		manager = meta["permissions"][0]
		sales = meta["permissions"][1]
		for row in (manager, sales):
			self.assertEqual(row["create"], 1)
			self.assertEqual(row["write"], 1)
			self.assertEqual(row["submit"], 1)
			self.assertEqual(row["cancel"], 1)
			self.assertEqual(row["amend"], 1)
		self.assertEqual(manager["delete"], 1)
		self.assertFalse(sales.get("delete"))


class TestFinancingRules(unittest.TestCase):
	def test_draft_accepts_an_order_that_names_a_unit(self):
		self.assertEqual(_financing(), DRAFT)

	def test_empty_status_becomes_draft(self):
		self.assertEqual(_financing(status=""), DRAFT)
		self.assertEqual(_financing(status=None), DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(FinancingError):
			_financing(status=SUBMITTED)

	def test_submit_sets_submitted_and_cancel_returns_to_draft(self):
		self.assertEqual(_financing(submitting=True), SUBMITTED)
		self.assertEqual(_financing(docstatus=1, status=DRAFT), SUBMITTED)
		self.assertEqual(_financing(docstatus=2, status=SUBMITTED), DRAFT)

	def test_lender_is_required_and_must_exist(self):
		with self.assertRaises(FinancingError):
			_financing(financing_institution="")
		with self.assertRaises(FinancingError):
			_financing(financing_institution="   ")
		with self.assertRaises(FinancingError):
			_financing(financing_institution=None)
		with self.assertRaises(FinancingError):
			_financing(institution_found=False)
		self.assertEqual(_financing(submitting=True), SUBMITTED)

	def test_order_must_exist_and_name_a_unit(self):
		with self.assertRaises(FinancingError):
			_financing(order_found=False)
		with self.assertRaises(FinancingError):
			_financing(vehicle_sales_order="")
		with self.assertRaises(FinancingError):
			_financing(vehicle_sales_order="   ")
		with self.assertRaises(FinancingError):
			_financing(order_vehicle_unit="")
		with self.assertRaises(FinancingError):
			_financing(order_vehicle_unit="   ")

	def test_sales_invoice_must_match_the_order_when_those_fields_are_set(self):
		self.assertEqual(
			_financing(
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_vehicle_sales_order="VSO-1",
				invoice_vehicle_unit="UNIT-1",
			),
			DRAFT,
		)
		self.assertEqual(
			_financing(sales_invoice="SINV-1", invoice_found=True, invoice_docstatus=0),
			DRAFT,
		)
		self.assertEqual(
			_financing(
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_vehicle_sales_order="",
				invoice_vehicle_unit="   ",
			),
			DRAFT,
		)
		self.assertEqual(_financing(sales_invoice="   "), DRAFT)
		with self.assertRaises(FinancingError):
			_financing(sales_invoice="SINV-1", invoice_found=False)
		with self.assertRaises(FinancingError):
			_financing(sales_invoice="SINV-1", invoice_found=True, invoice_docstatus=2)
		with self.assertRaises(FinancingError):
			_financing(
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_vehicle_sales_order="VSO-2",
			)
		with self.assertRaises(FinancingError):
			_financing(
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_vehicle_unit="UNIT-2",
			)

	def test_decision_is_approval_condition_or_decline(self):
		self.assertEqual(DECISIONS, ("Approval", "Condition", "Decline"))
		for decision in ("", "   ", None, *DECISIONS):
			self.assertEqual(_financing(decision=decision), DRAFT)
		self.assertEqual(_financing(decision="Approval", submitting=True), SUBMITTED)
		for decision in ("Approved", "Declined", "Pending", 1, True):
			with self.assertRaises(FinancingError) as raised:
				_financing(decision=decision)
			self.assertEqual(str(raised.exception), "Decision must be Approval, Condition, or Decline.")

	def test_policy_links_an_existing_insurance_row(self):
		self.assertEqual(_financing(policy=None), DRAFT)
		self.assertEqual(_financing(policy=""), DRAFT)
		self.assertEqual(_financing(policy="   "), DRAFT)
		self.assertEqual(_financing(policy="INS-1", policy_found=True), DRAFT)
		with self.assertRaises(FinancingError) as raised:
			_financing(policy="INS-1", policy_found=False)
		self.assertEqual(str(raised.exception), "Policy was not found.")
		with self.assertRaises(FinancingError):
			_financing(policy=1, policy_found=True)

	def test_security_interest_is_optional_text(self):
		self.assertEqual(_financing(security_interest=None), DRAFT)
		self.assertEqual(_financing(security_interest=""), DRAFT)
		self.assertEqual(_financing(security_interest="   "), DRAFT)
		self.assertEqual(_financing(security_interest="SI-1"), DRAFT)
		self.assertEqual(_financing(security_interest="SI-1", submitting=True), SUBMITTED)
		with self.assertRaises(FinancingError) as raised:
			_financing(security_interest=1)
		self.assertEqual(str(raised.exception), "Security Interest must be text.")
