# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate dashboard concern list stays short and scrollable."""

import unittest
from pathlib import Path

DASHBOARD = Path(__file__).resolve().parents[1] / "public" / "js" / "repair_service_dashboard.js"


class TestRepairEstimateDashboardConcerns(unittest.TestCase):
	def test_dashboard_shows_six_concerns_and_scrolls_the_rest(self):
		dashboard = DASHBOARD.read_text(encoding="utf-8")
		self.assertIn("const CONCERN_LIST_VISIBLE_COUNT = 6;", dashboard)
		self.assertIn("concerns.length > CONCERN_LIST_VISIBLE_COUNT", dashboard)
		self.assertIn("autods-sa-cc-stack--scroll", dashboard)
		self.assertIn("size_concern_stack_scroll($root.get(0));", dashboard)
		self.assertIn("overflow-y: auto;", dashboard)
		self.assertIn("overscroll-behavior: contain;", dashboard)
		self.assertIn(
			".autods-sa-cc-stack--scroll > .autods-sa-cc-card",
			dashboard,
		)
		self.assertIn("flex-shrink: 0;", dashboard)


if __name__ == "__main__":
	unittest.main()
