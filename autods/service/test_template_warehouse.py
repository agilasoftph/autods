# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Template warehouses follow ADR-096.

This file reads controller source and imports ``template_warehouse_rules``,
which does not import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import unittest
from pathlib import Path

from autods.service.template_warehouse_rules import (
	TemplateWarehouseError,
	check_charge_warehouses,
	resolve_template_warehouse,
)

SERVICE = Path(__file__).resolve().parent
REPO = SERVICE.parents[1]
RULES = SERVICE / "template_warehouse_rules.py"
CHARGES = SERVICE / "template_charges.py"
ESTIMATE = SERVICE / "doctype" / "repair_estimate" / "repair_estimate.py"
ESTIMATE_JS = SERVICE / "doctype" / "repair_estimate" / "repair_estimate.js"
ORDER = SERVICE / "doctype" / "repair_order" / "repair_order.py"
ORDER_JS = SERVICE / "doctype" / "repair_order" / "repair_order.js"
JOB_CARD = SERVICE / "doctype" / "job_card" / "job_card.py"
REQUEST = SERVICE / "doctype" / "spareparts_request" / "spareparts_request.py"
HOOKS = SERVICE.parent / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


class TestTemplateWarehouse(unittest.TestCase):
	def test_same_company_enabled_leaf_is_kept(self):
		self.assertEqual(
			resolve_template_warehouse("Beta", "Stores - Beta", "Beta", 0, 0),
			("Stores - Beta", None),
		)
		self.assertEqual(
			resolve_template_warehouse("Beta", " Stores - Beta ", " Beta ", "0", False),
			("Stores - Beta", None),
		)
		self.assertEqual(
			check_charge_warehouses(
				"Beta",
				[("Stores - Beta", " Beta ", 0, 0), ("", "Alpha", 1, 1), (None, "Alpha", 1, 1)],
			),
			"Beta",
		)

	def test_shared_template_drops_another_companys_warehouse(self):
		kept, message = resolve_template_warehouse("Beta", "Stores - Alpha", "Alpha", 0, 0)
		self.assertIsNone(kept)
		self.assertNotEqual(kept, "Stores - Beta")
		self.assertIn("Stores - Alpha", message)
		self.assertIn("Alpha", message)
		self.assertIn("Beta", message)
		self.assertIn("Set a warehouse of Beta", message)
		with self.assertRaises(TemplateWarehouseError) as raised:
			check_charge_warehouses("Beta", [("Stores - Alpha", "Alpha", 0, 0)])
		self.assertIn("Stores - Alpha", str(raised.exception))
		self.assertIn("Set a warehouse of Beta", str(raised.exception))

	def test_missing_disabled_and_group_warehouses(self):
		self.assertEqual(resolve_template_warehouse("Beta", "", "Alpha", 1, 1), (None, None))
		self.assertEqual(resolve_template_warehouse("Beta", None, "Alpha", 0, 0), (None, None))
		kept, message = resolve_template_warehouse("", "Stores - Beta", "Beta", 0, 0)
		self.assertIsNone(kept)
		self.assertIn("Set the company", message)
		kept, message = resolve_template_warehouse("Beta", "Stores - Beta", None, 0, 0)
		self.assertIsNone(kept)
		self.assertIn("none", message)
		kept, message = resolve_template_warehouse("Beta", "Stores - Beta", "Beta", 1, 0)
		self.assertIsNone(kept)
		self.assertIn("disabled", message)
		kept, message = resolve_template_warehouse("Beta", "Stores - Beta", "Beta", 0, 1)
		self.assertIsNone(kept)
		self.assertIn("group", message)
		self.assertIn("leaf", message)
		with self.assertRaises(TemplateWarehouseError) as disabled:
			check_charge_warehouses("Beta", [("Stores - Beta", "Beta", True, 0)])
		self.assertIn("disabled", str(disabled.exception))
		with self.assertRaises(TemplateWarehouseError) as group:
			check_charge_warehouses("Beta", [("Stores - Beta", "Beta", 0, "yes")])
		self.assertIn("leaf", str(group.exception))
		with self.assertRaises(TemplateWarehouseError) as blank_company:
			check_charge_warehouses(None, [("Stores - Beta", "Beta", 0, 0)])
		self.assertIn("Set the company", str(blank_company.exception))
		self.assertEqual(check_charge_warehouses("Beta", []), "Beta")
		self.assertIsNone(check_charge_warehouses("", []))

	def test_company_change_rejects_the_previous_warehouse(self):
		with self.assertRaises(TemplateWarehouseError) as raised:
			check_charge_warehouses("Gamma", [("Stores - Beta", "Beta", 0, 0)])
		self.assertIn("Stores - Beta", str(raised.exception))
		self.assertIn("Gamma", str(raised.exception))

	def test_controllers_resolve_and_reject_the_warehouse(self):
		charges = CHARGES.read_text(encoding="utf-8")
		keep = _method(charges, "_keep_template_warehouse")
		builder = _method(charges, "template_charge_rows")
		self.assertIn("resolve_template_warehouse", keep)
		self.assertIn("pop", keep)
		self.assertIn("company=company", builder)
		self.assertIn("warehouse_state", builder)
		self.assertNotIn("get_user_default", builder)
		for path, class_name in ((ESTIMATE, "RepairEstimate"), (ORDER, "RepairOrder")):
			source = path.read_text(encoding="utf-8")
			fetch = _method(source, "fetch_template_items", class_name)
			self.assertLess(fetch.index("template_charge_rows"), fetch.index("self.charges = []"))
			self.assertIn("self.company", fetch)
			self.assertNotIn("get_user_default", fetch)
			self.assertIn("validate_document_warehouses", _method(source, "validate_charges", class_name))
		conversion = _method(ESTIMATE.read_text(encoding="utf-8"), "create_repair_order", "RepairEstimate")
		self.assertLess(conversion.index("ro.company = self.company"), conversion.index('"warehouse"'))
		self.assertLess(conversion.index('"warehouse"'), conversion.index("ro.insert"))
		for path in (ESTIMATE_JS, ORDER_JS):
			script = path.read_text(encoding="utf-8")
			self.assertIn("set_query('warehouse', 'charges'", script)
			self.assertIn("company: doc.company", script)
			self.assertIn("is_group: 0", script)
			self.assertIn("disabled: 0", script)
		rules = RULES.read_text(encoding="utf-8")
		for banned in ("import frappe", "session.user", "get_user_default", "sys.modules"):
			self.assertNotIn(banned, rules)
		self.assertNotIn("template_warehouse_rules", HOOKS.read_text(encoding="utf-8"))

	def test_material_request_rejects_a_warehouse_that_cannot_issue(self):
		job = _method(JOB_CARD.read_text(encoding="utf-8"), "_create_material_request_from_repair_order")
		request = _method(REQUEST.read_text(encoding="utf-8"), "create_material_request_from_spareparts_request")
		for create in (job, request):
			self.assertLess(create.index("check_warehouses"), create.index("check_charge_warehouses"))
			self.assertLess(create.index("check_charge_warehouses"), create.index("material_request.company"))
			self.assertLess(create.index("material_request.company"), create.index("material_request.insert"))
			for banned in ("get_default_company", "get_user_default", "default_company", "Global Defaults"):
				self.assertNotIn(banned, create)

	def test_adr_096_records_the_template_warehouse(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-095"), text.index("## ADR-096"))
			section = text[text.index("## ADR-096") :]
			self.assertIn("Service Template warehouse", section)
			self.assertIn("enabled leaf", section)
			self.assertIn("not replaced", section)
			self.assertIn("ADR-095", section.split("## ADR-097")[0])


def _method(source, name, class_name=None):
	tree = ast.parse(source)
	if class_name:
		for node in tree.body:
			if isinstance(node, ast.ClassDef) and node.name == class_name:
				for child in node.body:
					if isinstance(child, ast.FunctionDef) and child.name == name:
						segment = ast.get_source_segment(source, child)
						if segment:
							return segment
		raise AssertionError(f"{class_name}.{name}")
	for node in ast.walk(tree):
		if isinstance(node, ast.FunctionDef) and node.name == name:
			segment = ast.get_source_segment(source, node)
			if segment:
				return segment
	raise AssertionError(name)


if __name__ == "__main__":
	unittest.main()
