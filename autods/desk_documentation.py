# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""User pages for every AutoDS DocType.

This module does not import Frappe. Frappe reads the DocType property
``documentation`` and opens that URL from the form Menu and the list Menu.
Running this module rewrites the pages under ``www/autods-docs``.
Each page uses ``autods/templates/autods_docs.html``. The sentences describe
the desk, so a page does not carry a screenshot.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

APP = Path(__file__).resolve().parent
REPO = APP.parent
DOCS_DIR = APP / "www" / "autods-docs"
PREFIX = "/autods-docs"
BASE_TEMPLATE = "autods/templates/autods_docs.html"
LAYOUT = frozenset({"Section Break", "Column Break", "Tab Break"})
LEGACY_VEHICLE_UNIT = "autods/autods/doctype/vehicle_unit/vehicle_unit.json"
DOC_LINE = re.compile(r'^ "documentation": "[^"]*",\n', re.M)
FIGURE = re.compile(r"\d|[₱$€£¥]|PHP")
FIELDTYPE_WORD = re.compile(
	r"\b(?:Currency|Float|Data|Int|Percent|Checkbox|Choices|Whole number|Dynamic Link|Link to)\b",
	re.IGNORECASE,
)

PURPOSES = {
	"Assignment": (
		"Records which User is responsible for a vehicle sale. "
		"The quote, the order, and the delivery keep their own Sales Person link."
	),
	"Customer Notice": "Records a notice for one service appointment or one Sales Invoice.",
	"Delivery Checklist Item": ("A checklist line the delivery and the pre-delivery inspection can tick."),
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
	"Parts Demand Suggestion": (
		"Records a suggested quantity for one Item. "
		"The quantity is a count. The quantity on hand stays on the Item."
	),
	"Parts Supersession": (
		"Which part replaces another. The two parts have to be different items. "
		"The quantity on hand stays on the Item."
	),
	"Pre-Delivery Inspection": (
		"The inspection a salesperson fills before delivery. "
		"The workshop inspection is Service Inspection. "
		"The checklist is loaded from Delivery Checklist Item."
	),
	"Pre-Delivery Inspection Checklist": (
		"A checklist line the salesperson ticks on Pre-Delivery Inspection."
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
	"Test Drive": (
		"Records a drive. The desk names the unit, one Customer or a prospect name, "
		"the User, and when the drive starts. The prospect name is text the desk types."
	),
	"Trade In": (
		"Records the used unit taken against a sale, with the appraisal facts. "
		"Customer is the person selling the used vehicle. Blank is allowed. "
		"The Sales Invoice link is where the allowance is invoiced. "
		"The Journal Entry link is the allowance journal the desk types."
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
		"Vehicle Unit is the vehicle in stock. "
		"Plate, engine, and chassis are on this form. "
		"The quantity for the unit is this record."
	),
	"VIN Decode": (
		"Records a decode for one Vehicle Unit. "
		"The controller writes the make, the model, and the year as text. "
		"The unit code stays the chassis. VINCheck stays unchanged."
	),
	"VINCheck": "A stored VIN lookup. The vehicle in stock is Vehicle Unit.",
	"Warranty Claim": (
		"Records a warranty claim for a sold unit and a repair order. "
		"The Sales Invoice link is where warranty money is invoiced."
	),
	"Workshop Load Suggestion": (
		"Records a suggested job count for one date. " "The count is a number of jobs. It is not an amount."
	),
	"Principal Settings": (
		"The brand shown as the Principal Management desk icon name, "
		"the dealer site identity, and the connections to the principal site."
	),
	"Principal Order": ("The dealer request to the principal. " "Rates stay on the Purchase Order."),
	"Principal Advisory": "A recall, campaign, bulletin, or circular from the principal.",
	"Principal Coverage Rule": "Coverage text for a vehicle make. The repair order keeps the coverage used on the job.",
	"Principal Catalog Row": "An inbound make, model, variant, or item waiting for the desk to accept.",
	"Principal Sync Log": "One handshake or sync attempt. The log stores no secret.",
}

MODULE_NOTES = {
	"AutoDS": "Shared masters used across the desk.",
	"Vehicle Sales": "The sale of a vehicle.",
	"Service": "The workshop visit, from the appointment to the gate pass.",
	"Spareparts": "Which part fits a vehicle. The quantity on hand stays on the Item.",
	"Sales and Pricing": "Insurance companies and the name of a pricing approach.",
	"Principal Management": (
		"The dealer connection to the principal, with orders, advisories, and the brand on the desk icon."
	),
}

CHECKS = {
	"Parts Supersession": (
		"Original Part and Superseded Part are both required.",
		"Original Part and Superseded Part must be different items. A part cannot replace itself.",
		"An Active Direct Replacement that is not Two-Way cannot close a cycle. "
		"The chain has to end on a part that does not lead back to the original part.",
		"Upgrade, Downgrade, and Alternative are saved without that chain check. "
		"A Two-Way record is saved without that chain check. "
		"An Inactive record is saved without that chain check.",
	),
}

EXTRAS = {
	"Vehicle Sales Quote": (
		"When the quote is submitted and status is not Cancelled, Lost, Expired, or Ordered, "
		"the form shows Create → Sales Order, which opens a Vehicle Sales Order.",
		"The accessories row is added on the quote, in Accessories.",
		"The Vehicle Unit list hides Sold units. Saving or submitting a quote that names a Sold unit is refused.",
	),
	"Repair Estimate": (
		"Actions → Approve is on the form while the estimate is submitted and status is Submitted. "
		"Service Manager and System Manager can approve.",
		"Create → Repair Order is on the form while the estimate is submitted, status is Submitted "
		"or Approved, and no repair order is linked. The form asks for at least one charge line "
		"before it creates the order.",
		"When a repair order is linked, the form shows View → Open Repair Order.",
	),
	"Job Card": (
		"Create Material Request is on the form. It asks stock for the spareparts on this job. "
		"The Material Request is submitted when the user may submit Material Request. "
		"Otherwise the draft stays, and parts are issued only after that request is submitted.",
	),
	"Pre-Delivery Inspection": (
		"When the checklist is empty, the form loads every Delivery Checklist Item. "
		"Load Checklist adds any master line that is not already on the inspection.",
	),
	"Service Appointment": ("Cancel asks for the reason.",),
}


def page_frontmatter(title: str, *, breadcrumbs: bool) -> list[str]:
	lines = [
		"---",
		f"title: {json.dumps(title, ensure_ascii=False)}",
		f"base_template: {json.dumps(BASE_TEMPLATE, ensure_ascii=False)}",
	]
	if breadcrumbs:
		lines.append("add_breadcrumbs: 1")
	lines.extend(["sitemap: 0", "no_cache: 1", "---", ""])
	return lines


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


def show(value) -> str:
	text = " ".join(str(value or "").replace("\r", " ").split())
	return text.replace("{{", "&#123;&#123;").replace("{%", "&#123;%")


def first_line(options) -> str:
	for line in str(options or "").splitlines():
		if line.strip():
			return line.strip()
	return ""


def select_choices(options) -> list[str]:
	return [line.strip() for line in str(options or "").splitlines() if line.strip()]


def join_names(names) -> str:
	names = [name for name in names if name]
	if not names:
		return ""
	if len(names) == 1:
		return names[0]
	if len(names) == 2:
		return f"{names[0]} and {names[1]}"
	return ", ".join(names[:-1]) + ", and " + names[-1]


def linked_name(target: str, known: set[str]) -> str:
	target = show(target)
	if target in known:
		return f"[{target}]({url_for(target)})"
	return target


def choose_primary(metas):
	for meta in metas:
		if (meta.get("_path") or "").endswith("vehicle_sales/doctype/vehicle_unit/vehicle_unit.json"):
			return meta
	return metas[0]


def child_parents(catalog):
	found = {}
	for meta in catalog:
		parent = meta.get("name")
		by_name = {field.get("fieldname"): field for field in meta.get("fields") or []}
		for fieldname in meta.get("field_order") or []:
			field = by_name.get(fieldname)
			if not field or field.get("fieldtype") != "Table":
				continue
			child = show(first_line(field.get("options")))
			if not child:
				continue
			row = {"parent": parent, "label": show(field.get("label"))}
			bucket = found.setdefault(child, [])
			if row not in bucket:
				bucket.append(row)
	return found


def split_sentences(text: str) -> list[str]:
	return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part.strip()]


