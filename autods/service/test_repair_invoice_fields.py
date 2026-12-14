# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""A Sales Invoice created from a Repair Order stores that Repair Order.

This file reads sources and imports ``repair_invoice_fields``, which does not
import Frappe. It does not replace a Frappe module and it does not patch
``frappe.session.user``.
"""

import ast
import unittest
from pathlib import Path

from autods.service.repair_invoice_fields import REPAIR_INVOICE_FIELDS, repair_order_fieldnames

SERVICE = Path(__file__).resolve().parent
FIELDS_PY = SERVICE / "repair_invoice_fields.py"
SETUP_PY = SERVICE / "setup.py"
VEHICLE_SETUP_PY = SERVICE.parent / "vehicle_sales" / "setup.py"
REPAIR_PY = SERVICE / "doctype" / "repair_order" / "repair_order.py"
HOOKS_PY = SERVICE.parent / "hooks.py"
DECISION_LOGS = (
	SERVICE.parents[1] / "docs" / "autods" / "DECISION_LOG.md",
	SERVICE.parents[1] / "docs" / "project" / "DECISION_LOG.md",
)


class TestRepairInvoiceField(unittest.TestCase):
	def test_one_existing_link_fieldname(self):
		rows = REPAIR_INVOICE_FIELDS["Sales Invoice"]
		self.assertEqual(repair_order_fieldnames(), ("repair_order",))
		self.assertEqual(len(rows), 1)
		row = rows[0]
		self.assertEqual(row["fieldtype"], "Link")
		self.assertEqual(row["options"], "Repair Order")
		self.assertEqual(set(REPAIR_INVOICE_FIELDS), {"Sales Invoice"})

	def test_rules_do_not_import_frappe(self):
		source = FIELDS_PY.read_text(encoding="utf-8")
		tree = ast.parse(source)
		for node in ast.walk(tree):
			if isinstance(node, ast.Import):
				names = [alias.name.split(".")[0] for alias in node.names]
			elif isinstance(node, ast.ImportFrom):
				names = [(node.module or "").split(".")[0]]
			else:
				continue
			self.assertNotIn("frappe", names)
		for banned in ("GR000000003", "ACC-SINV", "commit(", "session.user", "insert("):
			self.assertNotIn(banned, source)


class TestRepairInvoiceInstall(unittest.TestCase):
	def test_missing_field_is_created_and_an_existing_field_is_left(self):
		source = SETUP_PY.read_text(encoding="utf-8")
		installer = _function(source, "install_repair_invoice_fields")
		self.assertIn("create_custom_fields", installer)
		self.assertIn("REPAIR_INVOICE_FIELDS", installer)
		self.assertIn("update=False", installer)
		vehicle = VEHICLE_SETUP_PY.read_text(encoding="utf-8")
		for name in ("after_migrate", "after_install"):
			body = _function(vehicle, name)
			self.assertIn("install_repair_invoice_fields", body)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("install_repair_invoice_fields", hooks)
		self.assertIn("autods.vehicle_sales.setup.after_migrate", hooks)

	def test_mapper_stores_the_repair_order_on_the_invoice(self):
		source = REPAIR_PY.read_text(encoding="utf-8")
		invoice = _function(source, "make_sales_invoice")
		self.assertIn('has_field("repair_order")', invoice)
		self.assertIn("target.repair_order = src.name", invoice)
		self.assertLess(
			invoice.index('has_field("repair_order")'), invoice.index("target.repair_order = src.name")
		)
		self.assertNotIn("GR000000003", invoice)

	def test_adr_070_leaves_the_later_items(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-070 — Repair invoice link", text)
			self.assertIn("AUTODS-005 through AUTODS-009", text)


def _function(source, name):
	tree = ast.parse(source)
	for node in tree.body:
		if isinstance(node, ast.FunctionDef) and node.name == name:
			segment = ast.get_source_segment(source, node)
			if segment is None:
				raise AssertionError(name)
			return segment
	raise AssertionError(name)


if __name__ == "__main__":
	unittest.main()
