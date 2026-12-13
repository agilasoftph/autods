# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer portal home follows ADR-061.

This file reads the website route, the hooks file, the static portal file,
and the decision logs. It imports ``customer_portal_rules``, which does not
import Frappe.
"""

import datetime
import unittest
from pathlib import Path

from autods.service.customer_portal_rules import (
	CARDS,
	COUNT_LABELS,
	NO_VEHICLES,
	NOT_A_PORTAL_USER,
	portal_customers,
	portal_repair_order_names,
	referenced_unit_names,
	visible_customer_portal,
)

SERVICE = Path(__file__).resolve().parent
APP = SERVICE.parent
REPO = APP.parent
RULES_PY = SERVICE / "customer_portal_rules.py"
HOOKS_PY = APP / "hooks.py"
WWW = APP / "www"
PAGE_HTML = WWW / "customer-portal.html"
PAGE_PY = WWW / "customer_portal.py"
PORTAL_HTML = APP / "public" / "customer_portal.html"
AUTODS_LOG = REPO / "docs" / "autods" / "DECISION_LOG.md"
PROJECT_LOG = REPO / "docs" / "project" / "DECISION_LOG.md"

USER = "owner@example.com"
GAP = " \u00b7 "
SECRET = "UNIT-SECRET-9"
RO_SECRET = "RO-SECRET"
CLAIM_SECRET = "WC-SECRET"
CLM_SECRET = "CLM-SECRET"
APPT_SECRET = "SA-SECRET"
NOTICE_SECRET = "CN-SECRET"
INVOICE_SECRET = "SINV-SECRET"
HIDDEN = (
	"plate_no",
	"plate",
	"chassis_number",
	"chassis",
	"engine_number",
	"engine",
	"purchase_price",
	"current_cost",
	"grand_total",
	"odometer",
	"advisor",
	"email",
	"mobile",
	"|safe",
)


def _portal(parent="CUST-1", user=USER, parenttype="Customer"):
	return {"user": user, "parent": parent, "parenttype": parenttype}


def _unit(
	name=SECRET,
	*,
	customer="CUST-1",
	make="Toyota",
	model="Vios",
	variant="G",
	year_model=2024,
	color="White",
	status="Sold",
):
	return {
		"name": name,
		"customer": customer,
		"make": make,
		"model": model,
		"variant": variant,
		"year_model": year_model,
		"color": color,
		"status": status,
		"chassis_number": SECRET,
		"engine_number": "ENG-SECRET",
		"plate_no": "PLT-SECRET",
		"purchase_price": "1500",
		"current_cost": "900",
	}


def _order(
	name=RO_SECRET,
	*,
	customer="CUST-1",
	docstatus=1,
	status="Submitted",
	vehicle_unit="",
	next_pms_date=None,
	insurance_claim_no="",
	insurance="",
	insurance_company="",
):
	return {
		"name": name,
		"customer": customer,
		"docstatus": docstatus,
		"status": status,
		"vehicle_unit": vehicle_unit,
		"next_pms_date": next_pms_date,
		"insurance_claim_no": insurance_claim_no,
		"insurance": insurance,
		"insurance_company": insurance_company,
	}


def _appointment(
	name=APPT_SECRET,
	*,
	customer="CUST-1",
	docstatus=0,
	status="Scheduled",
	vehicle_unit="",
):
	return {
		"name": name,
		"customer": customer,
		"docstatus": docstatus,
		"status": status,
		"vehicle_unit": vehicle_unit,
	}


def _claim(name=CLAIM_SECRET, *, repair_order=RO_SECRET, docstatus=1, status="Submitted"):
	return {
		"name": name,
		"repair_order": repair_order,
		"docstatus": docstatus,
		"status": status,
		"vehicle_unit": SECRET,
	}


def _notice(name=NOTICE_SECRET, *, appointment="", invoice=""):
	return {
		"name": name,
		"docstatus": 1,
		"service_appointment": appointment,
		"sales_invoice": invoice,
	}


def _open(
	user=USER,
	rows=None,
	units=(),
	orders=(),
	appointments=(),
	claims=(),
	notices=(),
	appointment_customers=None,
	invoice_customers=None,
	today="2026-06-01",
):
	if rows is None:
		rows = [_portal()]
	return visible_customer_portal(
		user,
		rows,
		units,
		orders,
		appointments,
		claims,
		notices,
		appointment_customers,
		invoice_customers,
		today,
	)


def _counts(result):
	return {item["label"]: item["count"] for item in result["counts"]}


def _lines(result):
	return [row["line"] for row in result["vehicles"]]


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + 1 :]
	ends = [at for token in ("\n\tdef ", "\ndef ") if (at := rest.find(token)) != -1]
	end = min(ends) if ends else len(rest)
	return source[start : start + 1 + end]


class TestCustomerPortalRules(unittest.TestCase):
	def test_sentences_cards_and_count_labels(self):
		self.assertEqual(NOT_A_PORTAL_USER, "This login is not a portal user for a customer.")
		self.assertEqual(NO_VEHICLES, "There are no vehicles.")
		self.assertEqual(
			CARDS,
			(
				("Repair History", "/repair-history"),
				("Warranty Details", "/warranty-details"),
				("Insurance Records", "/insurance-records"),
				("Appointment Request", "/appointment-request"),
				("Next PMS", "/next-pms"),
				("Customer Notices", "/customer-notice"),
			),
		)
		self.assertEqual(
			COUNT_LABELS,
			(
				"Vehicles",
				"Repair orders",
				"Warranty claims",
				"Insurance records",
				"Appointments",
				"Next PMS",
				"Notices",
			),
		)

	def test_guest_blank_and_whitespace_user_see_nothing(self):
		rows = [_portal(user="Guest"), _portal()]
		for user in ("Guest", " Guest ", "", "   ", "\n\t ", None):
			result = _open(user=user, rows=rows, units=[_unit()], orders=[_order()])
			self.assertEqual(result["message"], "")
			self.assertEqual(result["vehicles"], [])
			self.assertEqual(result["counts"], [])
			self.assertEqual(result["cards"], [])
			self.assertEqual(result["details"], [])
			self.assertEqual(portal_customers(user, rows), [])
			self.assertEqual(referenced_unit_names(user, rows, [], [_order(vehicle_unit=SECRET)], []), [])
			self.assertEqual(portal_repair_order_names(user, rows, [_order()]), [])

	def test_no_portal_row_uses_the_login_sentence(self):
		result = _open(rows=[], units=[_unit()])
		self.assertEqual(result["message"], NOT_A_PORTAL_USER)
		self.assertEqual(result["vehicles"], [])
		self.assertEqual(result["cards"], [])
		self.assertEqual(portal_customers(USER, []), [])

	def test_supplier_parent_blank_parent_and_other_user_are_not_a_portal(self):
		for rows in (
			[_portal(parenttype="Supplier")],
			[_portal(parent="")],
			[_portal(parent="   ")],
			[_portal(parent=None)],
			[_portal(user="other@example.com")],
			[_portal(parenttype="customer")],
		):
			result = _open(rows=rows, units=[_unit()])
			self.assertEqual(result["message"], NOT_A_PORTAL_USER)
			self.assertEqual(result["cards"], [])
			self.assertEqual(portal_customers(USER, rows), [])

	def test_unloaded_lists_do_not_say_there_are_no_vehicles(self):
		result = visible_customer_portal(USER, [_portal()], None, None, None, None, None, None, None, None)
		self.assertEqual(result["message"], "")
		self.assertEqual(result["vehicles_message"], "")
		self.assertEqual(result["cards"], [])
		result = _open(units=None, orders=[], appointments=[], claims=[], notices=[])
		self.assertEqual(result["vehicles_message"], "")
		self.assertEqual(result["cards"], [])

	def test_loaded_portal_user_with_nothing_still_gets_cards_and_zero_counts(self):
		result = _open()
		self.assertEqual(result["message"], "")
		self.assertEqual(result["vehicles_message"], NO_VEHICLES)
		self.assertEqual(result["vehicles"], [])
		self.assertEqual(result["details"], [])
		self.assertEqual([card["route"] for card in result["cards"]], [route for _title, route in CARDS])
		self.assertEqual(_counts(result), {label: 0 for label in COUNT_LABELS})

	def test_owned_unit_line_omits_the_document_name_and_stored_secrets(self):
		result = _open(units=[_unit()])
		line = "Toyota" + GAP + "Vios" + GAP + "G" + GAP + "2024" + GAP + "White" + GAP + "Sold"
		self.assertEqual(_lines(result), [line])
		self.assertEqual(set(result["vehicles"][0]), {"line"})
		blob = str(result)
		for private in (SECRET, "ENG-SECRET", "PLT-SECRET", "1500", "900", "CUST-1", RO_SECRET):
			self.assertNotIn(private, blob)
		self.assertEqual(_counts(result)["Vehicles"], 1)
		self.assertEqual(_counts(result)["Repair orders"], 0)

	def test_blank_description_uses_the_word_vehicle_and_keeps_both_rows(self):
		units = [
			_unit("U-2", make="", model="", variant="", year_model=0, color="", status=""),
			_unit("U-1", make="", model="", variant="", year_model=-1, color="", status="Delivered"),
		]
		result = _open(units=units)
		self.assertEqual(_lines(result), ["Vehicle", "Vehicle"])
		self.assertEqual(_counts(result)["Vehicles"], 2)
		self.assertNotIn("U-1", str(result))
		self.assertNotIn("U-2", str(result))

	def test_year_and_status_rules(self):
		result = _open(
			units=[
				_unit(
					"U-A", make="A", model="", variant="", year_model=" 2020 ", color="", status=" Reserved "
				),
				_unit("U-B", make="B", model="", variant="", year_model=True, color="", status=SECRET),
				_unit("U-C", make="", model="", variant="", year_model="0", color="", status="In Service"),
			]
		)
		self.assertEqual(_lines(result), ["A" + GAP + "2020" + GAP + "Reserved", "B", "In Service"])
		self.assertNotIn(SECRET, str(result))

	def test_other_customers_unit_stays_off_unless_this_login_names_it(self):
		units = [
			_unit(
				SECRET,
				customer="CUST-9",
				make="Honda",
				model="",
				variant="",
				year_model="",
				color="",
				status="Sold",
			)
		]
		hidden = _open(units=units, orders=[_order(customer="CUST-9", vehicle_unit=SECRET)])
		self.assertEqual(hidden["vehicles"], [])
		self.assertEqual(_counts(hidden)["Repair orders"], 0)
		shown = _open(units=units, orders=[_order(vehicle_unit=SECRET)])
		self.assertEqual(_lines(shown), ["Honda" + GAP + "Sold"])
		self.assertNotIn(SECRET, str(shown))
		self.assertNotIn("CUST-9", str(shown))
		self.assertEqual(_counts(shown)["Repair orders"], 1)

	def test_missing_unit_row_is_not_replaced_with_its_name(self):
		result = _open(orders=[_order(vehicle_unit=SECRET)])
		self.assertEqual(result["vehicles"], [])
		self.assertNotIn(SECRET, str(result))
		self.assertEqual(_counts(result)["Repair orders"], 1)
		self.assertEqual(
			referenced_unit_names(USER, [_portal()], [], [_order(vehicle_unit=SECRET)], []), [SECRET]
		)

	def test_repair_count_follows_submitted_visible_statuses(self):
		orders = [
			_order("RO-DRAFT-STATUS", status=" Draft "),
			_order("RO-DONE", status="Completed"),
			_order("RO-CANCEL", status="Cancelled"),
			_order("RO-OPEN", docstatus=0, status="Draft"),
			_order("RO-BOOL", docstatus=True, status="Submitted"),
			_order("RO-TWO", docstatus=2, status="Submitted"),
			_order("RO-OTHER", customer="CUST-9"),
			_order("RO-DUP", status="Submitted"),
			_order("RO-DUP", status="Submitted"),
		]
		result = _open(orders=orders)
		self.assertEqual(_counts(result)["Repair orders"], 3)
		self.assertEqual(
			portal_repair_order_names(USER, [_portal()], orders),
			["RO-DONE", "RO-DRAFT-STATUS", "RO-DUP"],
		)
		for private in ("RO-CANCEL", "RO-OPEN", "RO-OTHER", "RO-BOOL", "RO-TWO"):
			self.assertNotIn(private, portal_repair_order_names(USER, [_portal()], orders))

	def test_insurance_warranty_and_appointment_counts_stay_numbers(self):
		orders = [
			_order("RO-INS", insurance_claim_no=CLM_SECRET, insurance_company="INS-CO"),
			_order("RO-INS2", insurance="INS-ONLY"),
			_order("RO-PLAIN"),
			_order("RO-CANCEL", status="Cancelled", insurance_claim_no=CLM_SECRET),
		]
		claims = [
			_claim("WC-1", repair_order="RO-INS"),
			_claim("WC-1", repair_order="RO-INS"),
			_claim("WC-DRAFT", repair_order="RO-INS", docstatus=0, status="Draft"),
			_claim("WC-OTHER", repair_order="RO-OTHER"),
			_claim(status="Draft"),
		]
		appointments = [
			_appointment("SA-1", docstatus=0, vehicle_unit="U-APPT"),
			_appointment("SA-1", docstatus=0, vehicle_unit="U-APPT"),
			_appointment("SA-2", docstatus=2, status="Cancelled"),
			_appointment("SA-3", docstatus=True, status="Scheduled"),
			_appointment("SA-4", customer="CUST-9"),
			_appointment("SA-5", status="Unknown"),
		]
		units = [
			_unit(
				"U-APPT",
				customer="CUST-9",
				make="Mazda",
				model="",
				variant="",
				year_model="",
				color="",
				status="Sold",
			)
		]
		result = _open(units=units, orders=orders, claims=claims, appointments=appointments)
		counts = _counts(result)
		self.assertEqual(counts["Insurance records"], 2)
		self.assertEqual(counts["Warranty claims"], 1)
		self.assertEqual(counts["Appointments"], 2)
		self.assertEqual(_lines(result), ["Mazda" + GAP + "Sold"])
		blob = str(result)
		for private in (CLM_SECRET, "INS-CO", "INS-ONLY", "WC-1", "SA-1", "SA-2", "U-APPT", "CUST-9"):
			self.assertNotIn(private, blob)

	def test_notice_count_matches_one_linked_customer_and_hides_the_sentence(self):
		notices = [
			_notice("CN-APPT", appointment="SA-1"),
			_notice("CN-INV", invoice=INVOICE_SECRET),
			_notice("CN-BOTH", appointment="SA-1", invoice=INVOICE_SECRET),
			_notice("CN-NONE"),
			_notice("CN-OTHER", appointment="SA-9"),
			{"name": "CN-DRAFT", "docstatus": 0, "service_appointment": "SA-1", "sales_invoice": ""},
		]
		result = _open(
			notices=notices,
			appointment_customers={"SA-1": "CUST-1", "SA-9": "CUST-9"},
			invoice_customers={INVOICE_SECRET: " CUST-1 "},
		)
		self.assertEqual(_counts(result)["Notices"], 2)
		blob = str(result)
		for private in ("CN-APPT", "CN-INV", INVOICE_SECRET, "CN-OTHER", "SA-1", "CUST-1"):
			self.assertNotIn(private, blob)

	def test_next_pms_count_and_detail_omit_the_repair_order_name(self):
		orders = [
			_order("RO-LATER", next_pms_date="2026-07-02"),
			_order("RO-SOON", next_pms_date="2026-06-15"),
			_order("RO-PAST", next_pms_date="2026-05-01"),
			_order("RO-PADDED", status=" Draft ", next_pms_date="2026-06-02"),
			_order("RO-OTHER", customer="CUST-9", next_pms_date="2026-06-01"),
		]
		result = _open(orders=orders, today="2026-06-01")
		self.assertEqual(_counts(result)["Next PMS"], 2)
		self.assertEqual(_counts(result)["Repair orders"], 4)
		self.assertEqual(result["details"], [{"line": "Next PMS" + GAP + "2026-06-15"}])
		for private in ("RO-LATER", "RO-SOON", "RO-PAST", "RO-PADDED", "RO-OTHER"):
			self.assertNotIn(private, str(result))
		same_day = _open(orders=[_order(next_pms_date=datetime.date(2026, 6, 1))], today="2026-06-01")
		self.assertEqual(_counts(same_day)["Next PMS"], 1)
		blank = _open(orders=orders, today=None)
		self.assertEqual(_counts(blank)["Next PMS"], 0)
		self.assertEqual(blank["details"], [])

	def test_referenced_names_skip_units_already_loaded_and_other_customers(self):
		orders = [
			_order("RO-1", vehicle_unit=" U-NEW "),
			_order("RO-2", vehicle_unit=SECRET),
			_order("RO-3", customer="CUST-9", vehicle_unit="U-OTHER"),
			_order("RO-4", status="Cancelled", vehicle_unit="U-CANCEL"),
		]
		appointments = [_appointment(vehicle_unit="U-APPT")]
		names = referenced_unit_names(
			USER,
			[_portal()],
			[_unit(SECRET)],
			orders,
			appointments,
		)
		self.assertEqual(names, ["U-APPT", "U-NEW"])
		self.assertEqual(referenced_unit_names(USER, [_portal()], [], None, []), [])

	def test_portal_customers_are_distinct_and_sorted(self):
		rows = [
			_portal(parent="CUST-2"),
			_portal(parent=" CUST-10 "),
			_portal(parent="CUST-2"),
			_portal(parent="CUST-1"),
			{"user": f" {USER} ", "parent": "CUST-3", "parenttype": " Customer "},
			"not-a-row",
			None,
		]
		self.assertEqual(portal_customers(USER, rows), ["CUST-1", "CUST-10", "CUST-2", "CUST-3"])


class TestCustomerPortalFiles(unittest.TestCase):
	def test_page_source_redirects_before_a_query_and_gates_the_records(self):
		source = PAGE_PY.read_text(encoding="utf-8")
		rules = RULES_PY.read_text(encoding="utf-8")
		context = _method(source, "get_context")

		self.assertIn("ADR-061", source)
		self.assertIn("/customer-portal", source)
		self.assertIn("no_cache = 1", source)
		self.assertIn("sitemap = 0", source)
		self.assertIn("no_sitemap = 1", source)
		self.assertIn("frappe.session.user", source)
		self.assertNotIn("frappe.session.user =", source)
		self.assertNotIn("session.user =", source)
		self.assertNotIn("get_doc", source)
		self.assertNotIn("frappe.get_all", source)
		self.assertNotIn("get_list", source)
		self.assertNotIn("whitelist", source)
		self.assertNotIn("form_dict", source)
		self.assertNotIn(".sql", source)
		self.assertNotIn("insert(", source)
		self.assertNotIn('["in", []]', source)

		redirect_at = context.index('frappe.redirect("/login?redirect-to=/customer-portal")')
		self.assertLess(context.index('(user or "").strip() in ("", "Guest")'), redirect_at)
		self.assertLess(redirect_at, context.index("frappe.db"))

		gate = context.index('if preview["message"] == NOT_A_PORTAL_USER:')
		return_at = context.index("return", gate)
		self.assertLess(context.index('context.title = "Customer Portal"'), return_at)
		self.assertLess(return_at, context.index('"Vehicle Unit"'))
		self.assertLess(return_at, context.index('"Repair Order"'))
		self.assertLess(return_at, context.index("frappe.utils.today()"))
		self.assertNotIn("get_value", context[:return_at])
		self.assertLess(context.index("if not customers:"), context.index('"Vehicle Unit"'))

		first = context.index("visible_customer_portal(")
		second = context.index("visible_customer_portal(", first + 1)
		self.assertEqual(context[first:second].count("None"), 8)
		self.assertIn("frappe.utils.today()", context[second:])
		self.assertLess(context.index("if extra:"), context.index('"name": ["in", extra]'))
		self.assertLess(
			context.index("if order_names:"), context.index('"repair_order": ["in", order_names]')
		)
		self.assertLess(return_at, context.index("_linked_customers("))

		self.assertEqual(source.count('"Vehicle Unit"'), 2)
		self.assertEqual(source.count("_UNIT_FIELDS"), 3)
		for word in HIDDEN:
			self.assertNotIn(word, source, word)
			self.assertNotIn(word, rules, word)
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("from frappe", rules)
		self.assertNotIn("date.today", rules)
		self.assertNotIn("datetime.now", rules)
		self.assertIn('{"line": row["line"]}', rules)

	def test_template_is_counts_vehicles_details_and_links(self):
		html = PAGE_HTML.read_text(encoding="utf-8")
		self.assertEqual(
			html,
			'{% extends "templates/web.html" %}\n\n{% block title %}{{ _("Customer Portal") }}{% endblock %}\n\n{% block page_content %}\n<style>\n\t.customer-portal {\n\t\tmax-width: 100%;\n\t\tcolor: #1c2430;\n\t}\n\t.customer-portal h1 {\n\t\tmargin: 0 0 16px;\n\t\tfont-size: 1.35rem;\n\t\tline-height: 1.3;\n\t}\n\t.customer-portal h2 {\n\t\tdisplay: block;\n\t\twidth: 100%;\n\t\tmargin: 0 0 10px;\n\t\tfont-size: 1rem;\n\t\tline-height: 1.3;\n\t}\n\t.customer-portal .portal-section {\n\t\tdisplay: flex;\n\t\tflex-direction: column;\n\t\talign-items: stretch;\n\t\tjustify-content: flex-start;\n\t\twidth: 100%;\n\t\tmargin: 0 0 22px;\n\t\tpadding: 0;\n\t}\n\t.customer-portal .portal-section > * {\n\t\twidth: 100%;\n\t\tmax-width: 100%;\n\t}\n\t.customer-portal .portal-counts,\n\t.customer-portal .portal-vehicles,\n\t.customer-portal .portal-details,\n\t.customer-portal .portal-pages {\n\t\tdisplay: flex;\n\t\tflex-wrap: wrap;\n\t\tgap: 10px;\n\t\twidth: 100%;\n\t\tlist-style: none;\n\t\tmargin: 0;\n\t\tpadding: 0;\n\t}\n\t.customer-portal .portal-counts li,\n\t.customer-portal .portal-vehicles li,\n\t.customer-portal .portal-details li,\n\t.customer-portal .portal-pages li {\n\t\tbox-sizing: border-box;\n\t\tmin-width: 0;\n\t\tbackground: #fff;\n\t\tborder: 1px solid #d9e2ee;\n\t\tborder-radius: 12px;\n\t\tbox-shadow: 0 1px 2px rgba(20, 40, 80, 0.06);\n\t}\n\t.customer-portal .portal-counts li {\n\t\tflex: 0 1 calc(50% - 10px);\n\t\tpadding: 14px 12px;\n\t\tborder-top: 3px solid #1558d6;\n\t}\n\t.customer-portal .portal-number {\n\t\tdisplay: block;\n\t\tfont-size: 1.6rem;\n\t\tfont-weight: 700;\n\t\tline-height: 1.1;\n\t\tcolor: #1558d6;\n\t}\n\t.customer-portal .portal-caption {\n\t\tdisplay: block;\n\t\tmargin-top: 4px;\n\t\tfont-size: 0.9rem;\n\t\tline-height: 1.3;\n\t\tcolor: #5b6778;\n\t}\n\t.customer-portal .portal-vehicles li,\n\t.customer-portal .portal-details li {\n\t\tflex: 1 1 100%;\n\t\tpadding: 14px 16px;\n\t\tline-height: 1.45;\n\t\toverflow-wrap: anywhere;\n\t}\n\t.customer-portal .portal-details li {\n\t\tborder-left: 4px solid #1558d6;\n\t}\n\t.customer-portal .portal-pages li {\n\t\tflex: 1 1 100%;\n\t\tpadding: 0;\n\t\toverflow: hidden;\n\t}\n\t.customer-portal .portal-pages a {\n\t\tdisplay: flex;\n\t\talign-items: center;\n\t\tjustify-content: space-between;\n\t\tgap: 12px;\n\t\tmin-height: 48px;\n\t\tpadding: 14px 16px;\n\t\tcolor: #12315f;\n\t\tfont-weight: 600;\n\t\tline-height: 1.3;\n\t\ttext-decoration: none;\n\t}\n\t.customer-portal .portal-pages a::after {\n\t\tcontent: "\\203A";\n\t\tcolor: #1558d6;\n\t\tfont-size: 1.35rem;\n\t\tline-height: 1;\n\t}\n\t.customer-portal .portal-note {\n\t\tmargin: 0;\n\t\tpadding: 14px 16px;\n\t\tbackground: #fff;\n\t\tborder: 1px solid #d9e2ee;\n\t\tborder-radius: 12px;\n\t\tline-height: 1.45;\n\t}\n\t@media (min-width: 768px) {\n\t\t.customer-portal .portal-counts li {\n\t\t\tflex-basis: calc(25% - 10px);\n\t\t\tflex-grow: 0;\n\t\t}\n\t\t.customer-portal .portal-vehicles li,\n\t\t.customer-portal .portal-pages li {\n\t\t\tflex-basis: calc(50% - 10px);\n\t\t}\n\t}\n</style>\n<div class="customer-portal">\n<h1>{{ _("Customer Portal") }}</h1>\n{% if message %}\n<p class="portal-note">{{ message }}</p>\n{% else %}\n<section class="portal-section">\n<h2>{{ _("Dashboard") }}</h2>\n<ul class="portal-counts">\n\t{% for item in counts %}\n\t<li><span class="portal-number">{{ item.count }}</span><span class="portal-caption">{{ item.label }}</span></li>\n\t{% endfor %}\n</ul>\n</section>\n<section class="portal-section">\n<h2>{{ _("Vehicles") }}</h2>\n{% if vehicles_message %}\n<p class="portal-note">{{ vehicles_message }}</p>\n{% else %}\n<ul class="portal-vehicles">\n\t{% for vehicle in vehicles %}\n\t<li>{{ vehicle.line }}</li>\n\t{% endfor %}\n</ul>\n{% endif %}\n</section>\n{% if details %}\n<section class="portal-section">\n<h2>{{ _("Details") }}</h2>\n<ul class="portal-details">\n\t{% for detail in details %}\n\t<li>{{ detail.line }}</li>\n\t{% endfor %}\n</ul>\n</section>\n{% endif %}\n<section class="portal-section">\n<h2>{{ _("Pages") }}</h2>\n<ul class="portal-pages">\n\t{% for card in cards %}\n\t<li><a href="{{ card.route }}">{{ card.title }}</a></li>\n\t{% endfor %}\n</ul>\n</section>\n{% endif %}\n</div>\n{% endblock %}\n',
		)
		self.assertIn("flex-direction: column", html)
		self.assertIn("align-items: stretch", html)
		self.assertIn(".portal-section > *", html)
		self.assertIn("width: 100%", html)
		shown = html.replace("templates", "")
		for word in (*HIDDEN, "|safe"):
			self.assertNotIn(word, shown, word)
		self.assertNotIn("<table", html)
		self.assertIn("{{ item.count }}", html)
		self.assertIn("{{ item.label }}", html)
		self.assertIn("{{ vehicle.line }}", html)
		self.assertIn("{{ vehicles_message }}", html)
		self.assertIn("{{ detail.line }}", html)
		self.assertIn('href="{{ card.route }}"', html)
		self.assertIn("{{ card.title }}", html)
		self.assertIn("flex: 0 1 calc(50% - 10px)", html)
		self.assertIn("min-height: 48px", html)
		self.assertIn("@media (min-width: 768px)", html)

	def test_hooks_static_file_and_existing_routes_stay_unchanged(self):
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("customer-portal", hooks)
		self.assertNotIn("customer_portal", hooks)
		self.assertNotIn("website_route_rules", hooks)
		portal = PORTAL_HTML.read_text(encoding="utf-8")
		self.assertNotIn("customer-portal", portal)
		self.assertNotIn("/repair-history", portal)
		for name in (
			"repair-history.html",
			"repair_history.py",
			"warranty-details.html",
			"warranty_details.py",
			"insurance-records.html",
			"insurance_records.py",
			"appointment-request.html",
			"appointment_request.py",
			"next-pms.html",
			"next_pms.py",
			"customer-notice.html",
			"customer_notice.py",
		):
			text = (WWW / name).read_text(encoding="utf-8")
			self.assertNotIn("customer-portal", text, name)
			self.assertNotIn("customer_portal_rules", text, name)
		modules = (APP / "modules.txt").read_text(encoding="utf-8")
		self.assertNotIn("customer_portal", modules)
		icons = list((APP / "desktop_icon").glob("*portal*"))
		self.assertEqual(icons, [])
		self.assertFalse((SERVICE / "doctype" / "customer_portal").exists())

	def test_decision_logs_record_adr_061(self):
		expected = {
			AUTODS_LOG: "The same section is in `docs/project/DECISION_LOG.md`.",
			PROJECT_LOG: "The same section is in `docs/autods/DECISION_LOG.md`.",
		}
		for path, sentence in expected.items():
			text = path.read_text(encoding="utf-8")
			self.assertEqual(text.count("## ADR-061 — Customer portal home"), 1)
			self.assertIn("## ADR-060 — Principal Management", text)
			section = text[text.index("## ADR-061 — Customer portal home") :]
			self.assertIn(sentence, section)
			self.assertIn("/customer-portal", section)
			self.assertIn("autods/public/customer_portal.html` stays unwired", section)
			self.assertIn("`hooks.py` is not edited.", section)
			self.assertIn("No new DocType.", section)
			self.assertIn("No commission DocType.", section)