def plain_definition(name: str, opening: str) -> str:
	"""Turn a stored purpose into one plain sentence."""
	text = opening.strip()
	if text.startswith(name):
		return text
	lowered = text[:1].lower() + text[1:]
	if text.startswith(("Records ", "Names ")):
		return f"{name} {lowered}"
	if text.startswith("Which "):
		return f"{name} records {lowered}"
	if text.startswith(("Parts ", "Operations ")):
		return f"{name} lists {lowered}"
	if text.startswith(("Workshop ", "Work ", "Handover ", "Receipt ")):
		return f"{name} is for {lowered}"
	return f"{name} is {lowered}"


def intro_paragraphs(meta):
	name = meta.get("name")
	module = meta.get("module") or "AutoDS"
	purpose = PURPOSES.get(name)
	if not purpose:
		article = "an" if module[:1].lower() in "aeiou" else "a"
		opening = f"{name} is {article} {module} form."
		when = (
			None if meta.get("issingle") else (f"The desk opens the {name} list to add or update the record.")
		)
		return opening, when
	parts = split_sentences(show(purpose))
	opening = plain_definition(name, parts[0])
	rest = " ".join(parts[1:]).strip()
	if rest:
		return opening, rest
	if meta.get("issingle"):
		return opening, None
	return opening, f"The desk opens the {name} list to add or update the record."


