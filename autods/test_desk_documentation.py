# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Desk documentation follows ADR-051.

This file reads DocType JSON and the generated pages. It imports
``desk_documentation``, which does not import Frappe.
"""

import ast
import json
import re
import unittest
from pathlib import Path

from autods.desk_documentation import (
	DOCS_DIR,
	REPO,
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
LAYOUT = frozenset({"Section Break", "Column Break", "Tab Break"})
LEGACY_VEHICLE_UNIT = "autods/autods/doctype/vehicle_unit/vehicle_unit.json"
PAGE_LINK = re.compile(r"\(/autods-docs/([^)\s]+)\)")


def documented_fields(meta):
	by_name = {field.get("fieldname"): field for field in meta.get("fields") or []}
	tab = ""
	section = ""
	rows = []
	for fieldname in meta.get("field_order") or []:
		field = by_name[fieldname]
		fieldtype = field.get("fieldtype") or ""
		label = " ".join(str(field.get("label") or "").split())
		if fieldtype == "Tab Break":
			tab = label
			section = ""
			continue
		if fieldtype == "Section Break":
			section = label
			continue
		if fieldtype in LAYOUT:
			continue
		if fieldname == "dashboard_html":
			shown = "Dashboard"
		elif label:
			shown = label
		elif section:
			shown = section
		elif tab:
			shown = tab
		else:
			shown = fieldname
		rows.append(
			{
				"fieldname": fieldname,
				"shown": shown,
				"section": section,
				"tab": tab,
				"empty_label": not label,
			}
		)
	counts = {}
	for row in rows:
		counts[row["shown"]] = counts.get(row["shown"], 0) + 1
	for row in rows:
		row["repeated"] = counts[row["shown"]] > 1
		row["needs_fieldname"] = row["empty_label"] and row["shown"] != row["fieldname"]
	return rows


def paragraphs(text):
	return [part.strip() for part in text.split("\n\n") if part.strip()]


def starts_with_label(text, shown):
	if not text.startswith(shown):
		return False
	rest = text[len(shown) :]
	if not rest or rest[0] in ".!?":
		return True
	return rest.startswith((" is ", " names ", " follows ", " (", " in ", " on the legacy file"))


def matches_field(text, shown, place="", legacy=False, fieldname=""):
	if text.startswith("#"):
		return False
	if not starts_with_label(text, shown):
		return False
	if legacy != ("on the legacy file" in text):
		return False
	if place and f"in {place}" not in text:
		return False
	if fieldname and f"({fieldname})" not in text:
		return False
	return True


def procedure_text(page):
	start = page.index("## How to")
	lines = page[start:].splitlines()
	kept = [lines[0]]
	for line in lines[1:]:
		if line.startswith("## "):
			break
		kept.append(line)
	return "\n".join(kept)


def module_block(index, module):
	for part in index.split("\n## ")[1:]:
		if part.startswith(module + "\n"):
			return part
	raise AssertionError(module)


def link_line(block, name):
	prefix = f"- [{name}]("
	for line in block.splitlines():
		if line.startswith(prefix):
			return line
	raise AssertionError(name)


class TestDeskDocumentation(unittest.TestCase):
	def test_pages_on_disk_match_the_renderer(self):
		pages = rendered_pages()
		on_disk = {path.name: path.read_text(encoding="utf-8") for path in DOCS_DIR.glob("*.md")}
		self.assertEqual(set(on_disk), set(pages))
		for name, text in pages.items():
			self.assertEqual(on_disk[name], text, name)
			self.assertTrue(text.endswith("\n"), name)
			self.assertIn('base_template: "autods/templates/autods_docs.html"', text, name)
			self.assertNotIn("![", text, name)
			self.assertNotIn("{{", text, name)
			self.assertNotIn("{%", text, name)
			self.assertNotIn("₱", text, name)
			self.assertNotIn("PHP", text, name)
			self.assertNotIn("Frappe hides", text, name)
			self.assertNotRegex(text, r"(?m)[ \t]+$")
			self.assert_heading_has_a_body(text, name)
			if name == "index.md":
				self.assertNotIn("add_breadcrumbs:", text)
			else:
				self.assertIn("add_breadcrumbs: 1", text, name)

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
		for meta in catalog:
			raw = (REPO / meta["_path"]).read_text(encoding="utf-8")
			parsed = json.loads(raw)
			self.assertEqual(parsed["documentation"], url_for(meta["name"]))
			self.assertNotIn("documentation", {field.get("fieldname") for field in parsed["fields"]})

	def test_content_field_labels_are_on_the_page(self):
		catalog = load_catalog()
		pages = rendered_pages(catalog)
		for meta in catalog:
			page = pages[f"{slug(meta['name'])}.md"]
			legacy = (meta.get("_path") or "").endswith(LEGACY_VEHICLE_UNIT)
			region = (
				page[page.index("## Legacy file") :] if legacy else page[page.index("## Prerequisites") :]
			)
			blocks = paragraphs(region)
			for row in documented_fields(meta):
				place = (row["section"] or row["tab"]) if row["repeated"] else ""
				if row["repeated"]:
					self.assertTrue(place, f"{meta['name']} {row['fieldname']}")
				fieldname = row["fieldname"] if row["needs_fieldname"] else ""
				found = [
					block
					for block in blocks
					if matches_field(
						block,
						row["shown"],
						place=place,
						legacy=legacy,
						fieldname=fieldname,
					)
				]
				self.assertTrue(
					found,
					f"{meta['name']} {row['fieldname']} {row['shown']!r} missing",
				)
				if row["fieldname"] == "dashboard_html":
					self.assertIn("Dashboard", found[0])
					self.assertIn("dashboard_html", found[0])

	def test_index_and_child_rows(self):
		pages = rendered_pages()
		index = pages["index.md"]
		self.assertIn("These pages describe the AutoDS forms.", index)
		self.assertIn("open Menu and choose Documentation", index)
		self.assertIn("Any desk user who can open the form", index)
		self.assertNotIn("(table)", index)
		self.assertIn("[Test Drive](/autods-docs/test-drive)", index)
		self.assertIn("[Vehicle Unit](/autods-docs/vehicle-unit)", index)
		company = link_line(module_block(index, "Vehicle Sales"), "Vehicle Sales Company Settings")
		self.assertIn("row on Vehicle Sales Settings", company)
		settings = link_line(module_block(index, "Vehicle Sales"), "Vehicle Sales Settings")
		self.assertIn("(settings)", settings)
		spare = link_line(module_block(index, "Service"), "Spareparts Request Item")
		self.assertIn("row on Spareparts Request", spare)
		legacy = link_line(module_block(index, "AutoDS"), "Vehicle Unit")
		self.assertIn("/autods-docs/vehicle-unit", legacy)
		self.assertIn("the vehicle in stock is Vehicle Sales → Vehicle Unit", legacy)
		current = link_line(module_block(index, "Vehicle Sales"), "Vehicle Unit")
		self.assertIn("/autods-docs/vehicle-unit", current)
		self.assertNotIn("the vehicle in stock", current)
		self.assertIn("## How to add a row", pages["vehicle-sales-company-settings.md"])
		self.assertIn("## How to open Vehicle Sales Settings", pages["vehicle-sales-settings.md"])
		opened = procedure_text(pages["vehicle-sales-settings.md"])
		self.assertIn("Open the form, then save it.", opened)
		self.assertNotIn("list", opened.lower())
		self.assertNotRegex(opened, r"(?m)^\d+\. Add")

	def test_procedures_for_quote_estimate_parts_and_units(self):
		pages = rendered_pages()
		quote = pages["vehicle-sales-quote.md"]
		quote_steps = procedure_text(quote)
		self.assertIn("## How to create Vehicle Sales Quote", quote_steps)
		self.assertIn("Create → Sales Order", quote_steps)
		self.assertIn("not Cancelled, Lost, Expired, or Ordered", quote_steps)
		self.assertIn("[Vehicle Sales Order](/autods-docs/vehicle-sales-order)", quote)
		self.assertIn("[Vehicle Sales Quote Accessory](/autods-docs/vehicle-sales-quote-accessory)", quote)
		estimate = pages["repair-estimate.md"]
		estimate_steps = procedure_text(estimate)
		self.assertIn("Actions → Approve", estimate_steps)
		self.assertIn("Service Manager", estimate_steps)
		self.assertIn("Create → Repair Order", estimate_steps)
		self.assertIn("charge line", estimate_steps)
		self.assertIn("View → Open Repair Order", estimate_steps)
		self.assertNotIn("Job cards", estimate)
		self.assertNotIn("Load Service Template", estimate)
		self.assertIn("Draft, Submitted, Approved, Rejected, and Converted to RO", estimate)
		self.assertIn("Approved comes from the Approve button", estimate)
		spare = pages["spareparts-request.md"]
		spare_steps = procedure_text(spare)
		self.assertIn(
			"Spareparts Request asks the parts counter for items on a repair, "
			"and the quantity on hand stays on the Item.",
			spare,
		)
		self.assertIn("Create Material Request", spare_steps)
		self.assertIn("draft", spare_steps)
		self.assertIn("the same company", spare_steps)
		self.assertNotRegex(spare_steps, r"(?m)^\d+\. Submit\.")
		appointment = pages["service-appointment.md"]
		self.assertIn("Cancel asks for the reason.", procedure_text(appointment))
		order = pages["repair-order.md"]
		self.assertIn("**Repair Order is the workshop order.**", order)
		self.assertIn("Draft, Submitted, Completed, and Cancelled", order)
		self.assertIn("\n5. Submit.", procedure_text(order))
		drive = pages["test-drive.md"]
		self.assertIn("**Test Drive records a drive.**", drive)
		self.assertIn(
			"**Service BOM lists parts for a service on a vehicle item.**",
			pages["service-bom.md"],
		)
		self.assertIn("## How to create Test Drive", drive)
		self.assertIn("\n5. Submit.", procedure_text(drive))
		self.assertIn("Starts On", drive)
		self.assertIn("read only", drive)
		self.assertIn("Draft, then Submitted", drive)
		self.assertNotIn("end time", drive.lower())
		self.assertNotIn("odometer", drive.lower())
		self.assertNotIn("amount", drive.lower())
		unit = pages["vehicle-unit.md"]
		self.assertIn("**Vehicle Unit is the vehicle in stock.**", unit)
		self.assertIn("No other record is required.", unit)
		self.assertIn("Plate, engine, and chassis are on this form.", unit)
		self.assertIn("The quantity for the unit is this record.", unit)
		self.assertIn("text_editor_wvug", unit)
		self.assertIn("text_editor_wvug", pages["vehicle-item.md"])
		self.assertLess(unit.index("## Related"), unit.index("## Legacy file"))
		self.assertIn(
			"The file autods/autods/doctype/vehicle_unit is not the inventory record. "
			"The desk form is the Vehicle Sales Vehicle Unit.",
			unit,
		)
		for label in ("Purchase Receipt (legacy)", "Delivery Note (legacy)"):
			self.assertTrue(
				any(label in block and "not shown on the form" in block for block in paragraphs(unit)),
				label,
			)

	def test_links_point_only_at_emitted_pages(self):
		pages = rendered_pages()
		emitted = {name[: -len(".md")] for name in pages if name != "index.md"}
		for name, text in pages.items():
			for target in PAGE_LINK.findall(text):
				self.assertIn(target, emitted, f"{name} links to {target}")
			self.assertNotIn("/autods-docs/sales-invoice", text, name)
		self.assertIn("Sales Invoice", pages["vehicle-sales-order.md"])
		self.assertIn("- [AutoDS documentation index](/autods-docs)", pages["test-drive.md"])

	def assert_heading_has_a_body(self, text, name):
		body = text.split("---", 2)[-1]
		lines = body.splitlines()
		headings = []
		for index, line in enumerate(lines):
			if line.startswith("#"):
				level = len(line) - len(line.lstrip("#"))
				headings.append((index, level, line))
		for index, (start, level, line) in enumerate(headings):
			end = headings[index + 1][0] if index + 1 < len(headings) else len(lines)
			next_level = headings[index + 1][1] if index + 1 < len(headings) else None
			body_lines = [row for row in lines[start + 1 : end] if row.strip() and not row.startswith("#")]
			if next_level is not None and next_level > level:
				continue
			self.assertTrue(body_lines, f"{name} empty {line}")

	def test_layout_template_stays_on_the_docs_route(self):
		template = (REPO / "autods" / "templates" / "autods_docs.html").read_text(encoding="utf-8")
		self.assertIn('{% extends "templates/web.html" %}', template)
		self.assertIn("autods-docs-toc", template)
		self.assertIn('href="/autods-docs"', template)
		self.assertIn("On this page", template)

	def test_hooks_are_untouched_and_adr_051_is_recorded(self):
		hooks = HOOKS.read_text(encoding="utf-8")
		self.assertNotIn("autods-docs", hooks)
		self.assertNotIn("website_route_rules", hooks)
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-051 — Desk documentation link", text)
		source = (REPO / "autods" / "desk_documentation.py").read_text(encoding="utf-8")
		tree = ast.parse(source)
		for node in ast.walk(tree):
			if isinstance(node, ast.Import):
				names = [alias.name.split(".")[0] for alias in node.names]
			elif isinstance(node, ast.ImportFrom):
				names = [(node.module or "").split(".")[0]]
			else:
				continue
			self.assertNotIn("frappe", names)


if __name__ == "__main__":
	unittest.main()
