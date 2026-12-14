# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Receiving follows ADR-063.

This file reads the controller source and imports ``vehicle_receiving_rules``,
which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_receiving_rules import (
	CUSTOMER,
	DEALERSHIP,
	ReceivingUnitError,
	check_received_unit,
)

REPO = Path(__file__).resolve().parents[2]
RECEIVING_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_receiving" / "vehicle_receiving.py"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_receiving_rules.py"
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
		"receiving_company": "Acme",
		"unit_found": True,
	}
	values.update(overrides)
	return check_received_unit(
		values["unit_name"],
		values["ownership"],
		values["unit_company"],
		values["receiving_company"],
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


class TestVehicleReceivingUnitRules(unittest.TestCase):
	def test_same_company_receiving_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(unit_company="  Acme  ", receiving_company=" Acme"))

	def test_other_company_is_rejected_without_a_write(self):
		with self.assertRaises(ReceivingUnitError) as raised:
			_check(unit_company="Acme", receiving_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit UNIT-1 belongs to Acme and cannot be received for Beta.",
		)

	def test_customer_owned_unit_is_rejected(self):
		with self.assertRaises(ReceivingUnitError) as raised:
			_check(ownership=CUSTOMER, unit_company="", receiving_company="Acme")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit UNIT-1 is customer-owned and cannot be received.",
		)
		with self.assertRaises(ReceivingUnitError):
			_check(ownership=" Customer ", unit_company="Acme", receiving_company="Acme")

	def test_blank_ownership_is_not_guessed(self):
		self.assertIsNone(_check(ownership="   ", unit_company="", receiving_company="Acme"))
		self.assertIsNone(_check(ownership=None, unit_company="Acme", receiving_company="Beta"))

	def test_rules_module_does_not_import_frappe_or_write_the_unit(self):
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
		for banned in (
			"set_value",
			"warehouse",
			"purchase_price",
			"default_company",
			"Journal Entry",
			"insert(",
		):
			self.assertNotIn(banned, source)


class TestVehicleReceivingController(unittest.TestCase):
	def test_check_runs_before_any_unit_write(self):
		source = RECEIVING_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertLess(
			validate.index("_validate_or_link_vehicle_unit"), validate.index("_check_received_unit")
		)
		submit = _method(source, "on_submit")
		guard = submit.index("_check_received_unit")
		self.assertLess(submit.index("_ensure_vehicle_unit"), guard)
		self.assertLess(guard, submit.index("_post_cost_ledger"))
		self.assertLess(guard, submit.index("_update_vehicle_unit_links"))
		check = _method(source, "_check_received_unit")
		for banned in ("set_value", "warehouse", "purchase_price", "default_company", "ownership ="):
			self.assertNotIn(banned, check)
		links = _method(source, "_update_vehicle_unit_links")
		self.assertIn('"warehouse"', links)
		self.assertIn('"purchase_price"', links)
		self.assertNotIn("ownership", links)
		self.assertNotIn('"company"', links)
		created = _method(source, "_ensure_vehicle_unit")
		self.assertNotIn("ownership", created)
		self.assertNotIn("company", created)
		self.assertNotIn("check_received_unit", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_063_leaves_the_later_items(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-063 — Vehicle Receiving ownership check", text)
			self.assertIn("AUTODS-003 through AUTODS-011", text)


if __name__ == "__main__":
	unittest.main()
