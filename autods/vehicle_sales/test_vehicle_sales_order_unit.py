# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Sales Order follows ADR-090.

This file reads the controller source and imports ``vehicle_sales_order_rules``,
which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_sales_order_rules import (
	CUSTOMER,
	DEALERSHIP,
	OrderUnitError,
	check_ordered_unit,
)

REPO = Path(__file__).resolve().parents[2]
ORDER_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_sales_order" / "vehicle_sales_order.py"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_sales_order_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"unit_name": "UNIT-1",
		"ownership": DEALERSHIP,
		"unit_company": "Acme",
		"order_company": "Acme",
		"unit_found": True,
	}
	values.update(overrides)
	return check_ordered_unit(
		values["unit_name"],
		values["ownership"],
		values["unit_company"],
		values["order_company"],
		values["unit_found"],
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


class TestVehicleSalesOrderUnitRules(unittest.TestCase):
	def test_same_company_order_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(unit_company="  Acme  ", order_company=" Acme"))

	def test_other_company_is_rejected(self):
		with self.assertRaises(OrderUnitError) as raised:
			_check(unit_company="Acme", order_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit UNIT-1 belongs to Acme and cannot be ordered for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(unit_company="", order_company="Acme"))
		self.assertIsNone(_check(unit_company="Acme", order_company=""))
		self.assertIsNone(_check(unit_company=None, order_company=None))

	def test_customer_owned_unit_is_not_reserved(self):
		with self.assertRaises(OrderUnitError) as raised:
			_check(ownership=CUSTOMER, unit_company="", order_company="Acme")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit UNIT-1 is customer-owned and cannot be reserved.",
		)

	def test_blank_ownership_is_not_guessed(self):
		self.assertIsNone(_check(ownership="   ", unit_company="", order_company="Beta"))
		self.assertIsNone(_check(ownership=None, unit_company="Acme", order_company="Beta"))

	def test_missing_unit_is_reported(self):
		with self.assertRaises(OrderUnitError) as raised:
			_check(unit_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Unit UNIT-1 was not found.")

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


class TestVehicleSalesOrderController(unittest.TestCase):
	def test_check_runs_before_the_unit_is_reserved(self):
		source = ORDER_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertLess(
			validate.index("_validate_vehicle_unit_status"), validate.index("_check_ordered_unit")
		)
		submit = _method(source, "on_submit")
		guard = submit.index("_check_ordered_unit")
		self.assertLess(guard, submit.index("_reserve_vehicle_unit"))
		self.assertLess(guard, submit.index("db_set"))
		check = _method(source, "_check_ordered_unit")
		for banned in ("set_value", "get_user_default", "self.company =", "ownership ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("vehicle_sales_order_rules", HOOKS_PY.read_text(encoding="utf-8"))
		reserve = _method(source, "_reserve_vehicle_unit")
		self.assertLess(reserve.index("_assert_vehicle_reservation"), reserve.index("set_value"))
		guard_reservation = _method(source, "_assert_vehicle_reservation")
		self.assertLess(
			guard_reservation.index("for_update=lock"),
			guard_reservation.index("other_submitted_order_query"),
		)

	def test_adr_090_follows_material_receipt(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-089"), text.index("## ADR-090"))
			self.assertIn("cannot be reserved", text)
			self.assertIn("blank company is not filled", text)


if __name__ == "__main__":
	unittest.main()
