# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Desk documentation for every AutoDS DocType.

This module does not import Frappe. Frappe version-16 reads the DocType
property ``documentation`` and adds a Documentation item to the form Menu and
the list Menu. That item calls ``window.open`` on the URL. The Menu code does
not check for System Manager.

On a new unsaved document, Frappe hides the whole form Menu. The list Menu
still shows Documentation.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

APP = Path(__file__).resolve().parent
REPO = APP.parent
DOCS_DIR = APP / "www" / "autods-docs"
PREFIX = "/autods-docs"
LAYOUT = frozenset({"Section Break", "Column Break", "Tab Break"})
MONEY = (
	"Money is posted on Sales Invoice, Payment Entry, Journal Entry, "
	"Stock Entry, and the buying documents. This page does not state a "
	"price, a rate, a tax, or a balance."
)
DOC_LINE = re.compile(r'^ "documentation": "[^"]*",\n', re.M)
STUB_INTRO = (
	"The AutoDS module still has a legacy Vehicle Unit file. "
	"The desk form is the Vehicle Sales record in the field list above. "
	"The legacy file is not the inventory record. Its fields are:"
)

PURPOSES = {
	"Assignment": (
		"Records which User is responsible for a vehicle sale. "
		"The quote, the order, and the delivery keep their own Sales Person link."
	),
	"Customer Notice": "Records a notice for one service appointment or one Sales Invoice.",
	"Delivery Checklist Item": "A checklist line the delivery can tick.",
	"Discount Approval": (
		"Records approval of a discount already stored on the quote or the order. "
		"The Sales Invoice link is where that money is invoiced."
	),
	"Financing": (
		"Records the lender, the decision, and the policy for an order. "
		"The Sales Invoice link is where financing money is invoiced."
	),
	"Gate Pass": (
		"Workshop entry and exit. Release of a sold unit is Release Authorization, " "under Vehicle Sales."
	),
	"Job Card": "Work from a repair order: the technician, the work area, and the hours.",
	"Parts Compatibility": "Which part fits a vehicle. The quantity on hand stays on the Item.",
	"Parts Supersession": "Which part replaces another. The quantity on hand stays on the Item.",
	"Pre-Delivery Inspection": (
		"The inspection a salesperson fills before delivery. "
		"The workshop inspection is Service Inspection."
	),
	"Pricing Strategy": (
		"Names a pricing approach. Its rules are Pricing Rule records. "
		"Amounts stay on that ERPNext document."
	),
	"Principal Target": (
		"Records a unit quantity for a vehicle make. "
		"The Sales Invoice link is where principal money is invoiced."
	),
	"Registration": (
		"Records the filing for a sold unit. "
		"The Sales Invoice link is where a registration fee is invoiced."
	),
	"Release Authorization": (
		"Records that the unit on an order may be released. "
		"The checklist, the odometer, and the gate pass on handover stay on the "
		"Vehicle Delivery Note."
	),
	"Repair Estimate": (
		"A workshop estimate before the repair order. "
		"Approval is stored by the Approve button on this document."
	),
	"Repair Order": (
		"The workshop order. Invoice lines come from the charges table. " "The invoice is a Sales Invoice."
	),
	"Service Appointment": "A booked workshop visit.",
	"Service BOM": "Parts for a service on a vehicle item. The vehicle field is an Item link.",
	"Service BOO": "Operations for a service on a vehicle item.",
	"Service Inspection": (
		"The inspection the workshop fills. "
		"The salesperson's inspection before delivery is Pre-Delivery Inspection."
	),
	"ShopFloor Schedule": "A row on the workshop schedule.",
	"Spareparts Request": "Asks the parts counter for items on a repair. Stock stays on the Item.",
	"Test Drive": (
		"Records a drive. The desk names the unit, one Customer or a prospect name, "
		"the User, and when the drive starts. The prospect name is text the desk types."
	),
	"Trade In": (
		"Records the used unit taken against a sale, with the appraisal facts. "
		"The Sales Invoice link is where the allowance is invoiced."
	),
	"Vehicle Cost Ledger": (
		"The automotive cost subledger for one unit. The row names its voucher. "
		"General ledger posting stays on the Journal Entry and the other ERPNext documents."
	),
	"Vehicle Delivery Note": (
		"Handover of a unit to the customer. This form names the cost Journal Entry "
		"and the Vehicle Cost Ledger row when those exist. The invoice is a Sales Invoice."
	),
	"Vehicle Item": "The model line and its ERPNext Item. The vehicle in stock is Vehicle Unit.",
	"Vehicle Receiving": (
		"Receipt of a unit from a supplier. This form names the Journal Entry and the "
		"Vehicle Cost Ledger row when those exist. The supplier bill stays on the buying documents."
	),
	"Vehicle Sales Order": (
		"The vehicle sale. The unit is required. Delivery status and billing status are "
		"on this form. The invoice is a Sales Invoice."
	),
	"Vehicle Sales Quote": (
		"An offer for a vehicle. The quote can be saved while the unit is still blank. "
		"The invoice is a Sales Invoice."
	),
	"Vehicle Unit": (
		"The vehicle in stock. Plate, engine, and chassis are on this form. "
		"The quantity for the unit is this record."
	),
	"VINCheck": "A stored VIN lookup. The vehicle in stock is Vehicle Unit.",
	"Warranty Claim": (
		"Records a warranty claim for a sold unit and a repair order. "
		"The Sales Invoice link is where warranty money is invoiced."
	),
}


