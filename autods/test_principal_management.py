# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal Management is the desk module for the existing principal records.

ADR-060. Vehicle Make and Principal Target stay in Vehicle Sales. ADR-110
adds Principal Settings. Brand is the desk icon name. This file does not
import Frappe.
"""

import json
import unittest
from pathlib import Path

from autods.principal_management.principal_settings_rules import (
	DEFAULT_DESK_ICON_NAME,
	PrincipalSettingsError,
	desk_icon_name,
	evaluate_brand,
)

APP = Path(__file__).resolve().parent
MODULES = [
	"AutoDS",
	"Vehicle Sales",
	"Service",
	"Spareparts",
	"Sales and Pricing",
	"Principal Management",
]
DOCKED = (
	"Vehicle Sales",
	"Service",
	"Spareparts",
	"Sales and Pricing",
)
LINKED = ("Vehicle Make", "Principal Target")
SETTINGS = "Principal Settings"


def _load(path):
	return json.loads(path.read_text(encoding="utf-8"))


def _rows(blocks):
	width = 0
	row = []
	for block in blocks:
		col = block["data"]["col"]
		if width and width + col > 12:
			yield row
			row = []
			width = 0
		row.append(block)
		width += col
		if width == 12:
			yield row
			row = []
			width = 0
	if row:
		yield row


class TestPrincipalManagement(unittest.TestCase):
	def test_module_is_registered_without_a_dock_button(self):
		modules = [
			line.strip()
			for line in (APP / "modules.txt").read_text(encoding="utf-8").splitlines()
			if line.strip()
		]
		self.assertEqual(modules, MODULES)
		dock = _load(APP / "dock/autods/autods.json")
		titles = [row["title"] for row in dock["items"]]
		self.assertEqual(titles, list(DOCKED))
		self.assertNotIn("Principal Management", titles)
		hooks = (APP / "hooks.py").read_text(encoding="utf-8")
		self.assertNotIn("Principal Management", hooks)
		self.assertIn("autods.principal_management.desk_icon.apply_desk_icon_name", hooks)

	def test_desk_icon_opens_the_sidebar(self):
		icon = _load(APP / "desktop_icon/principal_management.json")
		self.assertEqual(icon["doctype"], "Desktop Icon")
		self.assertEqual(icon["label"], "Principal Management")
		self.assertEqual(icon["name"], "Principal Management")
		self.assertEqual(icon["link_type"], "Workspace Sidebar")
		self.assertEqual(icon["link_to"], "Principal Management")
		self.assertEqual(icon["icon_type"], "Link")
		self.assertEqual(icon["standard"], 1)
		self.assertEqual(icon["hidden"], 0)
		self.assertEqual(icon.get("parent_icon"), "")
		self.assertNotIn("logo_url", icon)
		self.assertNotEqual(icon.get("parent_icon"), "ERPNext")
		self.assertFalse((APP / "desktop_icon/principal_settings.json").exists())
		icons = list((APP / "desktop_icon").glob("*.json"))
		self.assertEqual(
			sorted(path.name for path in icons),
			[
				"autods.json",
				"principal_management.json",
				"sales_and_pricing.json",
				"service.json",
				"spareparts.json",
				"vehicle_sales.json",
			],
		)

	def test_sidebar_and_workspace_link_the_existing_records(self):
		sidebar = _load(APP / "principal_management/sidebar/principal_management/principal_management.json")
		self.assertEqual(sidebar["doctype"], "Sidebar")
		self.assertEqual(sidebar["name"], "Principal Management")
		self.assertEqual(sidebar["title"], "Principal Management")
		self.assertEqual(sidebar["module"], "Principal Management")
		self.assertEqual(sidebar["standard"], 1)
		home = sidebar["items"][0]
		self.assertEqual(home["label"], "Home")
		self.assertEqual(home["link_type"], "Workspace")
		self.assertEqual(home["link_to"], "Principal Management")
		linked = {
			(row["label"], row["link_type"], row["link_to"])
			for row in sidebar["items"]
			if row["link_type"] == "DocType"
		}
		self.assertTrue({(name, "DocType", name) for name in LINKED}.issubset(linked))
		self.assertIn(("Settings", "DocType", SETTINGS), linked)
		self.assertIn(("Principal Order", "DocType", "Principal Order"), linked)
		self.assertIn(("Principal Advisory", "DocType", "Principal Advisory"), linked)
		self.assertIn(("Principal Catalog Row", "DocType", "Principal Catalog Row"), linked)
		self.assertIn(("Principal Sync Log", "DocType", "Principal Sync Log"), linked)
		self.assertIn(("Purchase Order", "DocType", "Purchase Order"), linked)

		page = _load(APP / "principal_management/workspace/principal_management/principal_management.json")
		self.assertEqual(page["doctype"], "Workspace")
		self.assertEqual(page["name"], "Principal Management")
		self.assertEqual(page["module"], "Principal Management")
		self.assertEqual(page["public"], 1)
		self.assertEqual(page["standard"], 1)
		shortcuts = {row["label"]: row["link_to"] for row in page["shortcuts"]}
		for name in (*LINKED, SETTINGS, "Principal Order", "Principal Advisory", "Principal Catalog Row"):
			self.assertEqual(shortcuts[name], name)
		card_links = [
			row["link_to"]
			for row in page["links"]
			if row.get("type") == "Link" and row.get("link_type") == "DocType"
		]
		for name in (*LINKED, SETTINGS, "Principal Order", "Purchase Order", "Principal Advisory"):
			self.assertIn(name, card_links)
		blocks = json.loads(page["content"])
		rows = list(_rows(blocks))
		self.assertTrue(rows)
		for row in rows:
			self.assertEqual(sum(block["data"]["col"] for block in row), 12)
		self.assertEqual(page["charts"], [])
		self.assertEqual(page["number_cards"], [])
		text = json.dumps(page)
		for word in ("Currency", "amount", "incentive", "holdback", "commission"):
			self.assertNotIn(word, text)

	def test_existing_records_stay_in_vehicle_sales(self):
		for name, folder in (("Vehicle Make", "vehicle_make"), ("Principal Target", "principal_target")):
			meta = _load(APP / "vehicle_sales/doctype" / folder / f"{folder}.json")
			self.assertEqual(meta["name"], name)
			self.assertEqual(meta["module"], "Vehicle Sales")
		sales = (APP / "vehicle_sales/workspace/vehicle_sales/vehicle_sales.json").read_text(encoding="utf-8")
		self.assertIn("Principal Target", sales)
		self.assertFalse((APP / "desktop_icon/principal_target.json").exists())
		doctypes = sorted(
			path.name
			for path in (APP / "principal_management/doctype").iterdir()
			if path.is_dir() and (path / f"{path.name}.json").exists()
		)
		self.assertEqual(
			doctypes,
			[
				"principal_advisory",
				"principal_advisory_unit",
				"principal_catalog_row",
				"principal_connection",
				"principal_coverage_rule",
				"principal_order",
				"principal_order_item",
				"principal_settings",
				"principal_sync_log",
			],
		)
		self.assertFalse(list(APP.glob("**/*dealer_management*")))
		self.assertFalse(list(APP.glob("**/*commission*")))
		self.assertFalse((APP / "principal_management/doctype/warranty_claim").exists())
		claim = _load(APP / "service/doctype/warranty_claim/warranty_claim.json")
		self.assertEqual(claim["module"], "Service")

	def test_brand_is_the_desk_icon_name(self):
		meta = _load(APP / "principal_management/doctype/principal_settings/principal_settings.json")
		self.assertEqual(meta["name"], SETTINGS)
		self.assertEqual(meta["module"], "Principal Management")
		self.assertEqual(meta["issingle"], 1)
		fields = {row["fieldname"]: row for row in meta["fields"]}
		self.assertEqual(fields["brand"]["fieldname"], "brand")
		self.assertIn("auto_sync", fields)
		self.assertIn("integration_enabled", fields)
		self.assertIn("connections", fields)
		self.assertEqual(fields["integration_enabled"]["fieldtype"], "Check")
		self.assertEqual(fields["integration_enabled"]["label"], "Principal Integration Enabled")
		self.assertEqual(fields["brand"]["fieldtype"], "Data")
		self.assertEqual(fields["brand"]["label"], "Brand")
		self.assertEqual(fields["brand"]["default"], DEFAULT_DESK_ICON_NAME)
		self.assertEqual(fields["brand"]["reqd"], 1)
		self.assertNotIn("amount", json.dumps(meta).lower())

		self.assertEqual(desk_icon_name(None), DEFAULT_DESK_ICON_NAME)
		self.assertEqual(desk_icon_name("  "), DEFAULT_DESK_ICON_NAME)
		self.assertEqual(desk_icon_name(" Northwind "), "Northwind")
		self.assertEqual(evaluate_brand("Northwind", ["Vehicle Sales", "Service"]), "Northwind")
		with self.assertRaises(PrincipalSettingsError):
			evaluate_brand("Service", ["Vehicle Sales", "Service"])

		reader = (APP / "principal_management/desk_icon.py").read_text(encoding="utf-8")
		self.assertIn('get_single_value("Principal Settings", "brand")', reader)
		self.assertIn("desk_icon_name(brand)", reader)
		self.assertIn('frappe.db.set_value("Desktop Icon", ICON, "label", name', reader)
		self.assertIn("def read_desk_icon_name", reader)
		controller = (
			APP / "principal_management/doctype/principal_settings/principal_settings.py"
		).read_text(encoding="utf-8")
		self.assertIn("apply_desk_icon_name()", controller)
		self.assertIn("evaluate_brand", controller)
		patch = (APP / "patches/post_model_sync/apply_principal_desk_icon_brand.py").read_text(
			encoding="utf-8"
		)
		self.assertIn("apply_desk_icon_name()", patch)
		patches = (APP / "patches.txt").read_text(encoding="utf-8")
		self.assertIn("autods.patches.post_model_sync.apply_principal_desk_icon_brand", patches)
		self.assertIn("autods.patches.post_model_sync.enable_principal_integration", patches)
		enable = (APP / "patches/post_model_sync/enable_principal_integration.py").read_text(encoding="utf-8")
		self.assertIn("integration_enabled", enable)
		hooks = (APP / "hooks.py").read_text(encoding="utf-8")
		self.assertEqual(hooks.count("autods.principal_management.desk_icon.apply_desk_icon_name"), 2)

	def test_adr_060_is_in_both_logs(self):
		repo = APP.parent
		for path in (
			repo / "docs/autods/DECISION_LOG.md",
			repo / "docs/project/DECISION_LOG.md",
		):
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-060 — Principal Management", text)
			self.assertIn("Vehicle Make", text)
			self.assertIn("Principal Target", text)
			self.assertIn("## ADR-110 — Principal Settings brand", text)
			self.assertNotIn("## ADR-109 — Principal Settings brand", text)
			self.assertIn("Principal Settings", text)
			self.assertIn("brand", text)
			self.assertIn("## ADR-111 — Sales Invoice delivery order", text)
			self.assertIn("## ADR-112 — Job Card Repair Order company", text)
			self.assertIn("## ADR-113 — Job Card Repair Order unit", text)
			self.assertIn("## ADR-114 — Principal Management connection", text)
			self.assertNotIn("## ADR-113 — Principal Management connection", text)
			self.assertLess(text.index("## ADR-113"), text.index("## ADR-114"))
			self.assertIn("## ADR-117 — Principal app API and webhook", text)
			self.assertLess(text.index("## ADR-116"), text.index("## ADR-117"))
			self.assertIn("## ADR-118 — Principal webhook replaces generic claim upsert", text)
			self.assertLess(text.index("## ADR-117"), text.index("## ADR-118"))
