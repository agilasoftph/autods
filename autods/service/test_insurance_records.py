# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer insurance records follow ADR-057.

This file reads the website route, the hooks file, the static portal file,
and the Repair Order JSON. It imports ``insurance_records_rules``, which
does not import Frappe.
"""

import json
import unittest
from pathlib import Path

from autods.service.insurance_records_rules import (
	COMPLETED,
	DRAFT,
	NO_INSURANCE_RECORDS,
	NOT_A_PORTAL_USER,
	SUBMITTED,
	portal_customers,
	visible_insurance_records,
)

SERVICE = Path(__file__).resolve().parent
APP = SERVICE.parent
RULES_PY = SERVICE / "insurance_records_rules.py"
HOOKS_PY = APP / "hooks.py"
PAGE_HTML = APP / "www" / "insurance-records.html"
PAGE_PY = APP / "www" / "insurance_records.py"
PORTAL_HTML = APP / "public" / "customer_portal.html"
REPAIR_ORDER_JSON = SERVICE / "doctype" / "repair_order" / "repair_order.json"

USER = "advisor@example.com"
GAP = " \u00b7 "
OMITTED = (
	"plate_no",
	"chassis",
	"engine",
	"odometer",
	"grand_total",
	"insurance_billed",
	"participation",
	"depreciation",
	"premium",
	"sales_invoice",
	"vehicle_unit",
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
	claim="CLM-1",
	insurer="",
	company="Insurer Co",
	**extra,
):
	row = {
		"name": name,
		"customer": customer,
		"docstatus": docstatus,
		"status": status,
		"insurance_claim_no": claim,
		"insurance": insurer,
		"insurance_company": company,
	}
	row.update(extra)
	return row


def _visible(user=USER, rows=None, orders=None):
	if rows is None:
		rows = [_portal()]
	return visible_insurance_records(user, rows, orders)


def _names(result):
	return [order["name"] for order in result["orders"]]


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + 1 :]
	ends = [at for token in ("\n\tdef ", "\ndef ") if (at := rest.find(token)) != -1]
	end = min(ends) if ends else len(rest)
	return source[start : start + 1 + end]


class TestInsuranceRecordRules(unittest.TestCase):
	def test_sentences_and_statuses(self):
		self.assertEqual(NOT_A_PORTAL_USER, "This login is not a portal user for a customer.")
		self.assertEqual(NO_INSURANCE_RECORDS, "There are no insurance records.")
		self.assertEqual([DRAFT, SUBMITTED, COMPLETED], ["Draft", "Submitted", "Completed"])

	def test_guest_blank_and_whitespace_user_see_nothing(self):
		rows = [_portal(user="Guest"), _portal()]
		orders = [_order()]
		for user in ("Guest", " Guest ", "", "   ", "\n\t ", None):
			result = _visible(user=user, rows=rows, orders=orders)
			self.assertEqual(result["message"], "")
			self.assertEqual(result["orders"], [])
			self.assertEqual(portal_customers(user, rows), [])

	def test_no_portal_row_supplier_blank_and_other_user_are_hidden(self):
		for rows in (
			[],
			[_portal(parenttype="Supplier")],
			[_portal(parent="")],
			[_portal(parent="   ")],
			[_portal(parent=None)],
			[_portal(user="other@example.com")],
			[_portal(parenttype="customer")],
		):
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
			_order("RO-9", customer="CUST-9", claim="CLM-9"),
			_order("RO-10", customer="CUST-10", claim="CLM-10"),
			_order("RO-1", customer=" CUST-1 ", claim=" CLM-1 "),
		]
		result = _visible(rows=rows, orders=orders)
		self.assertEqual(_names(result), ["RO-1"])
		self.assertEqual(portal_customers(USER, rows), ["CUST-1"])
		self.assertNotIn("CUST-10", result["orders"][0]["line"])
		self.assertNotIn("CUST-1", result["orders"][0]["line"])

	def test_customer_prefix_does_not_match(self):
		rows = [_portal(parent="CUST-1")]
		orders = [
			_order("RO-10", customer="CUST-10", claim="CLM-10"),
			_order("RO-1", customer="CUST-1", claim="CLM-1"),
		]
		result = _visible(rows=rows, orders=orders)
		self.assertEqual(_names(result), ["RO-1"])

	def test_several_customers_and_statuses_are_listed(self):
		rows = [_portal(parent="CUST-1"), _portal(parent="CUST-2")]
		orders = [
			_order("RO-C", customer="CUST-2", status=COMPLETED, claim="C-2"),
			_order("RO-S", customer="CUST-1", status=" Submitted ", claim="C-1"),
			_order("RO-D", customer="CUST-1", status=DRAFT, claim="", company="Only Co"),
		]
		result = _visible(rows=rows, orders=orders)
		self.assertEqual(result["message"], "")
		self.assertEqual(_names(result), ["RO-C", "RO-D", "RO-S"])
		by_name = {order["name"]: order["line"] for order in result["orders"]}
		self.assertEqual(by_name["RO-D"], f"RO-D{GAP}{GAP}Only Co{GAP}{DRAFT}")
		self.assertTrue(by_name["RO-S"].endswith(f"{GAP}{SUBMITTED}"))
		self.assertTrue(by_name["RO-C"].endswith(f"{GAP}{COMPLETED}"))

	def test_company_wins_and_a_blank_company_uses_the_insurer_link(self):
		orders = [
			_order("RO-1", claim="CLM-1", insurer="Fallback Co", company="  Named Co  "),
			_order("RO-2", claim="", insurer=" Fallback Only ", company="   "),
		]
		result = _visible(orders=orders)
		by_name = {order["name"]: order["line"] for order in result["orders"]}
		self.assertEqual(by_name["RO-1"], f"RO-1{GAP}CLM-1{GAP}Named Co{GAP}{DRAFT}")
		self.assertEqual(by_name["RO-2"], f"RO-2{GAP}{GAP}Fallback Only{GAP}{DRAFT}")

	def test_orders_without_an_insurance_fact_are_dropped(self):
		orders = [
			_order("RO-EMPTY", claim="", insurer="", company=""),
			_order("RO-SPACE", claim="   ", insurer="  ", company=None),
			_order("RO-NUM", claim=1500, insurer=200, company=0),
			_order("RO-CANCEL", status="Cancelled", claim="CLM-X"),
			_order("RO-DOC0", docstatus=0, claim="CLM-X"),
			_order("RO-DOC2", docstatus=2, status=COMPLETED, claim="CLM-X"),
			_order("RO-STRING", docstatus="1", claim="CLM-X"),
			_order("RO-FLOAT", docstatus=1.0, claim="CLM-X"),
			_order("RO-BOOL", docstatus=True, claim="CLM-X"),
			_order("RO-OTHER", customer="CUST-9", claim="CLM-9"),
			_order("   ", claim="CLM-GHOST"),
			"RO-1",
			None,
		]
		result = _visible(orders=orders)
		self.assertEqual(result["message"], NO_INSURANCE_RECORDS)
		self.assertEqual(result["orders"], [])

	def test_orders_none_is_not_the_empty_sentence(self):
		result = _visible(orders=None)
		self.assertEqual(result["message"], "")
		self.assertEqual(result["orders"], [])

	def test_loaded_empty_list_uses_the_empty_sentence(self):
		result = _visible(orders=[])
		self.assertEqual(result["message"], NO_INSURANCE_RECORDS)

	def test_not_a_portal_sentence_wins(self):
		for orders in (None, [], [_order()]):
			result = _visible(rows=[], orders=orders)
			self.assertEqual(result["message"], NOT_A_PORTAL_USER)
			self.assertEqual(result["orders"], [])

	def test_duplicate_name_keeps_the_earlier_input_row(self):
		orders = [
			_order("RO-1", claim="FIRST", company="First Co"),
			_order("RO-1", claim="SECOND", company="Second Co"),
		]
		result = _visible(orders=orders)
		self.assertEqual(_names(result), ["RO-1"])
		self.assertEqual(result["orders"][0]["line"], f"RO-1{GAP}FIRST{GAP}First Co{GAP}{DRAFT}")

	def test_private_and_money_fields_stay_off_the_line(self):
		order = _order(name=" RO-9 ", customer=" CUST-1 ", claim=" CLM-9 ", company=" Insurer Co ")
		order["plate_no"] = "ABC 123"
		order["grand_total"] = "1500"
		order["insurance_billed_subtotal"] = "900"
		order["insurance_participation_fee"] = "50"
		order["customer_name"] = "Jane Owner"
		result = _visible(orders=[order])
		line = result["orders"][0]["line"]
		self.assertEqual(line, f"RO-9{GAP}CLM-9{GAP}Insurer Co{GAP}{DRAFT}")
		self.assertEqual(set(result["orders"][0]), {"name", "line"})
		for private in ("ABC 123", "1500", "900", "50", "Jane Owner", "CUST-1"):
			self.assertNotIn(private, line)


class TestInsuranceRecordsPage(unittest.TestCase):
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

		redirect_at = context.index('frappe.redirect("/login?redirect-to=/insurance-records")')
		self.assertLess(context.index('if (user or "").strip() in ("", "Guest"):'), redirect_at)
		self.assertLess(redirect_at, context.index("frappe.db"))

		first = context.index("visible_insurance_records(")
		first_call = context[first : context.index(")", first) + 1]
		self.assertTrue(first_call.endswith("None)"))
		message_return = context.index("if context.message:")
		return_at = context.index("return", message_return)
		repair_order_at = context.index('"Repair Order"')
		self.assertLess(context.index('context.title = "Insurance Records"'), return_at)
		self.assertLess(first, message_return)
		self.assertLess(return_at, repair_order_at)
		self.assertNotIn('"Repair Order"', context[:return_at])
		self.assertLess(context.index("if not customers:"), repair_order_at)
		second = context.index("visible_insurance_records(", first + 1)
		self.assertLess(repair_order_at, second)

		self.assertIn('filters={"user": user, "parenttype": "Customer"}', source)
		self.assertIn('fields=["user", "parent", "parenttype"]', source)
		self.assertIn('"customer": ["in", customers]', source)
		self.assertIn('"docstatus": 1', source)
		self.assertIn('["Draft", "Submitted", "Completed"]', source)
		for field in (
			"insurance_claim_no",
			"insurance_company",
			'"insurance"',
			'"name"',
			'"status"',
			'"customer"',
		):
			self.assertIn(field, source)

		self.assertIn("{% if message %}", html)
		self.assertIn("order.line", html)
		self.assertIn("Insurance Records", html)
		self.assertNotIn("|safe", html)
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("from frappe", rules)
		for word in OMITTED:
			self.assertNotIn(word, source)
			self.assertNotIn(word, html)
			self.assertNotIn(word, rules)

	def test_permissions_hooks_and_portal_stay_unwired(self):
		repair_order = json.loads(REPAIR_ORDER_JSON.read_text(encoding="utf-8"))
		roles = [row.get("role") for row in repair_order["permissions"]]
		self.assertNotIn("Website User", roles)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("insurance-records", hooks)
		self.assertNotIn("insurance_records", hooks)
		portal = PORTAL_HTML.read_text(encoding="utf-8")
		self.assertNotIn("insurance-records", portal)
		self.assertNotIn("insurance_records", portal)
