# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Appointment amend follows ADR-127.

This file reads the DocType JSON, the controller, and the desk page, and it
imports ``service_appointment_amend_rules``, which does not import Frappe.
"""

import ast
import json
import unittest
from pathlib import Path

from autods.service.service_appointment_amend_rules import (
	amended_draft_cancellation_reason,
	amended_draft_status,
)

SERVICE = Path(__file__).resolve().parent
REPO = SERVICE.parents[1]
RULES = SERVICE / "service_appointment_amend_rules.py"
APPOINTMENT = SERVICE / "doctype" / "service_appointment" / "service_appointment.py"
APPOINTMENT_JSON = SERVICE / "doctype" / "service_appointment" / "service_appointment.json"
DOCS = SERVICE.parent / "www" / "autods-docs" / "service-appointment.md"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _field(meta, name):
	return next(row for row in meta["fields"] if row["fieldname"] == name)


def _method(source, name):
	tree = ast.parse(source)
	for node in ast.walk(tree):
		if isinstance(node, ast.FunctionDef) and node.name == name:
			segment = ast.get_source_segment(source, node)
			if segment:
				return segment
	raise AssertionError(name)


class TestServiceAppointmentAmend(unittest.TestCase):
	def test_cancelled_amended_draft_becomes_scheduled(self):
		self.assertEqual(amended_draft_status(0, "SA-000000005", "Cancelled"), "Scheduled")
		self.assertEqual(amended_draft_status(0, "SA-000000005", ""), "Scheduled")
		self.assertEqual(amended_draft_status(0, "SA-000000005", None), "Scheduled")

	def test_other_drafts_keep_status(self):
		self.assertEqual(amended_draft_status(0, "", "Cancelled"), "Cancelled")
		self.assertEqual(amended_draft_status(0, "SA-000000005", "Confirmed"), "Confirmed")
		self.assertEqual(amended_draft_status(1, "SA-000000005", "Cancelled"), "Cancelled")
		self.assertEqual(amended_draft_status("0", "SA-000000005", "Cancelled"), "Cancelled")

	def test_new_amendment_clears_cancellation_reason(self):
		self.assertEqual(
			amended_draft_cancellation_reason(True, "SA-000000005", "Customer rescheduled"),
			"",
		)
		self.assertEqual(
			amended_draft_cancellation_reason(False, "SA-000000005", "Customer rescheduled"),
			"Customer rescheduled",
		)
		self.assertEqual(amended_draft_cancellation_reason(True, "", "Kept"), "Kept")

	def test_doctype_has_amended_from_and_does_not_copy_cancel_state(self):
		meta = json.loads(APPOINTMENT_JSON.read_text(encoding="utf-8"))
		self.assertEqual(meta["is_submittable"], 1)
		self.assertIn("amended_from", meta["field_order"])
		amended = _field(meta, "amended_from")
		self.assertEqual(amended["fieldtype"], "Link")
		self.assertEqual(amended["options"], "Service Appointment")
		self.assertEqual(amended["read_only"], 1)
		self.assertEqual(amended["no_copy"], 1)
		self.assertEqual(_field(meta, "status")["no_copy"], 1)
		self.assertEqual(_field(meta, "status")["default"], "Scheduled")
		self.assertEqual(_field(meta, "cancellation_reason")["no_copy"], 1)
		self.assertEqual(_field(meta, "repair_estimate")["no_copy"], 1)
		self.assertEqual(_field(meta, "repair_order")["no_copy"], 1)

	def test_controller_resets_an_amended_draft(self):
		source = APPOINTMENT.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		reset = _method(source, "_reset_amended_draft")
		self.assertIn("_reset_amended_draft", validate)
		self.assertIn("amended_draft_status", reset)
		self.assertIn("amended_draft_cancellation_reason", reset)
		rules = RULES.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)

	def test_desk_page_and_adr_127_record_amend(self):
		docs = DOCS.read_text(encoding="utf-8")
		self.assertIn("Amended From is read only.", docs)
		self.assertIn("It names [Service Appointment](/autods-docs/service-appointment).", docs)
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-127 — Service Appointment amend", text)
			self.assertLess(text.index("## ADR-126"), text.index("## ADR-127"))


if __name__ == "__main__":
	unittest.main()
