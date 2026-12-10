# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Registration follows ADR-034, ADR-037, and ADR-044.

This file reads the DocType JSON and the controller source, and it imports
``registration_rules``, which does not import Frappe. A bench that has already
loaded Frappe is left alone.
"""

import json
import re
import unittest
from datetime import date, datetime
from pathlib import Path

from autods.vehicle_sales.registration_rules import (
	DRAFT,
	SUBMITTED,
	RegistrationError,
	evaluate_registration,
)

SALES = Path(__file__).resolve().parent
REGISTRATION_JSON = SALES / "doctype" / "registration" / "registration.json"
REGISTRATION_PY = SALES / "doctype" / "registration" / "registration.py"
RULES_PY = SALES / "registration_rules.py"

MONEY_WORDS = (
	"GL Entry",
	"Journal Entry",
	"Payment Entry",
	"Vehicle Cost Ledger",
	"grand_total",
)

_LABEL_TOKENS = re.compile(r"[A-Za-z]+")
_BANNED_LABEL_TOKENS = {"LTO", "OR", "CR"}


def _meta():
	return json.loads(REGISTRATION_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _registration(**overrides):
	values = {
		"vehicle_unit": "UNIT-1",
		"unit_found": True,
		"unit_status": "Sold",
		"filing_date": None,
		"filed_by": None,
		"user_found": False,
		"receipt_number": None,
		"certificate_number": None,
		"sales_invoice": None,
		"invoice_found": False,
		"invoice_docstatus": None,
		"invoice_vehicle_unit": None,
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_registration(**values)


class TestRegistrationDocument(unittest.TestCase):
	def test_doctype_is_a_submittable_registration_series(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Registration")
		self.assertEqual(meta["module"], "Vehicle Sales")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(meta["autoname"], "naming_series:")
		naming_series = _field(meta, "naming_series")
		self.assertEqual(naming_series["options"], "RG-.YYYY.-")
		self.assertEqual(naming_series["reqd"], 1)

	def test_links_the_sold_unit_and_an_optional_sales_invoice(self):
		meta = _meta()
		vehicle_unit = _field(meta, "vehicle_unit")
		self.assertEqual(vehicle_unit["options"], "Vehicle Unit")
		self.assertEqual(vehicle_unit["reqd"], 1)
		sales_invoice = _field(meta, "sales_invoice")
		self.assertEqual(sales_invoice["options"], "Sales Invoice")
		self.assertFalse(sales_invoice.get("reqd"))
		status = _field(meta, "status")
		self.assertEqual(status["options"], "Draft\nSubmitted")
		self.assertEqual(status.get("default"), "Draft")
		self.assertFalse(status.get("allow_on_submit"))

	def test_registration_does_not_copy_identity_or_store_money(self):
		meta = _meta()
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		fieldtypes = {field["fieldtype"] for field in meta["fields"]}
		for copied in (
			"plate_no",
			"engine_number",
			"chassis_number",
			"code",
			"customer",
			"vehicle_sales_order",
			"amount",
			"grand_total",
		):
			self.assertNotIn(copied, fieldnames)
		self.assertNotIn("Currency", fieldtypes)
		for field in meta["fields"]:
			tokens = {token.upper() for token in _LABEL_TOKENS.findall(field.get("label") or "")}
			self.assertTrue(_BANNED_LABEL_TOKENS.isdisjoint(tokens), field.get("label"))
		source = REGISTRATION_PY.read_text(encoding="utf-8")
		self.assertIn("evaluate_registration", source)
		self.assertNotIn("insert(", source)
		for word in MONEY_WORDS:
			self.assertNotIn(word, source)
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("sys.modules", rules)
		self.assertNotIn("import frappe", rules)

	def test_permissions_are_system_manager_and_sales_user(self):
		rows = _meta()["permissions"]
		self.assertEqual([row["role"] for row in rows], ["System Manager", "Sales User"])
		for row in rows:
			self.assertEqual(row["submit"], 1)
			self.assertEqual(row["cancel"], 1)
			self.assertEqual(row["create"], 1)
			self.assertEqual(row["write"], 1)
			self.assertEqual(row["read"], 1)
		by_role = {row["role"]: row for row in rows}
		self.assertEqual(by_role["System Manager"]["delete"], 1)
		self.assertFalse(by_role["Sales User"].get("delete"))

	def test_fee_and_authority_names_are_not_fields(self):
		meta = _meta()
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		for refused in (
			"fee",
			"registration_fee",
			"lto",
			"or_number",
			"cr_number",
			"or_no",
			"cr_no",
			"official_receipt",
			"certificate_of_registration",
			"release_date",
			"paper_release_date",
			"conduction_sticker",
			"chattel_mortgage",
			"compulsory_cover",
			"financing",
			"vehicle_delivery_note",
			"fee_amount",
		):
			self.assertNotIn(refused, fieldnames)
		links = {field["options"] for field in meta["fields"] if field["fieldtype"] == "Link"}
		self.assertEqual(links, {"Vehicle Unit", "Sales Invoice", "User"})
		filing_date = _field(meta, "filing_date")
		self.assertEqual(filing_date["fieldtype"], "Date")
		self.assertEqual(filing_date["label"], "Filing Date")
		self.assertFalse(filing_date.get("reqd"))
		filed_by = _field(meta, "filed_by")
		self.assertEqual(filed_by["fieldtype"], "Link")
		self.assertEqual(filed_by["options"], "User")
		self.assertEqual(filed_by["label"], "Filed By")
		self.assertFalse(filed_by.get("reqd"))
		receipt = _field(meta, "receipt_number")
		self.assertEqual(receipt["fieldtype"], "Data")
		self.assertEqual(receipt["label"], "Receipt Number")
		self.assertFalse(receipt.get("reqd"))
		certificate = _field(meta, "certificate_number")
		self.assertEqual(certificate["fieldtype"], "Data")
		self.assertEqual(certificate["label"], "Certificate Number")
		self.assertFalse(certificate.get("reqd"))
		self.assertEqual(_field(meta, "status")["options"], "Draft\nSubmitted")
		self.assertNotIn("Currency", {field["fieldtype"] for field in meta["fields"]})
		for field in meta["fields"]:
			for key in ("fieldname", "label", "options"):
				tokens = {token.upper() for token in _LABEL_TOKENS.findall(field.get(key) or "")}
				self.assertTrue(_BANNED_LABEL_TOKENS.isdisjoint(tokens), field.get(key))


class TestRegistrationRules(unittest.TestCase):
	def test_passing_draft_returns_draft(self):
		self.assertEqual(_registration(), DRAFT)

	def test_blank_status_returns_draft(self):
		self.assertEqual(_registration(status=""), DRAFT)
		self.assertEqual(_registration(status=None), DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(RegistrationError):
			_registration(status=SUBMITTED)

	def test_submitting_returns_submitted(self):
		self.assertEqual(_registration(submitting=True), SUBMITTED)

	def test_submitted_docstatus_returns_submitted(self):
		self.assertEqual(_registration(docstatus=1), SUBMITTED)

	def test_cancelled_docstatus_returns_draft(self):
		self.assertEqual(_registration(docstatus=2, status=SUBMITTED), DRAFT)

	def test_vehicle_unit_must_be_present_found_and_sold(self):
		with self.assertRaises(RegistrationError):
			_registration(vehicle_unit="")
		with self.assertRaises(RegistrationError):
			_registration(unit_found=False)
		for unit_status in ("Available", "Reserved", "In Service", ""):
			with self.assertRaises(RegistrationError):
				_registration(unit_status=unit_status)

	def test_missing_sales_invoice_raises(self):
		with self.assertRaises(RegistrationError):
			_registration(sales_invoice="SINV-1", invoice_found=False)

	def test_cancelled_sales_invoice_raises(self):
		with self.assertRaises(RegistrationError):
			_registration(sales_invoice="SINV-1", invoice_found=True, invoice_docstatus=2)

	def test_sales_invoice_for_another_unit_raises(self):
		with self.assertRaises(RegistrationError):
			_registration(
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_vehicle_unit="OTHER",
			)

	def test_open_invoice_without_a_unit_dimension_stays_draft(self):
		self.assertEqual(
			_registration(
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=0,
				invoice_vehicle_unit=None,
			),
			DRAFT,
		)

	def test_submitted_invoice_without_a_unit_dimension_stays_draft(self):
		self.assertEqual(
			_registration(
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_vehicle_unit=None,
			),
			DRAFT,
		)

	def test_submitted_invoice_for_this_unit_stays_draft(self):
		self.assertEqual(
			_registration(
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_vehicle_unit="UNIT-1",
			),
			DRAFT,
		)

	def test_filing_facts_are_optional(self):
		self.assertEqual(_registration(), DRAFT)
		self.assertEqual(
			_registration(
				filing_date="2026-12-11",
				filed_by="admin@example.com",
				user_found=True,
				receipt_number="R-100",
				certificate_number="C-200",
				submitting=True,
			),
			SUBMITTED,
		)
		self.assertEqual(_registration(filing_date=""), DRAFT)
		self.assertEqual(_registration(filing_date="   "), DRAFT)
		self.assertEqual(_registration(filing_date=date(2026, 12, 11)), DRAFT)
		self.assertEqual(_registration(filing_date=datetime(2026, 12, 11, 1, 2)), DRAFT)
		self.assertEqual(_registration(filed_by=""), DRAFT)
		self.assertEqual(_registration(filed_by="   "), DRAFT)
		self.assertEqual(_registration(receipt_number=""), DRAFT)
		self.assertEqual(_registration(certificate_number="  kept  "), DRAFT)

	def test_filing_date_must_be_a_date(self):
		for filing_date in ("2026-13-01", "11/12/2026", "20261211", "not-a-date", 20261211, True):
			with self.assertRaises(RegistrationError) as raised:
				_registration(filing_date=filing_date)
			self.assertEqual(str(raised.exception), "Filing Date must be a date.")

	def test_filed_by_must_name_a_user(self):
		with self.assertRaises(RegistrationError) as raised:
			_registration(filed_by="missing@example.com", user_found=False)
		self.assertEqual(str(raised.exception), "Filed By was not found.")
		with self.assertRaises(RegistrationError):
			_registration(filed_by=1, user_found=True)

	def test_receipt_and_certificate_numbers_are_text(self):
		with self.assertRaises(RegistrationError) as raised:
			_registration(receipt_number=100)
		self.assertEqual(str(raised.exception), "Receipt Number must be text.")
		with self.assertRaises(RegistrationError) as raised:
			_registration(certificate_number=200)
		self.assertEqual(str(raised.exception), "Certificate Number must be text.")

	def test_draft_invoice_for_this_unit_stays_draft(self):
		self.assertEqual(
			_registration(
				sales_invoice="SINV-1",
				invoice_found=True,
				invoice_docstatus=0,
				invoice_vehicle_unit="UNIT-1",
			),
			DRAFT,
		)
