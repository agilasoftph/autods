# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Receiving follows ADR-102.

This file reads the controller source and imports ``vehicle_receiving_order_rules``,
which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_receiving_order_rules import (
	ReceivingOrderError,
	check_receiving_order,
)

REPO = Path(__file__).resolve().parents[2]
RECEIVING_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_receiving" / "vehicle_receiving.py"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_receiving_order_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"order_name": "PO-1",
		"order_company": "Acme",
		"receiving_company": "Acme",
		"order_found": True,
	}
	values.update(overrides)
	return check_receiving_order(
		values["order_name"],
		values["order_company"],
		values["receiving_company"],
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


class TestVehicleReceivingOrderRules(unittest.TestCase):
	def test_same_company_receiving_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(order_company="  Acme  ", receiving_company=" Acme"))

	def test_receiving_without_a_purchase_order_stays(self):
		self.assertIsNone(_check(order_name="", order_found=False))
		self.assertIsNone(_check(order_name=None, order_company="Beta", order_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(ReceivingOrderError) as raised:
			_check(order_company="Acme", receiving_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Purchase Order PO-1 belongs to Acme and cannot be received for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(order_company="", receiving_company="Acme"))
		self.assertIsNone(_check(order_company="Acme", receiving_company=""))
		self.assertIsNone(_check(order_company=None, receiving_company=None))

	def test_missing_purchase_order_is_reported(self):
		with self.assertRaises(ReceivingOrderError) as raised:
			_check(order_found=False)
		self.assertEqual(str(raised.exception), "Purchase Order PO-1 was not found.")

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


class TestVehicleReceivingOrderController(unittest.TestCase):
	def test_check_runs_before_submit_posts(self):
		source = RECEIVING_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertLess(validate.index("_check_received_unit"), validate.index("_check_receiving_order"))
		submit = _method(source, "on_submit")
		guard = submit.index("_check_receiving_order")
		self.assertLess(guard, submit.index("_ensure_vehicle_unit"))
		self.assertLess(guard, submit.index("_post_cost_ledger"))
		check = _method(source, "_check_receiving_order")
		for banned in ("set_value", "get_user_default", "self.company =", "ownership ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("vehicle_receiving_order_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_102_follows_the_delivery_order_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-101"), text.index("## ADR-102"))
			self.assertIn("## ADR-102 — Vehicle Receiving purchase order company", text)
			self.assertIn("cannot be received for", text)
			self.assertIn("blank company is not filled", text)


if __name__ == "__main__":
	unittest.main()
