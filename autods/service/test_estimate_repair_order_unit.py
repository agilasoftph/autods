# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate follows ADR-149.

This file reads the Repair Estimate controller source and imports
``estimate_repair_order_unit_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.estimate_repair_order_unit_rules import (
	EstimateRepairOrderUnitError,
	check_estimate_repair_order_unit,
)

REPO = Path(__file__).resolve().parents[2]
ESTIMATE_PY = REPO / "autods" / "service" / "doctype" / "repair_estimate" / "repair_estimate.py"
RULES_PY = REPO / "autods" / "service" / "estimate_repair_order_unit_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"order_name": "RO-1",
		"order_unit": "VU-1",
		"estimate_unit": "VU-1",
		"order_found": True,
	}
	values.update(overrides)
	return check_estimate_repair_order_unit(
		values["order_name"],
		values["order_unit"],
		values["estimate_unit"],
		values["order_found"],
	)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestEstimateRepairOrderUnitRules(unittest.TestCase):
	def test_same_unit_estimate_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(order_unit="  VU-1  ", estimate_unit=" VU-1"))

	def test_estimate_without_a_repair_order_stays(self):
		self.assertIsNone(_check(order_name="", order_found=False))
		self.assertIsNone(_check(order_name=None, order_unit="VU-2", order_found=False))

	def test_other_unit_is_rejected(self):
		with self.assertRaises(EstimateRepairOrderUnitError) as raised:
			_check(order_unit="VU-1", estimate_unit="VU-2")
		self.assertEqual(
			str(raised.exception),
			"Repair Order RO-1 names Vehicle Unit VU-1 and cannot be used on a Repair Estimate for Vehicle Unit VU-2.",
		)

	def test_blank_unit_is_not_filled(self):
		self.assertIsNone(_check(order_unit="", estimate_unit="VU-1"))
		self.assertIsNone(_check(order_unit="VU-1", estimate_unit=""))
		self.assertIsNone(_check(order_unit=None, estimate_unit=None))

	def test_missing_order_is_reported(self):
		with self.assertRaises(EstimateRepairOrderUnitError) as raised:
			_check(order_found=False)
		self.assertEqual(str(raised.exception), "Repair Order RO-1 was not found.")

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
		for banned in ("set_value", "get_user_default", "current_cost", "insert("):
			self.assertNotIn(banned, source)


class TestEstimateRepairOrderUnitController(unittest.TestCase):
	def test_check_runs_before_submit_charges(self):
		source = ESTIMATE_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_estimate_repair_order_unit", validate)
		submit = _method(source, "before_submit")
		self.assertIn("_check_estimate_repair_order_unit", submit)
		guard = submit.index("_check_estimate_repair_order_unit")
		self.assertLess(guard, submit.index("_charge_rows"))
		check = _method(source, "_check_estimate_repair_order_unit")
		for banned in ("set_value", "get_user_default", "self.vehicle_unit =", "self.repair_order ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("estimate_repair_order_unit_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_149_follows_the_spareparts_job_card_order_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-133"), text.index("## ADR-134"))
			self.assertLess(text.index("## ADR-134"), text.index("## ADR-149"))
			self.assertIn("## ADR-134 — Spareparts Request Job Card Repair Order", text)
			self.assertIn("## ADR-149 — Repair Estimate Repair Order unit", text)
			self.assertIn("cannot be used on a Repair Estimate for that Vehicle Unit", text)
			self.assertIn("blank unit is not filled", text)


if __name__ == "__main__":
	unittest.main()
