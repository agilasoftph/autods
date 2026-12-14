# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""A Repair Order charge is billed to one payer.

This file reads sources and imports ``repair_charge_payer``, which does not
import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import unittest
from pathlib import Path

from autods.service.repair_charge_payer import ChargePayerError, mapper_payer_args, payers_by_charge

SERVICE = Path(__file__).resolve().parent
RULES_PY = SERVICE / "repair_charge_payer.py"
INVOICE_PY = SERVICE / "repair_order_invoice.py"
REPAIR_PY = SERVICE / "doctype" / "repair_order" / "repair_order.py"
DECISION_LOGS = (
	SERVICE.parents[1] / "docs" / "autods" / "DECISION_LOG.md",
	SERVICE.parents[1] / "docs" / "project" / "DECISION_LOG.md",
)


class TestOnePayerPerCharge(unittest.TestCase):
	def test_each_charge_has_one_payer(self):
		assigned = payers_by_charge(
			[
				("row-1", ("Customer", "party-a")),
				("row-2", ("Insurance", "party-b")),
				("", ("Warranty", "party-c")),
			]
		)
		self.assertEqual(
			assigned,
			{
				"row-1": ("Customer", "party-a"),
				"row-2": ("Insurance", "party-b"),
			},
		)

	def test_same_charge_on_a_second_payer_is_rejected(self):
		with self.assertRaises(ChargePayerError):
			payers_by_charge(
				[
					("row-1", ("Customer", "party-a")),
					("row-1", ("Insurance", "party-b")),
				]
			)

	def test_same_charge_on_the_same_payer_is_kept(self):
		assigned = payers_by_charge(
			[
				("row-1", ("Customer", "party-a")),
				("row-1", ("Customer", "party-a")),
			]
		)
		self.assertEqual(assigned["row-1"], ("Customer", "party-a"))

	def test_desk_payer_is_used_when_the_call_argument_is_empty(self):
		chosen = mapper_payer_args(None, {"bill_type": "Insurance", "bill_to": "party-b"})
		self.assertEqual(chosen["bill_type"], "Insurance")
		self.assertEqual(chosen["bill_to"], "party-b")
		explicit = mapper_payer_args(
			{"bill_type": "Warranty", "bill_to": "party-c"},
			{"bill_type": "Insurance", "bill_to": "party-b"},
		)
		self.assertEqual(explicit["bill_type"], "Warranty")

	def test_rules_do_not_import_frappe(self):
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
		for banned in ("GR000000003", "ACC-SINV", "session.user", "commit("):
			self.assertNotIn(banned, source)


class TestMapperUsesThePayerRule(unittest.TestCase):
	def test_groups_reject_a_charge_on_two_payers(self):
		source = INVOICE_PY.read_text(encoding="utf-8")
		group = _function(source, "build_invoice_groups")
		self.assertIn("payers_by_charge", group)
		self.assertLess(group.index("payers_by_charge"), group.index("return groups"))

	def test_mapper_reads_the_desk_payer_and_skips_child_copy(self):
		source = REPAIR_PY.read_text(encoding="utf-8")
		invoice = _function(source, "make_sales_invoice")
		self.assertIn("mapper_payer_args", invoice)
		self.assertIn("flags", invoice)
		self.assertIn("lambda row: False", invoice)
		self.assertIn('group["lines"]', invoice)
		self.assertIn("target.repair_order = src.name", invoice)

	def test_adr_071_leaves_the_later_items(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-071 — One payer per repair charge", text)
			self.assertIn("AUTODS-005 through AUTODS-009", text)


def _function(source, name):
	tree = ast.parse(source)
	for node in tree.body:
		if isinstance(node, ast.FunctionDef) and node.name == name:
			segment = ast.get_source_segment(source, node)
			if segment is None:
				raise AssertionError(name)
			return segment
	raise AssertionError(name)


if __name__ == "__main__":
	unittest.main()