def prerequisite_lines(meta, known: set[str]) -> list[str]:
	by_name = {field.get("fieldname"): field for field in meta.get("fields") or []}
	seen = []
	for fieldname in meta.get("field_order") or []:
		field = by_name.get(fieldname)
		if not field or field.get("fieldtype") != "Link" or not field.get("reqd"):
			continue
		target = show(first_line(field.get("options")))
		if not target or target in seen:
			continue
		seen.append(target)
	lines = ["## Prerequisites", ""]
	if not seen:
		lines.append("No other record is required.")
	else:
		lines.append("Create these records first.")
		lines.append("")
		lines.extend(f"- {linked_name(target, known)}" for target in seen)
	lines.append("")
	return lines


def child_steps(parents) -> list[str]:
	if not parents:
		return [
			"Open the parent form.",
			"Add a row in the table.",
			"Fill the row.",
			"Save the parent.",
		]
	if len(parents) == 1:
		parent = parents[0]["parent"]
		label = parents[0]["label"]
		where = f"in {label} on {parent}" if label else f"in the table on {parent}"
		return [
			f"Open {parent}.",
			f"Add a row {where}.",
			"Fill the row.",
			f"Save {parent}.",
		]
	names = []
	places = []
	for row in parents:
		if row["parent"] not in names:
			names.append(row["parent"])
		if row["label"]:
			places.append(f"in {row['label']} on {row['parent']}")
		else:
			places.append(f"in the table on {row['parent']}")
	return [
		f"Open {join_names(names)}.",
		f"Add a row {join_names(places)}.",
		"Fill the row.",
		"Save the parent.",
	]


def procedure_lines(meta, parents) -> list[str]:
	name = meta.get("name")
	if meta.get("istable"):
		heading = "## How to add a row"
		steps = child_steps(parents)
		lead = "Add the row on the parent."
	elif meta.get("issingle"):
		heading = f"## How to open {name}"
		steps = [f"Open {name}.", "Fill the form.", "Save."]
		lead = "Open the form, then save it."
	else:
		heading = f"## How to create {name}"
		steps = [
			f"Open the {name} list.",
			f"Add {name}.",
			"Fill the form.",
			"Save.",
		]
		if meta.get("is_submittable"):
			lead = "Add the record, save it, and submit it."
		else:
			lead = "Add the record, then save it."
	if meta.get("is_submittable"):
		steps.append("Submit.")
	lines = [heading, "", lead, ""]
	lines.extend(f"{index}. {step}" for index, step in enumerate(steps, start=1))
	lines.append("")
	extras = EXTRAS.get(name, ())
	if extras:
		lines.extend(["### Also on this form", ""])
		for extra in extras:
			lines.append(extra)
			lines.append("")
	return lines


def desk_label(field, section: str, tab: str) -> str:
	if field.get("fieldname") == "dashboard_html":
		return "Dashboard"
	label = show(field.get("label"))
	if label:
		return label
	if section:
		return section
	if tab:
		return tab
	return field.get("fieldname") or ""


def usable_description(value) -> str:
	text = show(value)
	if not text or FIGURE.search(text) or FIELDTYPE_WORD.search(text):
		return ""
	if text[-1] not in ".!?":
		text += "."
	return text


def field_map(meta):
	return {field.get("fieldname"): field for field in meta.get("fields") or []}


def layout_events(meta):
	"""Walk ``field_order``. Headings follow labeled tabs and sections only."""
	by_name = field_map(meta)
	tab = ""
	section = ""
	tab_open = False
	events = []
	fields = []
	for fieldname in meta.get("field_order") or []:
		field = by_name.get(fieldname)
		if not field:
			continue
		fieldtype = field.get("fieldtype") or ""
		if fieldtype == "Tab Break":
			tab_open = True
			tab = show(field.get("label"))
			section = ""
			if tab:
				events.append(("h", 2, tab))
			continue
		if fieldtype == "Section Break":
			section = show(field.get("label"))
			if section:
				events.append(("h", 3 if tab_open else 2, section))
			continue
		if fieldtype == "Column Break":
			continue
		fields.append((field, tab, section))
		events.append(("f", len(fields) - 1))
	labels = [desk_label(field, section, tab) for field, tab, section in fields]
	counts = {}
	for label in labels:
		counts[label] = counts.get(label, 0) + 1
	return events, fields, counts


