# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair charge and Sales Invoice comparison follows ADR-080.

This file reads source and imports ``repair_invoice_reconciliation``, which
does not import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import unittest
from decimal import Decimal
from pathlib import Path

from autods.service.repair_invoice_reconciliation import reconcile_repair_invoices

REPO = Path(__file__).resolve().parents[2]
RULES = REPO / "autods" / "service" / "repair_invoice_reconciliation.py"
REPORT = REPO / "autods" / "service" / "repair_invoice_reconciliation_report.py"
HOOKS = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)
_WRITE_CALLS = {
	"set_value",
	"insert",
	"save",
	"submit",
	"cancel",
	"commit",
	"add_entry",
	"sql",
	"db_set",
	"set_single_value",
	"rename_doc",
	"delete",
	"make_sales_invoice",
}


def _order(name, company, currency="PHP", customer="CUST-1", insurance="INS-1", warranty="WAR-1"):
	return {
		"name": name,
		"docstatus": 1,
		"company": company,
		"currency": currency,
		"customer": customer,
		"insurance_company": insurance,
		"warranty": warranty,
	}


def _charge(name, amount, bill_type, item, bill_to=""):
	return {
		"name": name,
		"amount": amount,
		"bill_type": bill_type,
		"item": item,
		"bill_to": bill_to,
	}


def _invoice(name, company, customer, bill_type, items, currency="PHP", docstatus=1, repair_order="RO-A"):
	return {
		"name": name,
		"docstatus": docstatus,
		"company": company,
		"customer": customer,
		"custom_repair_bill_type": bill_type,
		"currency": currency,
		"is_return": 0,
		"repair_order": repair_order,
		"items": items,
	}


def _line(item, amount):
	return {"item_code": item, "amount": amount}


def _calls(source):
	names = set()
	for node in ast.walk(ast.parse(source)):
		if not isinstance(node, ast.Call):
			continue
		func = node.func
		if isinstance(func, ast.Name):
			names.add(func.id)
		elif isinstance(func, ast.Attribute):
			names.add(func.attr)
	return names


