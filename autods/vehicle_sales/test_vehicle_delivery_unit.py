# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Delivery follows ADR-064.

This file reads the controller source and imports ``vehicle_delivery_rules``,
which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_delivery_rules import (
	CUSTOMER,
	DEALERSHIP,
	DeliveryUnitError,
	check_delivered_unit,
)

REPO = Path(__file__).resolve().parents[2]
DELIVERY_PY = (
	REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_delivery_note" / "vehicle_delivery_note.py"
)
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_delivery_rules.py"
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
		"delivery_company": "Acme",
		"unit_found": True,
	}
	values.update(overrides)
	return check_delivered_unit(
		values["unit_name"],
		values["ownership"],
		values["unit_company"],
		values["delivery_company"],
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


class TestVehicleDeliveryUnitRules(unittest.TestCase):
	def test_same_company_delivery_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(unit_company="  Acme  ", delivery_company=" Acme"))

	def test_other_company_is_rejected_without_posting_cost(self):
		with self.assertRaises(DeliveryUnitError) as raised:
			_check(unit_company="Acme", delivery_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit UNIT-1 belongs to Acme and cannot be delivered for Beta.",
		)

	def test_customer_owned_unit_is_not_delivered_as_stock(self):
		with self.assertRaises(DeliveryUnitError) as raised:
			_check(ownership=CUSTOMER, unit_company="", delivery_company="Acme")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit UNIT-1 is customer-owned and cannot be delivered as stock.",
		)
		with self.assertRaises(DeliveryUnitError):
			_check(ownership=" Customer ", unit_company="Acme", delivery_company="Acme")

	def test_blank_ownership_is_not_guessed(self):
		self.assertIsNone(_check(ownership="   ", unit_company="", delivery_company="Acme"))
		self.assertIsNone(_check(ownership=None, unit_company="Acme", delivery_company="Beta"))

	def test_rules_module_does_not_import_frappe_or_post_cost(self):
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
		for banned in ("set_value", "warehouse", "current_cost", "default_company", "insert("):
			self.assertNotIn(banned, source)


class TestVehicleDeliveryController(unittest.TestCase):
	def test_check_runs_before_cost_is_posted(self):
		source = DELIVERY_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertLess(validate.index("_validate_vehicle_unit"), validate.index("_check_delivered_unit"))
		submit = _method(source, "on_submit")
		guard = submit.index("_check_delivered_unit")
		self.assertLess(guard, submit.index("_post_cogs_cost_ledger"))
		self.assertLess(guard, submit.index("_post_cogs_journal_entry"))
		self.assertLess(guard, submit.index("_update_vehicle_unit_links"))
		check = _method(source, "_check_delivered_unit")
		for banned in ("set_value", "warehouse", "current_cost", "default_company", "insert(", "ownership ="):
			self.assertNotIn(banned, check)
		links = _method(source, "_update_vehicle_unit_links")
		self.assertNotIn("warehouse", links)
		self.assertNotIn("current_cost", links)
		self.assertNotIn('"company"', links)
		self.assertNotIn("ownership", links)
		self.assertNotIn("check_delivered_unit", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_064_leaves_the_later_items(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-064 — Vehicle Delivery ownership check", text)
			self.assertIn("AUTODS-004 through AUTODS-011", text)


if __name__ == "__main__":
	unittest.main()