def select_body(meta, field) -> str:
	choices = [show(choice) for choice in select_choices(field.get("options"))]
	if not choices:
		return "It is filled on this form."
	if (
		meta.get("name") == "Test Drive"
		and field.get("fieldname") == "status"
		and choices == ["Draft", "Submitted"]
	):
		return "It is Draft, then Submitted."
	sentence = f"It is {join_names(choices)}."
	if meta.get("name") == "Repair Estimate" and field.get("fieldname") == "status":
		sentence += (
			" Submit, Approve, and Create Repair Order set it. Approved comes from the Approve button."
		)
	return sentence


def generated_body(meta, field, by_name, known: set[str]) -> str:
	fieldtype = field.get("fieldtype") or ""
	if meta.get("name") == "Repair Order" and field.get("fieldname") == "next_pms_date":
		return "It is the next preventive-maintenance date. It is filled on this form."
	if fieldtype == "Select":
		return select_body(meta, field)
	if fieldtype in {"Link", "Table"}:
		target = show(first_line(field.get("options")))
		if target:
			return f"It names {linked_name(target, known)}."
		return "It is filled on this form."
	if fieldtype == "Dynamic Link":
		source = by_name.get(first_line(field.get("options")))
		source_label = ""
		if source:
			source_label = show(source.get("label")) or first_line(field.get("options"))
		if source_label:
			return f"It follows {source_label}, the field that holds the document type."
		return "It follows the field that holds the document type."
	if fieldtype == "HTML":
		return "It is shown on the form."
	if fieldtype == "Check":
		return "It is a tick on this form."
	if fieldtype in {"Attach", "Attach Image"}:
		return "It is a file on this form."
	return "It is filled on this form."


def field_subject(field, tab: str, section: str, repeated: bool, legacy: bool) -> str:
	shown = desk_label(field, section, tab)
	text = shown
	label = show(field.get("label"))
	fieldname = field.get("fieldname") or ""
	if not label and fieldname and shown != fieldname:
		text = f"{shown} ({fieldname})"
	if repeated:
		place = section or tab
		if place:
			text = f"{text} in {place}"
	if legacy:
		text = f"{text} on the legacy file"
	return text


def field_sentence(meta, field, by_name, known, tab, section, repeated, legacy) -> str:
	subject = field_subject(field, tab, section, repeated, legacy)
	flags = []
	if field.get("reqd"):
		flags.append("required")
	if field.get("read_only"):
		flags.append("read only")
	if field.get("hidden"):
		body = "It is not shown on the form."
	else:
		body = usable_description(field.get("description")) or generated_body(meta, field, by_name, known)
	if flags:
		return f"{subject} is {join_names(flags)}. {body}"
	if body.startswith("It "):
		return f"{subject} {body[3:]}"
	return f"{subject}. {body}"


def append_fields(lines, meta, known: set[str], legacy: bool = False):
	events, fields, counts = layout_events(meta)
	by_name = field_map(meta)
	emitted = []
	for event in events:
		if event[0] == "h":
			if legacy:
				continue
			_, level, text = event
			while emitted and emitted[-1][0] == "h" and emitted[-1][1] >= level:
				emitted.pop()
			emitted.append(("h", level, text))
			continue
		field, tab, section = fields[event[1]]
		label = desk_label(field, section, tab)
		sentence = field_sentence(
			meta,
			field,
			by_name,
			known,
			tab,
			section,
			counts[label] > 1,
			legacy,
		)
		if not legacy and not any(item[0] == "h" for item in emitted):
			emitted.append(("h", 2, "Fields"))
		emitted.append(("p", sentence))
	while emitted and emitted[-1][0] == "h":
		emitted.pop()
	for item in emitted:
		if item[0] == "h":
			lines.append("#" * item[1] + " " + item[2])
			lines.append("")
		else:
			lines.append(item[1])
			lines.append("")


def names_sales_invoice(meta) -> bool:
	by_name = field_map(meta)
	for fieldname in meta.get("field_order") or []:
		field = by_name.get(fieldname)
		if (
			field
			and field.get("fieldtype") == "Link"
			and show(first_line(field.get("options"))) == "Sales Invoice"
		):
			return True
	for row in meta.get("links") or []:
		if show(row.get("link_doctype")) == "Sales Invoice":
			return True
	return False


