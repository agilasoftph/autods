# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Delivery Note follows ADR-106.

This file reads the controller source and imports
``vehicle_delivery_order_unit_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_delivery_order_unit_rules import (
	DeliveryOrderUnitError,
	check_delivery_order_unit,
)

REPO = Path(__file__).resolve().parents[2]
DELIVERY_PY = (
	REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_delivery_note" / "vehicle_delivery_note.py"
)
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_delivery_order_unit_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"order_name": "ORDER-1",
		"order_unit": "UNIT-1",
		"delivery_unit": "UNIT-1",
		"order_found": True,
	}
	values.update(overrides)
	return check_delivery_order_unit(
		values["order_name"],
		values["order_unit"],
		values["delivery_unit"],
		values["order_found"],
	)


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


class TestVehicleDeliveryOrderUnitRules(unittest.TestCase):
	def test_same_unit_delivery_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(order_unit="  UNIT-1  ", delivery_unit=" UNIT-1"))

	def test_delivery_without_an_order_stays(self):
		self.assertIsNone(_check(order_name="", order_found=False))
		self.assertIsNone(_check(order_name=None, order_unit="UNIT-2", order_found=False))

	def test_other_unit_is_rejected(self):
		with self.assertRaises(DeliveryOrderUnitError) as raised:
			_check(order_unit="UNIT-1", delivery_unit="UNIT-2")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Sales Order ORDER-1 names Vehicle Unit UNIT-1 and cannot be delivered as Vehicle Unit UNIT-2.",
		)

	def test_blank_unit_is_not_filled(self):
		self.assertIsNone(_check(order_unit="", delivery_unit="UNIT-1"))
		self.assertIsNone(_check(order_unit="UNIT-1", delivery_unit=""))
		self.assertIsNone(_check(order_unit=None, delivery_unit=None))

	def test_missing_order_is_reported(self):
		with self.assertRaises(DeliveryOrderUnitError) as raised:
			_check(order_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Sales Order ORDER-1 was not found.")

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


class TestVehicleDeliveryOrderUnitController(unittest.TestCase):
	def test_check_runs_before_submit_posts(self):
		source = DELIVERY_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertLess(validate.index("_check_delivery_order"), validate.index("_check_delivery_order_unit"))
		submit = _method(source, "on_submit")
		self.assertLess(submit.index("_check_delivery_order"), submit.index("_check_delivery_order_unit"))
		guard = submit.index("_check_delivery_order_unit")
		self.assertLess(guard, submit.index("_post_cogs_cost_ledger"))
		check = _method(source, "_check_delivery_order_unit")
		for banned in ("set_value", "get_user_default", "self.vehicle_unit =", "self.company ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("vehicle_delivery_order_unit_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_106_follows_the_invoice_unit_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-105"), text.index("## ADR-106"))
			self.assertIn("## ADR-106 — Vehicle Delivery Note order unit", text)
			self.assertIn("cannot be delivered as", text)
			self.assertIn("blank unit is not filled", text)


if __name__ == "__main__":
	unittest.main()
