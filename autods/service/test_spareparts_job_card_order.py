# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Spareparts Request is removed. Workshop parts demand stays on Material Request.

ADR-134, ADR-146, and ADR-147 stay in the decision log as the earlier Spareparts Request rules.
ADR-161 records the removal.
"""

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
APP = REPO / "autods"
PATCHES = APP / "patches.txt"
PATCH = APP / "patches" / "post_model_sync" / "remove_spareparts_request_doctype.py"
JOB_CARD = APP / "service" / "doctype" / "job_card" / "job_card.py"
JOB_CARD_JSON = APP / "service" / "doctype" / "job_card" / "job_card.json"
REPAIR_ORDER_JSON = APP / "service" / "doctype" / "repair_order" / "repair_order.json"
SERVICE_WORKSPACE = APP / "service" / "workspace" / "service" / "service.json"
SERVICE_SIDEBAR = APP / "service" / "workspace_sidebar" / "service.json"
HOOKS_PY = APP / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)
REMOVED = (
	APP / "service" / "doctype" / "spareparts_request",
	APP / "service" / "doctype" / "spareparts_request_item",
	APP / "service" / "spareparts_job_card_order_rules.py",
	APP / "service" / "spareparts_job_card_company_rules.py",
	APP / "service" / "spareparts_repair_order_company_rules.py",
	APP / "service" / "test_spareparts_job_card_company.py",
	APP / "service" / "test_spareparts_repair_order_company.py",
)


class TestSparepartsRequestRemoved(unittest.TestCase):
	def test_spareparts_request_doctypes_are_gone(self):
		for path in REMOVED:
			self.assertFalse(path.exists(), path)

	def test_job_card_still_creates_a_material_request(self):
		source = JOB_CARD.read_text(encoding="utf-8")
		self.assertIn("def create_material_request(", source)
		self.assertIn("def _create_material_request_from_repair_order(", source)
		self.assertTrue((APP / "service" / "doctype" / "job_card_spareparts_request").is_dir())

	def test_service_navigation_uses_material_request(self):
		workspace = SERVICE_WORKSPACE.read_text(encoding="utf-8")
		sidebar = SERVICE_SIDEBAR.read_text(encoding="utf-8")
		self.assertIn("Material Request", workspace)
		self.assertIn("Material Request", sidebar)
		self.assertNotIn('"Spareparts Request"', workspace)
		self.assertNotIn('"Spareparts Request"', sidebar)
		self.assertNotIn('"link_doctype": "Spareparts Request"', JOB_CARD_JSON.read_text(encoding="utf-8"))
		self.assertNotIn(
			'"link_doctype": "Spareparts Request"', REPAIR_ORDER_JSON.read_text(encoding="utf-8")
		)
		self.assertIn("Job Card Spareparts Request", JOB_CARD_JSON.read_text(encoding="utf-8"))
		self.assertNotIn("spareparts_request", HOOKS_PY.read_text(encoding="utf-8"))

	def test_migrate_removes_the_doctype_after_copying_open_requests(self):
		patches = PATCHES.read_text(encoding="utf-8")
		self.assertIn("autods.patches.post_model_sync.remove_spareparts_request_doctype", patches)
		source = PATCH.read_text(encoding="utf-8")
		self.assertIn("Material Issue", source)
		self.assertIn("ignore_permissions=True", source)
		self.assertNotIn("material_request.submit", source)
		self.assertIn('frappe.delete_doc("DocType", name, force=True, ignore_on_trash=True)', source)
		self.assertLess(
			source.index("_copy_open_requests_to_material_request"), source.index("frappe.delete_doc")
		)

	def test_adr_161_follows_lead_replacing_vehicle_lead(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-110"), text.index("## ADR-111"))
			self.assertLess(text.index("## ADR-133"), text.index("## ADR-134"))
			self.assertLess(text.index("## ADR-134"), text.index("## ADR-135"))
			self.assertLess(text.index("## ADR-160"), text.index("## ADR-161"))
			self.assertIn("## ADR-134 — Spareparts Request Job Card Repair Order", text)
			self.assertIn("## ADR-135 — Repair Estimate Repair Order company", text)
			self.assertIn("## ADR-146 — Spareparts Request Job Card company", text)
			self.assertIn("## ADR-147 — Spareparts Request Repair Order company", text)
			self.assertIn("## ADR-160 — Lead replaces Vehicle Lead", text)
			self.assertIn("## ADR-161 — Workshop parts demand uses Material Request", text)
			self.assertIn("ADR-160 is Lead replaces Vehicle Lead on develop", text)
			self.assertIn("Issue 110 asked to delete Spareparts Request", text)
			self.assertIn("Job Card Spareparts Request stays", text)
			self.assertIn("does not issue stock", text)


if __name__ == "__main__":
	unittest.main()
