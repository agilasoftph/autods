# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order status follows ADR-016. The estimate list stays on the estimate.

This file reads JSON and report sources. It does not import Frappe, so a bench
that has already loaded Frappe is left alone.
"""

import json
import unittest
from pathlib import Path


SERVICE = Path(__file__).resolve().parent
RO_OPTIONS = "Draft\nSubmitted\nCompleted\nCancelled"
ESTIMATE_OPTIONS = "Draft\nSubmitted\nApproved\nRejected\nConverted to RO"
OPEN_FILTER = '["", "Draft", "Submitted"]'
FULL_FILTER = '["", "Draft", "Submitted", "Completed", "Cancelled"]'


def _status_field(path):
	meta = json.loads(path.read_text(encoding="utf-8"))
	return next(field for field in meta["fields"] if field["fieldname"] == "status")


class TestRepairOrderStatusList(unittest.TestCase):
	def test_form_options_are_draft_submitted_completed_cancelled(self):
		status = _status_field(SERVICE / "doctype" / "repair_order" / "repair_order.json")
		self.assertEqual(status["options"], RO_OPTIONS)
		self.assertEqual(status.get("default"), "Draft")

	def test_estimate_keeps_approved_rejected_and_converted(self):
		status = _status_field(SERVICE / "doctype" / "repair_estimate" / "repair_estimate.json")
		self.assertEqual(status["options"], ESTIMATE_OPTIONS)

	def test_new_orders_are_still_created_as_draft(self):
		estimate = (SERVICE / "doctype" / "repair_estimate" / "repair_estimate.py").read_text(
			encoding="utf-8"
		)
		appointment = (
			SERVICE / "doctype" / "service_appointment" / "service_appointment.py"
		).read_text(encoding="utf-8")
		self.assertIn('ro.status = "Draft"', estimate)
		self.assertIn('ro.status = "Draft"', appointment)

	def test_open_repair_orders_keeps_docstatus_and_excludes_closed_words(self):
		source = (SERVICE / "report" / "open_repair_orders" / "open_repair_orders.py").read_text(
			encoding="utf-8"
		)
		self.assertIn("r.docstatus in (0, 1)", source)
		self.assertIn("r.status not in ('Completed', 'Cancelled')", source)

	def test_open_repair_orders_filter_is_blank_draft_and_submitted(self):
		source = (SERVICE / "report" / "open_repair_orders" / "open_repair_orders.js").read_text(
			encoding="utf-8"
		)
		self.assertIn(OPEN_FILTER, source)
		self.assertNotIn("In Progress", source)
		self.assertNotIn("Paint", source)

	def test_other_repair_order_reports_offer_only_the_form_list(self):
		reports = (
			"repair_order_summary/repair_order_summary.js",
			"repair_orders_by_status/repair_orders_by_status.js",
			"service_revenue_analysis/service_revenue_analysis.js",
		)
		for name in reports:
			source = (SERVICE / "report" / name).read_text(encoding="utf-8")
			with self.subTest(report=name):
				self.assertIn(FULL_FILTER, source)
				self.assertNotIn("In Progress", source)
				self.assertNotIn("Paint", source)
