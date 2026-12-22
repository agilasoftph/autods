# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Appointment cancel asks for a reason. ADR-128.

This file reads controller source, the DocType JSON, and the form script,
and it imports ``service_appointment_cancel_rules``, which does not import
Frappe.
"""

import ast
import json
import unittest
from pathlib import Path

from autods.service.service_appointment_cancel_rules import (
	ServiceAppointmentCancelError,
	cleaned_cancellation_reason,
	show_cancellation_reason,
)

SERVICE = Path(__file__).resolve().parent
REPO = SERVICE.parents[1]
RULES = SERVICE / "service_appointment_cancel_rules.py"
APPOINTMENT = SERVICE / "doctype" / "service_appointment" / "service_appointment.py"
APPOINTMENT_JS = SERVICE / "doctype" / "service_appointment" / "service_appointment.js"
APPOINTMENT_JSON = SERVICE / "doctype" / "service_appointment" / "service_appointment.json"
DASHBOARD = SERVICE.parent / "public" / "js" / "repair_service_dashboard.js"
DOCS = SERVICE.parent / "www" / "autods-docs" / "service-appointment.md"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


class TestServiceAppointmentCancel(unittest.TestCase):
	def test_blank_reason_is_rejected(self):
		for value in (None, "", "   ", 1):
			with self.assertRaises(ServiceAppointmentCancelError):
				cleaned_cancellation_reason(value)

	def test_reason_is_trimmed(self):
		self.assertEqual(
			cleaned_cancellation_reason("  Customer rescheduled  "),
			"Customer rescheduled",
		)

	def test_reason_shows_only_after_cancel(self):
		self.assertFalse(show_cancellation_reason(0))
		self.assertFalse(show_cancellation_reason(1))
		self.assertTrue(show_cancellation_reason(2))
		self.assertFalse(show_cancellation_reason("2"))

	def test_controller_requires_and_stores_the_reason(self):
		source = APPOINTMENT.read_text(encoding="utf-8")
		before_cancel = _method(source, "before_cancel")
		setter = _method(source, "set_cancellation_reason")
		on_cancel = _method(source, "on_cancel")
		self.assertIn("cleaned_cancellation_reason", before_cancel)
		self.assertIn("cleaned_cancellation_reason", setter)
		self.assertIn("check_permission", setter)
		self.assertIn('db_set("cancellation_reason"', setter)
		self.assertIn('db_set("status", "Cancelled")', on_cancel)
		rules = RULES.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)

	def test_form_hides_the_reason_until_cancel(self):
		meta = json.loads(APPOINTMENT_JSON.read_text(encoding="utf-8"))
		field = next(row for row in meta["fields"] if row["fieldname"] == "cancellation_reason")
		self.assertEqual(field["depends_on"], "eval:doc.docstatus==2")
		self.assertEqual(field["read_only"], 1)
		self.assertNotIn("reqd", field)
		script = APPOINTMENT_JS.read_text(encoding="utf-8")
		self.assertIn("before_cancel", script)
		self.assertIn("frappe.prompt", script)
		self.assertIn("set_cancellation_reason", script)
		self.assertIn("docstatus === 2", script)

	def test_dashboard_and_docs_keep_the_cancelled_reason(self):
		dashboard = DASHBOARD.read_text(encoding="utf-8")
		self.assertIn('=== "Cancelled"', dashboard)
		self.assertIn("sa.cancellation_reason", dashboard)
		docs = DOCS.read_text(encoding="utf-8")
		self.assertIn("Cancel asks for the reason.", docs)

	def test_adr_128_records_the_cancel_reason(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-128 — Service Appointment cancel reason", text)
			self.assertLess(text.index("## ADR-127"), text.index("## ADR-128"))
			self.assertIn("## ADR-125 — Repair Order estimate unit", text)
			self.assertIn("## ADR-117 — Principal app API and webhook", text)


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
