# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Lead retirement mapping. These checks do not need a site."""

import json
import unittest
from pathlib import Path

from autods.crm.vehicle_lead_retirement import (
	lead_status_from_stage,
	lead_values_from_vehicle_lead,
	linked_crm_lead_name,
	linked_lead_name,
)

APP = Path(__file__).resolve().parents[1]


class TestVehicleLeadRetirement(unittest.TestCase):
	def test_maps_list_columns_onto_lead(self):
		values = lead_values_from_vehicle_lead(
			{
				"lead_name": "Mark Cruz",
				"phone": "09181234567",
				"stage": "Contacted",
				"customer": "",
				"source": "Walk-in",
			}
		)
		self.assertEqual(values["doctype"], "Lead")
		self.assertEqual(values["lead_name"], "Mark Cruz")
		self.assertEqual(values["first_name"], "Mark")
		self.assertEqual(values["mobile_no"], "09181234567")
		self.assertEqual(values["status"], "Open")
		self.assertEqual(values["source"], "Walk-in")
		self.assertNotIn("customer", values)

	def test_new_stage_stays_lead(self):
		self.assertEqual(lead_status_from_stage("New"), "Lead")
		self.assertEqual(lead_status_from_stage(""), "Lead")

	def test_row_without_a_name_is_skipped(self):
		self.assertIsNone(lead_values_from_vehicle_lead({"phone": "09170000000"}))

	def test_reads_linked_lead_and_crm_lead(self):
		row = {"lead": "LEAD-0001", "crm_lead": "CRM-LEAD-2026-00001"}
		self.assertEqual(linked_lead_name(row), "LEAD-0001")
		self.assertEqual(linked_crm_lead_name(row), "CRM-LEAD-2026-00001")

	def test_app_has_no_vehicle_lead_doctype(self):
		matches = list(APP.glob("**/doctype/vehicle_lead"))
		self.assertEqual(matches, [])

	def test_vehicle_sales_desk_opens_lead_and_not_vehicle_lead(self):
		sidebar = json.loads((APP / "vehicle_sales/sidebar/vehicle_sales/vehicle_sales.json").read_text())
		workspace_sidebar = json.loads(
			(APP / "vehicle_sales/workspace_sidebar/vehicle_sales.json").read_text()
		)
		workspace = json.loads((APP / "vehicle_sales/workspace/vehicle_sales/vehicle_sales.json").read_text())
		for page in (sidebar, workspace_sidebar):
			links = [item.get("link_to") for item in page["items"]]
			self.assertIn("Lead", links)
			self.assertNotIn("Vehicle Lead", links)
		selling = [row.get("link_to") for row in workspace["links"]]
		self.assertIn("Lead", selling)
		self.assertNotIn("Vehicle Lead", selling)
		lead_js = (APP / "public/js/lead.js").read_text()
		self.assertIn("make_from_lead", lead_js)
		self.assertIn("Vehicle Sales Quote", lead_js)

	def test_decision_logs_keep_develop_adrs_and_record_lead_as_adr_160(self):
		repo = APP.parent
		for relative in ("docs/autods/DECISION_LOG.md", "docs/project/DECISION_LOG.md"):
			text = (repo / relative).read_text()
			self.assertIn("## ADR-135 — Repair Estimate Repair Order company", text)
			self.assertIn("## ADR-159 — Warranty coverage and reimbursement", text)
			self.assertIn("## ADR-160 — Lead replaces Vehicle Lead", text)
			self.assertNotIn("## ADR-159 — Lead replaces Vehicle Lead", text)
			self.assertLess(text.index("## ADR-156"), text.index("## ADR-160"))


if __name__ == "__main__":
	unittest.main()
