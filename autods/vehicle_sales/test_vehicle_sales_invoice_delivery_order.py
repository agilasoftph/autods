# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Sales Invoice follows ADR-111.

This file reads the Sales Invoice hook source and imports
``vehicle_sales_invoice_delivery_order_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_sales_invoice_delivery_order_rules import (
	InvoiceDeliveryOrderError,
	check_invoice_delivery_order,
)

REPO = Path(__file__).resolve().parents[2]
SI_PY = REPO / "autods" / "vehicle_sales" / "si_integration.py"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_sales_invoice_delivery_order_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"delivery_name": "DELIVERY-1",
		"delivery_order": "ORDER-1",
		"invoice_order": "ORDER-1",
		"delivery_found": True,
	}
	values.update(overrides)
	return check_invoice_delivery_order(
		values["delivery_name"],
		values["delivery_order"],
		values["invoice_order"],
		values["delivery_found"],
	)


def _function(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\ndef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestVehicleSalesInvoiceDeliveryOrderRules(unittest.TestCase):
	def test_same_order_invoice_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(delivery_order="  ORDER-1  ", invoice_order=" ORDER-1"))

	def test_invoice_without_a_delivery_stays(self):
		self.assertIsNone(_check(delivery_name="", delivery_found=False))
		self.assertIsNone(_check(delivery_name=None, delivery_order="ORDER-2", delivery_found=False))

	def test_other_order_is_rejected(self):
		with self.assertRaises(InvoiceDeliveryOrderError) as raised:
			_check(delivery_order="ORDER-1", invoice_order="ORDER-2")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Delivery Note DELIVERY-1 names Vehicle Sales Order ORDER-1 and cannot be invoiced as Vehicle Sales Order ORDER-2.",
		)

	def test_blank_order_is_not_filled(self):
		self.assertIsNone(_check(delivery_order="ORDER-1", invoice_order=""))
		self.assertIsNone(_check(delivery_order=None, invoice_order=None))
		self.assertIsNone(_check(delivery_order="", invoice_order="ORDER-2"))

	def test_missing_delivery_is_reported(self):
		with self.assertRaises(InvoiceDeliveryOrderError) as raised:
			_check(delivery_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Delivery Note DELIVERY-1 was not found.")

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


class TestVehicleSalesInvoiceDeliveryOrderHook(unittest.TestCase):
	def test_check_runs_before_submit_writes_links(self):
		source = SI_PY.read_text(encoding="utf-8")
		validate = _function(source, "set_vehicle_links")
		self.assertLess(
			validate.index("_check_invoice_delivery_unit"),
			validate.index("_check_invoice_delivery_order"),
		)
		submit = _function(source, "on_si_submit")
		self.assertLess(
			submit.index("_check_invoice_delivery_unit"),
			submit.index("_check_invoice_delivery_order"),
		)
		guard = submit.index("_check_invoice_delivery_order")
		self.assertLess(guard, submit.index("set_value"))
		check = _function(source, "_check_invoice_delivery_order")
		for banned in (
			"set_value",
			"get_user_default",
			"doc.vehicle_sales_order =",
			"doc.vehicle_unit =",
			"doc.company =",
		):
			self.assertNotIn(banned, check)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertIn("autods.vehicle_sales.si_integration.set_vehicle_links", hooks)
		self.assertNotIn("vehicle_sales_invoice_delivery_order_rules", hooks)

	def test_adr_111_follows_the_invoice_delivery_unit_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-109"), text.index("## ADR-110"))
			self.assertLess(text.index("## ADR-110"), text.index("## ADR-111"))
			self.assertIn("## ADR-110 — Principal Settings brand", text)
			self.assertIn("## ADR-111 — Sales Invoice delivery order", text)
			self.assertIn("cannot be invoiced as", text)
			self.assertIn("blank order is not filled", text)


if __name__ == "__main__":
	unittest.main()
