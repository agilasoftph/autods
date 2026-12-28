# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Inspected By follows ADR-165.

This file reads the Service Inspection, Repair Estimate, and Repair Order
controllers and imports ``inspected_by_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.inspected_by_rules import resolve_inspected_by

REPO = Path(__file__).resolve().parents[2]
RULES_PY = REPO / "autods" / "service" / "inspected_by_rules.py"
SYNC_PY = REPO / "autods" / "service" / "service_inspection_sync.py"
SI_PY = REPO / "autods" / "service" / "doctype" / "service_inspection" / "service_inspection.py"
ESTIMATE_PY = REPO / "autods" / "service" / "doctype" / "repair_estimate" / "repair_estimate.py"
ESTIMATE_JS = REPO / "autods" / "service" / "doctype" / "repair_estimate" / "repair_estimate.js"
ORDER_PY = REPO / "autods" / "service" / "doctype" / "repair_order" / "repair_order.py"
ORDER_JS = REPO / "autods" / "service" / "doctype" / "repair_order" / "repair_order.js"
PATCH_PY = REPO / "autods" / "patches" / "post_model_sync" / "map_inspected_by_to_employee.py"
PATCHES_TXT = REPO / "autods" / "patches.txt"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _resolve(**overrides):
	values = {
		"value": "HR-EMP-00001",
		"employee_exists": True,
		"employee_for_user": None,
		"default_employee": None,
	}
	values.update(overrides)
	return resolve_inspected_by(
		values["value"],
		values["employee_exists"],
		values["employee_for_user"],
		values["default_employee"],
	)


class TestInspectedByRules(unittest.TestCase):
	def test_employee_stays(self):
		self.assertEqual(_resolve(), "HR-EMP-00001")
		self.assertEqual(_resolve(value="  HR-EMP-00001  "), "HR-EMP-00001")

	def test_login_maps_to_employee(self):
		self.assertEqual(
			_resolve(
				value="advisor@example.com",
				employee_exists=False,
				employee_for_user="HR-EMP-00001",
			),
			"HR-EMP-00001",
		)

	def test_unmapped_login_is_not_stored(self):
		self.assertIsNone(
			_resolve(value="advisor@example.com", employee_exists=False, employee_for_user=None)
		)

	def test_blank_uses_default_employee(self):
		self.assertEqual(
			_resolve(value="", employee_exists=False, default_employee="HR-EMP-00002"),
			"HR-EMP-00002",
		)
		self.assertIsNone(_resolve(value=None, employee_exists=False, default_employee=None))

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
		for banned in ("session.user", "set_value", "insert("):
			self.assertNotIn(banned, source)


class TestInspectedByControllers(unittest.TestCase):
	def test_service_inspection_stores_employee(self):
		source = SI_PY.read_text(encoding="utf-8")
		self.assertIn("employee_for_inspected_by", source)
		self.assertIn("def _validate_links", source)
		self.assertNotIn("self.inspected_by = frappe.session.user", source)

	def test_repair_estimate_maps_before_link_check(self):
		source = ESTIMATE_PY.read_text(encoding="utf-8")
		self.assertIn("def _validate_links", source)
		self.assertIn("map_quality_inspection_employees", source)
		script = ESTIMATE_JS.read_text(encoding="utf-8")
		self.assertIn("get_inspected_by_employee", script)
		self.assertIn("quality_inspection", script)

	def test_repair_order_maps_before_link_check(self):
		source = ORDER_PY.read_text(encoding="utf-8")
		self.assertIn("def _validate_links", source)
		self.assertIn("map_quality_inspection_employees", source)
		script = ORDER_JS.read_text(encoding="utf-8")
		self.assertIn("get_inspected_by_employee", script)
		self.assertIn("quality_inspection", script)

	def test_patch_rewrites_stored_login_values(self):
		self.assertIn(
			"autods.patches.post_model_sync.map_inspected_by_to_employee",
			PATCHES_TXT.read_text(encoding="utf-8"),
		)
		self.assertIn("repair_stored_inspected_by", PATCH_PY.read_text(encoding="utf-8"))
		self.assertIn("map_user_to_employee", SYNC_PY.read_text(encoding="utf-8"))
		self.assertNotIn("inspected_by_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_165_follows_the_read_only_status(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-164"), text.index("## ADR-165"))
			self.assertIn("## ADR-165 — Inspected By stores Employee", text)
			self.assertIn("login user is mapped to that Employee", text)


if __name__ == "__main__":
	unittest.main()
