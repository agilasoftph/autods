# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Spareparts and Vehicle Sales open filtered Principal lists.

ADR-158. This file reads the desk JSON, the list scripts, and the decision
logs. It does not import Frappe.
"""

import json
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parent
REPO = APP.parent

SPAREPARTS_ORDER = '[["Principal Order", "order_kind", "=", "Parts"]]'
SPAREPARTS_CATALOG = '[["Principal Catalog Row", "kind", "=", "Item"]]'
SALES_CATALOG = '[["Principal Catalog Row", "kind", "in", ["Make", "Model", "Variant"]]]'

DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _load(path):
	return json.loads(path.read_text(encoding="utf-8"))


def _link(rows, label):
	return next(row for row in rows if row.get("label") == label and row.get("type") == "Link")


class TestPrincipalDeskFilters(unittest.TestCase):
	def test_spareparts_opens_parts_orders_and_item_catalog_rows(self):
		sidebar = _load(APP / "spareparts/sidebar/spareparts/spareparts.json")
		order = _link(sidebar["items"], "Principal Order")
		catalog = _link(sidebar["items"], "Principal Catalog Row")
		self.assertEqual(order["link_to"], "Principal Order")
		self.assertEqual(catalog["link_to"], "Principal Catalog Row")
		self.assertEqual(order["filters"], SPAREPARTS_ORDER)
		self.assertEqual(catalog["filters"], SPAREPARTS_CATALOG)

		workspace_sidebar = _load(APP / "spareparts/workspace_sidebar/spareparts.json")
		order = _link(workspace_sidebar["items"], "Principal Order")
		catalog = _link(workspace_sidebar["items"], "Principal Catalog Row")
		self.assertEqual(order["link_to"], "Principal Order")
		self.assertEqual(catalog["link_to"], "Principal Catalog Row")
		self.assertEqual(order["filters"], SPAREPARTS_ORDER)
		self.assertEqual(catalog["filters"], SPAREPARTS_CATALOG)

		workspace = _load(APP / "spareparts/workspace/spareparts/spareparts.json")
		order = _link(workspace["links"], "Principal Order")
		catalog = _link(workspace["links"], "Principal Catalog Row")
		self.assertEqual(order["link_to"], "Principal Order")
		self.assertEqual(catalog["link_to"], "Principal Catalog Row")

		order_list = (APP / "principal_management/doctype/principal_order/principal_order_list.js").read_text(
			encoding="utf-8"
		)
		catalog_list = (
			APP / "principal_management/doctype/principal_catalog_row/principal_catalog_row_list.js"
		).read_text(encoding="utf-8")
		self.assertIn('["Principal Order", "order_kind", "=", "Parts"]', order_list)
		self.assertIn('autods_principal_desk() !== "Spareparts"', order_list)
		self.assertIn('["Principal Catalog Row", "kind", "=", "Item"]', catalog_list)
		self.assertIn('desk === "Spareparts"', catalog_list)
		self.assertNotIn("Parts Principal Order", order_list)
		self.assertNotIn("frappe.", order_list.split("frappe.listview_settings", 1)[0])

	def test_vehicle_sales_opens_make_model_and_variant_catalog_rows(self):
		sidebar = _load(APP / "vehicle_sales/sidebar/vehicle_sales/vehicle_sales.json")
		catalog = _link(sidebar["items"], "Principal Catalog Row")
		self.assertEqual(catalog["link_to"], "Principal Catalog Row")
		self.assertEqual(catalog["filters"], SALES_CATALOG)

		workspace_sidebar = _load(APP / "vehicle_sales/workspace_sidebar/vehicle_sales.json")
		catalog = _link(workspace_sidebar["items"], "Principal Catalog Row")
		self.assertEqual(catalog["link_to"], "Principal Catalog Row")
		self.assertEqual(catalog["filters"], SALES_CATALOG)

		workspace = _load(APP / "vehicle_sales/workspace/vehicle_sales/vehicle_sales.json")
		catalog = _link(workspace["links"], "Principal Catalog Row")
		self.assertEqual(catalog["link_to"], "Principal Catalog Row")
		labels = [row.get("label") for row in workspace["links"]]
		self.assertIn("Principal Target", labels)
		self.assertIn("Principal Catalog Row", labels)

		catalog_list = (
			APP / "principal_management/doctype/principal_catalog_row/principal_catalog_row_list.js"
		).read_text(encoding="utf-8")
		self.assertIn('["Principal Catalog Row", "kind", "in", ["Make", "Model", "Variant"]]', catalog_list)
		self.assertIn('desk === "Vehicle Sales"', catalog_list)

	def test_principal_management_lists_stay_unfiltered(self):
		sidebar = _load(APP / "principal_management/sidebar/principal_management/principal_management.json")
		order = _link(sidebar["items"], "Principal Order")
		catalog = _link(sidebar["items"], "Principal Catalog Row")
		self.assertFalse(order.get("filters"))
		self.assertFalse(catalog.get("filters"))
		workspace = _load(
			APP / "principal_management/workspace/principal_management/principal_management.json"
		)
		for row in workspace["shortcuts"]:
			if row["link_to"] in ("Principal Order", "Principal Catalog Row"):
				self.assertEqual(row["stats_filter"], "[]")

	def test_doctype_names_dock_and_hooks_stay(self):
		order = _load(APP / "principal_management/doctype/principal_order/principal_order.json")
		catalog = _load(APP / "principal_management/doctype/principal_catalog_row/principal_catalog_row.json")
		self.assertEqual(order["name"], "Principal Order")
		self.assertEqual(catalog["name"], "Principal Catalog Row")
		self.assertFalse((APP / "principal_management/doctype/parts_principal_order").exists())
		dock = _load(APP / "dock/autods/autods.json")
		self.assertEqual(
			[row["title"] for row in dock["items"]],
			["Vehicle Sales", "Service", "Spareparts", "Sales and Pricing"],
		)
		hooks = (APP / "hooks.py").read_text(encoding="utf-8")
		self.assertNotIn("principal_order_list", hooks)
		self.assertNotIn("principal_catalog_row_list", hooks)

	def test_adr_158_is_in_both_logs_and_keeps_earlier_rows(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-114 — Principal Management connection", text)
			self.assertIn("## ADR-141 — Service Appointment Vehicle Unit company", text)
			self.assertIn("## ADR-153 — Service Appointment Repair Estimate company", text)
			self.assertIn("## ADR-154 — Trade In customer", text)
			self.assertIn("## ADR-155 — Registration and financing cover", text)
			self.assertIn("## ADR-156 — Principal app dealer connection", text)
			self.assertIn("## ADR-159 — Warranty coverage and reimbursement", text)
			self.assertIn("## ADR-160 — Lead replaces Vehicle Lead", text)
			self.assertIn("## ADR-161 — Workshop parts demand uses Material Request", text)
			self.assertIn("## ADR-157 — Trade In journal entry", text)
			self.assertIn("## ADR-158 — Filtered Principal desk links", text)
			self.assertLess(text.index("## ADR-141"), text.index("## ADR-154"))
			self.assertLess(text.index("## ADR-154"), text.index("## ADR-155"))
			self.assertLess(text.index("## ADR-155"), text.index("## ADR-159"))
			self.assertLess(text.index("## ADR-159"), text.index("## ADR-156"))
			self.assertLess(text.index("## ADR-156"), text.index("## ADR-160"))
			self.assertLess(text.index("## ADR-160"), text.index("## ADR-161"))
			self.assertLess(text.index("## ADR-161"), text.index("## ADR-157"))
			self.assertLess(text.index("## ADR-157"), text.index("## ADR-158"))
			self.assertNotIn("## ADR-159 — Filtered Principal desk links", text)
			self.assertIn("order_kind", text)
			self.assertIn("Make, Model, and Variant", text)
			self.assertNotIn("## ADR-151 — Filtered Principal desk links", text)
			self.assertNotIn("## ADR-154 — Filtered Principal desk links", text)
			self.assertNotIn("## ADR-155 — Filtered Principal desk links", text)
			self.assertNotIn("## ADR-156 — Filtered Principal desk links", text)
			self.assertNotIn("## ADR-157 — Filtered Principal desk links", text)


if __name__ == "__main__":
	unittest.main()
