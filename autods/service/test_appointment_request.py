# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer appointment requests follow ADR-058.

This file reads the website route, the hooks file, the static portal file,
and the Service Appointment JSON. It imports ``appointment_request_rules``,
which does not import Frappe.
"""

import datetime
import json
import unittest
from pathlib import Path

from autods.service.appointment_request_rules import (
	CHOOSE_CUSTOMER,
	END_AFTER_START,
	NEED_DATE,
	NEED_TIMES,
	NO_APPOINTMENT_REQUESTS,
	NOT_A_PORTAL_USER,
	SCHEDULED,
	SUBJECT_TOO_LONG,
	appointment_request,
	portal_customers,
	visible_appointment_requests,
)

SERVICE = Path(__file__).resolve().parent
APP = SERVICE.parent
RULES_PY = SERVICE / "appointment_request_rules.py"
HOOKS_PY = APP / "hooks.py"
PAGE_HTML = APP / "www" / "appointment-request.html"
PAGE_PY = APP / "www" / "appointment_request.py"
PORTAL_HTML = APP / "public" / "customer_portal.html"
APPOINTMENT_JSON = SERVICE / "doctype" / "service_appointment" / "service_appointment.json"

USER = "advisor@example.com"
GAP = " \u00b7 "
OMITTED = (
	"plate_no",
	"chassis",
	"engine",
	"odometer",
	"grand_total",
	"service_advisor",
	"contact_mobile",
	"vehicle_unit",
	"|safe",
	".submit(",
)


def _portal(parent="CUST-1", user=USER, parenttype="Customer"):
	return {"user": user, "parent": parent, "parenttype": parenttype}


def _post(**overrides):
	posted = {
		"customer": "CUST-1",
		"appointment_date": "2026-12-20",
		"appointment_start_time": "09:00",
		"appointment_end_time": "10:30",
		"subject": "Oil change",
	}
	posted.update(overrides)
	return posted


def _visit(user=USER, rows=None, posted=None):
	if rows is None:
		rows = [_portal()]
	return appointment_request(user, rows, posted)


def _saved(name="SA-1", customer="CUST-1", day="2026-12-20", status=SCHEDULED, docstatus=0):
	return {
		"name": name,
		"customer": customer,
		"appointment_date": day,
		"status": status,
		"docstatus": docstatus,
	}


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + 1 :]
	ends = [at for token in ("\n\tdef ", "\ndef ") if (at := rest.find(token)) != -1]
	end = min(ends) if ends else len(rest)
	return source[start : start + 1 + end]


class TestAppointmentRequestRules(unittest.TestCase):
	def test_sentences(self):
		self.assertEqual(NOT_A_PORTAL_USER, "This login is not a portal user for a customer.")
		self.assertEqual(NO_APPOINTMENT_REQUESTS, "There are no appointment requests.")
		self.assertEqual(CHOOSE_CUSTOMER, "Choose one of your customers.")
		self.assertEqual(END_AFTER_START, "End Time must be after Start Time.")
		self.assertEqual(SCHEDULED, "Scheduled")

	def test_guest_and_blank_user_get_no_form_and_no_appointment(self):
		for user in ("Guest", " Guest ", "", "   ", None):
			result = _visit(user=user, posted=_post())
			self.assertEqual(result["message"], "")
			self.assertFalse(result["show_form"])
			self.assertIsNone(result["appointment"])
			self.assertEqual(portal_customers(user, [_portal()]), [])

	def test_missing_portal_row_hides_the_form(self):
		for rows in (
			[],
			[_portal(parenttype="Supplier")],
			[_portal(parent="  ")],
			[_portal(user="other@example.com")],
			[_portal(parenttype="customer")],
		):
			result = _visit(rows=rows, posted=_post())
			self.assertEqual(result["message"], NOT_A_PORTAL_USER)
			self.assertFalse(result["show_form"])
			self.assertIsNone(result["appointment"])

	def test_visit_without_a_post_shows_the_form_and_inserts_nothing(self):
		result = _visit(posted=None)
		self.assertEqual(result["message"], "")
		self.assertTrue(result["show_form"])
		self.assertIsNone(result["appointment"])

	def test_one_customer_can_omit_the_posted_customer(self):
		result = _visit(posted=_post(customer=""))
		appointment = result["appointment"]
		self.assertEqual(appointment["customer"], "CUST-1")
		self.assertEqual(appointment["status"], SCHEDULED)
		self.assertEqual(appointment["naming_series"], "SA-.#########")
		self.assertEqual(appointment["doctype"], "Service Appointment")
		self.assertNotIn("docstatus", appointment)

	def test_a_foreign_customer_is_rejected(self):
		result = _visit(posted=_post(customer="CUST-10"))
		self.assertEqual(result["message"], CHOOSE_CUSTOMER)
		self.assertIsNone(result["appointment"])
		self.assertTrue(result["show_form"])

	def test_several_customers_require_one_of_their_own(self):
		rows = [_portal(parent="CUST-1"), _portal(parent="CUST-2")]
		missing = _visit(rows=rows, posted=_post(customer=""))
		self.assertEqual(missing["message"], CHOOSE_CUSTOMER)
		self.assertIsNone(missing["appointment"])
		chosen = _visit(rows=rows, posted=_post(customer=" CUST-2 "))
		self.assertEqual(chosen["appointment"]["customer"], "CUST-2")
		self.assertEqual(portal_customers(USER, rows), ["CUST-1", "CUST-2"])

	def test_date_and_times_are_required_and_ordered(self):
		self.assertEqual(_visit(posted=_post(appointment_date=""))["message"], NEED_DATE)
		self.assertEqual(_visit(posted=_post(appointment_date="tomorrow"))["message"], NEED_DATE)
		self.assertEqual(_visit(posted=_post(appointment_start_time=""))["message"], NEED_TIMES)
		self.assertEqual(_visit(posted=_post(appointment_end_time="nope"))["message"], NEED_TIMES)
		self.assertEqual(
			_visit(posted=_post(appointment_start_time="10:00", appointment_end_time="09:00"))["message"],
			END_AFTER_START,
		)
		self.assertEqual(
			_visit(posted=_post(appointment_start_time="09:00", appointment_end_time="09:00"))["message"],
			END_AFTER_START,
		)

	def test_a_valid_request_is_a_scheduled_draft_for_that_day(self):
		posted = _post(
			appointment_date=datetime.date(2026, 12, 20),
			appointment_start_time=datetime.time(9, 0),
			appointment_end_time="10:30:15",
			subject="  Brake check  ",
		)
		appointment = _visit(posted=posted)["appointment"]
		self.assertEqual(appointment["appointment_date"], "2026-12-20")
		self.assertEqual(appointment["expected_completion_date"], "2026-12-20")
		self.assertEqual(appointment["appointment_start_time"], "09:00:00")
		self.assertEqual(appointment["appointment_end_time"], "10:30:15")
		self.assertEqual(appointment["subject"], "Brake check")
		self.assertEqual(appointment["status"], SCHEDULED)
		for private in ("vehicle_unit", "plate_no", "service_advisor", "contact_mobile", "grand_total"):
			self.assertNotIn(private, appointment)

	def test_blank_subject_is_omitted_and_a_long_subject_is_rejected(self):
		blank = _visit(posted=_post(subject="   "))["appointment"]
		self.assertNotIn("subject", blank)
		long_subject = "x" * 141
		result = _visit(posted=_post(subject=long_subject))
		self.assertEqual(result["message"], SUBJECT_TOO_LONG)
		self.assertIsNone(result["appointment"])
		self.assertIsNone(_visit(posted=_post(subject=15))["appointment"])

	def test_saved_rows_keep_only_this_customers_known_statuses(self):
		rows = [_portal(parent=" CUST-1 ")]
		appointments = [
			_saved("SA-B", day="2026-01-01", docstatus=0),
			_saved("SA-A", day=datetime.date(2026, 3, 1), status="Confirmed", docstatus=1),
			_saved("SA-C", day=None, status="Cancelled", docstatus=2),
			_saved("SA-OTHER", customer="CUST-9"),
			_saved("SA-BAD", docstatus=True),
			_saved("SA-OPEN", status="Open"),
			_saved("   "),
			"SA-1",
			None,
		]
		result = visible_appointment_requests(USER, rows, appointments)
		self.assertEqual([row["name"] for row in result["appointments"]], ["SA-A", "SA-B", "SA-C"])
		self.assertEqual(result["appointments"][0]["line"], f"SA-A{GAP}2026-03-01{GAP}Confirmed")
		self.assertEqual(result["appointments"][2]["line"], f"SA-C{GAP}{GAP}Cancelled")
		self.assertNotIn("CUST-1", result["appointments"][0]["line"])

	def test_empty_loaded_list_uses_the_empty_sentence(self):
		self.assertEqual(
			visible_appointment_requests(USER, [_portal()], [])["message"], NO_APPOINTMENT_REQUESTS
		)
		pending = visible_appointment_requests(USER, [_portal()], None)
		self.assertEqual(pending["message"], "")
		self.assertEqual(pending["appointments"], [])

	def test_not_a_portal_sentence_wins_for_the_list(self):
		for appointments in (None, [], [_saved()]):
			result = visible_appointment_requests(USER, [], appointments)
			self.assertEqual(result["message"], NOT_A_PORTAL_USER)
			self.assertEqual(result["appointments"], [])


class TestAppointmentRequestPage(unittest.TestCase):
	def test_page_source_inserts_only_an_accepted_draft(self):
		source = PAGE_PY.read_text(encoding="utf-8")
		html = PAGE_HTML.read_text(encoding="utf-8")
		rules = RULES_PY.read_text(encoding="utf-8")
		context = _method(source, "get_context")

		self.assertIn("no_cache = 1", source)
		self.assertIn("sitemap = 0", source)
		self.assertIn("no_sitemap = 1", source)
		redirect_at = context.index('frappe.redirect("/login?redirect-to=/appointment-request")')
		self.assertLess(context.index('if (user or "").strip() in ("", "Guest"):'), redirect_at)
		self.assertLess(redirect_at, context.index("frappe.db"))
		self.assertLess(redirect_at, context.index("frappe.form_dict"))
		self.assertLess(context.index('frappe.request.method == "POST"'), context.index("doc.insert"))
		self.assertLess(context.index('if decision["appointment"]:'), context.index("doc.insert"))
		self.assertIn("ignore_permissions=True", source)
		self.assertIn('"Service Appointment"', source)
		self.assertIn('filters={"customer": ["in", customers]}', source)
		self.assertIn(
			'fields=["name", "customer", "appointment_date", "status", "docstatus"]',
			source,
		)
		self.assertLess(context.index("if not context.show_form:"), context.index('"Service Appointment"'))
		self.assertIn("csrf_token", html)
		self.assertIn('method="post"', html)
		self.assertIn("appointment.line", html)
		self.assertNotIn("|safe", html)
		self.assertNotIn("import frappe", rules)
		for word in OMITTED:
			self.assertNotIn(word, source)
			self.assertNotIn(word, html)
			self.assertNotIn(word, rules)

	def test_permissions_hooks_and_portal_stay_unwired(self):
		appointment = json.loads(APPOINTMENT_JSON.read_text(encoding="utf-8"))
		roles = [row.get("role") for row in appointment["permissions"]]
		self.assertNotIn("Website User", roles)
		self.assertEqual(appointment["is_submittable"], 1)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("appointment-request", hooks)
		self.assertNotIn("appointment_request", hooks)
		portal = PORTAL_HTML.read_text(encoding="utf-8")
		self.assertNotIn("appointment-request", portal)
		self.assertNotIn("appointment_request", portal)
