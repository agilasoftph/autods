# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""One Repair Order per Service Appointment. ADR-135.

This file reads controller source, the DocType JSON, and the form script,
and it imports ``appointment_repair_order_rules``, which does not import
Frappe.
"""

import ast
import json
import unittest
from pathlib import Path

from autods.service.appointment_repair_order_rules import existing_appointment_repair_order

SERVICE = Path(__file__).resolve().parent
REPO = SERVICE.parents[1]
RULES = SERVICE / "appointment_repair_order_rules.py"
APPOINTMENT = SERVICE / "doctype" / "service_appointment" / "service_appointment.py"
APPOINTMENT_JS = SERVICE / "doctype" / "service_appointment" / "service_appointment.js"
APPOINTMENT_JSON = SERVICE / "doctype" / "service_appointment" / "service_appointment.json"
ESTIMATE = SERVICE / "doctype" / "repair_estimate" / "repair_estimate.py"
HOOKS = SERVICE.parent / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _method(source, name, class_name=None):
	tree = ast.parse(source)
	nodes = tree.body
	if class_name:
		nodes = []
		for node in tree.body:
			if isinstance(node, ast.ClassDef) and node.name == class_name:
				nodes = node.body
				break
	for node in nodes:
		if isinstance(node, ast.FunctionDef) and node.name == name:
			segment = ast.get_source_segment(source, node)
			if segment:
				return segment
	raise AssertionError(name)


class TestAppointmentRepairOrderRules(unittest.TestCase):
	def test_blank_appointment_has_no_order(self):
		self.assertIsNone(existing_appointment_repair_order(None, None, []))
		self.assertIsNone(existing_appointment_repair_order("", "  ", [None, ""]))

	def test_appointment_link_wins(self):
		self.assertEqual(
			existing_appointment_repair_order(" RO-1 ", "RO-2", ["RO-3"]),
			"RO-1",
		)

	def test_estimate_order_is_used_when_appointment_link_is_blank(self):
		self.assertEqual(
			existing_appointment_repair_order("", "RO-217", []),
			"RO-217",
		)

	def test_order_that_names_the_appointment_is_used(self):
		self.assertEqual(
			existing_appointment_repair_order(None, None, ["", "RO-218"]),
			"RO-218",
		)

	def test_rules_module_does_not_import_frappe(self):
		source = RULES.read_text(encoding="utf-8")
		tree = ast.parse(source)
		for node in ast.walk(tree):
			if isinstance(node, ast.Import):
				names = [alias.name.split(".")[0] for alias in node.names]
			elif isinstance(node, ast.ImportFrom):
				names = [(node.module or "").split(".")[0]]
			else:
				continue
			self.assertNotIn("frappe", names)
		for banned in ("set_value", "get_user_default", "insert(", "commit("):
			self.assertNotIn(banned, source)


class TestAppointmentRepairOrderControllers(unittest.TestCase):
	def test_appointment_refuses_an_order_the_estimate_already_created(self):
		source = APPOINTMENT.read_text(encoding="utf-8")
		create = _method(source, "create_repair_order", "ServiceAppointment")
		lookup = _method(source, "_existing_repair_order", "ServiceAppointment")
		self.assertIn("_existing_repair_order", create)
		self.assertIn("Repair Order already linked", create)
		self.assertIn('db_set("repair_order"', create)
		self.assertLess(create.index("_existing_repair_order"), create.index("frappe.new_doc"))
		self.assertIn("existing_appointment_repair_order", lookup)
		self.assertIn("repair_estimate", lookup)
		self.assertIn("service_appointment", lookup)
		self.assertNotIn("get_user_default", create)
		self.assertNotIn("appointment_repair_order_rules", HOOKS.read_text(encoding="utf-8"))

	def test_estimate_writes_the_order_onto_the_appointment(self):
		source = ESTIMATE.read_text(encoding="utf-8")
		create = _method(source, "create_repair_order", "RepairEstimate")
		lookup = _method(source, "_existing_appointment_repair_order", "RepairEstimate")
		link = _method(source, "_link_appointment_repair_order", "RepairEstimate")
		self.assertIn("_existing_appointment_repair_order", create)
		self.assertIn("_link_appointment_repair_order", create)
		self.assertLess(create.index("_existing_appointment_repair_order"), create.index("ro.insert"))
		self.assertLess(create.index("ro.insert"), create.index("_link_appointment_repair_order"))
		self.assertIn("existing_appointment_repair_order", lookup)
		self.assertIn("set_value", link)
		self.assertIn("repair_order", link)

	def test_form_hides_create_when_an_order_already_exists(self):
		meta = json.loads(APPOINTMENT_JSON.read_text(encoding="utf-8"))
		field = next(row for row in meta["fields"] if row["fieldname"] == "repair_order")
		self.assertEqual(field["read_only"], 1)
		script = APPOINTMENT_JS.read_text(encoding="utf-8")
		self.assertIn("autods_offer_repair_order", script)
		self.assertIn("Repair Estimate", script)
		self.assertIn("service_appointment", script)
		self.assertIn("Open Repair Order", script)
		self.assertNotIn("if (allowed && !frm.doc.repair_order) {\n\t\t\tfrm.add_custom_button(__('Create Repair Order')", script)

	def test_adr_135_records_one_order_per_appointment(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-134"), text.index("## ADR-135"))
			self.assertIn("## ADR-135 — One Repair Order per Service Appointment", text)
			self.assertIn("A second Repair Order from the same appointment is refused", text)
			self.assertIn("writes that Repair Order onto the appointment", text)


if __name__ == "__main__":
	unittest.main()
