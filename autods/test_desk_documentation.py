# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Desk documentation follows ADR-051.

This file reads DocType JSON and the generated pages. It imports
``desk_documentation``, which does not import Frappe.
"""

import json
import unittest
from pathlib import Path

from autods.desk_documentation import (
	DOCS_DIR,
	MONEY,
	REPO,
	content_fields,
	field_label,
	load_catalog,
	rendered_pages,
	slug,
	url_for,
)

HOOKS = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


class TestDeskDocumentation(unittest.TestCase):
	def test_every_doctype_points_at_its_page(self):
		catalog = load_catalog()
		self.assertGreater(len(catalog), 100)
		names = {meta["name"] for meta in catalog}
		self.assertIn("Test Drive", names)
		self.assertIn("Vehicle Unit", names)
		slugs = {}
		for name in names:
			slugs.setdefault(slug(name), set()).add(name)
		self.assertTrue(all(len(group) == 1 for group in slugs.values()))
		pages = rendered_pages(catalog)
		for meta in catalog:
			raw = (REPO / meta["_path"]).read_text(encoding="utf-8")
			parsed = json.loads(raw)
			self.assertEqual(parsed["documentation"], url_for(meta["name"]))
			self.assertNotIn("documentation", {field.get("fieldname") for field in parsed["fields"]})
			page = pages[f"{slug(meta['name'])}.md"]
			for field in content_fields(meta):
				self.assertIn(field_label(field), page)
			self.assertIn(MONEY, page)
			self.assertNotIn("₱", page)
			self.assertNotIn("PHP ", page)

	def test_pages_on_disk_match_the_renderer(self):
		pages = rendered_pages()
		on_disk = {path.name: path.read_text(encoding="utf-8") for path in DOCS_DIR.glob("*.md")}
		self.assertEqual(set(on_disk), set(pages))
		for name, text in pages.items():
			self.assertEqual(on_disk[name], text)
			self.assertTrue(text.endswith("\n"))
			self.assertNotIn("{{", text)
			self.assertNotRegex(text, r"(?m)[ \t]+$")

	def test_index_names_the_menu_for_every_desk_user(self):
		index = rendered_pages()["index.md"]
		self.assertIn("open Menu and choose Documentation", index)
		self.assertIn("Any desk user who can open the form", index)
		self.assertIn("[Test Drive](/autods-docs/test-drive)", index)
		self.assertIn("[Vehicle Unit](/autods-docs/vehicle-unit)", index)

	def test_test_drive_and_vehicle_unit_pages(self):
		pages = rendered_pages()
		drive = pages["test-drive.md"]
		self.assertIn("**Prospect Name**", drive)
		self.assertIn("**Starts On** (required)", drive)
		self.assertIn("Choices: Draft, Submitted.", drive)
		unit = pages["vehicle-unit.md"]
		self.assertIn("**Plate No**", unit)
		self.assertIn("**Chassis Number**", unit)
		self.assertIn("**Engine Number**", unit)
		self.assertIn("## Legacy stub", unit)
		self.assertIn("legacy Vehicle Unit file", unit)
		repair = pages["repair-order.md"]
		self.assertIn("Choices: Draft, Submitted, Completed, Cancelled.", repair)

	def test_hooks_are_untouched_and_adr_051_is_recorded(self):
		hooks = HOOKS.read_text(encoding="utf-8")
		self.assertNotIn("autods-docs", hooks)
		self.assertNotIn("website_route_rules", hooks)
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-051 — Desk documentation link", text)


if __name__ == "__main__":
	unittest.main()