class TestRepairInvoiceReconciliation(unittest.TestCase):
	def test_company_a_and_company_b_match(self):
		company_a = reconcile_repair_invoices(
			_order("RO-A", "A"),
			[
				_charge("CHG-1", "100.00", "Customer", "LABOR"),
				_charge("CHG-2", "40.00", "Insurance", "PART"),
			],
			[
				_invoice(
					"SINV-A1",
					"A",
					"CUST-1",
					"Customer",
					[_line("LABOR", "100.00"), _line("FEE-PART", "25.00")],
				),
				_invoice("SINV-A2", "A", "INS-1", "Insurance", [_line("PART", "40.00")]),
			],
			["FEE-PART"],
		)
		company_b = reconcile_repair_invoices(
			_order("RO-B", "B", customer="CUST-2", warranty="WAR-2"),
			[_charge("CHG-9", "80.50", "Warranty", "PART2", bill_to="WAR-2")],
			[_invoice("SINV-B", "B", "WAR-2", "Warranty", [_line("PART2", "80.50")], repair_order="RO-B")],
			["FEE-PART"],
		)
		self.assertTrue(company_a.compared)
		self.assertFalse(company_a.mismatch)
		self.assertEqual(company_a.mismatches, ())
		self.assertEqual(
			[(row.bill_type, row.bill_to, row.charge_amount, row.invoice_amount) for row in company_a.payers],
			[
				("Customer", "CUST-1", Decimal("100.00"), Decimal("100.00")),
				("Insurance", "INS-1", Decimal("40.00"), Decimal("40.00")),
			],
		)
		self.assertTrue(company_b.compared)
		self.assertFalse(company_b.mismatch)
		self.assertEqual(company_b.payers[0].charge_amount, Decimal("80.50"))
		self.assertEqual(company_b.payers[0].invoice_amount, Decimal("80.50"))

	def test_charge_and_invoice_amounts_mismatch(self):
		result = reconcile_repair_invoices(
			_order("RO-A", "A"),
			[_charge("CHG-1", "100.00", "Customer", "LABOR")],
			[
				_invoice(
					"SINV-A", "A", "CUST-1", "Customer", [_line("LABOR", "90.00"), _line("EXTRA", "5.00")]
				)
			],
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Customer charges for CUST-1 do not match the Sales Invoices.", result.mismatches)
		self.assertEqual(result.payers[0].charge_amount, Decimal("100.00"))
		self.assertEqual(result.payers[0].invoice_amount, Decimal("95.00"))

	def test_blank_company_draft_and_unplaced_charges_are_not_compared(self):
		charges = [_charge("CHG-1", "100.00", "Customer", "LABOR")]
		invoices = [_invoice("SINV-A", "A", "CUST-1", "Customer", [_line("LABOR", "10.00")])]
		blank_company = dict(_order("RO-A", "A"))
		blank_company["company"] = "  "
		draft = dict(_order("RO-A", "A"))
		draft["docstatus"] = 0
		unplaced = [_charge("CHG-1", "100.00", "", "LABOR")]
		no_party = [_charge("CHG-1", "100.00", "Insurance", "PART")]
		order = _order("RO-A", "A", insurance="")
		for result in (
			reconcile_repair_invoices(blank_company, charges, invoices),
			reconcile_repair_invoices(draft, charges, invoices),
			reconcile_repair_invoices(_order("RO-A", "A"), unplaced, invoices),
			reconcile_repair_invoices(order, no_party, invoices),
		):
			self.assertFalse(result.compared)
			self.assertFalse(result.mismatch)
			self.assertEqual(result.payers, ())
			self.assertEqual(result.mismatches, ())
		skipped = reconcile_repair_invoices(_order("RO-A", "A"), unplaced, invoices)
		self.assertNotIn("CUST-1", repr(skipped))
		self.assertNotIn("Customer", repr(skipped))

	def test_other_company_currency_and_payer_are_not_used(self):
		result = reconcile_repair_invoices(
			_order("RO-A", "A", currency="PHP"),
			[_charge("CHG-1", "100.00", "Customer", "LABOR")],
			[
				_invoice("SINV-A", "A", "CUST-1", "Customer", [_line("LABOR", "100.00")]),
				_invoice("SINV-B", "B", "CUST-1", "Customer", [_line("LABOR", "40.00")]),
				_invoice("SINV-BLANK", "", "CUST-1", "Customer", [_line("LABOR", "15.00")]),
				_invoice("SINV-USD", "A", "CUST-1", "Customer", [_line("LABOR", "70.00")], currency="USD"),
				_invoice("SINV-NONE", "A", "", "", [_line("LABOR", "30.00")]),
				_invoice("SINV-OLD", "A", "CUST-1", "Customer", [_line("LABOR", "15.00")], docstatus=2),
				_invoice(
					"SINV-OTHER",
					"A",
					"CUST-1",
					"Customer",
					[_line("LABOR", "15.00")],
					repair_order="RO-OTHER",
				),
			],
		)
		returned = dict(_invoice("SINV-RET", "A", "CUST-1", "Customer", [_line("LABOR", "100.00")]))
		returned["is_return"] = 1
		with_return = reconcile_repair_invoices(
			_order("RO-A", "A"),
			[_charge("CHG-1", "100.00", "Customer", "LABOR")],
			[
				_invoice("SINV-A", "A", "CUST-1", "Customer", [_line("LABOR", "100.00")]),
				returned,
			],
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Sales Invoice SINV-B belongs to B, not A.", result.mismatches)
		self.assertIn("Sales Invoice SINV-BLANK belongs to a blank company, not A.", result.mismatches)
		self.assertIn("Sales Invoice SINV-USD is in USD, not PHP.", result.mismatches)
		self.assertIn("Sales Invoice SINV-NONE does not store a payer.", result.mismatches)
		self.assertEqual(result.payers[0].invoice_amount, Decimal("100.00"))
		self.assertFalse(with_return.mismatch)
		self.assertNotIn("RO-OTHER", " ".join(result.mismatches))
		self.assertNotIn("SINV-OLD", " ".join(result.mismatches))

	def test_draft_invoice_counts_and_a_missing_amount_does_not(self):
		draft = reconcile_repair_invoices(
			_order("RO-A", "A"),
			[_charge("CHG-1", "20.00", "Warranty", "PART", bill_to="WAR-9")],
			[
				_invoice(
					"SINV-D",
					"A",
					"WAR-9",
					"Warranty",
					[_line("PART", "20.00")],
					docstatus=0,
				)
			],
		)
		self.assertTrue(draft.compared)
		self.assertFalse(draft.mismatch)
		self.assertEqual(draft.payers[0].invoice_amount, Decimal("20.00"))
		missing = reconcile_repair_invoices(
			_order("RO-A", "A"),
			[_charge("CHG-1", "20.00", "Customer", "LABOR")],
			[_invoice("SINV-X", "A", "CUST-1", "Customer", [_line("LABOR", "")])],
		)
		self.assertTrue(missing.mismatch)
		self.assertIn("Sales Invoice SINV-X has a line with no amount.", missing.mismatches)
		self.assertEqual(missing.payers[0].invoice_amount, Decimal("0.00"))

	def test_two_payers_for_one_charge_and_a_fee_item_are_not_compared(self):
		split = reconcile_repair_invoices(
			_order("RO-A", "A"),
			[
				_charge("CHG-1", "50.00", "Customer", "LABOR"),
				_charge("CHG-1", "50.00", "Insurance", "LABOR"),
			],
			[_invoice("SINV-A", "A", "CUST-1", "Customer", [_line("LABOR", "50.00")])],
		)
		overlap = reconcile_repair_invoices(
			_order("RO-A", "A"),
			[_charge("CHG-1", "25.00", "Customer", "FEE-PART")],
			[_invoice("SINV-A", "A", "CUST-1", "Customer", [_line("FEE-PART", "25.00")])],
			["FEE-PART"],
		)
		for result in (split, overlap):
			self.assertFalse(result.compared)
			self.assertEqual(result.payers, ())
			self.assertEqual(result.mismatches, ())

	def test_missing_invoice_is_a_mismatch_and_nothing_is_written(self):
		result = reconcile_repair_invoices(
			_order("RO-A", "A"),
			[_charge("CHG-1", "25.00", "Customer", "LABOR")],
			[],
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Customer charges for CUST-1 do not match the Sales Invoices.", result.mismatches)
		self.assertEqual(result.payers[0].invoice_amount, Decimal("0.00"))
		rules = RULES.read_text(encoding="utf-8")
		report = REPORT.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("session.user", rules)
		self.assertNotIn("party_for_charge", rules)
		self.assertNotIn("normalize_bill_type", rules)
		self.assertIn("reconcile_repair_invoices", report)
		self.assertIn("limit_page_length=0", report)
		self.assertNotIn("grand_total", report)
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(rules)))
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(report)))
		self.assertNotIn("repair_invoice_reconciliation", HOOKS.read_text(encoding="utf-8"))

	def test_adr_080_records_the_repair_invoice_comparison(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-079"), text.index("## ADR-080"))
			self.assertIn("does not rewrite a Repair Order", text)
			self.assertIn("custom_repair_bill_type", text)


if __name__ == "__main__":
	unittest.main()
