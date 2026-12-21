# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Sales Invoice follows ADR-104.

This file reads the Sales Invoice hook source and imports
``vehicle_sales_invoice_delivery_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_sales_invoice_delivery_rules import (
	InvoiceDeliveryError,
	check_invoice_delivery,
)

REPO = Path(__file__).resolve().parents[2]
SI_PY = REPO / "autods" / "vehicle_sales" / "si_integration.py"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_sales_invoice_delivery_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"delivery_name": "VDN-1",
		"delivery_company": "Acme",
		"invoice_company": "Acme",
		"delivery_found": True,
	}
	values.update(overrides)
	return check_invoice_delivery(
		values["delivery_name"],
		values["delivery_company"],
		values["invoice_company"],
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


class TestVehicleSalesInvoiceDeliveryRules(unittest.TestCase):
	def test_same_company_invoice_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(delivery_company="  Acme  ", invoice_company=" Acme"))

	def test_invoice_without_a_delivery_stays(self):
		self.assertIsNone(_check(delivery_name="", delivery_found=False))
		self.assertIsNone(_check(delivery_name=None, delivery_company="Beta", delivery_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(InvoiceDeliveryError) as raised:
			_check(delivery_company="Acme", invoice_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Delivery Note VDN-1 belongs to Acme and cannot be invoiced for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(delivery_company="", invoice_company="Acme"))
		self.assertIsNone(_check(delivery_company="Acme", invoice_company=""))
		self.assertIsNone(_check(delivery_company=None, invoice_company=None))

	def test_missing_delivery_is_reported(self):
		with self.assertRaises(InvoiceDeliveryError) as raised:
			_check(delivery_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Delivery Note VDN-1 was not found.")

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


class TestVehicleSalesInvoiceDeliveryHook(unittest.TestCase):
	def test_check_runs_before_submit_writes_links(self):
		source = SI_PY.read_text(encoding="utf-8")
		validate = _function(source, "set_vehicle_links")
		self.assertLess(validate.index("_check_invoice_order"), validate.index("_check_invoice_delivery"))
		submit = _function(source, "on_si_submit")
		self.assertLess(submit.index("_check_invoice_order"), submit.index("_check_invoice_delivery"))
		guard = submit.index("_check_invoice_delivery")
		self.assertLess(guard, submit.index("set_value"))
		check = _function(source, "_check_invoice_delivery")
		for banned in ("set_value", "get_user_default", "doc.company =", "ownership ="):
			self.assertNotIn(banned, check)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertIn("autods.vehicle_sales.si_integration.set_vehicle_links", hooks)
		self.assertNotIn("vehicle_sales_invoice_delivery_rules", hooks)

	def test_adr_104_follows_the_invoice_order_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-103"), text.index("## ADR-104"))
			self.assertIn("## ADR-104 — Sales Invoice delivery company", text)
			self.assertIn("cannot be invoiced for", text)
			self.assertIn("blank company is not filled", text)


if __name__ == "__main__":
	unittest.main()
