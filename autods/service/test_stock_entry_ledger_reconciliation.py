# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Stock Entry versus Stock Ledger checks without a Frappe site."""

import ast
import unittest
from pathlib import Path

from autods.service.stock_entry_ledger_reconciliation import reconcile_stock_entry_ledger

_REPO = Path(__file__).resolve().parents[2]
_RULES = _REPO / "autods" / "service" / "stock_entry_ledger_reconciliation.py"
_REPORT = _REPO / "autods" / "service" / "stock_entry_ledger_reconciliation_report.py"


def _entry(**overrides):
	values = {
		"name": "STE-A",
		"docstatus": 1,
		"company": "Alpha Motors",
		"purpose": "Material Issue",
	}
	values.update(overrides)
	return values


def _line(item="ITEM-A", qty="2"):
	return {"item_code": item, "qty": qty}


def _ledger(item="ITEM-A", actual="-2", company="Alpha Motors", voucher="STE-A", cancelled=0):
	return {
		"item_code": item,
		"actual_qty": actual,
		"company": company,
		"voucher_type": "Stock Entry",
		"voucher_no": voucher,
		"is_cancelled": cancelled,
	}


class TestStockEntryLedgerReconciliation(unittest.TestCase):
	def test_issue_matches_outgoing_ledger(self):
		result = reconcile_stock_entry_ledger(
			_entry(),
			[_line("ITEM-A", "1"), _line("ITEM-B", "2")],
			[_ledger("ITEM-A", "-1"), _ledger("ITEM-B", "-2")],
		)
		self.assertTrue(result.compared)
		self.assertFalse(result.mismatch)
		self.assertEqual(result.as_dict()["movement_qty"], "3.000")
		self.assertEqual(result.as_dict()["ledger_qty"], "3.000")

	def test_quantity_mismatch(self):
		result = reconcile_stock_entry_ledger(_entry(), [_line(qty="2")], [_ledger(actual="-1")])
		self.assertTrue(result.mismatch)
		self.assertIn("Item ITEM-A quantity does not match the Stock Ledger.", result.mismatches)

	def test_other_company_is_not_this_ledger(self):
		result = reconcile_stock_entry_ledger(
			_entry(),
			[_line()],
			[_ledger(company="Beta Motors"), _ledger(voucher="STE-B"), _ledger(cancelled=1)],
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Stock Ledger item belongs to Beta Motors, not Alpha Motors.", result.mismatches)
		self.assertIn("Stock Entry STE-A has no Stock Ledger Entry.", result.mismatches)
		self.assertEqual(result.as_dict()["ledger_qty"], "0.000")

	def test_blank_company_draft_and_other_purpose_are_not_sources(self):
		for entry in (
			_entry(company=""),
			_entry(company=None),
			_entry(docstatus=0),
			_entry(purpose="Material Transfer"),
			_entry(purpose=""),
		):
			result = reconcile_stock_entry_ledger(entry, [_line()], [_ledger()])
			self.assertFalse(result.compared)
			self.assertFalse(result.mismatch)
			self.assertNotIn("Alpha Motors", repr(result))
			self.assertNotIn("Beta", repr(result))

	def test_line_without_item_is_reported(self):
		result = reconcile_stock_entry_ledger(_entry(), [{"item_code": "", "qty": "2"}], [])
		self.assertIn("Stock Entry STE-A has a line with no item.", result.mismatches)

	def test_rules_only_read(self):
		source = _RULES.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", source)
		self.assertNotIn("session.user", source)
		report = ast.parse(_REPORT.read_text(encoding="utf-8"))
		calls = {
			node.func.attr
			for node in ast.walk(report)
			if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
		}
		self.assertTrue(
			calls.isdisjoint(
				{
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
				}
			)
		)
		hooks = (_REPO / "autods" / "hooks.py").read_text(encoding="utf-8")
		self.assertNotIn("stock_entry_ledger_reconciliation", hooks)

	def test_adr_087_follows_warranty_links(self):
		for relative in ("docs/autods/DECISION_LOG.md", "docs/project/DECISION_LOG.md"):
			text = (_REPO / relative).read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-086"), text.index("## ADR-087"))
			self.assertIn("outgoing quantity", text)
			self.assertIn("does not insert a Stock Ledger Entry", text)


if __name__ == "__main__":
	unittest.main()
