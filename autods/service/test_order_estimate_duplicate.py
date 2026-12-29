# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order follows ADR-171.

This file reads the Repair Order controller source and imports
``order_estimate_duplicate_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.order_estimate_duplicate_rules import (
	OrderEstimateDuplicateError,
	check_order_estimate_duplicate,
	existing_estimate_repair_order,
)

REPO = Path(__file__).resolve().parents[2]
ORDER_PY = REPO / "autods" / "service" / "doctype" / "repair_order" / "repair_order.py"
RULES_PY = REPO / "autods" / "service" / "order_estimate_duplicate_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"estimate_name": "RE-1",
		"current_name": "RO-1",
		"order_names": ["RO-1"],
	}
	values.update(overrides)
	return check_order_estimate_duplicate(
		values["estimate_name"],
		values["current_name"],
		values["order_names"],
	)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestOrderEstimateDuplicateRules(unittest.TestCase):
	def test_same_order_can_be_saved_again(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(current_name="  RO-1  ", order_names=[" RO-1 "]))
		self.assertIsNone(existing_estimate_repair_order("RO-1", ["RO-1"]))

	def test_order_without_an_estimate_stays(self):
		self.assertIsNone(_check(estimate_name="", order_names=["RO-2"]))
		self.assertIsNone(_check(estimate_name=None, order_names=["RO-2"]))
		self.assertIsNone(_check(estimate_name="   ", order_names=["RO-2"]))

	def test_first_order_for_an_estimate_stays(self):
		self.assertIsNone(_check(current_name=None, order_names=[]))
		self.assertIsNone(_check(current_name="", order_names=[None, ""]))

	def test_another_order_is_rejected(self):
		with self.assertRaises(OrderEstimateDuplicateError) as raised:
			_check(current_name="RO-2", order_names=["RO-1"])
		self.assertEqual(
			str(raised.exception),
			"Repair Estimate RE-1 is already used on Repair Order RO-1.",
		)
		self.assertEqual(
			existing_estimate_repair_order("RO-2", ["", "RO-1", "RO-3"]),
			"RO-1",
		)

	def test_rules_module_does_not_import_frappe(self):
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
		for banned in ("set_value", "get_user_default", "insert(", "commit("):
			self.assertNotIn(banned, source)


class TestOrderEstimateDuplicateController(unittest.TestCase):
	def test_check_runs_on_save_and_before_submit(self):
		source = ORDER_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_order_estimate_duplicate", validate)
		self.assertLess(
			validate.index("_check_order_estimate_unit"),
			validate.index("_check_order_estimate_duplicate"),
		)
		submit = _method(source, "before_submit")
		self.assertIn("_check_order_estimate_duplicate", submit)
		self.assertLess(
			submit.index("_check_order_estimate_duplicate"),
			submit.index("require_entry_gate_pass"),
		)
		check = _method(source, "_check_order_estimate_duplicate")
		self.assertIn("check_order_estimate_duplicate", check)
		self.assertIn("repair_estimate", check)
		self.assertIn('docstatus": ["<", 2]', check)
		self.assertIn("frappe.get_all", check)
		for banned in ("set_value", "get_user_default", "self.repair_estimate =", "insert("):
			self.assertNotIn(banned, check)
		self.assertNotIn("order_estimate_duplicate_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_171_follows_job_card_repair_order(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-170"), text.index("## ADR-171"))
			self.assertIn("## ADR-171 — One Repair Order per Repair Estimate", text)
			self.assertIn("already used on Repair Order", text)
			self.assertIn("GitHub issue 253", text)
			self.assertIn("## ADR-170 — Job Card Repair Order required", text)


if __name__ == "__main__":
	unittest.main()
