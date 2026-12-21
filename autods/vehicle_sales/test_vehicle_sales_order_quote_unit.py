# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Sales Order follows ADR-107.

This file reads the controller source and imports
``vehicle_sales_order_quote_unit_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_sales_order_quote_unit_rules import (
	OrderQuoteUnitError,
	check_order_quote_unit,
)

REPO = Path(__file__).resolve().parents[2]
ORDER_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_sales_order" / "vehicle_sales_order.py"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_sales_order_quote_unit_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"quote_name": "QUOTE-1",
		"quote_unit": "UNIT-1",
		"order_unit": "UNIT-1",
		"quote_found": True,
	}
	values.update(overrides)
	return check_order_quote_unit(
		values["quote_name"],
		values["quote_unit"],
		values["order_unit"],
		values["quote_found"],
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


class TestVehicleSalesOrderQuoteUnitRules(unittest.TestCase):
	def test_same_unit_order_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(quote_unit="  UNIT-1  ", order_unit=" UNIT-1"))

	def test_order_without_a_quote_stays(self):
		self.assertIsNone(_check(quote_name="", quote_found=False))
		self.assertIsNone(_check(quote_name=None, quote_unit="UNIT-2", quote_found=False))

	def test_unallocated_quote_stays(self):
		self.assertIsNone(_check(quote_unit="", order_unit="UNIT-2"))
		self.assertIsNone(_check(quote_unit=None, order_unit="UNIT-2"))

	def test_other_unit_is_rejected(self):
		with self.assertRaises(OrderQuoteUnitError) as raised:
			_check(quote_unit="UNIT-1", order_unit="UNIT-2")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Sales Quote QUOTE-1 names Vehicle Unit UNIT-1 and cannot be ordered as Vehicle Unit UNIT-2.",
		)

	def test_blank_unit_is_not_filled(self):
		self.assertIsNone(_check(quote_unit="UNIT-1", order_unit=""))
		self.assertIsNone(_check(quote_unit=None, order_unit=None))

	def test_missing_quote_is_reported(self):
		with self.assertRaises(OrderQuoteUnitError) as raised:
			_check(quote_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Sales Quote QUOTE-1 was not found.")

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


class TestVehicleSalesOrderQuoteUnitController(unittest.TestCase):
	def test_check_runs_before_submit_reserves(self):
		source = ORDER_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertLess(validate.index("_check_order_quote"), validate.index("_check_order_quote_unit"))
		submit = _method(source, "on_submit")
		self.assertLess(submit.index("_check_order_quote"), submit.index("_check_order_quote_unit"))
		guard = submit.index("_check_order_quote_unit")
		self.assertLess(guard, submit.index("_reserve_vehicle_unit"))
		check = _method(source, "_check_order_quote_unit")
		for banned in ("set_value", "get_user_default", "self.vehicle_unit =", "self.company ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("vehicle_sales_order_quote_unit_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_107_follows_the_delivery_order_unit_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-106"), text.index("## ADR-107"))
			self.assertIn("## ADR-107 — Vehicle Sales Order quote unit", text)
			self.assertIn("cannot be ordered as", text)
			self.assertIn("blank unit is not filled", text)


if __name__ == "__main__":
	unittest.main()
