# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer warranty details follow ADR-056.

This file reads the website route, the hooks file, the static portal file,
and the Warranty Claim JSON. It imports ``warranty_details_rules``, which
does not import Frappe.
"""

import datetime
import json
import unittest
from pathlib import Path

from autods.service.warranty_details_rules import (
	NO_WARRANTY_DETAILS,
	NOT_A_PORTAL_USER,
	SUBMITTED,
	portal_customers,
	portal_repair_order_names,
	visible_warranty_details,
)

SERVICE = Path(__file__).resolve().parent
APP = SERVICE.parent
RULES_PY = SERVICE / "warranty_details_rules.py"
HOOKS_PY = APP / "hooks.py"
PAGE_HTML = APP / "www" / "warranty-details.html"
PAGE_PY = APP / "www" / "warranty_details.py"
PORTAL_HTML = APP / "public" / "customer_portal.html"
CLAIM_JSON = SERVICE / "doctype" / "warranty_claim" / "warranty_claim.json"

USER = "advisor@example.com"
GAP = " \u00b7 "
OMITTED = (
	"plate_no",
	"chassis",
	"engine",
	"odometer",
	"vehicle_unit",
	"sales_invoice",
	"grand_total",
	"campaign",
	"principal_decision",
	"failed_part_return",
	"insurance",
	"|safe",
)


def _portal(parent="CUST-1", user=USER, parenttype="Customer"):
	return {"user": user, "parent": parent, "parenttype": parenttype}


def _order(name="RO-1", customer="CUST-1", failure_date="2026-04-01", coverage="3 year"):
	return {
		"name": name,
		"customer": customer,
		"failure_date": failure_date,
		"coverage": coverage,
	}


def _claim(name="WC-1", repair_order="RO-1", docstatus=1, status=SUBMITTED, **extra):
	row = {
		"name": name,
		"repair_order": repair_order,
		"docstatus": docstatus,
		"status": status,
	}
	row.update(extra)
	return row


def _visible(user=USER, rows=None, claims=None, orders=None):
	if rows is None:
		rows = [_portal()]
	if orders is None:
		orders = [_order()]
	return visible_warranty_details(user, rows, claims, orders)


def _names(result):
	return [claim["name"] for claim in result["claims"]]


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + 1 :]
	ends = [at for token in ("\n\tdef ", "\ndef ") if (at := rest.find(token)) != -1]
	end = min(ends) if ends else len(rest)
	return source[start : start + 1 + end]


class TestWarrantyDetailsRules(unittest.TestCase):
	def test_sentences(self):
		self.assertEqual(NOT_A_PORTAL_USER, "This login is not a portal user for a customer.")
		self.assertEqual(NO_WARRANTY_DETAILS, "There are no warranty details.")
		self.assertEqual(SUBMITTED, "Submitted")

	def test_guest_blank_and_whitespace_user_see_nothing(self):
		rows = [_portal(user="Guest"), _portal()]
		claims = [_claim()]
		for user in ("Guest", " Guest ", "", "   ", "\n\t ", None):
			result = _visible(user=user, rows=rows, claims=claims)
			self.assertEqual(result["message"], "")
			self.assertEqual(result["claims"], [])
			self.assertEqual(portal_customers(user, rows), [])
			self.assertEqual(portal_repair_order_names(user, rows, [_order()]), [])

	def test_no_portal_row_uses_the_login_sentence(self):
		result = _visible(rows=[], claims=[_claim()])
		self.assertEqual(result["message"], NOT_A_PORTAL_USER)
		self.assertEqual(result["claims"], [])

	def test_supplier_blank_parent_and_other_user_are_hidden(self):
		for rows in (
			[_portal(parenttype="Supplier")],
			[_portal(parent="")],
			[_portal(parent="   ")],
			[_portal(parent=None)],
			[_portal(user="other@example.com")],
			[_portal(parenttype="customer")],
		):
			result = _visible(rows=rows, claims=[_claim()])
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
		claims = [
			_claim("WC-9", repair_order="RO-9"),
			_claim("WC-10", repair_order="RO-10"),
			_claim("WC-1", repair_order=" RO-1 "),
		]
		result = _visible(rows=rows, claims=claims, orders=orders)
		self.assertEqual(_names(result), ["WC-1"])
		self.assertEqual(portal_customers(USER, rows), ["CUST-1"])
		self.assertNotIn("CUST-10", result["claims"][0]["line"])

	def test_padded_ids_match_and_customer_prefix_does_not(self):
		rows = [_portal(parent=" CUST-1 ")]
		orders = [_order("RO-1", customer="CUST-1"), _order("RO-10", customer="CUST-10")]
		claims = [_claim("WC-1", "RO-1"), _claim("WC-10", "RO-10")]
		result = _visible(rows=rows, claims=claims, orders=orders)
		self.assertEqual(_names(result), ["WC-1"])
		self.assertEqual(portal_customers(USER, rows), ["CUST-1"])

	def test_several_portal_customers_see_only_their_claims(self):
		rows = [_portal(parent="CUST-2"), _portal(parent="CUST-1")]
		orders = [_order("RO-1", customer="CUST-1"), _order("RO-2", customer="CUST-2")]
		claims = [_claim("WC-1", "RO-1"), _claim("WC-2", "RO-2"), _claim("WC-9", "RO-9")]
		result = _visible(rows=rows, claims=claims, orders=orders)
		self.assertEqual(_names(result), ["WC-1", "WC-2"])
		self.assertEqual(portal_repair_order_names(USER, rows, orders), ["RO-1", "RO-2"])

	def test_submitted_claim_on_an_owned_order_is_included(self):
		result = _visible(claims=[_claim(status=" Submitted ")])
		self.assertEqual(result["message"], "")
		self.assertEqual(
			result["claims"][0]["line"],
			f"WC-1{GAP}RO-1{GAP}2026-04-01{GAP}3 year{GAP}{SUBMITTED}",
		)

	def test_draft_cancelled_and_unowned_claims_are_dropped(self):
		claims = [
			_claim("WC-DRAFT", docstatus=0, status="Draft"),
			_claim("WC-DRAFT-SUBMITTED", docstatus=1, status="Draft"),
			_claim("WC-CANCEL", docstatus=2, status=SUBMITTED),
			_claim("WC-STRING", docstatus="1"),
			_claim("WC-FLOAT", docstatus=1.0),
			_claim("WC-BOOL", docstatus=True),
			_claim("WC-OTHER", repair_order="RO-9"),
			_claim("WC-BLANK-RO", repair_order="   "),
			_claim("   ", repair_order="RO-1"),
			"WC-1",
			None,
		]
		result = _visible(claims=claims)
		self.assertEqual(result["message"], NO_WARRANTY_DETAILS)
		self.assertEqual(result["claims"], [])
		self.assertEqual(portal_repair_order_names(USER, [_portal()], None), [])

	def test_claims_none_is_not_the_empty_sentence(self):
		result = _visible(claims=None)
		self.assertEqual(result["message"], "")
		self.assertEqual(result["claims"], [])
		self.assertNotEqual(result["message"], NO_WARRANTY_DETAILS)

	def test_loaded_empty_list_uses_the_empty_sentence(self):
		result = _visible(claims=[])
		self.assertEqual(result["message"], NO_WARRANTY_DETAILS)

	def test_not_a_portal_sentence_wins(self):
		for claims in (None, [], [_claim()]):
			result = _visible(rows=[], claims=claims)
			self.assertEqual(result["message"], NOT_A_PORTAL_USER)
			self.assertEqual(result["claims"], [])

	def test_coverage_and_date_come_from_the_owned_order(self):
		orders = [
			_order("RO-1", failure_date="2026-05-02", coverage="  Powertrain  "),
			_order("RO-1", failure_date="2026-01-01", coverage="Ignored duplicate"),
		]
		claim = _claim()
		claim["coverage"] = "From the claim"
		claim["failure_date"] = "1999-01-01"
		claim["vehicle_unit"] = "CHASSIS-1"
		claim["sales_invoice"] = "SINV-1"
		claim["customer"] = "CUST-1"
		result = _visible(claims=[claim], orders=orders)
		line = result["claims"][0]["line"]
		self.assertEqual(line, f"WC-1{GAP}RO-1{GAP}2026-05-02{GAP}Powertrain{GAP}{SUBMITTED}")
		for private in ("From the claim", "1999-01-01", "CHASSIS-1", "SINV-1", "CUST-1", "Ignored"):
			self.assertNotIn(private, line)
		self.assertEqual(set(result["claims"][0]), {"name", "line"})

	def test_blank_coverage_and_unparsed_date_leave_empty_slots(self):
		orders = [_order(failure_date="not-a-date", coverage="   ")]
		result = _visible(claims=[_claim()], orders=orders)
		self.assertEqual(result["claims"][0]["line"], f"WC-1{GAP}RO-1{GAP}{GAP}{GAP}{SUBMITTED}")

	def test_numeric_coverage_is_not_shown(self):
		orders = [_order(coverage=1500)]
		result = _visible(claims=[_claim()], orders=orders)
		self.assertNotIn("1500", result["claims"][0]["line"])
		self.assertEqual(result["claims"][0]["line"], f"WC-1{GAP}RO-1{GAP}2026-04-01{GAP}{GAP}{SUBMITTED}")

	def test_dates_sort_descending_with_blanks_last_then_name(self):
		orders = [
			_order("RO-A", failure_date=datetime.date(2026, 1, 1)),
			_order("RO-B", failure_date="2026-01-01"),
			_order("RO-C", failure_date=None),
			_order("RO-D", failure_date="   "),
			_order("RO-E", failure_date="not-a-date"),
			_order("RO-G", failure_date="2026-03-01T09:30:00"),
			_order("RO-F", failure_date=datetime.datetime(2026, 2, 15, 8, 0)),
		]
		claims = [
			_claim(f"WC-{name[-1]}", name)
			for name in ("RO-B", "RO-A", "RO-D", "RO-C", "RO-E", "RO-G", "RO-F")
		]
		result = _visible(claims=claims, orders=orders)
		self.assertEqual(_names(result), ["WC-G", "WC-F", "WC-A", "WC-B", "WC-C", "WC-D", "WC-E"])
		by_name = {claim["name"]: claim["line"] for claim in result["claims"]}
		self.assertEqual(by_name["WC-G"], f"WC-G{GAP}RO-G{GAP}2026-03-01{GAP}3 year{GAP}{SUBMITTED}")
		self.assertNotIn("09:30", by_name["WC-G"])
		self.assertEqual(by_name["WC-D"], f"WC-D{GAP}RO-D{GAP}{GAP}3 year{GAP}{SUBMITTED}")

	def test_duplicate_claim_name_keeps_the_later_failure_date(self):
		orders = [
			_order("RO-EARLY", failure_date="2026-01-01", coverage="Early"),
			_order("RO-LATE", failure_date="2026-06-01", coverage="Late"),
		]
		claims = [
			_claim("WC-1", "RO-EARLY"),
			_claim("WC-1", "RO-LATE"),
		]
		result = _visible(claims=claims, orders=orders)
		self.assertEqual(_names(result), ["WC-1"])
		self.assertEqual(
			result["claims"][0]["line"], f"WC-1{GAP}RO-LATE{GAP}2026-06-01{GAP}Late{GAP}{SUBMITTED}"
		)

	def test_same_date_tie_keeps_the_earlier_name(self):
		orders = [
			_order("RO-1", failure_date="2026-06-01", coverage="First"),
			_order("RO-2", failure_date=datetime.datetime(2026, 6, 1, 23, 59), coverage="Second"),
		]
		claims = [_claim("WC-2", "RO-2"), _claim("WC-1", "RO-1")]
		result = _visible(claims=claims, orders=orders)
		self.assertEqual(_names(result), ["WC-1", "WC-2"])

	def test_order_names_skip_other_customers_and_blanks(self):
		orders = [
			_order(" RO-B ", customer=" CUST-1 "),
			_order("RO-A", customer="CUST-1"),
			_order("RO-Z", customer="CUST-10"),
			_order("   ", customer="CUST-1"),
			_order("RO-A", customer="CUST-1"),
			"RO-1",
			None,
		]
		self.assertEqual(portal_repair_order_names(USER, [_portal()], orders), ["RO-A", "RO-B"])
		self.assertEqual(portal_repair_order_names(USER, [], orders), [])


class TestWarrantyDetailsPage(unittest.TestCase):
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

		redirect_at = context.index('frappe.redirect("/login?redirect-to=/warranty-details")')
		self.assertLess(context.index('if (user or "").strip() in ("", "Guest"):'), redirect_at)
		self.assertLess(redirect_at, context.index("frappe.db"))

		first = context.index("visible_warranty_details(")
		first_call = context[first : context.index(")", first) + 1]
		self.assertIn("None, None", first_call)
		message_return = context.index("if context.message:")
		return_at = context.index("return", message_return)
		repair_order_at = context.index('"Repair Order"')
		self.assertLess(context.index('context.title = "Warranty Details"'), return_at)
		self.assertLess(first, message_return)
		self.assertLess(return_at, repair_order_at)
		self.assertNotIn('"Repair Order"', context[:return_at])
		self.assertNotIn('"Warranty Claim"', context[:return_at])
		self.assertLess(context.index("if not customers:"), repair_order_at)

		empty_orders = context.index("if not order_names:")
		claim_at = context.index('"Warranty Claim"')
		self.assertLess(repair_order_at, empty_orders)
		self.assertLess(empty_orders, claim_at)
		self.assertNotIn("Warranty Claim", context[:empty_orders])

		self.assertIn('filters={"user": user, "parenttype": "Customer"}', source)
		self.assertIn('fields=["user", "parent", "parenttype"]', source)
		self.assertIn('"customer": ["in", customers]', source)
		self.assertIn('fields=["name", "customer", "failure_date", "coverage"]', source)
		self.assertIn('"repair_order": ["in", order_names]', source)
		self.assertIn('"docstatus": 1', source)
		self.assertIn('"status": "Submitted"', source)
		self.assertIn('fields=["name", "docstatus", "status", "repair_order"]', source)

		self.assertIn("{% if message %}", html)
		self.assertIn("claim.line", html)
		self.assertIn("Warranty Details", html)
		self.assertNotIn("|safe", html)
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("from frappe", rules)
		for word in OMITTED:
			self.assertNotIn(word, source)
			self.assertNotIn(word, html)
			self.assertNotIn(word, rules)

	def test_permissions_hooks_and_portal_stay_unwired(self):
		claim = json.loads(CLAIM_JSON.read_text(encoding="utf-8"))
		roles = [row.get("role") for row in claim["permissions"]]
		self.assertNotIn("Website User", roles)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("warranty-details", hooks)
		self.assertNotIn("warranty_details", hooks)
		portal = PORTAL_HTML.read_text(encoding="utf-8")
		self.assertNotIn("warranty-details", portal)
		self.assertNotIn("warranty_details", portal)