def slug(name: str) -> str:
	return name.strip().lower().replace(" ", "-")


def url_for(name: str) -> str:
	return f"{PREFIX}/{slug(name)}"


def iter_doctype_paths():
	for path in sorted(APP.rglob("doctype/*/*.json")):
		if path.parent.parent.name != "doctype":
			continue
		yield path


def load_catalog():
	rows = []
	for path in iter_doctype_paths():
		meta = json.loads(path.read_text(encoding="utf-8"))
		if meta.get("doctype") != "DocType":
			continue
		meta["_path"] = path.relative_to(REPO).as_posix()
		rows.append(meta)
	return rows


def module_order():
	text = (APP / "modules.txt").read_text(encoding="utf-8")
	return [line.strip() for line in text.splitlines() if line.strip()]


def content_fields(meta):
	return [field for field in meta.get("fields") or [] if field.get("fieldtype") not in LAYOUT]


def field_label(field):
	label = (field.get("label") or "").strip()
	if label:
		return label
	if field.get("fieldname") == "dashboard_html":
		return "Dashboard"
	return field.get("fieldname") or ""


def clean(value):
	text = " ".join(str(value or "").replace("\r", " ").split())
	return text.replace("{{", "&#123;&#123;").replace("{%", "&#123;%")


def first_line(options):
	for line in str(options or "").splitlines():
		if line.strip():
			return line.strip()
	return ""


def select_choices(options):
	return [line.strip() for line in str(options or "").splitlines() if line.strip()]


def join_names(names):
	if not names:
		return ""
	if len(names) == 1:
		return names[0]
	if len(names) == 2:
		return f"{names[0]} and {names[1]}"
	return ", ".join(names[:-1]) + ", and " + names[-1]


def parents_for(catalog):
	found = {}
	for meta in catalog:
		parent = meta.get("name")
		for field in meta.get("fields") or []:
			if field.get("fieldtype") != "Table":
				continue
			child = first_line(field.get("options"))
			if not child:
				continue
			found.setdefault(child, [])
			if parent not in found[child]:
				found[child].append(parent)
	return found


def choose_primary(metas):
	for meta in metas:
		if meta.get("_path", "").endswith("vehicle_sales/doctype/vehicle_unit/vehicle_unit.json"):
			return meta
	return metas[0]


def opening(meta, parents):
	custom = PURPOSES.get(meta.get("name"))
	if custom:
		return custom
	name = meta.get("name")
	module = meta.get("module") or "AutoDS"
	if meta.get("istable"):
		if parents:
			return f"{name} is a table on {join_names(parents)}."
		return f"{name} is a child table."
	if meta.get("issingle"):
		return f"{name} is the single settings record for {module}."
	return f"{name} is a form in {module}."


def describe(field, by_name, known_names):
	fieldtype = field.get("fieldtype") or ""
	options = field.get("options") or ""
	if fieldtype == "Link":
		target = first_line(options)
		return f"Link to {clean(target)}." if target else "Link."
	if fieldtype == "Table":
		target = first_line(options)
		if not target:
			return "Table."
		if target in known_names:
			return f"Table of [{clean(target)}]({url_for(target)})."
		return f"Table of {clean(target)}."
	if fieldtype == "Select":
		choices = select_choices(options)
		if not choices:
			return "Select."
		return "Choices: " + ", ".join(clean(choice) for choice in choices) + "."
	if fieldtype == "Dynamic Link":
		source = by_name.get(first_line(options))
		source_label = field_label(source) if source else first_line(options)
		if source_label:
			return f"Dynamic link. The document type is taken from {clean(source_label)}."
		return "Dynamic link."
	if fieldtype == "Currency":
		return "Currency."
	if fieldtype == "Percent":
		return "Percent."
	if fieldtype == "Float":
		return "Number."
	if fieldtype == "Int":
		return "Whole number."
	if fieldtype == "Check":
		return "Checkbox."
	if fieldtype == "Date":
		return "Date."
	if fieldtype == "Datetime":
		return "Date and time."
	if fieldtype == "Time":
		return "Time."
	if fieldtype == "Attach Image":
		return "Image file."
	if fieldtype == "Attach":
		return "File."
	if fieldtype == "HTML":
		return "Shown on the form."
	if fieldtype == "Icon":
		return "Icon."
	return "Text."


