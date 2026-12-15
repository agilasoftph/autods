# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Insurance fee comparison follows ADR-081.

This file reads source and imports ``insurance_fee_reconciliation``, which
does not import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import unittest
from decimal import Decimal
from pathlib import Path

from autods.service.insurance_fee_reconciliation import reconcile_insurance_fees

REPO = Path(__file__).resolve().parents[2]
RULES = REPO / "autods" / "service" / "insurance_fee_reconciliation.py"
REPORT = REPO / "autods" / "service" / "insurance_fee_reconciliation_report.py"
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
_ITEMS = {
	"insurance_participation_item": "FEE-PART",
	"insurance_depreciation_item": "FEE-DEP",
	"insurance_other_fee_item": "FEE-OTH",
}


def _order(name, company, participation="0", depreciation="0", other="0", customer="CUST-1"):
	return {
		"name": name,
		"docstatus": 1,
		"company": company,
		"currency": "PHP",
		"customer": customer,
		"insurance_participation_fee": participation,
		"insurance_depreciation_fee": depreciation,
		"insurance_other_fees_customer": other,
	}


def _invoice(
	name, company, customer, items, bill_type="Customer", currency="PHP", docstatus=1, repair_order="RO-A"
):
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


class TestInsuranceFeeReconciliation(unittest.TestCase):
	def test_company_a_and_company_b_match(self):
		company_a = reconcile_insurance_fees(
			_order("RO-A", "A", participation="25.00", other="10.00"),
			[
				_invoice(
					"SINV-A",
					"A",
					"CUST-1",
					[_line("LABOR", "100.00"), _line("FEE-PART", "25.00"), _line("FEE-OTH", "10.00")],
				)
			],
			_ITEMS,
			[{"item": "LABOR", "amount": "100.00"}],
		)
		company_b = reconcile_insurance_fees(
			_order("RO-B", "B", depreciation="8.50", customer="CUST-2"),
			[_invoice("SINV-B", "B", "CUST-2", [_line("FEE-DEP", "8.50")], repair_order="RO-B")],
			_ITEMS,
		)
		self.assertTrue(company_a.compared)
		self.assertFalse(company_a.mismatch)
		self.assertEqual(
			[(row.fee, row.order_amount, row.invoice_amount) for row in company_a.fees],
			[
				("Insurance participation fee", Decimal("25.00"), Decimal("25.00")),
				("Insurance other fees", Decimal("10.00"), Decimal("10.00")),
			],
		)
		self.assertTrue(company_b.compared)
		self.assertFalse(company_b.mismatch)
		self.assertEqual(company_b.fees[0].invoice_amount, Decimal("8.50"))

	def test_fee_amount_mismatch(self):
		result = reconcile_insurance_fees(
			_order("RO-A", "A", participation="25.00"),
			[_invoice("SINV-A", "A", "CUST-1", [_line("FEE-PART", "20.00")])],
			_ITEMS,
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Insurance participation fee does not match the Sales Invoices.", result.mismatches)
		self.assertEqual(result.fees[0].order_amount, Decimal("25.00"))
		self.assertEqual(result.fees[0].invoice_amount, Decimal("20.00"))

	def test_blank_company_draft_and_blank_customer_are_not_compared(self):
		invoices = [_invoice("SINV-A", "A", "CUST-1", [_line("FEE-PART", "10.00")])]
		blank_company = dict(_order("RO-A", "A", participation="25.00"))
		blank_company["company"] = "  "
		draft = dict(_order("RO-A", "A", participation="25.00"))
		draft["docstatus"] = 0
		for result in (
			reconcile_insurance_fees(blank_company, invoices, _ITEMS),
			reconcile_insurance_fees(draft, invoices, _ITEMS),
			reconcile_insurance_fees(
				_order("RO-A", "A", participation="25.00", customer=""), invoices, _ITEMS
			),
		):
			self.assertFalse(result.compared)
			self.assertFalse(result.mismatch)
			self.assertEqual(result.fees, ())
			self.assertEqual(result.mismatches, ())
		skipped = reconcile_insurance_fees(
			_order("RO-A", "A", participation="25.00", customer=""), invoices, _ITEMS
		)
		self.assertNotIn("CUST-1", repr(skipped))
		self.assertNotIn("FEE-PART", repr(skipped))

	def test_missing_item_is_reported_and_not_filled(self):
		items = dict(_ITEMS)
		items["insurance_participation_item"] = ""
		result = reconcile_insurance_fees(
			_order("RO-A", "A", participation="25.00"),
			[_invoice("SINV-A", "A", "CUST-1", [_line("FEE-DEP", "25.00")])],
			items,
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Insurance participation fee has no item.", result.mismatches)
		self.assertIsNone(result.fees[0].item)
		self.assertIsNone(result.fees[0].invoice_amount)
		self.assertEqual(result.fees[0].order_amount, Decimal("25.00"))

	def test_a_shared_item_is_not_split(self):
		charge = reconcile_insurance_fees(
			_order("RO-A", "A", participation="25.00"),
			[_invoice("SINV-A", "A", "CUST-1", [_line("FEE-PART", "25.00")])],
			_ITEMS,
			[{"item": "FEE-PART", "amount": "40.00"}],
		)
		shared = dict(_ITEMS)
		shared["insurance_depreciation_item"] = "FEE-PART"
		both = reconcile_insurance_fees(
			_order("RO-A", "A", participation="25.00", depreciation="10.00"),
			[_invoice("SINV-A", "A", "CUST-1", [_line("FEE-PART", "35.00")])],
			shared,
		)
		for result in (charge, both):
			self.assertTrue(result.compared)
			self.assertTrue(result.mismatch)
			self.assertEqual(result.fees, ())
		self.assertIn(
			"Insurance participation fee uses FEE-PART, which is also used by a charge.",
			charge.mismatches,
		)
		self.assertIn(
			"Insurance participation fee uses FEE-PART, which is also used by another fee.",
			both.mismatches,
		)
		self.assertIn(
			"Insurance depreciation fee uses FEE-PART, which is also used by another fee.",
			both.mismatches,
		)

	def test_other_company_currency_and_payer_are_not_used(self):
		result = reconcile_insurance_fees(
			_order("RO-A", "A", participation="25.00"),
			[
				_invoice("SINV-A", "A", "CUST-1", [_line("FEE-PART", "25.00")]),
				_invoice("SINV-B", "B", "CUST-1", [_line("FEE-PART", "40.00")]),
				_invoice("SINV-USD", "A", "CUST-1", [_line("FEE-PART", "70.00")], currency="USD"),
				_invoice("SINV-INS", "A", "INS-1", [_line("FEE-PART", "15.00")], bill_type="Insurance"),
				_invoice("SINV-NONE", "A", "", [_line("FEE-PART", "30.00")], bill_type=""),
				_invoice("SINV-OLD", "A", "CUST-1", [_line("FEE-PART", "15.00")], docstatus=2),
				_invoice("SINV-OTHER", "A", "CUST-1", [_line("FEE-PART", "15.00")], repair_order="RO-OTHER"),
			],
			_ITEMS,
		)
		returned = dict(_invoice("SINV-RET", "A", "CUST-1", [_line("FEE-PART", "25.00")]))
		returned["is_return"] = 1
		with_return = reconcile_insurance_fees(
			_order("RO-A", "A", participation="25.00"),
			[
				_invoice("SINV-A", "A", "CUST-1", [_line("FEE-PART", "25.00")]),
				returned,
			],
			_ITEMS,
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Sales Invoice SINV-B belongs to B, not A.", result.mismatches)
		self.assertIn("Sales Invoice SINV-USD is in USD, not PHP.", result.mismatches)
		self.assertIn("Sales Invoice SINV-INS stores a fee item for Insurance.", result.mismatches)
		self.assertIn("Sales Invoice SINV-NONE does not store a payer.", result.mismatches)
		self.assertEqual(result.fees[0].invoice_amount, Decimal("25.00"))
		self.assertFalse(with_return.mismatch)
		self.assertNotIn("RO-OTHER", " ".join(result.mismatches))
		self.assertNotIn("SINV-OLD", " ".join(result.mismatches))

	def test_draft_invoice_counts_and_a_missing_amount_does_not(self):
		draft = reconcile_insurance_fees(
			_order("RO-A", "A", participation="20.00"),
			[_invoice("SINV-D", "A", "CUST-1", [_line("FEE-PART", "20.00")], docstatus=0)],
			_ITEMS,
		)
		self.assertTrue(draft.compared)
		self.assertFalse(draft.mismatch)
		self.assertEqual(draft.fees[0].invoice_amount, Decimal("20.00"))
		missing = reconcile_insurance_fees(
			_order("RO-A", "A", participation="20.00"),
			[_invoice("SINV-X", "A", "CUST-1", [_line("FEE-PART", "")])],
			_ITEMS,
		)
		self.assertTrue(missing.mismatch)
		self.assertIn("Sales Invoice SINV-X has a fee line with no amount.", missing.mismatches)
		self.assertIsNone(missing.fees[0].invoice_amount)

	def test_nothing_is_written(self):
		rules = RULES.read_text(encoding="utf-8")
		report = REPORT.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("session.user", rules)
		self.assertIn("reconcile_insurance_fees", report)
		self.assertIn("limit_page_length=0", report)
		self.assertNotIn("grand_total", report)
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(rules)))
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(report)))
		self.assertNotIn("insurance_fee_reconciliation", HOOKS.read_text(encoding="utf-8"))

	def test_adr_081_records_the_insurance_fee_comparison(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-081", text)
			self.assertIn("ADR-080 is the repair invoice comparison", text)
			self.assertIn("does not rewrite a Repair Order", text)
			if "## ADR-080" in text:
				self.assertLess(text.index("## ADR-080"), text.index("## ADR-081"))


if __name__ == "__main__":
	unittest.main()
