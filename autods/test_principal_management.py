# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal Management is the desk module for the existing principal records.

ADR-060. Vehicle Make and Principal Target stay in Vehicle Sales. This file
does not import Frappe.
"""

import json
import unittest
from pathlib import Path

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
		self.assertNotIn("principal_management", hooks)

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
		self.assertEqual(linked, {(name, "DocType", name) for name in LINKED})

		page = _load(APP / "principal_management/workspace/principal_management/principal_management.json")
		self.assertEqual(page["doctype"], "Workspace")
		self.assertEqual(page["name"], "Principal Management")
		self.assertEqual(page["module"], "Principal Management")
		self.assertEqual(page["public"], 1)
		self.assertEqual(page["standard"], 1)
		shortcuts = {row["label"]: row["link_to"] for row in page["shortcuts"]}
		self.assertEqual(shortcuts, {name: name for name in LINKED})
		card_links = [
			row["link_to"]
			for row in page["links"]
			if row.get("type") == "Link" and row.get("link_type") == "DocType"
		]
		self.assertEqual(card_links, list(LINKED))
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
		self.assertNotIn("Principal Target", sales)
		self.assertFalse((APP / "desktop_icon/principal_target.json").exists())
		self.assertFalse((APP / "principal_management/doctype").exists())
		self.assertFalse(list(APP.glob("**/*dealer_management*")))
		self.assertFalse(list(APP.glob("**/*commission*")))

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
