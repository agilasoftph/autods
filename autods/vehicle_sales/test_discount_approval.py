# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Discount Approval follows ADR-046.

This file reads the DocType JSON, the controller, and the form script, and it
imports ``discount_approval_rules``, which does not import Frappe. A bench that
has already loaded Frappe is left alone.
"""

import json
import unittest
from pathlib import Path

from autods.vehicle_sales.discount_approval_rules import (
	DRAFT,
	SUBMITTED,
	DiscountApprovalError,
	evaluate_discount_approval,
)

VEHICLE_SALES = Path(__file__).resolve().parent
APP = VEHICLE_SALES.parent
APPROVAL_JSON = VEHICLE_SALES / "doctype" / "discount_approval" / "discount_approval.json"
APPROVAL_PY = VEHICLE_SALES / "doctype" / "discount_approval" / "discount_approval.py"
APPROVAL_JS = VEHICLE_SALES / "doctype" / "discount_approval" / "discount_approval.js"
RULES_PY = VEHICLE_SALES / "discount_approval_rules.py"
UNIT_JSON = VEHICLE_SALES / "doctype" / "vehicle_unit" / "vehicle_unit.json"
MODULES_TXT = APP / "modules.txt"
HOOKS_PY = APP / "hooks.py"
WORKSPACE = VEHICLE_SALES / "workspace" / "vehicle_sales" / "vehicle_sales.json"

NEED_ONE = "Set a Vehicle Sales Quote or a Vehicle Sales Order."
NOT_BOTH = "Set a Vehicle Sales Quote or a Vehicle Sales Order, not both."

MONEY_AND_IDENTITY = (
	"discount_amount",
	"additional_discount_percentage",
	"fee",
	"incentive",
	"holdback",
	"premium",
	"amortization",
	"plate_no",
	"chassis_number",
	"engine_number",
	"code",
)

UNIT_FIELD_ORDER = [
	"code",
	"description",
	"item",
	"customer",
	"plate_no",
	"image",
	"ownership",
	"company",
	"ownership_ambiguous",
	"column_break_1",
	"make",
	"model",
	"variant",
	"year_model",
	"edition",
	"color",
	"engine_number",
	"chassis_number",
	"column_break_2",
	"status",
	"transmission_type",
	"drive_type",
	"fuel_type",
	"body_type",
	"specifications_tab",
	"specifications",
	"vehicle_sales_tab",
	"purchase_date",
	"purchase_price",
	"current_cost",
	"warehouse",
	"column_break_trans",
	"vehicle_receiving",
	"vehicle_delivery_note",
	"sales_invoice",
	"purchase_receipt",
	"delivery_note",
	"cost_section",
	"total_accessory_cost",
	"total_unit_cost",
	"configuration_tab",
	"accessories",
	"insurance_tab",
]

CONTROLLER_BANNED = (
	"session",
	"frappe.whitelist",
	"frappe.db.set_value",
	".save(",
	"insert(",
	"GL Entry",
	"Journal Entry",
	"Payment Entry",
	"Stock Entry",
	"Vehicle Cost Ledger",
)


def _meta():
	return json.loads(APPROVAL_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _approval(**overrides):
	values = {
		"vehicle_sales_quote": "Q-1",
		"quote_found": True,
		"quote_docstatus": 0,
		"quote_customer_name": "Ada",
		"quote_vehicle_unit": "UNIT-1",
		"vehicle_sales_order": None,
		"order_found": False,
		"order_docstatus": None,
		"order_customer_name": None,
		"order_vehicle_unit": None,
		"unit_found": True,
		"sales_invoice": None,
		"invoice_found": False,
		"invoice_docstatus": None,
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_discount_approval(**values)


class TestDiscountApprovalDocument(unittest.TestCase):
	def test_doctype_is_a_submittable_discount_approval_series(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Discount Approval")
		self.assertEqual(meta["module"], "Vehicle Sales")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(meta.get("track_changes"), 1)
		self.assertEqual(meta["autoname"], "naming_series:")
		series = _field(meta, "naming_series")
		self.assertEqual(series["options"], "DA-.YYYY.-")
		self.assertEqual(series["reqd"], 1)

	def test_fields_are_the_adr_046_list(self):
		self.assertEqual(
			_meta()["field_order"],
			[
				"naming_series",
				"vehicle_sales_quote",
				"vehicle_sales_order",
				"customer_name",
				"vehicle_unit",
				"column_break_status",
				"status",
				"sales_invoice",
				"connections_tab",
			],
		)

	def test_quote_and_order_are_list_filters(self):
		meta = _meta()
		quote = _field(meta, "vehicle_sales_quote")
		order = _field(meta, "vehicle_sales_order")
		self.assertEqual(quote["fieldtype"], "Link")
		self.assertEqual(order["fieldtype"], "Link")
		self.assertEqual(quote["options"], "Vehicle Sales Quote")
		self.assertEqual(order["options"], "Vehicle Sales Order")
		for field in (quote, order):
			self.assertFalse(field.get("reqd"))
			self.assertEqual(field.get("in_list_view"), 1)
			self.assertEqual(field.get("in_standard_filter"), 1)
			self.assertFalse(field.get("allow_on_submit"))
			self.assertFalse(field.get("no_copy"))

	def test_customer_and_unit_are_read_only_copies(self):
		meta = _meta()
		customer = _field(meta, "customer_name")
		unit = _field(meta, "vehicle_unit")
		self.assertEqual(customer["fieldtype"], "Data")
		self.assertEqual(customer["label"], "Customer Name")
		self.assertEqual(unit["fieldtype"], "Link")
		self.assertEqual(unit["options"], "Vehicle Unit")
		for field in (customer, unit):
			self.assertEqual(field.get("read_only"), 1)
			self.assertEqual(field.get("in_list_view"), 1)
			self.assertEqual(field.get("in_standard_filter"), 1)
			self.assertNotIn("fetch_from", field)
			self.assertNotIn("allow_on_submit", field)
			self.assertNotIn("no_copy", field)

	def test_status_is_draft_then_submitted(self):
		status = _field(_meta(), "status")
		self.assertEqual(status["options"], "Draft\nSubmitted")
		self.assertEqual(status.get("default"), "Draft")
		self.assertEqual(status.get("read_only"), 1)
		self.assertEqual(status.get("no_copy"), 1)
		self.assertFalse(status.get("allow_on_submit"))

	def test_invoice_is_optional(self):
		invoice = _field(_meta(), "sales_invoice")
		self.assertEqual(invoice["fieldtype"], "Link")
		self.assertEqual(invoice["options"], "Sales Invoice")
		self.assertFalse(invoice.get("reqd"))
		self.assertFalse(invoice.get("allow_on_submit"))
		self.assertFalse(invoice.get("no_copy"))

	def test_money_identity_and_child_tables_are_absent(self):
		meta = _meta()
		fieldtypes = {field["fieldtype"] for field in meta["fields"]}
		for fieldtype in ("Currency", "Percent", "Float", "Table"):
			self.assertNotIn(fieldtype, fieldtypes)
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		for forbidden in MONEY_AND_IDENTITY:
			self.assertNotIn(forbidden, fieldnames)
		links = {field["options"] for field in meta["fields"] if field["fieldtype"] == "Link"}
		self.assertEqual(
			links,
			{"Vehicle Sales Quote", "Vehicle Sales Order", "Vehicle Unit", "Sales Invoice"},
		)

	def test_controller_writes_the_party_and_cancel_sets_status(self):
		source = APPROVAL_PY.read_text(encoding="utf-8")
		self.assertIn("def validate(self):", source)
		self.assertIn("def before_submit(self):", source)
		self.assertIn("self._apply(submitting=False)", source)
		self.assertIn("self._apply(submitting=True)", source)
		self.assertIn("evaluate_discount_approval", source)
		self.assertIn("self.status = decision.status", source)
		self.assertIn("self.customer_name = decision.customer_name", source)
		self.assertIn("self.vehicle_unit = decision.vehicle_unit", source)
		self.assertIn('db_set("status"', source)
		self.assertNotIn("self.customer_name", source.split("def on_cancel", 1)[1].split("def _apply", 1)[0])
		for word in CONTROLLER_BANNED:
			self.assertNotIn(word, source)

	def test_permissions_are_system_manager_and_sales_user(self):
		rows = _meta()["permissions"]
		self.assertEqual([row["role"] for row in rows], ["System Manager", "Sales User"])
		for row in rows:
			for key in ("read", "write", "create", "submit", "cancel", "amend"):
				self.assertEqual(row[key], 1)
			self.assertNotIn("if_owner", row)
		by_role = {row["role"]: row for row in rows}
		self.assertEqual(by_role["System Manager"]["delete"], 1)
		self.assertFalse(by_role["Sales User"].get("delete"))

	def test_no_new_module_hook_icon_or_route(self):
		modules = [
			line.strip() for line in MODULES_TXT.read_text(encoding="utf-8").splitlines() if line.strip()
		]
		self.assertEqual(
			modules,
			["AutoDS", "Vehicle Sales", "Service", "Spareparts", "Sales and Pricing", "Principal Management"],
		)
		self.assertNotIn("Discount Approval", HOOKS_PY.read_text(encoding="utf-8"))
		self.assertFalse((APP / "desktop_icon" / "discount_approval.json").exists())

	def test_workspace_adds_one_shortcut_on_its_own_row(self):
		workspace = json.loads(WORKSPACE.read_text(encoding="utf-8"))
		labels = [row["label"] for row in workspace["shortcuts"]]
		self.assertEqual(
			labels[:6],
			[
				"Vehicle Quotation",
				"Vehicle Sales Order",
				"Vehicle Delivery",
				"Sales Invoice",
				"Vehicle Receiving",
				"Discount Approval",
			],
		)
		added = next(row for row in workspace["shortcuts"] if row["label"] == "Discount Approval")
		self.assertEqual(added["type"], "DocType")
		self.assertEqual(added["link_to"], "Discount Approval")
		self.assertEqual(added["doc_view"], "List")
		self.assertEqual(added["color"], "Grey")
		self.assertEqual(added["stats_filter"], "[]")
		content = json.loads(workspace["content"])
		ids = [block["id"] for block in content]
		added_at = ids.index("vs_sc6")
		self.assertEqual(ids[added_at - 1], "vs_sc5")
		self.assertLess(added_at, ids.index("vs_h_ms"))
		block = content[added_at]
		self.assertEqual(block["type"], "shortcut")
		self.assertEqual(block["data"]["shortcut_name"], "Discount Approval")
		self.assertEqual(block["data"]["col"], 4)
		by_id = {item["id"]: item for item in content}
		self.assertEqual(
			[by_id[key]["data"]["col"] for key in ("vs_sc1", "vs_sc2", "vs_sc3")],
			[4, 4, 4],
		)
		self.assertEqual([by_id[key]["data"]["col"] for key in ("vs_sc4", "vs_sc5")], [6, 6])
		self.assertEqual(by_id["vs_h_ms"]["data"]["col"], 12)

	def test_vehicle_unit_link_shows_the_plate_and_adds_no_field(self):
		meta = json.loads(UNIT_JSON.read_text(encoding="utf-8"))
		self.assertEqual(meta.get("show_title_field_in_link"), 1)
		self.assertEqual(meta.get("title_field"), "plate_no")
		self.assertEqual(meta.get("autoname"), "field:code")
		self.assertEqual(meta["field_order"], UNIT_FIELD_ORDER)
		self.assertEqual(
			[row["role"] for row in meta["permissions"]],
			["System Manager", "Service User", "Service Manager"],
		)
		by_role = {row["role"]: row for row in meta["permissions"]}
		self.assertFalse(by_role["Service User"].get("write"))
		self.assertFalse(by_role["Service Manager"].get("write"))

	def test_form_script_copies_the_party_and_does_not_save(self):
		script = APPROVAL_JS.read_text(encoding="utf-8")
		for snippet in (
			"frappe.db.get_value",
			"set_value",
			"vehicle_sales_quote",
			"vehicle_sales_order",
			"customer_name",
			"vehicle_unit",
			"frm.doc[chosen]",
		):
			self.assertIn(snippet, script)
		self.assertIn('frm.set_value("customer_name", "")', script)
		self.assertIn('frm.set_value("vehicle_unit", "")', script)
		for banned in ("frm.save", "frappe.call", "whitelist", "session"):
			self.assertNotIn(banned, script)
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)


class TestDiscountApprovalRules(unittest.TestCase):
	def test_quote_only_stores_the_quote_party(self):
		decision = _approval(
			quote_docstatus=0,
			order_found=True,
			order_docstatus=2,
			order_customer_name="Other",
			order_vehicle_unit="OTHER-UNIT",
			vehicle_sales_order="",
		)
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.customer_name, "Ada")
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_order_only_stores_the_order_party(self):
		for order_docstatus in (0, 1):
			decision = _approval(
				vehicle_sales_quote="",
				quote_found=False,
				quote_customer_name="Quote Customer",
				quote_vehicle_unit="QUOTE-UNIT",
				vehicle_sales_order="O-1",
				order_found=True,
				order_docstatus=order_docstatus,
				order_customer_name="Order Customer",
				order_vehicle_unit="ORDER-UNIT",
			)
			self.assertEqual(decision.status, DRAFT)
			self.assertEqual(decision.customer_name, "Order Customer")
			self.assertEqual(decision.vehicle_unit, "ORDER-UNIT")

	def test_blank_source_party_stays_blank(self):
		for customer_name in (None, "", " "):
			decision = _approval(quote_customer_name=customer_name)
			self.assertEqual(decision.customer_name, "")
		decision = _approval(quote_vehicle_unit=" ", unit_found=False)
		self.assertEqual(decision.vehicle_unit, "")
		self.assertEqual(decision.customer_name, "Ada")

	def test_whitespace_quote_leaves_the_order(self):
		decision = _approval(
			vehicle_sales_quote="  ",
			quote_found=False,
			quote_customer_name="Quote Customer",
			quote_vehicle_unit="QUOTE-UNIT",
			vehicle_sales_order="O-1",
			order_found=True,
			order_docstatus=0,
			order_customer_name="Order Customer",
			order_vehicle_unit="ORDER-UNIT",
		)
		self.assertEqual(decision.customer_name, "Order Customer")
		self.assertEqual(decision.vehicle_unit, "ORDER-UNIT")

	def test_neither_link_raises(self):
		for quote, order in (("", ""), ("  ", None), (None, "  "), (" ", " ")):
			with self.assertRaises(DiscountApprovalError) as raised:
				_approval(
					vehicle_sales_quote=quote,
					vehicle_sales_order=order,
					quote_found=False,
					order_found=False,
					unit_found=False,
				)
			self.assertEqual(str(raised.exception), NEED_ONE)

	def test_both_links_raise(self):
		with self.assertRaises(DiscountApprovalError) as raised:
			_approval(
				vehicle_sales_quote="Q-1",
				vehicle_sales_order="O-1",
				order_found=True,
				order_docstatus=2,
			)
		self.assertEqual(str(raised.exception), NOT_BOTH)

	def test_missing_quote_raises(self):
		with self.assertRaises(DiscountApprovalError) as raised:
			_approval(quote_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Sales Quote was not found.")

	def test_missing_order_raises(self):
		with self.assertRaises(DiscountApprovalError) as raised:
			_approval(vehicle_sales_quote="", vehicle_sales_order="O-1", order_found=False, unit_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Sales Order was not found.")

	def test_cancelled_quote_raises(self):
		with self.assertRaises(DiscountApprovalError) as raised:
			_approval(quote_docstatus=2)
		self.assertEqual(str(raised.exception), "Vehicle Sales Quote is cancelled.")

	def test_cancelled_order_raises(self):
		with self.assertRaises(DiscountApprovalError) as raised:
			_approval(
				vehicle_sales_quote="",
				vehicle_sales_order="O-1",
				order_found=True,
				order_docstatus=2,
				unit_found=False,
			)
		self.assertEqual(str(raised.exception), "Vehicle Sales Order is cancelled.")

	def test_draft_and_submitted_source_pass(self):
		for quote_docstatus in (0, 1):
			self.assertEqual(_approval(quote_docstatus=quote_docstatus).status, DRAFT)

	def test_missing_unit_raises(self):
		with self.assertRaises(DiscountApprovalError) as raised:
			_approval(quote_vehicle_unit="UNIT-MISSING", unit_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Unit was not found.")

	def test_other_side_unit_is_not_copied(self):
		decision = _approval(
			quote_vehicle_unit="",
			unit_found=False,
			vehicle_sales_order="",
			order_vehicle_unit="OTHER-UNIT",
		)
		self.assertEqual(decision.vehicle_unit, "")

	def test_blank_status_returns_draft(self):
		self.assertEqual(_approval(status="").status, DRAFT)
		self.assertEqual(_approval(status=None).status, DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(DiscountApprovalError) as raised:
			_approval(status=SUBMITTED)
		self.assertEqual(
			str(raised.exception), "A draft Discount Approval stays Draft until it is submitted."
		)

	def test_submitting_returns_submitted(self):
		decision = _approval(submitting=True)
		self.assertEqual(decision.status, SUBMITTED)
		self.assertEqual(decision.customer_name, "Ada")
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_submitted_docstatus_returns_submitted(self):
		decision = _approval(docstatus=1, status=DRAFT)
		self.assertEqual(decision.status, SUBMITTED)

	def test_cancelled_docstatus_returns_draft(self):
		decision = _approval(docstatus=2, status=SUBMITTED)
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.customer_name, "Ada")
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_whitespace_invoice_is_blank(self):
		decision = _approval(sales_invoice="  ", invoice_found=False, invoice_docstatus=2)
		self.assertEqual(decision.status, DRAFT)

	def test_missing_invoice_raises(self):
		with self.assertRaises(DiscountApprovalError) as raised:
			_approval(sales_invoice="SINV-1", invoice_found=False)
		self.assertEqual(str(raised.exception), "Sales Invoice was not found.")

	def test_cancelled_invoice_raises(self):
		with self.assertRaises(DiscountApprovalError) as raised:
			_approval(sales_invoice="SINV-1", invoice_found=True, invoice_docstatus=2)
		self.assertEqual(str(raised.exception), "Sales Invoice is cancelled.")

	def test_open_invoice_passes_without_a_deal_match(self):
		for invoice_docstatus in (0, 1):
			decision = _approval(
				sales_invoice="SINV-1", invoice_found=True, invoice_docstatus=invoice_docstatus
			)
			self.assertEqual(decision.status, DRAFT)
			self.assertEqual(decision.customer_name, "Ada")

	def test_rules_do_not_import_frappe(self):
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)
