# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate dashboard reflow. Issue 248.

The desk form is narrower than the browser window. The dashboard and the
form tab strip must shrink with that form so tabs and Service History stay
visible. This file reads the dashboard script. It does not import Frappe.
"""

import unittest
from pathlib import Path

DASHBOARD = Path(__file__).resolve().parents[1] / "public" / "js" / "repair_service_dashboard.js"


class TestRepairEstimateDashboardReflow(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		cls.source = DASHBOARD.read_text(encoding="utf-8")

	def test_dashboard_root_shrinks_with_the_form(self):
		self.assertIn("max-width: min(1100px, 100%);", self.source)
		self.assertIn("container-type: inline-size;", self.source)
		self.assertIn("container-name: autods-sa;", self.source)
		self.assertNotIn("width: min(220px, 38vw);", self.source)

	def test_service_history_reflows_from_dashboard_width(self):
		self.assertIn("@container autods-sa (max-width: 720px)", self.source)
		self.assertIn("@container autods-sa (max-width: 900px)", self.source)
		self.assertIn("@container autods-sa (max-width: 520px)", self.source)
		self.assertIn("flex: 1 1 240px;", self.source)

	def test_form_tabs_wrap_on_service_dashboard_forms(self):
		self.assertIn("autods-service-dash-form", self.source)
		self.assertIn("flex-wrap: wrap !important;", self.source)
		self.assertIn("ensure_service_dash_form_reflow", self.source)


if __name__ == "__main__":
	unittest.main()
