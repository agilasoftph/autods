# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Trade In follows ADR-032, ADR-035, ADR-045, ADR-154, and ADR-157.

This file reads the DocType JSON and the controller source, and it imports
``trade_in_rules``, which does not import Frappe. A bench that has already
loaded Frappe is left alone.
"""

import json
import unittest
from pathlib import Path

from autods.vehicle_sales.trade_in_rules import (
	CONDITIONS,
	DRAFT,
	SUBMITTED,
	TradeInError,
	evaluate_trade_in,
)

SALES = Path(__file__).resolve().parent
TRADE_JSON = SALES / "doctype" / "trade_in" / "trade_in.json"
TRADE_PY = SALES / "doctype" / "trade_in" / "trade_in.py"
RULES_PY = SALES / "trade_in_rules.py"

MONEY_WORDS = (
	"GL Entry",
	"Payment Entry",
	"Vehicle Cost Ledger",
	"grand_total",
)


def _meta():
	return json.loads(TRADE_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _trade(**overrides):
	values = {
		"vehicle_sales_order": "VSO-1",
		"order_found": True,
		"order_vehicle_unit": "NEW-1",
		"acquired_vehicle_unit": "USED-1",
		"acquired_found": True,
		"customer": None,
		"customer_found": False,
		"sales_invoice": None,
		"invoice_found": False,
		"invoice_docstatus": None,
		"invoice_vehicle_sales_order": None,
		"invoice_vehicle_unit": None,
		"journal_entry": None,
		"journal_found": False,
		"journal_docstatus": None,
		"odometer": None,
		"condition": None,
		"encumbered": 0,
		"incoming_registration": None,
		"transfer_document": None,
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_trade_in(**values)


class TestTradeInDocument(unittest.TestCase):
	def test_doctype_links_the_sale_the_acquired_unit_and_the_sales_invoice(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Trade In")
		self.assertEqual(meta["module"], "Vehicle Sales")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(_field(meta, "vehicle_sales_order")["options"], "Vehicle Sales Order")
		self.assertEqual(_field(meta, "vehicle_sales_order")["reqd"], 1)
		self.assertEqual(_field(meta, "acquired_vehicle_unit")["options"], "Vehicle Unit")
		self.assertEqual(_field(meta, "acquired_vehicle_unit")["reqd"], 1)
		self.assertEqual(_field(meta, "sales_invoice")["options"], "Sales Invoice")
		self.assertEqual(_field(meta, "journal_entry")["options"], "Journal Entry")
		self.assertFalse(_field(meta, "journal_entry").get("reqd"))
		status = _field(meta, "status")
		self.assertEqual(status["options"], "Draft\nSubmitted")
		self.assertEqual(status.get("default"), "Draft")
		self.assertFalse(status.get("allow_on_submit"))
		self.assertEqual(_field(meta, "naming_series")["options"], "TI-.YYYY.-")
		odometer = _field(meta, "odometer")
		self.assertEqual(odometer["fieldtype"], "Int")
		self.assertEqual(odometer.get("non_negative"), 1)
		self.assertFalse(odometer.get("reqd"))
		condition = _field(meta, "condition")
		self.assertEqual(condition["fieldtype"], "Select")
		self.assertEqual(condition["options"], "\nGood\nFair\nPoor")
		self.assertFalse(condition.get("reqd"))
		encumbered = _field(meta, "encumbered")
		self.assertEqual(encumbered["fieldtype"], "Check")
		self.assertEqual(encumbered.get("default"), "0")
		self.assertFalse(encumbered.get("reqd"))

	def test_trade_in_does_not_copy_identity_or_store_money(self):
		meta = _meta()
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		fieldtypes = {field["fieldtype"] for field in meta["fields"]}
		for copied in (
			"plate_no",
			"engine_number",
			"chassis_number",
			"code",
			"grand_total",
			"allowance",
			"supplier",
		):
			self.assertNotIn(copied, fieldnames)
		self.assertIn("customer", fieldnames)
		self.assertIn("journal_entry", fieldnames)
		self.assertNotIn("Currency", fieldtypes)
		source = TRADE_PY.read_text(encoding="utf-8")
		self.assertIn("odometer", source)
		self.assertIn("condition", source)
		self.assertIn("encumbered", source)
		self.assertIn("customer", source)
		self.assertIn("journal_entry", source)
		self.assertNotIn("supplier", source)
		for word in MONEY_WORDS:
			self.assertNotIn(word, source)
		self.assertNotIn("insert(", source)
		self.assertNotIn("set_value", source)
		self.assertIn("evaluate_trade_in", source)
		self.assertNotIn("sys.modules", RULES_PY.read_text(encoding="utf-8"))

	def test_permissions_are_system_manager_and_sales_user(self):
		roles = [row["role"] for row in _meta()["permissions"]]
		self.assertEqual(roles, ["System Manager", "Sales User"])
		for row in _meta()["permissions"]:
			self.assertEqual(row["submit"], 1)
			self.assertEqual(row["cancel"], 1)


class TestTradeInRules(unittest.TestCase):
	def test_draft_links_a_sale_and_a_different_acquired_unit(self):
		self.assertEqual(_trade(), DRAFT)

	def test_empty_status_becomes_draft(self):
		self.assertEqual(_trade(status=""), DRAFT)
		self.assertEqual(_trade(status=None), DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(TradeInError):
			_trade(status=SUBMITTED)

	def test_submit_sets_submitted_and_cancel_returns_to_draft(self):
		self.assertEqual(_trade(submitting=True), SUBMITTED)
		self.assertEqual(_trade(docstatus=1, status=DRAFT), SUBMITTED)
		self.assertEqual(_trade(docstatus=2, status=SUBMITTED), DRAFT)

	def test_sale_must_exist_and_name_the_unit_being_sold(self):
		with self.assertRaises(TradeInError):
			_trade(order_found=False)
		with self.assertRaises(TradeInError):
			_trade(order_vehicle_unit="")
		with self.assertRaises(TradeInError):
			_trade(vehicle_sales_order="")

	def test_acquired_unit_must_exist_and_differ_from_the_sale(self):
		with self.assertRaises(TradeInError):
			_trade(acquired_found=False)
		with self.assertRaises(TradeInError):
			_trade(acquired_vehicle_unit="NEW-1")

	def test_sales_invoice_must_match_the_sale_when_those_fields_are_set(self):
		self.assertEqual(
			_trade(
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_vehicle_sales_order="VSO-1",
				invoice_vehicle_unit="NEW-1",
			),
			DRAFT,
		)
		self.assertEqual(_trade(sales_invoice="SINV-1", invoice_found=True, invoice_docstatus=0), DRAFT)
		with self.assertRaises(TradeInError):
			_trade(sales_invoice="SINV-1", invoice_found=False)
		with self.assertRaises(TradeInError):
			_trade(sales_invoice="SINV-1", invoice_found=True, invoice_docstatus=2)
		with self.assertRaises(TradeInError):
			_trade(
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_vehicle_sales_order="VSO-2",
			)
		with self.assertRaises(TradeInError):
			_trade(
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_vehicle_unit="USED-1",
			)

	def test_appraisal_facts_are_optional_and_checked(self):
		self.assertEqual(_trade(odometer=0, condition="Good", encumbered=1), DRAFT)
		self.assertEqual(_trade(odometer=None, condition="", encumbered=None), DRAFT)
		self.assertEqual(_trade(condition="Fair", encumbered="0"), DRAFT)
		self.assertEqual(_trade(condition="Poor", encumbered=True), DRAFT)
		self.assertEqual(CONDITIONS, ("Good", "Fair", "Poor"))
		for odometer in (-1, 1.5, True, "100"):
			with self.assertRaises(TradeInError):
				_trade(odometer=odometer)
		with self.assertRaises(TradeInError):
			_trade(condition="Wreck")
		with self.assertRaises(TradeInError):
			_trade(encumbered=2)

	def test_incoming_registration_and_transfer_document_are_optional_text(self):
		meta = _meta()
		for name, label in (
			("incoming_registration", "Incoming Registration"),
			("transfer_document", "Transfer Document"),
		):
			field = _field(meta, name)
			self.assertEqual(field["fieldtype"], "Data")
			self.assertEqual(field["label"], label)
			self.assertFalse(field.get("reqd"))
			self.assertFalse(field.get("allow_on_submit"))
			self.assertNotIn("options", field)
		order = meta["field_order"]
		self.assertLess(order.index("encumbered"), order.index("incoming_registration"))
		self.assertLess(order.index("incoming_registration"), order.index("transfer_document"))
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		for absent in ("supplier", "allowance"):
			self.assertNotIn(absent, fieldnames)
		links = {field.get("options") for field in meta["fields"] if field["fieldtype"] == "Link"}
		self.assertNotIn("Registration", links)
		self.assertNotIn("Supplier", links)
		self.assertIn("Customer", links)
		self.assertIn("Journal Entry", links)
		self.assertEqual(
			_trade(incoming_registration="REG-1", transfer_document="Deed of sale"),
			DRAFT,
		)
		self.assertEqual(_trade(incoming_registration=None, transfer_document=None), DRAFT)
		self.assertEqual(_trade(incoming_registration="", transfer_document=""), DRAFT)
		self.assertEqual(_trade(incoming_registration="   ", transfer_document="   "), DRAFT)
		with self.assertRaises(TradeInError):
			_trade(incoming_registration=1)
		with self.assertRaises(TradeInError):
			_trade(transfer_document=2)

	def test_customer_is_optional_and_must_exist_when_set(self):
		meta = _meta()
		field = _field(meta, "customer")
		self.assertEqual(field["fieldtype"], "Link")
		self.assertEqual(field["options"], "Customer")
		self.assertEqual(field["label"], "Customer")
		self.assertFalse(field.get("reqd"))
		self.assertFalse(field.get("allow_on_submit"))
		order = meta["field_order"]
		self.assertLess(order.index("acquired_vehicle_unit"), order.index("customer"))
		self.assertLess(order.index("customer"), order.index("odometer"))
		self.assertEqual(_trade(), DRAFT)
		self.assertEqual(_trade(customer="", customer_found=False), DRAFT)
		self.assertEqual(_trade(customer="   ", customer_found=False), DRAFT)
		self.assertEqual(_trade(customer="CUST-1", customer_found=True), DRAFT)
		self.assertEqual(
			_trade(customer="CUST-1", customer_found=True, submitting=True),
			"Submitted",
		)
		with self.assertRaises(TradeInError) as raised:
			_trade(customer="Missing", customer_found=False)
		self.assertEqual(str(raised.exception), "Customer was not found.")
		source = TRADE_PY.read_text(encoding="utf-8")
		self.assertIn('self._exists("Customer", self.customer)', source)
		self.assertIn("self.customer = (self.customer or \"\").strip()", source)
		self.assertNotIn("set_value", source)
		self.assertNotIn(".customer =", source.replace("self.customer = (self.customer or \"\").strip()", ""))

	def test_journal_entry_is_optional_and_must_exist_when_set(self):
		meta = _meta()
		field = _field(meta, "journal_entry")
		self.assertEqual(field["fieldtype"], "Link")
		self.assertEqual(field["options"], "Journal Entry")
		self.assertEqual(field["label"], "Journal Entry")
		self.assertFalse(field.get("reqd"))
		self.assertFalse(field.get("allow_on_submit"))
		order = meta["field_order"]
		self.assertLess(order.index("sales_invoice"), order.index("journal_entry"))
		fieldnames = {item["fieldname"] for item in meta["fields"]}
		self.assertNotIn("allowance", fieldnames)
		self.assertNotIn("Currency", {item["fieldtype"] for item in meta["fields"]})
		self.assertEqual(_trade(), DRAFT)
		self.assertEqual(_trade(journal_entry="", journal_found=False), DRAFT)
		self.assertEqual(_trade(journal_entry="   ", journal_found=False), DRAFT)
		self.assertEqual(
			_trade(journal_entry="JE-1", journal_found=True, journal_docstatus=0),
			DRAFT,
		)
		self.assertEqual(
			_trade(journal_entry="JE-1", journal_found=True, journal_docstatus=1),
			DRAFT,
		)
		self.assertEqual(
			_trade(
				journal_entry="JE-1",
				journal_found=True,
				journal_docstatus=1,
				submitting=True,
			),
			"Submitted",
		)
		with self.assertRaises(TradeInError) as missing:
			_trade(journal_entry="Missing", journal_found=False)
		self.assertEqual(str(missing.exception), "Journal Entry was not found.")
		with self.assertRaises(TradeInError) as cancelled:
			_trade(journal_entry="JE-1", journal_found=True, journal_docstatus=2)
		self.assertEqual(str(cancelled.exception), "Journal Entry is cancelled.")
		source = TRADE_PY.read_text(encoding="utf-8")
		self.assertIn('self.journal_entry = (self.journal_entry or "").strip()', source)
		self.assertIn('"Journal Entry"', source)
		self.assertNotIn("insert(", source)
		self.assertNotIn("set_value", source)
		customer = _field(meta, "customer")
		self.assertEqual(customer["options"], "Customer")
		self.assertFalse(customer.get("reqd"))
