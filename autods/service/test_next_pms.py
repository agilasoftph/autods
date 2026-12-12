# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer next PMS follows ADR-059.

This file reads the website route, the hooks file, the static portal file,
the Repair Order JSON, and the decision logs. It imports ``next_pms_rules``,
which does not import Frappe.
"""

import datetime
import json
import unittest
from pathlib import Path

from autods.service.next_pms_rules import (
	COMPLETED,
	DRAFT,
	NO_NEXT_PMS,
	NOT_A_PORTAL_USER,
	SUBMITTED,
	portal_customers,
	visible_next_pms,
)

SERVICE = Path(__file__).resolve().parent
APP = SERVICE.parent
REPO = APP.parent
RULES_PY = SERVICE / "next_pms_rules.py"
HOOKS_PY = APP / "hooks.py"
WWW = APP / "www"
PAGE_HTML = WWW / "next-pms.html"
PAGE_PY = WWW / "next_pms.py"
PORTAL_HTML = APP / "public" / "customer_portal.html"
REPAIR_ORDER_JSON = SERVICE / "doctype" / "repair_order" / "repair_order.json"
REPAIR_ORDER_PY = SERVICE / "doctype" / "repair_order" / "repair_order.py"
REPAIR_ORDER_MD = WWW / "autods-docs" / "repair-order.md"
AUTODS_LOG = REPO / "docs" / "autods" / "DECISION_LOG.md"
PROJECT_LOG = REPO / "docs" / "project" / "DECISION_LOG.md"

USER = "advisor@example.com"
GAP = " \u00b7 "
TODAY = datetime.date(2026, 12, 12)
HIDDEN = (
	"amount",
	"plate",
	"chassis",
	"engine",
	"address",
	"email",
	"mobile",
	"odometer",
	"advisor",
)


def _portal(parent="CUST-1", user=USER, parenttype="Customer"):
	return {"user": user, "parent": parent, "parenttype": parenttype}


def _order(
	name="RO-1",
	*,
	customer="CUST-1",
	docstatus=1,
	status=DRAFT,
	next_pms_date="2026-12-20",
):
	return {
		"name": name,
		"customer": customer,
		"docstatus": docstatus,
		"status": status,
		"next_pms_date": next_pms_date,
	}


def _visible(user=USER, rows=None, orders=None, today=TODAY):
	if rows is None:
		rows = [_portal()]
	return visible_next_pms(user, rows, orders, today)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + 1 :]
	ends = [at for token in ("\n\tdef ", "\ndef ") if (at := rest.find(token)) != -1]
	end = min(ends) if ends else len(rest)
	return source[start : start + 1 + end]


class TestNextPmsRules(unittest.TestCase):
	def test_sentences_and_statuses(self):
		self.assertEqual(NOT_A_PORTAL_USER, "This login is not a portal user for a customer.")
		self.assertEqual(NO_NEXT_PMS, "There is no next PMS.")
		self.assertEqual([DRAFT, SUBMITTED, COMPLETED], ["Draft", "Submitted", "Completed"])
		self.assertEqual(GAP, " \u00b7 ")

	def test_guest_blank_whitespace_and_non_strings_see_nothing(self):
		rows = [_portal(user="Guest"), _portal()]
		orders = [_order(next_pms_date="2026-12-12")]
		for user in ("Guest", " Guest ", "", "   ", "\n\t ", None, 1):
			result = _visible(user=user, rows=rows, orders=orders)
			self.assertEqual(result, {"message": "", "line": ""})
			self.assertEqual(portal_customers(user, rows), [])

	def test_not_a_portal_sentence_wins_over_a_loaded_list(self):
		orders = [_order(next_pms_date="2026-12-12")]
		cases = [
			[],
			[_portal(parent="SUP-1", parenttype="Supplier")],
			[_portal(parent="")],
			[_portal(parent="   ")],
			[_portal(parent=None)],
			[_portal(user="other@example.com", parent="CUST-1")],
			[_portal(parenttype="customer")],
		]
		for rows in cases:
			for loaded in (orders, [], None):
				result = _visible(rows=rows, orders=loaded)
				self.assertEqual(result["message"], NOT_A_PORTAL_USER)
				self.assertEqual(result["line"], "")
				self.assertNotEqual(result["message"], NO_NEXT_PMS)
			self.assertEqual(portal_customers(USER, rows), [])

	def test_padded_customer_matches_and_prefix_does_not(self):
		rows = [_portal(parent=" CUST-1 ")]
		orders = [
			_order("RO-10", customer="CUST-10", next_pms_date="2026-12-13"),
			_order("RO-1", customer=" CUST-1 ", next_pms_date="2026-12-20"),
		]
		result = _visible(rows=rows, orders=orders)
		self.assertEqual(result["message"], "")
		self.assertEqual(result["line"], f"RO-1{GAP}2026-12-20")
		self.assertNotIn("CUST-10", result["line"])
		self.assertNotIn("CUST-1", result["line"])
		self.assertEqual(portal_customers(USER, rows), ["CUST-1"])

	def test_padded_login_and_every_portal_parent(self):
		rows = [
			{"user": f" {USER} ", "parent": " CUST-2 ", "parenttype": " Customer "},
			_portal(parent="CUST-1"),
			_portal(parent="CUST-2"),
			_portal(parent="SUP-1", parenttype="Supplier"),
			"not-a-row",
			None,
		]
		orders = [
			_order("RO-1", customer="CUST-1", next_pms_date="2026-12-28"),
			_order("RO-2", customer="CUST-2", next_pms_date="2026-12-14"),
			_order("RO-9", customer="CUST-9", next_pms_date="2026-12-12"),
		]
		result = _visible(rows=rows, orders=orders)
		self.assertEqual(result["line"], f"RO-2{GAP}2026-12-14")
		self.assertEqual(portal_customers(USER, rows), ["CUST-1", "CUST-2"])

	def test_draft_submitted_and_completed_qualify(self):
		for status, day in (
			(DRAFT, "2026-12-15"),
			(SUBMITTED, "2026-12-16"),
			(COMPLETED, "2026-12-17"),
		):
			result = _visible(orders=[_order(status=status, next_pms_date=day)])
			self.assertEqual(result["message"], "")
			self.assertEqual(result["line"], f"RO-1{GAP}{day}")

	def test_status_must_match_exactly(self):
		for status in (" Draft ", "draft", "Submitted ", "Completed\n", "Cancelled", "Open", "   "):
			result = _visible(orders=[_order(status=status, next_pms_date="2026-12-12")])
			self.assertEqual(result["message"], NO_NEXT_PMS, status)
			self.assertEqual(result["line"], "")

	def test_bad_rows_are_dropped_even_when_the_date_is_earlier(self):
		orders = [
			_order("RO-CANCEL", status="Cancelled", next_pms_date="2026-12-12"),
			_order("RO-OPEN", status="Open", next_pms_date="2026-12-12"),
			_order("RO-DOC0", docstatus=0, next_pms_date="2026-12-12"),
			_order("RO-DOC2", docstatus=2, next_pms_date="2026-12-12"),
			_order("RO-STR", docstatus="1", next_pms_date="2026-12-12"),
			_order("RO-FLOAT", docstatus=1.0, next_pms_date="2026-12-12"),
			_order("RO-BOOL", docstatus=True, next_pms_date="2026-12-12"),
			_order("   ", next_pms_date="2026-12-12"),
			_order(None, next_pms_date="2026-12-12"),
			"not-a-row",
			None,
			_order("RO-FOREIGN", customer="CUST-9", next_pms_date="2026-12-12"),
			_order("RO-OK", next_pms_date="2026-12-22"),
		]
		result = _visible(orders=orders)
		self.assertEqual(result["message"], "")
		self.assertEqual(result["line"], f"RO-OK{GAP}2026-12-22")
		self.assertNotIn("RO-FOREIGN", result["line"])
		self.assertNotIn("CUST-9", result["line"])
		self.assertNotIn("CUST-1", result["line"])

	def test_only_bad_rows_have_no_next_pms(self):
		orders = [
			_order(status="Cancelled"),
			_order(docstatus=0),
			_order(docstatus=2),
			_order(docstatus="1"),
			_order(docstatus=1.0),
			_order(docstatus=True),
			"RO-1",
			None,
		]
		result = _visible(orders=orders)
		self.assertEqual(result["message"], NO_NEXT_PMS)
		self.assertEqual(result["line"], "")

	def test_unreadable_next_pms_dates_are_ignored(self):
		orders = [
			_order("RO-BLANK", next_pms_date=""),
			_order("RO-SPACE", next_pms_date="   "),
			_order("RO-NONE", next_pms_date=None),
			_order("RO-WORD", next_pms_date="yesterday"),
			_order("RO-INT", next_pms_date=20261212),
			_order("RO-BAD", next_pms_date="not-a-date"),
			_order("RO-OK", next_pms_date=" 2026-12-20T15:00:00 "),
		]
		result = _visible(orders=orders)
		self.assertEqual(result["line"], f"RO-OK{GAP}2026-12-20")
		self.assertNotIn("15:00", result["line"])
		self.assertEqual(result["message"], "")

	def test_repair_date_and_expected_completion_are_not_the_pms_date(self):
		decoy = _order("RO-DECOY", next_pms_date="")
		decoy["repair_date"] = "2026-12-12"
		decoy["expected_completion_date"] = "2026-12-13"
		real = _order("RO-REAL", next_pms_date="2026-12-28")
		result = _visible(orders=[decoy, real])
		self.assertEqual(result["line"], f"RO-REAL{GAP}2026-12-28")
		alone = _visible(orders=[decoy])
		self.assertEqual(alone["message"], NO_NEXT_PMS)
		self.assertEqual(alone["line"], "")

	def test_date_datetime_and_iso_use_the_calendar_day(self):
		orders = [
			_order("RO-DATE", next_pms_date=datetime.date(2026, 12, 20)),
			_order("RO-DT", next_pms_date=datetime.datetime(2026, 12, 18, 15, 0, 0)),
			_order("RO-ISO", next_pms_date="2026-12-19"),
			_order("RO-ISOT", next_pms_date="2026-12-21T15:00:00"),
		]
		result = _visible(orders=orders, today=datetime.date(2026, 12, 1))
		self.assertEqual(result["line"], f"RO-DT{GAP}2026-12-18")
		self.assertNotIn("15:00", result["line"])

	def test_today_accepts_a_date_a_datetime_and_an_iso_string(self):
		orders = [
			_order("RO-PAST", next_pms_date="2026-12-11"),
			_order("RO-TODAY", next_pms_date="2026-12-12"),
			_order("RO-NEXT", next_pms_date="2026-12-13"),
		]
		for today in (
			datetime.date(2026, 12, 12),
			datetime.datetime(2026, 12, 12, 23, 59),
			"2026-12-12",
			"2026-12-12T15:00:00",
			" 2026-12-12 ",
		):
			result = _visible(orders=orders, today=today)
			self.assertEqual(result["message"], "")
			self.assertEqual(result["line"], f"RO-TODAY{GAP}2026-12-12")

	def test_today_wins_over_a_later_day_and_a_past_day_loses(self):
		orders = [
			_order("RO-LATER", next_pms_date="2026-12-13"),
			_order("RO-PAST", next_pms_date="2026-12-11"),
			_order("RO-TODAY", next_pms_date=datetime.date(2026, 12, 12)),
		]
		result = _visible(orders=orders)
		self.assertEqual(result["line"], f"RO-TODAY{GAP}2026-12-12")
		past_only = _visible(orders=[_order("RO-PAST", next_pms_date="2026-12-11")])
		self.assertEqual(past_only["message"], NO_NEXT_PMS)
		self.assertEqual(past_only["line"], "")

	def test_tie_keeps_the_name_that_sorts_first(self):
		orders = [
			_order("RO-2", next_pms_date="2026-12-20"),
			_order("RO-10", next_pms_date=datetime.date(2026, 12, 20)),
			_order("RO-B", next_pms_date="2026-12-20T08:00:00"),
			_order("RO-A", next_pms_date=datetime.datetime(2026, 12, 20, 1, 0)),
		]
		result = _visible(orders=orders)
		self.assertEqual(result["message"], "")
		self.assertEqual(result["line"], f"RO-10{GAP}2026-12-20")

	def test_two_rows_with_one_name_use_the_earlier_date(self):
		orders = [
			_order("RO-1", next_pms_date="2026-12-25", status=COMPLETED),
			_order("RO-2", next_pms_date="2026-12-19", status=SUBMITTED),
			_order("RO-1", next_pms_date=datetime.datetime(2026, 12, 18, 23, 30), status=DRAFT),
		]
		result = _visible(orders=orders)
		self.assertEqual(result["line"], f"RO-1{GAP}2026-12-18")
		self.assertNotIn("23:30", result["line"])
		self.assertEqual(result["message"], "")

	def test_minimum_date_for_a_name_is_what_competes(self):
		orders = [
			_order("RO-1", next_pms_date="2026-12-01"),
			_order("RO-1", next_pms_date="2026-12-15"),
			_order("RO-2", next_pms_date="2026-12-20"),
		]
		result = _visible(orders=orders)
		self.assertEqual(result["line"], f"RO-2{GAP}2026-12-20")
		alone = _visible(
			orders=[
				_order("RO-1", next_pms_date="2026-12-01"),
				_order("RO-1", next_pms_date="2026-12-30"),
			]
		)
		self.assertEqual(alone["message"], NO_NEXT_PMS)
		self.assertEqual(alone["line"], "")

	def test_loaded_list_with_no_qualifying_date(self):
		for orders in ([], [_order(next_pms_date="")], [_order(next_pms_date="   ")], {"name": "RO-1"}):
			result = _visible(orders=orders)
			self.assertEqual(result["message"], NO_NEXT_PMS)
			self.assertEqual(result["line"], "")

	def test_orders_none_is_empty_for_a_portal_user(self):
		for today in (None, "", TODAY, "soon"):
			result = _visible(orders=None, today=today)
			self.assertEqual(result, {"message": "", "line": ""})
			self.assertNotEqual(result["message"], NO_NEXT_PMS)

	def test_unreadable_today_with_a_loaded_list(self):
		orders = [_order(next_pms_date="2026-12-20")]
		for today in (None, "", "   ", "soon", "yesterday", 20261212):
			result = _visible(orders=orders, today=today)
			self.assertEqual(result["message"], NO_NEXT_PMS)
			self.assertEqual(result["line"], "")

	def test_line_is_only_the_name_and_the_date(self):
		order = _order(name=" RO-9 ", customer=" CUST-1 ", next_pms_date="2026-12-20")
		order["plate_no"] = "ABC 123"
		order["chassis_number"] = "CHASSIS-9"
		order["engine_number"] = "ENGINE-9"
		order["address"] = "12 Main"
		order["email"] = "a@b.c"
		order["mobile"] = "555"
		order["odometer"] = "44000"
		order["service_advisor"] = "ADV-1"
		order["customer_name"] = "Ada"
		order["grand_total"] = "1500"
		result = _visible(orders=[order])
		self.assertEqual(set(result), {"message", "line"})
		self.assertEqual(result["message"], "")
		self.assertEqual(result["line"], f"RO-9{GAP}2026-12-20")
		for private in (
			"ABC 123",
			"CHASSIS-9",
			"ENGINE-9",
			"12 Main",
			"a@b.c",
			"555",
			"44000",
			"ADV-1",
			"Ada",
			"1500",
			"CUST-1",
		):
			self.assertNotIn(private, result["line"])
			self.assertNotIn(private, result["message"])


class TestNextPmsFiles(unittest.TestCase):
	def test_page_source_follows_the_session_and_query_rules(self):
		source = PAGE_PY.read_text(encoding="utf-8")
		rules = RULES_PY.read_text(encoding="utf-8")
		context = _method(source, "get_context")

		self.assertIn("ADR-059", source)
		self.assertIn("/next-pms", source)
		self.assertIn("no_cache = 1", source)
		self.assertIn("sitemap = 0", source)
		self.assertIn("no_sitemap = 1", source)
		self.assertIn("frappe.session.user", source)
		self.assertNotIn("frappe.session.user =", source)
		self.assertNotIn("session.user =", source)
		self.assertNotIn("get_doc", source)
		self.assertNotIn("frappe.get_all", source)
		self.assertNotIn('["in", []]', source)
		self.assertIn("frappe.db.get_all", source)

		strip_at = context.index('(user or "").strip() in ("", "Guest")')
		redirect_at = context.index('frappe.redirect("/login?redirect-to=/next-pms")')
		query_at = context.index("frappe.db.get_all")
		self.assertLess(strip_at, redirect_at)
		self.assertLess(redirect_at, query_at)

		first = context.index("visible_next_pms(")
		first_call = context[first : context.index(")", first)]
		self.assertIn("None, None", first_call)
		gate = context.index('if preview["message"] == NOT_A_PORTAL_USER:')
		return_at = context.index("return", gate)
		repair_at = context.index('"Repair Order"')
		self.assertLess(context.index('context.title = "Next PMS"'), return_at)
		self.assertLess(first, gate)
		self.assertLess(return_at, repair_at)
		self.assertLess(context.index("if not customers:"), repair_at)
		self.assertNotIn('"Repair Order"', context[:return_at])

		second = context.index("visible_next_pms(", first + 1)
		second_call = context[second : context.index("\n", second)]
		self.assertIn("frappe.utils.today()", second_call)
		self.assertNotIn("None", second_call)
		self.assertIn('result["message"] or result["line"]', context)
		self.assertLess(repair_at, second)

		self.assertIn('filters={"user": user, "parenttype": "Customer"}', source)
		self.assertIn('fields=["user", "parent", "parenttype"]', source)
		self.assertIn('"customer": ["in", customers]', source)
		self.assertIn('"docstatus": 1', source)
		self.assertIn('["Draft", "Submitted", "Completed"]', source)
		self.assertNotIn('"Cancelled"', source)
		self.assertEqual(
			source.count('fields=["name", "docstatus", "status", "customer", "next_pms_date"]'),
			1,
		)
		for word in (
			"repair_date",
			"expected_completion_date",
			"plate_no",
			"grand_total",
			"amount",
			"plate",
			"chassis",
			"engine",
			"address",
			"email",
			"mobile",
			"odometer",
			"advisor",
		):
			self.assertNotIn(word, source, word)

		self.assertNotIn("import frappe", rules)
		self.assertNotIn("from frappe", rules)
		self.assertNotIn("date.today", rules)
		self.assertNotIn("datetime.now", rules)
		self.assertNotIn("repair_date", rules)
		self.assertNotIn("expected_completion_date", rules)
		for word in HIDDEN:
			self.assertNotIn(word, rules, word)
		line_fn = _method(rules, "_line")
		self.assertIn("{name}", line_fn)
		self.assertIn("isoformat", line_fn)
		self.assertNotIn("customer", line_fn)
		for word in HIDDEN:
			self.assertNotIn(word, line_fn, word)

	def test_template_is_one_paragraph(self):
		html = PAGE_HTML.read_text(encoding="utf-8")
		self.assertEqual(
			html,
			'{% extends "templates/web.html" %}\n'
			'{% block title %}{{ _("Next PMS") }}{% endblock %}\n'
			"{% block page_content %}\n"
			'<h1>{{ _("Next PMS") }}</h1>\n'
			"{% if message %}\n"
			"<p>{{ message }}</p>\n"
			"{% endif %}\n"
			"{% endblock %}\n",
		)
		self.assertNotIn("|safe", html)
		self.assertNotIn("<ul>", html)
		self.assertNotIn("<li>", html)
		shown = html.replace("templates", "")
		for word in (*HIDDEN, "customer", "|safe"):
			self.assertNotIn(word, shown, word)

	def test_repair_order_json_and_controller(self):
		repair_order = json.loads(REPAIR_ORDER_JSON.read_text(encoding="utf-8"))
		field_order = repair_order["field_order"]
		repair_at = field_order.index("repair_date")
		self.assertEqual(field_order[repair_at + 1], "next_pms_date")
		self.assertEqual(field_order[repair_at + 2], "service_type")
		self.assertEqual(field_order.count("next_pms_date"), 1)

		fields = repair_order["fields"]
		names = [field["fieldname"] for field in fields]
		index = names.index("repair_date")
		self.assertEqual(names[index + 1], "next_pms_date")
		self.assertEqual(names[index + 2], "service_type")
		field = fields[index + 1]
		self.assertEqual(
			field,
			{
				"fieldname": "next_pms_date",
				"fieldtype": "Date",
				"label": "Next PMS Date",
			},
		)
		for flag in (
			"default",
			"reqd",
			"read_only",
			"hidden",
			"allow_on_submit",
			"in_list_view",
			"in_standard_filter",
			"fetch_from",
			"options",
			"description",
		):
			self.assertNotIn(flag, field)

		status = next(row for row in fields if row["fieldname"] == "status")
		self.assertEqual(status["options"], "Draft\nSubmitted\nCompleted\nCancelled")
		self.assertEqual(status.get("default"), "Draft")
		self.assertNotIn("allow_on_submit", status)

		principal = next(row for row in fields if row["fieldname"] == "principal_decision")
		self.assertEqual(principal.get("allow_on_submit"), 1)
		self.assertEqual(repair_order["search_fields"], "plate_no, vehicle_id_no, customer")

		roles = [row.get("role") for row in repair_order["permissions"]]
		self.assertNotIn("Website User", roles)
		self.assertNotIn("next_pms_date", REPAIR_ORDER_PY.read_text(encoding="utf-8"))

	def test_guide_hooks_portal_and_other_routes(self):
		guide = REPAIR_ORDER_MD.read_text(encoding="utf-8")
		self.assertIn(
			"Repair Date is filled on this form.\n\n"
			"Next PMS Date is the next preventive-maintenance date. It is filled on this form.",
			guide,
		)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("next-pms", hooks)
		self.assertNotIn("next_pms", hooks)
		portal = PORTAL_HTML.read_text(encoding="utf-8")
		self.assertNotIn("next-pms", portal)
		for name in (
			"repair_history.py",
			"warranty_details.py",
			"insurance_records.py",
			"appointment_request.py",
			"customer_notice.py",
		):
			self.assertNotIn("next_pms", (WWW / name).read_text(encoding="utf-8"))

	def test_decision_logs_record_adr_059(self):
		expected = {
			AUTODS_LOG: "The same section is in `docs/project/DECISION_LOG.md`.",
			PROJECT_LOG: "The same section is in `docs/autods/DECISION_LOG.md`.",
		}
		for path, sentence in expected.items():
			text = path.read_text(encoding="utf-8")
			self.assertEqual(text.count("## ADR-059 — Customer next PMS"), 1)
			self.assertIn("Later, not built: next PMS. No date for it is stored.", text)
			section = text[text.index("## ADR-059 — Customer next PMS") :]
			self.assertIn(sentence, section)
			self.assertIn("Later, not built: a Principal Management module.", section)
			self.assertIn("Principal Management", section)
