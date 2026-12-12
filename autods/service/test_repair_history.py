# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer repair history follows ADR-055.

This file reads the website route, the hooks file, the static portal file,
and the Repair Order and Repair Type JSON. It imports ``repair_history_rules``,
which does not import Frappe.
"""

import datetime
import json
import unittest
from pathlib import Path

from autods.service.repair_history_rules import (
	COMPLETED,
	DRAFT,
	NO_REPAIR_HISTORY,
	NOT_A_PORTAL_USER,
	SUBMITTED,
	portal_customers,
	qualifying_repair_type_codes,
	visible_repair_history,
)

SERVICE = Path(__file__).resolve().parent
APP = SERVICE.parent
RULES_PY = SERVICE / "repair_history_rules.py"
HOOKS_PY = APP / "hooks.py"
WWW = APP / "www"
PAGE_HTML = WWW / "repair-history.html"
PAGE_PY = WWW / "repair_history.py"
PORTAL_HTML = APP / "public" / "customer_portal.html"
REPAIR_ORDER_JSON = SERVICE / "doctype" / "repair_order" / "repair_order.json"
REPAIR_TYPE_JSON = APP / "autods" / "doctype" / "repair_type" / "repair_type.json"

USER = "advisor@example.com"
GAP = " \u00b7 "
OMITTED = (
	"plate_no",
	"chassis",
	"engine",
	"odometer",
	"service_description",
	"service_type",
	"is_general_repair",
	"is_body_repair",
	"grand_total",
	"|safe",
)


def _portal(parent="CUST-1", user=USER, parenttype="Customer"):
	return {"user": user, "parent": parent, "parenttype": parenttype}


def _order(
	name="RO-1",
	*,
	customer="CUST-1",
	docstatus=1,
	status=DRAFT,
	repair_date="2026-01-15",
	repair_type="PMS",
):
	return {
		"name": name,
		"customer": customer,
		"docstatus": docstatus,
		"status": status,
		"repair_date": repair_date,
		"repair_type": repair_type,
	}


def _visible(user=USER, rows=None, orders=None, descriptions=None):
	if rows is None:
		rows = [_portal()]
	return visible_repair_history(user, rows, orders, descriptions or {})


def _names(result):
	return [order["name"] for order in result["orders"]]


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + 1 :]
	ends = [at for token in ("\n\tdef ", "\ndef ") if (at := rest.find(token)) != -1]
	end = min(ends) if ends else len(rest)
	return source[start : start + 1 + end]


class TestRepairHistoryRules(unittest.TestCase):
	def test_sentences_and_statuses(self):
		self.assertEqual(NOT_A_PORTAL_USER, "This login is not a portal user for a customer.")
		self.assertEqual(NO_REPAIR_HISTORY, "There is no repair history.")
		self.assertEqual([DRAFT, SUBMITTED, COMPLETED], ["Draft", "Submitted", "Completed"])

	def test_guest_blank_and_whitespace_user_see_nothing_even_with_orders(self):
		rows = [_portal(user="Guest"), _portal()]
		orders = [_order()]
		for user in ("Guest", " Guest ", "", "   ", "\n\t ", None):
			result = _visible(user=user, rows=rows, orders=orders)
			self.assertEqual(result["message"], "")
			self.assertEqual(result["orders"], [])
			self.assertEqual(qualifying_repair_type_codes(user, rows, orders), [])
			self.assertEqual(portal_customers(user, rows), [])

	def test_no_portal_row_uses_the_login_sentence(self):
		result = _visible(rows=[], orders=[_order()])
		self.assertEqual(result["message"], NOT_A_PORTAL_USER)
		self.assertEqual(result["orders"], [])

	def test_supplier_parent_is_not_a_customer_portal(self):
		rows = [_portal(parent="CUST-1", parenttype="Supplier")]
		result = _visible(rows=rows, orders=[_order()])
		self.assertEqual(result["message"], NOT_A_PORTAL_USER)
		self.assertEqual(result["orders"], [])
		self.assertEqual(portal_customers(USER, rows), [])

	def test_blank_parent_is_not_a_customer_portal(self):
		for parent in ("", "   ", None):
			rows = [_portal(parent=parent)]
			result = _visible(rows=rows, orders=[_order()])
			self.assertEqual(result["message"], NOT_A_PORTAL_USER)
			self.assertEqual(result["orders"], [])
			self.assertEqual(portal_customers(USER, rows), [])

	def test_other_users_row_is_hidden(self):
		rows = [_portal(user="other@example.com", parent="CUST-1")]
		result = _visible(rows=rows, orders=[_order()])
		self.assertEqual(result["message"], NOT_A_PORTAL_USER)
		self.assertEqual(result["orders"], [])

	def test_lowercase_parenttype_is_not_customer(self):
		rows = [_portal(parenttype="customer")]
		result = _visible(rows=rows, orders=[_order()])
		self.assertEqual(result["message"], NOT_A_PORTAL_USER)
		self.assertEqual(portal_customers(USER, rows), [])

	def test_bad_rows_do_not_drop_a_real_customer_parent(self):
		rows = [
			{"user": "other@example.com", "parent": "CUST-9", "parenttype": "Customer"},
			{"user": USER, "parent": "SUP-1", "parenttype": "Supplier"},
			{"user": USER, "parent": "   ", "parenttype": "Customer"},
			"not-a-row",
			None,
			{"user": f" {USER} ", "parent": " CUST-1 ", "parenttype": " Customer "},
		]
		orders = [
			_order("RO-9", customer="CUST-9"),
			_order("RO-10", customer="CUST-10"),
			_order("RO-1", customer=" CUST-1 "),
		]
		result = _visible(rows=rows, orders=orders)
		self.assertEqual(result["message"], "")
		self.assertEqual(_names(result), ["RO-1"])
		self.assertEqual(portal_customers(USER, rows), ["CUST-1"])

	def test_padded_ids_match_and_customer_prefix_does_not(self):
		rows = [_portal(parent=" CUST-1 ")]
		orders = [
			_order("RO-10", customer="CUST-10"),
			_order("RO-1", customer="CUST-1"),
		]
		result = _visible(rows=rows, orders=orders)
		self.assertEqual(_names(result), ["RO-1"])
		self.assertNotIn("CUST-10", result["orders"][0]["line"])
		self.assertNotIn("CUST-1", result["orders"][0]["line"])

	def test_portal_customers_are_distinct_and_sorted(self):
		rows = [
			_portal(parent="CUST-2"),
			_portal(parent=" CUST-10 "),
			_portal(parent="CUST-2"),
			_portal(parent="CUST-1"),
			_portal(parent="SUP-1", parenttype="Supplier"),
		]
		self.assertEqual(portal_customers(USER, rows), ["CUST-1", "CUST-10", "CUST-2"])

	def test_submitted_draft_status_is_included(self):
		result = _visible(orders=[_order(status=" Draft ")])
		self.assertEqual(result["message"], "")
		self.assertEqual(len(result["orders"]), 1)
		self.assertTrue(result["orders"][0]["line"].endswith(f"{GAP}{DRAFT}"))

	def test_submitted_and_completed_are_included(self):
		orders = [
			_order("RO-S", status=SUBMITTED, repair_date="2026-02-01"),
			_order("RO-C", status=COMPLETED, repair_date="2026-03-01"),
		]
		result = _visible(orders=orders)
		self.assertEqual(_names(result), ["RO-C", "RO-S"])
		self.assertTrue(result["orders"][0]["line"].endswith(f"{GAP}{COMPLETED}"))
		self.assertTrue(result["orders"][1]["line"].endswith(f"{GAP}{SUBMITTED}"))

	def test_cancelled_docstatus_and_unknown_status_are_dropped(self):
		orders = [
			_order("RO-CANCEL", status="Cancelled"),
			_order("RO-DRAFT-DOC", docstatus=0, status=DRAFT),
			_order("RO-CANCEL-DOC", docstatus=2, status=COMPLETED),
			_order("RO-UNKNOWN", status="Open"),
			_order("RO-BLANK-STATUS", status="   "),
			_order("RO-STRING-DOC", docstatus="1", status=DRAFT),
			_order("RO-FLOAT-DOC", docstatus=1.0, status=DRAFT),
		]
		result = _visible(orders=orders)
		self.assertEqual(result["message"], NO_REPAIR_HISTORY)
		self.assertEqual(result["orders"], [])
		self.assertEqual(qualifying_repair_type_codes(USER, [_portal()], orders), [])

	def test_bool_docstatus_is_dropped(self):
		orders = [_order(docstatus=True, status=DRAFT)]
		result = _visible(orders=orders)
		self.assertEqual(result["message"], NO_REPAIR_HISTORY)
		self.assertEqual(result["orders"], [])

	def test_loaded_empty_list_uses_the_history_sentence(self):
		result = _visible(orders=[])
		self.assertEqual(result["message"], NO_REPAIR_HISTORY)
		self.assertEqual(result["orders"], [])

	def test_orders_none_for_a_portal_user_is_not_the_history_sentence(self):
		result = _visible(orders=None)
		self.assertEqual(result["message"], "")
		self.assertEqual(result["orders"], [])
		self.assertNotEqual(result["message"], NO_REPAIR_HISTORY)
		self.assertEqual(qualifying_repair_type_codes(USER, [_portal()], None), [])

	def test_not_a_portal_sentence_wins_for_none_empty_and_rows(self):
		passing = [_order()]
		for orders in (None, [], passing):
			result = _visible(rows=[], orders=orders)
			self.assertEqual(result["message"], NOT_A_PORTAL_USER)
			self.assertEqual(result["orders"], [])
			self.assertNotEqual(result["message"], NO_REPAIR_HISTORY)

	def test_description_is_used_when_it_has_text(self):
		result = _visible(
			orders=[_order(repair_type=" PMS ")],
			descriptions={"PMS": "  Periodic maintenance  "},
		)
		self.assertEqual(
			result["orders"][0]["line"],
			f"RO-1{GAP}2026-01-15{GAP}Periodic maintenance{GAP}{DRAFT}",
		)

	def test_blank_and_whitespace_description_fall_back_to_the_code(self):
		for description in ("", "   ", None, 0):
			result = _visible(orders=[_order(repair_type="PMS")], descriptions={"PMS": description})
			self.assertIn(f"{GAP}PMS{GAP}", result["orders"][0]["line"])

	def test_missing_description_keeps_the_stored_code(self):
		result = _visible(orders=[_order(repair_type="PMS")], descriptions={})
		self.assertIn(f"{GAP}PMS{GAP}", result["orders"][0]["line"])

	def test_foreign_code_description_is_ignored(self):
		result = _visible(
			orders=[_order(repair_type="PMS")],
			descriptions={"OTHER": "Body and paint"},
		)
		line = result["orders"][0]["line"]
		self.assertIn(f"{GAP}PMS{GAP}", line)
		self.assertNotIn("Body and paint", line)

	def test_whitespace_repair_type_is_an_empty_slot_and_not_a_code(self):
		orders = [_order(repair_type="   ", repair_date="2026-03-01")]
		result = _visible(orders=orders, descriptions={"PMS": "Periodic"})
		self.assertEqual(result["orders"][0]["line"], f"RO-1{GAP}2026-03-01{GAP}{GAP}{DRAFT}")
		self.assertEqual(qualifying_repair_type_codes(USER, [_portal()], orders), [])

	def test_dates_sort_descending_with_blanks_last_then_name(self):
		orders = [
			_order("RO-B", repair_date="2026-01-01"),
			_order("RO-A", repair_date=datetime.date(2026, 1, 1)),
			_order("RO-D", repair_date=None),
			_order("RO-C", repair_date="   "),
			_order("RO-E", repair_date="not-a-date"),
			_order("RO-G", repair_date="2026-03-01T09:30:00"),
			_order("RO-F", repair_date=datetime.datetime(2026, 2, 15, 8, 0)),
			_order("RO-H", repair_date=" 2026-02-15 "),
		]
		result = _visible(orders=orders)
		self.assertEqual(_names(result), ["RO-G", "RO-F", "RO-H", "RO-A", "RO-B", "RO-C", "RO-D", "RO-E"])
		by_name = {order["name"]: order["line"] for order in result["orders"]}
		self.assertEqual(by_name["RO-G"], f"RO-G{GAP}2026-03-01{GAP}PMS{GAP}{DRAFT}")
		self.assertNotIn("09:30", by_name["RO-G"])
		self.assertEqual(by_name["RO-F"], f"RO-F{GAP}2026-02-15{GAP}PMS{GAP}{DRAFT}")
		self.assertEqual(by_name["RO-D"], f"RO-D{GAP}{GAP}PMS{GAP}{DRAFT}")
		self.assertEqual(by_name["RO-E"], f"RO-E{GAP}{GAP}PMS{GAP}{DRAFT}")
		self.assertEqual(by_name["RO-C"], f"RO-C{GAP}{GAP}PMS{GAP}{DRAFT}")

	def test_duplicate_name_keeps_the_later_date(self):
		orders = [
			_order("RO-1", repair_date="2026-01-01", status=DRAFT, repair_type="EARLY"),
			_order("RO-1", repair_date="2026-06-01", status=COMPLETED, repair_type="LATE"),
		]
		descriptions = {"EARLY": "Early visit", "LATE": "Late visit"}
		result = _visible(orders=orders, descriptions=descriptions)
		self.assertEqual(_names(result), ["RO-1"])
		self.assertEqual(
			result["orders"][0]["line"],
			f"RO-1{GAP}2026-06-01{GAP}Late visit{GAP}{COMPLETED}",
		)
		self.assertEqual(qualifying_repair_type_codes(USER, [_portal()], orders), ["LATE"])

	def test_same_date_tie_keeps_the_earlier_input_row(self):
		orders = [
			_order(
				"RO-1",
				repair_date="2026-06-01",
				status=DRAFT,
				repair_type="FIRST",
			),
			_order(
				"RO-1",
				repair_date=datetime.datetime(2026, 6, 1, 23, 59),
				status=SUBMITTED,
				repair_type="SECOND",
			),
		]
		descriptions = {"FIRST": "First row", "SECOND": "Second row"}
		result = _visible(orders=orders, descriptions=descriptions)
		self.assertEqual(len(result["orders"]), 1)
		self.assertEqual(
			result["orders"][0]["line"],
			f"RO-1{GAP}2026-06-01{GAP}First row{GAP}{DRAFT}",
		)
		self.assertEqual(qualifying_repair_type_codes(USER, [_portal()], orders), ["FIRST"])

	def test_blank_name_is_dropped(self):
		orders = [
			_order("   ", repair_date="2026-12-01", repair_type="GHOST"),
			_order(None, repair_date="2026-11-01", repair_type="ALSO"),
			_order("RO-1", repair_date="2026-01-01"),
		]
		result = _visible(orders=orders)
		self.assertEqual(_names(result), ["RO-1"])
		self.assertEqual(qualifying_repair_type_codes(USER, [_portal()], orders), ["PMS"])

	def test_qualifying_codes_come_from_passing_rows_only(self):
		orders = [
			_order("RO-2", repair_type=" TYPE-B ", repair_date="2026-05-01"),
			_order("RO-1", repair_type="TYPE-A", repair_date="2026-04-01"),
			_order("RO-3", repair_type="   ", repair_date="2026-06-01"),
			_order("RO-4", repair_type="", repair_date="2026-02-01"),
			_order("RO-5", repair_type="TYPE-Z", status="Cancelled"),
			_order("RO-6", repair_type="TYPE-Y", docstatus=0),
			_order("RO-7", repair_type="TYPE-X", docstatus=2),
			_order("RO-8", repair_type="TYPE-W", customer="CUST-10"),
			_order("RO-9", repair_type="TYPE-V", status="Unknown"),
			_order("RO-11", repair_type="TYPE-U", docstatus=True),
		]
		self.assertEqual(
			qualifying_repair_type_codes(USER, [_portal()], orders),
			["TYPE-A", "TYPE-B"],
		)
		self.assertEqual(qualifying_repair_type_codes("Guest", [_portal()], orders), [])
		self.assertEqual(qualifying_repair_type_codes(USER, [], orders), [])

	def test_line_shape_uses_the_middle_dot_and_hides_private_fields(self):
		order = _order(name=" RO-9 ", customer=" CUST-1 ", repair_date="2026-07-04", repair_type="PMS")
		order["plate_no"] = "ABC 123"
		order["chassis_number"] = "CHASSIS-9"
		order["engine_number"] = "ENGINE-9"
		order["odometer"] = "44000"
		order["service_description"] = "Full story"
		order["service_type"] = "Body"
		order["grand_total"] = "1500"
		result = _visible(orders=[order], descriptions={"PMS": "Periodic"})
		line = result["orders"][0]["line"]
		self.assertEqual(line, f"RO-9{GAP}2026-07-04{GAP}Periodic{GAP}{DRAFT}")
		self.assertEqual(result["orders"][0]["name"], "RO-9")
		self.assertEqual(set(result["orders"][0]), {"name", "line"})
		for private in ("ABC 123", "CHASSIS-9", "ENGINE-9", "44000", "Full story", "1500", "CUST-1"):
			self.assertNotIn(private, line)
		self.assertEqual(result["message"], "")

	def test_non_dict_order_is_dropped(self):
		result = _visible(orders=["RO-1", None, _order("RO-2")])
		self.assertEqual(_names(result), ["RO-2"])


class TestRepairHistoryPage(unittest.TestCase):
	def test_page_source_follows_the_session_and_query_rules(self):
		source = PAGE_PY.read_text(encoding="utf-8")
		html = PAGE_HTML.read_text(encoding="utf-8")
		rules = RULES_PY.read_text(encoding="utf-8")
		context = _method(source, "get_context")

		self.assertIn("no_cache = 1", source)
		self.assertIn("sitemap = 0", source)
		self.assertIn("no_sitemap = 1", source)
		self.assertIn("frappe.session.user", source)
		self.assertNotIn("session.user =", source)
		self.assertNotIn("get_doc", source)
		self.assertNotIn("frappe.get_all", source)
		self.assertNotIn('["in", []]', source)
		self.assertIn("frappe.db.get_all", source)

		guest_at = context.index('if (user or "").strip() in ("", "Guest"):')
		redirect_at = context.index('frappe.redirect("/login?redirect-to=/repair-history")')
		self.assertLess(guest_at, redirect_at)
		self.assertLess(redirect_at, context.index("frappe.db"))

		first = context.index("visible_repair_history(")
		first_call = context[first : context.index(")", first) + 1]
		self.assertIn("None", first_call)
		message_return = context.index("if context.message:")
		return_at = context.index("return", message_return)
		repair_order_at = context.index('"Repair Order"')
		self.assertLess(context.index('context.title = "Repair History"'), return_at)
		self.assertLess(context.index("context.message"), return_at)
		self.assertLess(context.index("context.orders"), return_at)
		self.assertLess(first, message_return)
		self.assertLess(return_at, repair_order_at)
		self.assertNotIn('"Repair Order"', context[:return_at])
		self.assertLess(context.index("if not customers:"), repair_order_at)

		codes_at = context.index("if codes:")
		repair_type_at = context.index('"Repair Type"')
		self.assertLess(repair_order_at, codes_at)
		self.assertLess(codes_at, repair_type_at)
		self.assertNotIn("Repair Type", context[:codes_at])
		second = context.index("visible_repair_history(", first + 1)
		self.assertLess(repair_type_at, second)
		self.assertNotIn("None", context[second : context.index(")", second) + 1])

		self.assertIn('filters={"user": user, "parenttype": "Customer"}', source)
		self.assertIn('fields=["user", "parent", "parenttype"]', source)
		self.assertIn('"customer": ["in", customers]', source)
		self.assertIn('"docstatus": 1', source)
		self.assertIn('["Draft", "Submitted", "Completed"]', source)
		self.assertNotIn('"Cancelled"', source)
		self.assertIn(
			'fields=["name", "docstatus", "status", "customer", "repair_date", "repair_type"]',
			source,
		)
		self.assertIn('filters={"name": ["in", codes]}', source)
		self.assertIn('fields=["name", "description"]', source)

		self.assertIn("{% if message %}", html)
		self.assertIn("order.line", html)
		self.assertIn("Repair History", html)
		self.assertNotIn("|safe", html)
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("from frappe", rules)
		for word in OMITTED:
			self.assertNotIn(word, source)
			self.assertNotIn(word, html)
			self.assertNotIn(word, rules)

	def test_permissions_hooks_and_portal_stay_unwired(self):
		repair_order = json.loads(REPAIR_ORDER_JSON.read_text(encoding="utf-8"))
		repair_type = json.loads(REPAIR_TYPE_JSON.read_text(encoding="utf-8"))
		order_roles = [row.get("role") for row in repair_order["permissions"]]
		type_roles = [row.get("role") for row in repair_type["permissions"]]
		self.assertNotIn("Website User", order_roles)
		self.assertNotIn("Website User", type_roles)
		status = next(field for field in repair_order["fields"] if field["fieldname"] == "status")
		self.assertEqual(status.get("default"), "Draft")
		self.assertNotIn("allow_on_submit", status)

		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("repair-history", hooks)
		self.assertNotIn("repair_history", hooks)
		portal = PORTAL_HTML.read_text(encoding="utf-8")
		self.assertNotIn("repair-history", portal)
		self.assertNotIn("repair_history", portal)