def field_lines(meta, known_names):
	fields = content_fields(meta)
	if not fields:
		return ["The name is the record. There are no other fields."]
	by_name = {field.get("fieldname"): field for field in meta.get("fields") or []}
	labels = [field_label(field) for field in fields]
	repeated = {label for label in labels if labels.count(label) > 1}
	lines = []
	for field in fields:
		label = field_label(field)
		shown = clean(label)
		if label in repeated and field.get("fieldname"):
			shown = f"{shown} ({clean(field['fieldname'])})"
		flags = []
		if field.get("reqd"):
			flags.append("required")
		if field.get("read_only"):
			flags.append("read only")
		if field.get("hidden"):
			flags.append("hidden")
		suffix = f" ({', '.join(flags)})" if flags else ""
		sentence = f"- **{shown}**{suffix}. {describe(field, by_name, known_names)}"
		description = clean(field.get("description"))
		if description:
			sentence = f"{sentence} {description}"
		lines.append(sentence)
	return lines


def render_page(name, metas, parents, known_names):
	primary = choose_primary(metas)
	others = [meta for meta in metas if meta.get("_path") != primary.get("_path")]
	lines = [
		"---",
		f"title: {json.dumps(name, ensure_ascii=False)}",
		"sitemap: 0",
		"no_cache: 1",
		"---",
		"",
		f"# {name}",
		"",
		opening(primary, parents.get(name) or []),
		"",
		MONEY,
		"",
		"## Fields",
		"",
		*field_lines(primary, known_names),
	]
	if others:
		lines.extend(["", "## Legacy stub", "", STUB_INTRO, ""])
		for other in others:
			lines.extend(field_lines(other, known_names))
	lines.extend(
		[
			"",
			"All forms are listed on the [AutoDS documentation index](/autods-docs).",
			"",
		]
	)
	return "\n".join(lines)


def render_index(catalog):
	order = module_order()
	grouped = {module: [] for module in order}
	for meta in catalog:
		module = meta.get("module") or "AutoDS"
		grouped.setdefault(module, [])
		if meta.get("name") not in [row.get("name") for row in grouped[module]]:
			grouped[module].append(meta)
	lines = [
		"---",
		'title: "AutoDS"',
		"sitemap: 0",
		"no_cache: 1",
		"---",
		"",
		"# AutoDS",
		"",
		"These pages describe the AutoDS forms.",
		"",
		"On a saved document, open Menu and choose Documentation. "
		"The same item is on the list Menu. Any desk user who can open the form "
		"or the list can use it. Frappe hides the form Menu until the document has been saved.",
		"",
		MONEY,
		"",
	]
	for module in grouped:
		rows = grouped[module]
		if not rows:
			continue
		lines.extend([f"## {module}", ""])
		for meta in sorted(rows, key=lambda row: row.get("name") or ""):
			name = meta.get("name")
			path = meta.get("_path") or ""
			note = ""
			if path.endswith("autods/autods/doctype/vehicle_unit/vehicle_unit.json"):
				note = " (legacy file)"
			elif meta.get("istable"):
				note = " (table)"
			elif meta.get("issingle"):
				note = " (settings)"
			lines.append(f"- [{name}]({url_for(name)}){note}")
		lines.append("")
	return "\n".join(lines)


def rendered_pages(catalog=None):
	catalog = catalog if catalog is not None else load_catalog()
	known = {meta.get("name") for meta in catalog}
	parents = parents_for(catalog)
	by_name = {}
	for meta in catalog:
		by_name.setdefault(meta.get("name"), []).append(meta)
	pages = {"index.md": render_index(catalog)}
	for name in sorted(by_name):
		pages[f"{slug(name)}.md"] = render_page(name, by_name[name], parents, known)
	return pages


def insert_documentation(raw, url):
	line = f' "documentation": "{url}",\n'
	if DOC_LINE.search(raw):
		return DOC_LINE.sub(line, raw, count=1)
	needle = '"doctype": "DocType",\n'
	if needle not in raw:
		raise RuntimeError("DocType JSON has no doctype key")
	return raw.replace(needle, needle + line, 1)


def sync():
	catalog = load_catalog()
	pages = rendered_pages(catalog)
	DOCS_DIR.mkdir(parents=True, exist_ok=True)
	expected = set(pages)
	for path in DOCS_DIR.glob("*.md"):
		if path.name not in expected:
			path.unlink()
	for name, text in pages.items():
		target = DOCS_DIR / name
		if not target.exists() or target.read_text(encoding="utf-8") != text:
			target.write_text(text, encoding="utf-8")
	for meta in catalog:
		path = REPO / meta["_path"]
		raw = path.read_text(encoding="utf-8")
		updated = insert_documentation(raw, url_for(meta["name"]))
		json.loads(updated)
		if updated != raw:
			path.write_text(updated, encoding="utf-8")
	return pages


if __name__ == "__main__":
	written = sync()
	print(f"{len(written)} pages")
