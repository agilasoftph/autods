# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer Notice follows ADR-038 and ADR-039.

This file reads the DocType JSON, the controller, and the form script, and it
imports ``customer_notice_rules``, which does not import Frappe. A bench that has
already loaded Frappe is left alone. Workspace, desktop icon, and module desktop
files are read only to confirm this slice does not add a shortcut.
"""

import json
import unittest
from pathlib import Path

from autods.service.customer_notice_rules import (
	DRAFT,
	EARLIER_MAIL,
	NAME_LATER,
	NEED_EVENT,
	NO_EMAIL,
	NOT_A_PORTAL_USER,
	ONE_EVENT,
	QUEUE_LINE,
	SUBMITTED,
	CustomerNoticeError,
	evaluate_customer_notice,
	notice_form_text,
	notice_mail,
	require_customer_email,
	visible_customer_notices,
)

SERVICE = Path(__file__).resolve().parent
APP = SERVICE.parent
NOTICE_JSON = SERVICE / "doctype" / "customer_notice" / "customer_notice.json"
NOTICE_PY = SERVICE / "doctype" / "customer_notice" / "customer_notice.py"
NOTICE_JS = SERVICE / "doctype" / "customer_notice" / "customer_notice.js"
RULES_PY = SERVICE / "customer_notice_rules.py"
HOOKS_PY = APP / "hooks.py"
WWW = APP / "www"
PAGE_HTML = WWW / "customer-notice.html"
PAGE_PY = WWW / "customer_notice.py"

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
		for row in rows:
			self.assertEqual(row["email"], 1)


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
		self.assertEqual(_notice(submitting=True, customer_email="customer@example.com"), SUBMITTED)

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

	def test_draft_ignores_a_bad_address(self):
		for customer_email in ("", "  ", None, "no-at-sign", "a b@example.com", "a@b\tc", "a@b\nc"):
			self.assertEqual(_notice(customer_email=customer_email), DRAFT)

	def test_submit_rejects_a_bad_address(self):
		for customer_email in ("", "  ", None, "no-at-sign", "a b@example.com", "a@b\tc", "a@b\nc"):
			with self.assertRaises(CustomerNoticeError) as raised:
				_notice(submitting=True, customer_email=customer_email)
			self.assertEqual(str(raised.exception), NO_EMAIL)

	def test_submit_with_both_links_keeps_the_link_sentence(self):
		with self.assertRaises(CustomerNoticeError) as raised:
			_notice(
				submitting=True,
				customer_email="",
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_customer="CUST-1",
			)
		self.assertEqual(str(raised.exception), ONE_EVENT)

	def test_submit_with_neither_link_keeps_the_link_sentence(self):
		with self.assertRaises(CustomerNoticeError) as raised:
			_notice(
				submitting=True,
				customer_email="customer@example.com",
				service_appointment="",
				sales_invoice="",
			)
		self.assertEqual(str(raised.exception), NEED_EVENT)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + 1 :]
	ends = [at for token in ("\n\tdef ", "\ndef ") if (at := rest.find(token)) != -1]
	end = min(ends) if ends else len(rest)
	return source[start : start + 1 + end]


def _sendmail_call(source):
	start = source.index("frappe.sendmail(")
	depth = 0
	for index in range(start, len(source)):
		if source[index] == "(":
			depth += 1
		elif source[index] == ")":
			depth -= 1
			if depth == 0:
				return source[start : index + 1]
	raise AssertionError("sendmail call does not close")


class TestCustomerNoticeSend(unittest.TestCase):
	def test_rules_do_not_import_frappe_or_send(self):
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sendmail", rules)
		self.assertNotIn("sys.modules", rules)

	def test_stored_fields_stay_the_adr_038_list(self):
		fieldnames = [field["fieldname"] for field in _meta()["fields"]]
		self.assertEqual(
			fieldnames,
			["naming_series", "service_appointment", "sales_invoice", "column_break_status", "status", "connections_tab"],
		)

	def test_submit_queues_one_email_and_cancel_does_not(self):
		source = NOTICE_PY.read_text(encoding="utf-8")
		self.assertEqual(source.count("frappe.sendmail("), 1)
		self.assertNotIn("enqueue", source)
		self.assertNotIn("allow_guest", source)
		self.assertNotIn("session", source)
		self.assertEqual(source.count("@frappe.whitelist()"), 1)
		call = _sendmail_call(source)
		self.assertIn(call, _method(source, "on_submit"))
		self.assertNotIn("frappe.sendmail(", _method(source, "validate"))
		self.assertNotIn("frappe.sendmail(", _method(source, "before_submit"))
		self.assertNotIn("frappe.sendmail(", _method(source, "on_cancel"))
		self.assertNotIn("frappe.sendmail(", _method(source, "preview_notice"))
		self.assertIn("delayed=True", call)
		self.assertIn("add_unsubscribe_link=0", call)
		self.assertIn("recipients=[email]", call)
		self.assertIn("reference_doctype=self.doctype", call)
		self.assertIn("reference_name=self.name", call)
		for forbidden in (
			"sender=",
			"cc=",
			"bcc=",
			"template=",
			"attachments=",
			"communication=",
			"header=",
			"now=",
		):
			self.assertNotIn(forbidden, call)
		self.assertNotIn("try", _method(source, "on_submit"))
		on_cancel = _method(source, "on_cancel")
		self.assertIn('self.db_set("status", self.status)', on_cancel)
		self.assertIn("DRAFT", on_cancel)
		validate = _method(source, "validate")
		self.assertNotIn("customer_email", validate)
		self.assertNotIn("_read_customer_email", validate)
		self.assertIn("_read_customer_email", _method(source, "before_submit"))
		self.assertIn("_email_for_send", _method(source, "on_submit"))
		self.assertIn("_message_for_send", _method(source, "on_submit"))
		self.assertIn("_read_customer_email", _method(source, "_email_for_send"))
		self.assertIn("notice_mail", _method(source, "_message_for_send"))
		reader = _method(source, "_read_customer_email")
		self.assertIn('"Customer"', reader)
		self.assertIn('"email_id"', reader)
		self.assertIn('has_permission("Customer", "read"', reader)
		preview = _method(source, "preview_notice")
		self.assertIn("has_permission", preview)
		self.assertNotIn("sendmail", preview)

	def test_form_script_shows_the_intro_and_does_not_save_it(self):
		script = NOTICE_JS.read_text(encoding="utf-8")
		self.assertIn("preview_notice", script)
		self.assertIn("frm.set_intro", script)
		self.assertIn('split("&")', script)
		self.assertIn('"&amp;"', script)
		self.assertIn('"&lt;"', script)
		self.assertIn('"&gt;"', script)
		self.assertIn('"<br>"', script)
		self.assertNotIn("sendmail", script)
		self.assertNotIn("set_value", script)


class TestCustomerNoticeMailRules(unittest.TestCase):
	def test_require_customer_email_strips_a_usable_address(self):
		self.assertEqual(require_customer_email("  customer@example.com  "), "customer@example.com")

	def test_require_customer_email_rejects_unusable_addresses(self):
		for email_id in ("", "  ", None, "no-at-sign", "a b@example.com", "a@b\tc", "a@b\nc"):
			with self.assertRaises(CustomerNoticeError) as raised:
				require_customer_email(email_id)
			self.assertEqual(str(raised.exception), NO_EMAIL)

	def test_notice_mail_names_the_appointment_once(self):
		subject, message = notice_mail("CN-2026-00001", "APT-1", "  ")
		self.assertEqual(subject, "Customer Notice CN-2026-00001")
		self.assertEqual(
			message,
			"Your service advisor recorded Customer Notice CN-2026-00001 for Service Appointment APT-1.",
		)
		self.assertEqual(message.count("APT-1"), 1)
		self._assert_plain(subject + message)

	def test_notice_mail_names_the_invoice_once(self):
		subject, message = notice_mail("CN-2026-00002", None, "SINV-1")
		self.assertEqual(subject, "Customer Notice CN-2026-00002")
		self.assertEqual(
			message,
			"Your service advisor recorded Customer Notice CN-2026-00002 for Sales Invoice SINV-1.",
		)
		self.assertEqual(message.count("SINV-1"), 1)
		self._assert_plain(subject + message)

	def test_notice_mail_rejects_both_or_neither(self):
		with self.assertRaises(CustomerNoticeError) as both:
			notice_mail("CN-1", "APT-1", "SINV-1")
		self.assertEqual(str(both.exception), ONE_EVENT)
		with self.assertRaises(CustomerNoticeError) as neither:
			notice_mail("CN-1", "  ", None)
		self.assertEqual(str(neither.exception), NEED_EVENT)

	def test_form_text_shows_a_usable_address(self):
		text = _form()
		self.assertIn("Customer: CUST-1", text)
		self.assertIn("Address: customer@example.com", text)
		self.assertIn("Subject: Customer Notice CN-2026-00001", text)
		self.assertIn(
			"Your service advisor recorded Customer Notice CN-2026-00001 for Service Appointment APT-1.",
			text,
		)
		self.assertIn(QUEUE_LINE, text)
		self.assertNotIn(EARLIER_MAIL, text)
		self._assert_plain(text)

	def test_form_text_shows_a_blank_address(self):
		text = _form(customer_email="  ")
		self.assertIn("Customer: CUST-1", text)
		self.assertIn(NO_EMAIL, text)
		self.assertNotIn("Address:", text)
		self.assertIn(QUEUE_LINE, text)

	def test_form_text_waits_for_the_notice_name(self):
		text = _form(notice_name="")
		self.assertIn(NAME_LATER, text)
		self.assertNotIn("Subject:", text)
		self.assertIn(QUEUE_LINE, text)

	def test_form_text_for_a_cancelled_notice_keeps_the_event(self):
		text = _form(notice_cancelled=True)
		self.assertIn("Customer: CUST-1", text)
		self.assertIn("Address: customer@example.com", text)
		self.assertIn(QUEUE_LINE, text)
		self.assertIn(EARLIER_MAIL, text)

	def test_form_text_for_a_cancelled_appointment_is_the_rule_sentence(self):
		text = _form(appointment_status="Cancelled", notice_cancelled=False)
		self.assertEqual(text, "Service Appointment is cancelled.")

	def test_form_text_for_a_cancelled_notice_and_a_cancelled_appointment(self):
		text = _form(appointment_docstatus=2, notice_cancelled=True)
		self.assertIn("Service Appointment is cancelled.", text)
		self.assertIn(EARLIER_MAIL, text)
		self.assertNotIn("Customer:", text)

	def test_form_text_for_a_cancelled_invoice(self):
		text = _form(
			service_appointment=None,
			appointment_found=False,
			appointment_customer=None,
			sales_invoice="SINV-1",
			invoice_found=True,
			invoice_docstatus=2,
			invoice_customer="CUST-1",
		)
		self.assertEqual(text, "Sales Invoice is cancelled.")

	def test_form_text_for_both_links_does_not_raise(self):
		text = _form(
			sales_invoice="SINV-1", invoice_found=True, invoice_docstatus=1, invoice_customer="CUST-9"
		)
		self.assertEqual(text, ONE_EVENT)

	def test_form_text_for_neither_link_does_not_raise(self):
		text = _form(service_appointment="", appointment_found=False, appointment_customer=None)
		self.assertEqual(text, NEED_EVENT)

	def test_form_text_for_a_missing_customer_does_not_raise(self):
		text = _form(appointment_customer="")
		self.assertEqual(text, "Service Appointment must name a Customer.")

	def test_form_text_for_an_invoice_shows_that_event(self):
		text = _form(
			service_appointment=None,
			appointment_found=False,
			appointment_status=None,
			appointment_customer=None,
			sales_invoice="SINV-1",
			invoice_found=True,
			invoice_docstatus=1,
			invoice_customer="CUST-2",
			notice_name="CN-2026-00002",
		)
		self.assertIn("Customer: CUST-2", text)
		self.assertIn("for Sales Invoice SINV-1.", text)

	def _assert_plain(self, text):
		lowered = text.lower()
		for word in ("http", "plate", "amount", "portal"):
			self.assertNotIn(word, lowered)


def _form(**overrides):
	values = {
		"notice_name": "CN-2026-00001",
		"service_appointment": "APT-1",
		"appointment_found": True,
		"appointment_docstatus": 0,
		"appointment_status": "Scheduled",
		"appointment_customer": "CUST-1",
		"sales_invoice": None,
		"invoice_found": False,
		"invoice_docstatus": None,
		"invoice_customer": None,
		"customer_email": "customer@example.com",
		"notice_cancelled": False,
	}
	values.update(overrides)
	return notice_form_text(**values)


PORTAL_USER = "ada@example.com"


def _portal_row(parent, user=PORTAL_USER, parenttype="Customer"):
	return {"user": user, "parent": parent, "parenttype": parenttype}


def _listed(name, docstatus=1, appointment=None, invoice=None):
	return {
		"name": name,
		"docstatus": docstatus,
		"service_appointment": appointment,
		"sales_invoice": invoice,
	}


def _visible(user=PORTAL_USER, rows=None, notices=None, appointments=None, invoices=None, default_row=True):
	if default_row and rows is None:
		rows = [_portal_row("CUST-1")]
	return visible_customer_notices(
		user,
		rows,
		notices,
		appointments or {},
		invoices or {},
	)


class TestCustomerNoticePortal(unittest.TestCase):
	def test_appointment_notice_uses_the_mail_sentence(self):
		result = _visible(
			notices=[_listed("CN-2026-00002", appointment="SA-000000001")],
			appointments={"SA-000000001": "CUST-1"},
		)
		self.assertEqual(result["message"], "")
		self.assertEqual(len(result["notices"]), 1)
		_subject, line = notice_mail("CN-2026-00002", "SA-000000001", None)
		self.assertEqual(result["notices"][0]["line"], line)
		self.assertEqual(set(result["notices"][0]), {"name", "line"})
		self._assert_private(result, "CUST-1")

	def test_invoice_notice_uses_the_mail_sentence(self):
		result = _visible(
			notices=[_listed("CN-2026-00002", invoice="SINV-0001")],
			invoices={"SINV-0001": "CUST-1"},
		)
		_subject, line = notice_mail("CN-2026-00002", None, "SINV-0001")
		self.assertEqual(result["notices"][0]["line"], line)
		self.assertEqual(set(result["notices"][0]), {"name", "line"})
		self._assert_private(result, "CUST-1")

	def test_two_customers_sort_notice_names_lexicographically(self):
		result = _visible(
			rows=[_portal_row("CUST-1"), _portal_row("CUST-10")],
			notices=[
				_listed("CN-2026-00010", appointment="SA-000000010"),
				_listed("CN-2026-00002", appointment="SA-000000002"),
			],
			appointments={"SA-000000010": "CUST-10", "SA-000000002": "CUST-1"},
		)
		self.assertEqual(
			[notice["name"] for notice in result["notices"]],
			["CN-2026-00002", "CN-2026-00010"],
		)
		self._assert_private(result, "CUST-1", "CUST-10")

	def test_repeated_rows_and_notice_names_stay_one_line(self):
		result = _visible(
			rows=[_portal_row("CUST-1"), _portal_row("CUST-1")],
			notices=[
				_listed("CN-2026-00002", appointment="SA-000000001"),
				_listed("CN-2026-00002", appointment="SA-000000001"),
			],
			appointments={"SA-000000001": "CUST-1"},
		)
		self.assertEqual(len(result["notices"]), 1)

	def test_draft_and_cancelled_notices_are_hidden(self):
		for docstatus in (0, 2):
			result = _visible(
				notices=[_listed("CN-2026-00002", docstatus=docstatus, appointment="SA-000000001")],
				appointments={"SA-000000001": "CUST-1"},
			)
			self.assertEqual(result["notices"], [])
			self.assertEqual(result["message"], "")

	def test_both_links_hide_the_other_customers_document(self):
		result = _visible(
			notices=[_listed("CN-2026-00002", appointment="SA-000000001", invoice="SINV-0001")],
			appointments={"SA-000000001": "CUST-1"},
			invoices={"SINV-0001": "CUST-10"},
		)
		self.assertEqual(result["notices"], [])
		blob = str(result)
		self.assertNotIn("SINV-0001", blob)
		self.assertNotIn("SA-000000001", blob)
		self.assertNotIn("CUST-10", blob)

	def test_neither_link_is_hidden(self):
		for appointment, invoice in ((None, None), ("  ", ""), ("", "  ")):
			result = _visible(
				notices=[_listed("CN-2026-00002", appointment=appointment, invoice=invoice)],
			)
			self.assertEqual(result["notices"], [])

	def test_customer_prefix_does_not_match_a_longer_customer(self):
		only_short = _visible(
			rows=[_portal_row("CUST-1")],
			notices=[_listed("CN-2026-00010", appointment="SA-000000010")],
			appointments={"SA-000000010": "CUST-10"},
		)
		only_long = _visible(
			rows=[_portal_row("CUST-10")],
			notices=[_listed("CN-2026-00002", appointment="SA-000000002")],
			appointments={"SA-000000002": "CUST-1"},
		)
		self.assertEqual(only_short["notices"], [])
		self.assertEqual(only_long["notices"], [])
		self.assertNotIn("CUST-10", str(only_short))
		self.assertNotIn("CUST-1", str(only_long))

	def test_missing_blank_and_blank_parent_do_not_match(self):
		missing = _visible(
			notices=[_listed("CN-2026-00002", appointment="SA-000000001")],
			appointments={},
		)
		blank_customer = _visible(
			notices=[_listed("CN-2026-00002", appointment="SA-000000001")],
			appointments={"SA-000000001": "  "},
		)
		blank_parent = _visible(
			rows=[_portal_row("  "), _portal_row("CUST-1")],
			notices=[_listed("CN-2026-00002", invoice="SINV-0001")],
			invoices={"SINV-0001": ""},
		)
		self.assertEqual(missing["notices"], [])
		self.assertEqual(blank_customer["notices"], [])
		self.assertEqual(blank_parent["notices"], [])
		self.assertEqual(blank_parent["message"], "")

	def test_supplier_row_is_not_a_customer_portal(self):
		result = _visible(
			rows=[_portal_row("CUST-1", parenttype="Supplier")],
			notices=[_listed("CN-2026-00002", appointment="SA-000000001")],
			appointments={"SA-000000001": "CUST-1"},
		)
		self.assertEqual(result["notices"], [])
		self.assertEqual(result["message"], NOT_A_PORTAL_USER)

	def test_another_users_row_is_hidden(self):
		result = _visible(
			rows=[_portal_row("CUST-1", user="other@example.com")],
			notices=[_listed("CN-2026-00002", appointment="SA-000000001")],
			appointments={"SA-000000001": "CUST-1"},
		)
		self.assertEqual(result["notices"], [])
		self.assertEqual(result["message"], NOT_A_PORTAL_USER)

	def test_no_portal_rows_use_the_login_sentence(self):
		for rows in ([], None):
			result = _visible(
				rows=rows,
				notices=[_listed("CN-2026-00002", appointment="SA-000000001")],
				default_row=False,
			)
			self.assertEqual(result["message"], NOT_A_PORTAL_USER)
			self.assertEqual(result["notices"], [])

	def test_guest_and_blank_user_see_nothing(self):
		rows = [_portal_row("CUST-1", user="Guest")]
		notices = [_listed("CN-2026-00002", appointment="SA-000000001")]
		appointments = {"SA-000000001": "CUST-1"}
		for user in ("Guest", "", "  ", None):
			result = _visible(user=user, rows=rows, notices=notices, appointments=appointments)
			self.assertEqual(result["notices"], [])
			self.assertEqual(result["message"], "")

	def test_portal_user_with_no_notice_is_not_the_login_sentence(self):
		result = _visible(notices=[])
		self.assertEqual(result["message"], "")
		self.assertEqual(result["notices"], [])

	def test_page_redirects_guest_before_a_query(self):
		source = PAGE_PY.read_text(encoding="utf-8")
		html = PAGE_HTML.read_text(encoding="utf-8")
		self.assertTrue(PAGE_HTML.is_file())
		self.assertTrue(PAGE_PY.is_file())
		self.assertFalse((WWW / "customer_notice.html").exists())
		self.assertIn("no_cache = 1", source)
		self.assertIn("sitemap = 0", source)
		context = _method(source, "get_context")
		redirect_at = context.index('frappe.redirect("/login?redirect-to=/customer-notice")')
		self.assertLess(redirect_at, context.index("frappe.db"))
		self.assertLess(context.index("if context.message"), context.index('"Customer Notice"'))
		self.assertNotIn("session.user =", source)
		self.assertIn("frappe.session.user", source)
		self.assertNotIn("whitelist", source)
		self.assertNotIn("form_dict", source)
		self.assertNotIn("frappe.get_all", source)
		self.assertNotIn(".sql", source)
		for word in (
			"customer_portal",
			"email_id",
			"grand_total",
			"|safe",
			"target_quantity",
			"incentive",
			"holdback",
			"plate_no",
		):
			self.assertNotIn(word, source)
			self.assertNotIn(word, html)
		self.assertNotIn("plate", source)
		self.assertIn("notice.line", html)
		self.assertIn("{% else %}", html)
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertIn("def visible_customer_notices", rules)
		self.assertNotIn("import frappe", rules)

	def _assert_private(self, result, *customers):
		blob = str(result)
		lowered = blob.lower()
		for word in ("http", "plate", "amount", "email", "grand_total"):
			self.assertNotIn(word, lowered)
		for customer in customers:
			self.assertNotIn(customer, blob)
