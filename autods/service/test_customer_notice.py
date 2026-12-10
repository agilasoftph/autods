# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer Notice follows ADR-038.

This file reads the DocType JSON and the controller source, and it imports
``customer_notice_rules``, which does not import Frappe. A bench that has already
loaded Frappe is left alone. Workspace, desktop icon, and module desktop files
are read only to confirm this slice does not add a shortcut.
"""

import json
import unittest
from pathlib import Path

from autods.service.customer_notice_rules import (
	DRAFT,
	SUBMITTED,
	CustomerNoticeError,
	evaluate_customer_notice,
)

SERVICE = Path(__file__).resolve().parent
APP = SERVICE.parent
NOTICE_JSON = SERVICE / "doctype" / "customer_notice" / "customer_notice.json"
NOTICE_PY = SERVICE / "doctype" / "customer_notice" / "customer_notice.py"
RULES_PY = SERVICE / "customer_notice_rules.py"
HOOKS_PY = APP / "hooks.py"

LAYOUT_FILES = (
	APP / "service" / "workspace" / "service" / "service.json",
	APP / "service" / "workspace_sidebar" / "service.json",
	APP / "workspace_sidebar" / "service.json",
	APP / "service" / "module_onboarding" / "service" / "service.json",
)

MONEY_WORDS = (
	"GL Entry",
	"Journal Entry",
	"Payment Entry",
	"Vehicle Cost Ledger",
	"grand_total",
	"sendmail",
	"customer_portal",
	"user_data_fields",
	"enqueue",
	"publish_realtime",
)

COPIED_FIELDS = (
	"customer",
	"vehicle_unit",
	"plate_no",
	"engine_number",
	"chassis_number",
	"code",
	"amount",
	"grand_total",
	"target_quantity",
	"incentive",
	"holdback",
	"vehicle_make",
)


def _meta():
	return json.loads(NOTICE_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _notice(**overrides):
	values = {
		"service_appointment": "APT-1",
		"appointment_found": True,
		"appointment_docstatus": 0,
		"appointment_status": "Scheduled",
		"appointment_customer": "CUST-1",
		"sales_invoice": None,
		"invoice_found": False,
		"invoice_docstatus": None,
		"invoice_customer": None,
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_customer_notice(**values)


class TestCustomerNoticeDocument(unittest.TestCase):
	def test_doctype_is_a_submittable_notice_series(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Customer Notice")
		self.assertEqual(meta["module"], "Service")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(meta["autoname"], "naming_series:")
		naming_series = _field(meta, "naming_series")
		self.assertEqual(naming_series["options"], "CN-.YYYY.-")
		self.assertEqual(naming_series["reqd"], 1)

	def test_names_one_appointment_or_one_invoice(self):
		meta = _meta()
		appointment = _field(meta, "service_appointment")
		invoice = _field(meta, "sales_invoice")
		self.assertEqual(appointment["options"], "Service Appointment")
		self.assertEqual(invoice["options"], "Sales Invoice")
		self.assertFalse(appointment.get("reqd"))
		self.assertFalse(invoice.get("reqd"))
		status = _field(meta, "status")
		self.assertEqual(status["options"], "Draft\nSubmitted")
		self.assertEqual(status.get("default"), "Draft")
		self.assertEqual(status.get("read_only"), 1)
		self.assertEqual(status.get("no_copy"), 1)
		self.assertFalse(status.get("allow_on_submit"))
		links = {field["options"] for field in meta["fields"] if field["fieldtype"] == "Link"}
		self.assertEqual(links, {"Service Appointment", "Sales Invoice"})

	def test_notice_does_not_copy_the_customer_or_store_money(self):
		meta = _meta()
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		fieldtypes = {field["fieldtype"] for field in meta["fields"]}
		for copied in COPIED_FIELDS:
			self.assertNotIn(copied, fieldnames)
		self.assertNotIn("Currency", fieldtypes)
		self.assertNotIn("Table", fieldtypes)
		source = NOTICE_PY.read_text(encoding="utf-8")
		self.assertIn("evaluate_customer_notice", source)
		self.assertNotIn("insert(", source)
		self.assertNotIn("session", source)
		self.assertNotIn("frappe.db.set_value", source)
		for word in MONEY_WORDS:
			self.assertNotIn(word, source)
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)

	def test_portal_route_and_privacy_hook_stay_unwired(self):
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertIn("# user_data_fields = [", hooks)
		for line in hooks.splitlines():
			self.assertFalse(line.startswith("user_data_fields"))
		self.assertNotIn("customer_portal", hooks)
		self.assertNotIn("website_route_rules", hooks)

	def test_desk_layout_files_do_not_list_the_notice(self):
		for path in LAYOUT_FILES:
			text = path.read_text(encoding="utf-8")
			self.assertNotIn("Customer Notice", text, path.name)
			self.assertNotIn("customer_notice", text, path.name)

	def test_permissions_are_system_manager_and_service_roles(self):
		rows = _meta()["permissions"]
		self.assertEqual(
			[row["role"] for row in rows],
			["System Manager", "Service User", "Service Manager"],
		)
		for row in rows:
			self.assertEqual(row["submit"], 1)
			self.assertEqual(row["cancel"], 1)
			self.assertEqual(row["create"], 1)
			self.assertEqual(row["write"], 1)
			self.assertEqual(row["read"], 1)
			self.assertEqual(row["amend"], 1)
		by_role = {row["role"]: row for row in rows}
		self.assertEqual(by_role["System Manager"]["delete"], 1)
		self.assertFalse(by_role["Service User"].get("delete"))
		self.assertFalse(by_role["Service Manager"].get("delete"))


class TestCustomerNoticeRules(unittest.TestCase):
	def test_passing_appointment_returns_draft(self):
		self.assertEqual(_notice(), DRAFT)

	def test_passing_invoice_returns_draft(self):
		self.assertEqual(
			_notice(
				service_appointment=None,
				appointment_found=False,
				appointment_status=None,
				appointment_customer=None,
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=0,
				invoice_customer="CUST-1",
			),
			DRAFT,
		)

	def test_blank_status_returns_draft(self):
		self.assertEqual(_notice(status=""), DRAFT)
		self.assertEqual(_notice(status=None), DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(CustomerNoticeError):
			_notice(status=SUBMITTED)

	def test_submitting_returns_submitted(self):
		self.assertEqual(_notice(submitting=True), SUBMITTED)

	def test_submitted_docstatus_returns_submitted(self):
		self.assertEqual(_notice(docstatus=1), SUBMITTED)

	def test_cancelled_docstatus_returns_draft(self):
		self.assertEqual(_notice(docstatus=2, status=SUBMITTED), DRAFT)

	def test_neither_event_raises(self):
		with self.assertRaises(CustomerNoticeError):
			_notice(service_appointment="", sales_invoice="")
		with self.assertRaises(CustomerNoticeError):
			_notice(service_appointment="  ", sales_invoice=None)

	def test_both_events_raise(self):
		with self.assertRaises(CustomerNoticeError):
			_notice(
				sales_invoice="SINV-1", invoice_found=True, invoice_docstatus=1, invoice_customer="CUST-1"
			)

	def test_whitespace_invoice_leaves_the_appointment(self):
		self.assertEqual(_notice(sales_invoice="  "), DRAFT)

	def test_missing_appointment_raises(self):
		with self.assertRaises(CustomerNoticeError):
			_notice(appointment_found=False)

	def test_cancelled_appointment_raises(self):
		with self.assertRaises(CustomerNoticeError):
			_notice(appointment_docstatus=2)
		with self.assertRaises(CustomerNoticeError):
			_notice(appointment_status="Cancelled")

	def test_appointment_without_a_customer_raises(self):
		for customer in ("", "  ", None):
			with self.assertRaises(CustomerNoticeError):
				_notice(appointment_customer=customer)

	def test_open_appointment_statuses_pass(self):
		for appointment_status in ("Scheduled", "Confirmed", "In Progress", "Completed", "No-show", ""):
			self.assertEqual(_notice(appointment_status=appointment_status), DRAFT)

	def test_missing_sales_invoice_raises(self):
		with self.assertRaises(CustomerNoticeError):
			_notice(
				service_appointment=None,
				sales_invoice="SINV-1",
				invoice_found=False,
			)

	def test_cancelled_sales_invoice_raises(self):
		with self.assertRaises(CustomerNoticeError):
			_notice(
				service_appointment=None,
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=2,
				invoice_customer="CUST-1",
			)

	def test_sales_invoice_without_a_customer_raises(self):
		with self.assertRaises(CustomerNoticeError):
			_notice(
				service_appointment=None,
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_customer="",
			)

	def test_open_sales_invoice_passes(self):
		for invoice_docstatus in (0, 1):
			self.assertEqual(
				_notice(
					service_appointment=None,
					sales_invoice="SINV-1",
					invoice_found=True,
					invoice_docstatus=invoice_docstatus,
					invoice_customer="CUST-1",
				),
				DRAFT,
			)
