# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Sales Invoice follows ADR-105.

This file reads the Sales Invoice hook source and imports
``vehicle_sales_invoice_unit_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_sales_invoice_unit_rules import (
	CUSTOMER,
	DEALERSHIP,
	InvoiceUnitError,
	check_invoice_unit,
)

REPO = Path(__file__).resolve().parents[2]
SI_PY = REPO / "autods" / "vehicle_sales" / "si_integration.py"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_sales_invoice_unit_rules.py"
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
		"invoice_company": "Acme",
		"unit_found": True,
	}
	values.update(overrides)
	return check_invoice_unit(
		values["unit_name"],
		values["ownership"],
		values["unit_company"],
		values["invoice_company"],
		values["unit_found"],
	)


def _function(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\ndef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestVehicleSalesInvoiceUnitRules(unittest.TestCase):
	def test_same_company_invoice_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(unit_company="  Acme  ", invoice_company=" Acme"))

	def test_invoice_without_a_unit_stays(self):
		self.assertIsNone(_check(unit_name="", unit_found=False))
		self.assertIsNone(_check(unit_name=None, ownership=CUSTOMER, unit_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(InvoiceUnitError) as raised:
			_check(unit_company="Acme", invoice_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit UNIT-1 belongs to Acme and cannot be invoiced for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(unit_company="", invoice_company="Acme"))
		self.assertIsNone(_check(unit_company="Acme", invoice_company=""))
		self.assertIsNone(_check(unit_company=None, invoice_company=None))

	def test_customer_owned_unit_is_not_invoiced(self):
		with self.assertRaises(InvoiceUnitError) as raised:
			_check(ownership=CUSTOMER, unit_company="", invoice_company="Acme")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit UNIT-1 is customer-owned and cannot be invoiced.",
		)

	def test_blank_ownership_is_not_guessed(self):
		self.assertIsNone(_check(ownership="   ", unit_company="", invoice_company="Beta"))
		self.assertIsNone(_check(ownership=None, unit_company="Acme", invoice_company="Beta"))

	def test_missing_unit_is_reported(self):
		with self.assertRaises(InvoiceUnitError) as raised:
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


class TestVehicleSalesInvoiceUnitHook(unittest.TestCase):
	def test_check_runs_before_submit_writes_links(self):
		source = SI_PY.read_text(encoding="utf-8")
		validate = _function(source, "set_vehicle_links")
		self.assertLess(validate.index("_check_invoice_delivery"), validate.index("_check_invoice_unit"))
		submit = _function(source, "on_si_submit")
		self.assertLess(submit.index("_check_invoice_delivery"), submit.index("_check_invoice_unit"))
		guard = submit.index("_check_invoice_unit")
		self.assertLess(guard, submit.index("set_value"))
		check = _function(source, "_check_invoice_unit")
		for banned in ("set_value", "get_user_default", "doc.company =", "ownership ="):
			self.assertNotIn(banned, check)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertIn("autods.vehicle_sales.si_integration.set_vehicle_links", hooks)
		self.assertNotIn("vehicle_sales_invoice_unit_rules", hooks)

	def test_adr_105_follows_the_invoice_delivery_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-104"), text.index("## ADR-105"))
			self.assertIn("## ADR-105 — Sales Invoice unit company", text)
			self.assertIn("cannot be invoiced for", text)
			self.assertIn("blank company is not filled", text)


if __name__ == "__main__":
	unittest.main()
