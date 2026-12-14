# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Appointment company follows ADR-073.

This file reads controller source and imports ``appointment_company_rules``,
which does not import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import json
import unittest
from pathlib import Path

from autods.service.appointment_company_rules import appointment_company, child_company

SERVICE = Path(__file__).resolve().parent
REPO = SERVICE.parents[1]
RULES = SERVICE / "appointment_company_rules.py"
APPOINTMENT = SERVICE / "doctype" / "service_appointment" / "service_appointment.py"
APPOINTMENT_JSON = SERVICE / "doctype" / "service_appointment" / "service_appointment.json"
ESTIMATE = SERVICE / "doctype" / "repair_estimate" / "repair_estimate.py"
ORDER = SERVICE / "doctype" / "repair_order" / "repair_order.py"
HOOKS = SERVICE.parent / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


class TestAppointmentCompany(unittest.TestCase):
	def test_appointment_company_a(self):
		self.assertEqual(child_company("A"), "A")
		self.assertEqual(appointment_company("A", "B", False), "A")
		self.assertEqual(appointment_company(" A ", None, True), "A")

	def test_appointment_company_b(self):
		self.assertEqual(child_company("B"), "B")
		self.assertEqual(appointment_company("B", "A", True), "B")
		self.assertEqual(child_company(" B "), "B")

	def test_user_default_a_while_the_appointment_is_b(self):
		self.assertEqual(appointment_company("B", "A", True), "B")
		self.assertEqual(appointment_company("B", "A", False), "B")
		self.assertEqual(child_company("B"), "B")
		self.assertIsNone(child_company(""))
		self.assertEqual(appointment_company("", "A", True), "A")
		self.assertIsNone(appointment_company("   ", "A", False))

	def test_controllers_keep_the_appointment_company(self):
		appointment = APPOINTMENT.read_text(encoding="utf-8")
		setter = _method(appointment, "_set_appointment_company")
		self.assertIn("appointment_company", setter)
		self.assertLess(setter.index("is_new"), setter.index("get_user_default"))
		estimate = _method(appointment, "create_repair_estimate")
		order = _method(appointment, "create_repair_order")
		self.assertIn("child_company", estimate)
		self.assertIn("child_company", order)
		self.assertNotIn("get_user_default", estimate)
		self.assertNotIn("get_user_default", order)
		for path in (ESTIMATE, ORDER):
			defaults = _method(path.read_text(encoding="utf-8"), "set_financial_defaults")
			self.assertLess(defaults.index("service_appointment"), defaults.index("get_user_default"))
		rules = RULES.read_text(encoding="utf-8")
		for banned in ("import frappe", "session.user", "ownership", "vehicle_unit", "sys.modules"):
			self.assertNotIn(banned, rules)
		self.assertNotIn("appointment_company_rules", HOOKS.read_text(encoding="utf-8"))

	def test_company_field_does_not_require_vehicle_ownership(self):
		meta = json.loads(APPOINTMENT_JSON.read_text(encoding="utf-8"))
		field = next(row for row in meta["fields"] if row["fieldname"] == "company")
		self.assertEqual(field["fieldtype"], "Link")
		self.assertEqual(field["options"], "Company")
		self.assertNotIn("reqd", field)
		self.assertNotIn("default", field)
		self.assertNotIn("fetch_from", field)
		self.assertIn("company", meta["field_order"])

	def test_adr_073_records_the_appointment_company(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-073", text)
			self.assertIn("AUTODS-007 through AUTODS-009", text)


def _method(source, name):
	tree = ast.parse(source)
	for node in ast.walk(tree):
		if isinstance(node, ast.FunctionDef) and node.name == name:
			segment = ast.get_source_segment(source, node)
			if segment:
				return segment
	raise AssertionError(name)


if __name__ == "__main__":
	unittest.main()
