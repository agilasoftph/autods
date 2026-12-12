# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Desk icon and workspace layout checks that do not need a site."""

import json
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parent

DOCKED = (
	"Vehicle Sales",
	"Service",
	"Spareparts",
	"Sales and Pricing",
)


def _load(path):
	return json.loads(path.read_text())


def _rows(blocks):
	width = 0
	row = []
	for block in blocks:
		col = block["data"]["col"]
		if width + col > 12:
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


class TestDeskLayout(unittest.TestCase):
	def test_apps_screen_hook_opens_the_desk(self):
		hooks = (APP / "hooks.py").read_text()
		self.assertIn("add_to_apps_screen = [", hooks)
		self.assertIn('app_home = "/desk/vehicle-sales"', hooks)
		self.assertNotIn("autods.api.permission.has_app_permission", hooks)

	def test_installed_brand_is_the_mark(self):
		logo = (APP / "public/images/autods-logo.png").read_bytes()
		favicon = (APP / "public/images/autods-favicon.png").read_bytes()
		self.assertEqual(logo, favicon)
		self.assertTrue(logo.startswith(b"\x89PNG\r\n\x1a\n"))
		hooks = (APP / "hooks.py").read_text()
		self.assertIn('app_logo_url = "/assets/autods/images/autods-logo.png"', hooks)
		self.assertIn('"favicon": "/assets/autods/images/autods-favicon.png"', hooks)
		self.assertIn('"splash_image": app_logo_url', hooks)
		self.assertNotIn("autods-logo.svg", hooks)
		self.assertFalse((APP / "public/images/autods-logo.svg").exists())
		icon = _load(APP / "desktop_icon/autods.json")
		self.assertEqual(icon["logo_url"], "/assets/autods/images/autods-logo.png")

	def test_dock_icons_match_sidebars(self):
		dock = _load(APP / "dock/autods/autods.json")
		self.assertEqual(dock["doctype"], "Dock")
		self.assertEqual(dock["name"], "autods")
		self.assertEqual(dock["standard"], 1)
		titles = [row["title"] for row in dock["items"]]
		self.assertEqual(titles, list(DOCKED))
		self.assertNotIn("AutoDS", titles)
		for row in dock["items"]:
			self.assertEqual(row["link_type"], "Sidebar")
			self.assertEqual(row["hidden"], 0)
			self.assertTrue(row["icon"])
			sidebar = _load(_sidebar_path(row["link_to"]))
			self.assertEqual(sidebar["doctype"], "Sidebar")
			self.assertEqual(sidebar["name"], row["link_to"])
			self.assertEqual(sidebar["title"], row["link_to"])
			self.assertEqual(sidebar["standard"], 1)
			self.assertTrue(sidebar["items"])

	def test_module_icons_are_not_nested_under_erpnext(self):
		for path in (APP / "desktop_icon").glob("*.json"):
			icon = _load(path)
			self.assertNotEqual(icon.get("parent_icon"), "ERPNext", path.name)
		app_icon = _load(APP / "desktop_icon/autods.json")
		self.assertEqual(app_icon["icon_type"], "App")
		self.assertEqual(app_icon["label"], "AutoDS")
		self.assertTrue(app_icon["link"].startswith("/desk/"))

	def test_workspace_blocks_fit_the_grid_and_name_real_records(self):
		pages = {
			"Vehicle Sales": APP / "vehicle_sales/workspace/vehicle_sales/vehicle_sales.json",
			"Service": APP / "service/workspace/service/service.json",
			"Spareparts": APP / "spareparts/workspace/spareparts/spareparts.json",
			"Sales and Pricing": APP / "sales_and_pricing/workspace/sales_and_pricing/sales_and_pricing.json",
			"Principal Management": APP
			/ "principal_management/workspace/principal_management/principal_management.json",
		}
		for name, path in pages.items():
			page = _load(path)
			self.assertEqual(page["name"], name)
			self.assertEqual(page["public"], 1)
			blocks = json.loads(page["content"])
			self.assertTrue(blocks)
			for row in _rows(blocks):
				self.assertLessEqual(sum(block["data"]["col"] for block in row), 12, name)
			self._assert_block_targets(page, blocks)

	def _assert_block_targets(self, page, blocks):
		shortcuts = {row["label"] for row in page["shortcuts"]}
		cards = {row["label"] for row in page["links"] if row.get("type") == "Card Break"}
		number_cards = {row["number_card_name"] for row in page["number_cards"]}
		charts = {row["chart_name"] for row in page["charts"]}
		for block in blocks:
			data = block["data"]
			if block["type"] == "shortcut":
				self.assertIn(data["shortcut_name"], shortcuts, page["name"])
			elif block["type"] == "card":
				self.assertIn(data["card_name"], cards, page["name"])
			elif block["type"] == "number_card":
				self.assertIn(data["number_card_name"], number_cards, page["name"])
			elif block["type"] == "chart":
				self.assertIn(data["chart_name"], charts, page["name"])
			elif block["type"] == "header":
				self.assertEqual(data["col"], 12)
			else:
				self.fail(f"{page['name']} has unexpected block {block['type']}")


def _sidebar_path(title):
	scrubbed = title.lower().replace(" ", "_")
	module = {
		"Vehicle Sales": "vehicle_sales",
		"Service": "service",
		"Spareparts": "spareparts",
		"Sales and Pricing": "sales_and_pricing",
	}[title]
	return APP / module / "sidebar" / scrubbed / f"{scrubbed}.json"


if __name__ == "__main__":
	unittest.main()
