# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Material Transfer versus Stock Ledger checks without a Frappe site."""

import ast
import unittest
from pathlib import Path

from autods.service.stock_transfer_ledger_reconciliation import reconcile_stock_transfer_ledger

_REPO = Path(__file__).resolve().parents[2]
_RULES = _REPO / "autods" / "service" / "stock_transfer_ledger_reconciliation.py"
_REPORT = _REPO / "autods" / "service" / "stock_transfer_ledger_reconciliation_report.py"


def _entry(**overrides):
	values = {
		"name": "STE-A",
		"docstatus": 1,
		"company": "Alpha Motors",
		"purpose": "Material Transfer",
	}
	values.update(overrides)
	return values


def _line(item="ITEM-A", qty="2", source="WH-S", target="WH-T"):
	return {
		"item_code": item,
		"transfer_qty": qty,
		"s_warehouse": source,
		"t_warehouse": target,
	}


def _ledger(
	item="ITEM-A", actual="-2", warehouse="WH-S", company="Alpha Motors", voucher="STE-A", cancelled=0
):
	return {
		"item_code": item,
		"actual_qty": actual,
		"warehouse": warehouse,
		"company": company,
		"voucher_type": "Stock Entry",
		"voucher_no": voucher,
		"is_cancelled": cancelled,
	}


class TestStockTransferLedgerReconciliation(unittest.TestCase):
	def test_transfer_matches_both_warehouses(self):
		result = reconcile_stock_transfer_ledger(
			_entry(),
			[_line("ITEM-A", "1"), _line("ITEM-B", "2", "WH-S2", "WH-T2")],
			[
				_ledger("ITEM-A", "-1", "WH-S"),
				_ledger("ITEM-A", "1", "WH-T"),
				_ledger("ITEM-B", "-2", "WH-S2"),
				_ledger("ITEM-B", "2", "WH-T2"),
			],
		)
		self.assertTrue(result.compared)
		self.assertFalse(result.mismatch)
		self.assertEqual(result.as_dict()["movement_qty"], "3.000")
		self.assertEqual(result.as_dict()["outgoing_qty"], "3.000")
		self.assertEqual(result.as_dict()["incoming_qty"], "3.000")

	def test_outgoing_and_incoming_can_disagree(self):
		result = reconcile_stock_transfer_ledger(
			_entry(),
			[_line()],
			[_ledger(actual="-1", warehouse="WH-S"), _ledger(actual="2", warehouse="WH-T")],
		)
		self.assertIn("Item ITEM-A outgoing quantity does not match the Stock Ledger.", result.mismatches)
		self.assertFalse(
			any("incoming quantity" in message for message in result.mismatches),
		)

	def test_other_company_voucher_and_cancel_are_excluded(self):
		result = reconcile_stock_transfer_ledger(
			_entry(),
			[_line()],
			[
				_ledger(company="Beta Motors"),
				_ledger(voucher="STE-B"),
				_ledger(cancelled=1),
			],
		)
		self.assertIn("Stock Ledger item belongs to Beta Motors, not Alpha Motors.", result.mismatches)
		self.assertIn("Stock Entry STE-A has no Stock Ledger Entry.", result.mismatches)
		self.assertEqual(result.as_dict()["outgoing_qty"], "0.000")
		self.assertEqual(result.as_dict()["incoming_qty"], "0.000")

	def test_blank_company_draft_and_other_purpose_are_not_sources(self):
		for entry in (
			_entry(company=""),
			_entry(company=None),
			_entry(docstatus=0),
			_entry(purpose="Material Issue"),
			_entry(purpose="Material Transfer for Manufacture"),
			_entry(purpose=""),
		):
			result = reconcile_stock_transfer_ledger(entry, [_line()], [_ledger(company="Beta Motors")])
			self.assertFalse(result.compared)
			self.assertFalse(result.mismatch)
			self.assertNotIn("Alpha Motors", repr(result))
			self.assertNotIn("Beta", repr(result))

	def test_blank_warehouse_is_not_filled(self):
		result = reconcile_stock_transfer_ledger(
			_entry(),
			[
				{
					"item_code": "ITEM-A",
					"transfer_qty": "2",
					"s_warehouse": "",
					"t_warehouse": "WH-T",
					"qty": "9",
				}
			],
			[_ledger(actual="-2", warehouse="WH-FROM")],
		)
		self.assertIn("Stock Entry STE-A has a line for ITEM-A with no source warehouse.", result.mismatches)
		self.assertIn(
			"Stock Ledger warehouse WH-FROM is not on Stock Entry STE-A for ITEM-A.", result.mismatches
		)
		self.assertEqual(result.as_dict()["movement_qty"], "0.000")
		self.assertNotIn("WH-FROM", result.as_dict()["movement_qty"])

	def test_transfer_qty_is_not_recomputed(self):
		result = reconcile_stock_transfer_ledger(
			_entry(),
			[{**_line(qty=""), "qty": "5", "conversion_factor": "2"}],
			[_ledger(actual="-5"), _ledger(actual="5", warehouse="WH-T")],
		)
		self.assertEqual(result.as_dict()["movement_qty"], "0.000")
		self.assertTrue(result.mismatch)

	def test_rules_only_read(self):
		source = _RULES.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", source)
		self.assertNotIn("session.user", source)
		self.assertNotIn("conversion_factor", source)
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
		self.assertNotIn("stock_transfer_ledger_reconciliation", hooks)

	def test_adr_088_follows_material_issue(self):
		for relative in ("docs/autods/DECISION_LOG.md", "docs/project/DECISION_LOG.md"):
			text = (_REPO / relative).read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-087"), text.index("## ADR-088"))
			self.assertIn("incoming quantity", text)
			self.assertIn("does not insert a Stock Ledger Entry", text)


if __name__ == "__main__":
	unittest.main()