def check_lines(name: str) -> list[str]:
	rows = CHECKS.get(name)
	if not rows:
		return []
	lines = ["## Checks", ""]
	for row in rows:
		lines.append(row)
		lines.append("")
	return lines


def related_lines(meta, parents, known: set[str]) -> list[str]:
	items = []
	seen = set()

	def add(key, text):
		if not key or key in seen:
			return
		seen.add(key)
		items.append(text)

	for row in parents:
		add(row["parent"], linked_name(row["parent"], known))
	by_name = field_map(meta)
	for fieldname in meta.get("field_order") or []:
		field = by_name.get(fieldname)
		if not field or field.get("fieldtype") != "Table":
			continue
		target = show(first_line(field.get("options")))
		if target in known:
			add(target, linked_name(target, known))
	for row in meta.get("links") or []:
		target = show(row.get("link_doctype"))
		if target in known:
			add(target, linked_name(target, known))
	if names_sales_invoice(meta):
		add("Sales Invoice", "Sales Invoice")
	lines = ["## Related", "", "Other pages for this form.", ""]
	lines.extend(f"- {item}" for item in items)
	lines.append("- [AutoDS documentation index](/autods-docs)")
	lines.append("")
	return lines


def legacy_lines(metas, known: set[str]) -> list[str]:
	lines = [
		"## Legacy file",
		"",
		"The file autods/autods/doctype/vehicle_unit is not the inventory record. "
		"The desk form is the Vehicle Sales Vehicle Unit.",
		"",
	]
	for meta in metas:
		append_fields(lines, meta, known, legacy=True)
	return lines


def render_page(name, metas, parents, known: set[str]) -> str:
	primary = choose_primary(metas)
	others = [meta for meta in metas if meta.get("_path") != primary.get("_path")]
	opening, when = intro_paragraphs(primary)
	lines = page_frontmatter(name, breadcrumbs=True)
	lines.extend(
		[
			f"# {name}",
			"",
			f"**{opening}**",
			"",
		]
	)
	if when:
		lines.append(when)
		lines.append("")
	lines.extend(prerequisite_lines(primary, known))
	lines.extend(procedure_lines(primary, parents.get(name) or []))
	append_fields(lines, primary, known, legacy=False)
	lines.extend(check_lines(name))
	lines.extend(related_lines(primary, parents.get(name) or [], known))
	if others:
		lines.extend(legacy_lines(others, known))
	return "\n".join(lines)


def index_note(meta, parents) -> str:
	path = meta.get("_path") or ""
	if path.endswith(LEGACY_VEHICLE_UNIT):
		return " — the vehicle in stock is Vehicle Sales → Vehicle Unit"
	if meta.get("istable"):
		names = []
		for row in parents.get(meta.get("name")) or []:
			if row["parent"] not in names:
				names.append(row["parent"])
		if names:
			return " — row on " + join_names(names)
		return " — row"
	if meta.get("issingle"):
		return " (settings)"
	return ""


def render_index(catalog, parents) -> str:
	order = module_order()
	grouped = {module: [] for module in order}
	for meta in catalog:
		module = meta.get("module") or "AutoDS"
		grouped.setdefault(module, [])
		names = [row.get("name") for row in grouped[module]]
		if meta.get("name") not in names:
			grouped[module].append(meta)
	lines = page_frontmatter("AutoDS", breadcrumbs=False)
	lines.extend(
		[
			"# AutoDS",
			"",
			"**These pages describe the AutoDS forms.**",
			"",
			"## Open a page",
			"",
			"On a saved document, open Menu and choose Documentation.",
			"",
			"The same item is on the list Menu.",
			"",
			"Any desk user who can open the form or the list can use it.",
			"",
		]
	)
	for module, rows in grouped.items():
		if not rows:
			continue
		lines.extend([f"## {module}", ""])
		note = MODULE_NOTES.get(module)
		if note:
			lines.append(note)
			lines.append("")
		for meta in sorted(rows, key=lambda row: row.get("name") or ""):
			name = meta.get("name")
			lines.append(f"- [{name}]({url_for(name)}){index_note(meta, parents)}")
		lines.append("")
	return "\n".join(lines)


def rendered_pages(catalog=None):
	catalog = catalog if catalog is not None else load_catalog()
	known = {meta.get("name") for meta in catalog}
	parents = child_parents(catalog)
	by_name = {}
	for meta in catalog:
		by_name.setdefault(meta.get("name"), []).append(meta)
	pages = {"index.md": render_index(catalog, parents)}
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
