# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Journal accounts follow ADR-065.

This file reads the controllers as text and imports ``journal_account_rules``,
which does not import Frappe. It does not replace a Frappe module and it does
not patch ``frappe.session.user``.
"""

import ast
import sys
import unittest
from pathlib import Path

from autods.vehicle_sales.journal_account_rules import (
	DELIVERY_POSTING,
	RECEIVING_POSTING,
	JournalAccountError,
	check_posting_accounts,
)

REPO = Path(__file__).resolve().parents[2]
RECEIVING_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_receiving" / "vehicle_receiving.py"
DELIVERY_PY = (
	REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_delivery_note" / "vehicle_delivery_note.py"
)
RULES_PY = REPO / "autods" / "vehicle_sales" / "journal_account_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _row(label, name, company, disabled=0, is_group=0, found=True):
	return {
		"label": label,
		"name": name,
		"found": found,
		"company": company,
		"disabled": disabled,
		"is_group": is_group,
	}


def _rows(company, inventory, clearing, center):
	return [
		_row("Vehicle Inventory Account", inventory, company),
		_row("Stock Received But Not Billed", clearing, company),
		_row("Cost Center", center, company),
	]


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = rest.find("\n\n@")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestJournalAccountRules(unittest.TestCase):
	def test_two_companies_with_different_accounts_both_succeed(self):
		self.assertIsNone(check_posting_accounts("Acme", _rows("Acme", "Inv-A", "SRNB-A", "CC-A")))
		self.assertIsNone(check_posting_accounts("Beta", _rows("Beta", "Inv-B", "SRNB-B", "CC-B")))
		self.assertIsNone(
			check_posting_accounts(" Acme ", [_row("Vehicle Inventory Account", " Inv-A ", " Acme ")])
		)

	def test_wrong_company_disabled_and_group_accounts_fail(self):
		with self.assertRaises(JournalAccountError) as wrong:
			check_posting_accounts("Acme", [_row("Vehicle Inventory Account", "Inv-B", "Beta")])
		self.assertEqual(
			str(wrong.exception),
			"Vehicle Inventory Account Inv-B belongs to Beta and cannot be used for Acme.",
		)
		with self.assertRaises(JournalAccountError) as disabled:
			check_posting_accounts("Acme", [_row("Cost of Goods Sold Account", "COGS-A", "Acme", disabled=1)])
		self.assertEqual(str(disabled.exception), "Cost of Goods Sold Account COGS-A is disabled.")
		with self.assertRaises(JournalAccountError) as group:
			check_posting_accounts("Acme", [_row("Cost Center", "CC-A", "Acme", is_group=1)])
		self.assertEqual(str(group.exception), "Cost Center CC-A is a group account.")

	def test_missing_config_fails_without_guessing_a_company(self):
		with self.assertRaises(JournalAccountError) as missing:
			check_posting_accounts("Acme", [_row("Stock Received But Not Billed", "", "Acme")])
		self.assertEqual(str(missing.exception), "Stock Received But Not Billed is not configured.")
		with self.assertRaises(JournalAccountError) as blank:
			check_posting_accounts("", [_row("Vehicle Inventory Account", "Inv-A", "Acme")])
		self.assertEqual(str(blank.exception), "Company is required to post the Journal Entry.")
		self.assertNotIn("Acme", str(blank.exception))
		with self.assertRaises(JournalAccountError) as no_company:
			check_posting_accounts("Acme", [_row("Vehicle Inventory Account", "Inv-A", "")])
		self.assertEqual(str(no_company.exception), "Vehicle Inventory Account Inv-A has no Company.")

	def test_rules_do_not_import_frappe_or_write_a_ledger(self):
		source = RULES_PY.read_text(encoding="utf-8")
		tree = ast.parse(source)
		for node in ast.walk(tree):
			if isinstance(node, ast.Import):
				names = [alias.name.split(".")[0] for alias in node.names]
			elif isinstance(node, ast.ImportFrom):
				names = [(node.module or "").split(".")[0]]
			else:
				continue
			self.assertNotIn("frappe", names)
		for banned in ("set_value", "insert(", "default_company", "session.user", "sys.modules"):
			self.assertNotIn(banned, source)
		self.assertNotIn("frappe", sys.modules.get("autods.vehicle_sales.journal_account_rules").__dict__)
		receiving_fields = [field for _label, field, _doctype in RECEIVING_POSTING]
		self.assertEqual(
			receiving_fields,
			["vehicle_inventory_account", "stock_received_but_not_billed", "cost_center"],
		)
		delivery_fields = [field for _label, field, _doctype in DELIVERY_POSTING]
		self.assertEqual(
			delivery_fields,
			["vehicle_inventory_account", "cogs_account", "cost_center"],
		)


class TestJournalAccountControllers(unittest.TestCase):
	def test_receiving_rejects_before_ledger_or_journal(self):
		source = RECEIVING_PY.read_text(encoding="utf-8")
		before = _method(source, "before_submit")
		self.assertIn("_check_journal_accounts", before)
		submit = _method(source, "on_submit")
		self.assertLess(submit.index("_post_cost_ledger"), submit.index("_post_journal_entry"))
		journal = _method(source, "_post_journal_entry")
		self.assertNotIn("Skipping Journal Entry", journal)
		self.assertLess(journal.index("auto_post_je"), journal.index("_check_journal_accounts"))
		self.assertLess(journal.index("_check_journal_accounts"), journal.index("new_doc"))
		check = _method(source, "_check_journal_accounts")
		self.assertIn("RECEIVING_POSTING", check)
		self.assertNotIn("default_company", check)
		for banned in ("insert(", "new_doc", "add_cost_ledger_entry", "set_value", "session.user"):
			self.assertNotIn(banned, check)
		self.assertNotIn("check_posting_accounts", HOOKS_PY.read_text(encoding="utf-8"))

	def test_delivery_rejects_before_ledger_or_journal(self):
		source = DELIVERY_PY.read_text(encoding="utf-8")
		before = _method(source, "before_submit")
		self.assertLess(before.index("_check_journal_accounts"), before.index("session.user"))
		submit = _method(source, "on_submit")
		self.assertLess(submit.index("_post_cogs_cost_ledger"), submit.index("_post_cogs_journal_entry"))
		journal = _method(source, "_post_cogs_journal_entry")
		self.assertNotIn("Skipping COGS Journal Entry", journal)
		self.assertNotIn("get_value", journal)
		self.assertLess(journal.index("auto_post_je"), journal.index("cogs_journal_amount"))
		self.assertLess(journal.index("_check_journal_accounts"), journal.index("new_doc"))
		check = _method(source, "_check_journal_accounts")
		self.assertIn("DELIVERY_POSTING", check)
		self.assertNotIn("default_company", check)
		for banned in ("insert(", "new_doc", "add_cost_ledger_entry", "set_value"):
			self.assertNotIn(banned, check)

	def test_adr_065_leaves_the_later_items(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-065 — Journal account check", text)
			self.assertIn("AUTODS-005 through AUTODS-011", text)


if __name__ == "__main__":
	unittest.main()
