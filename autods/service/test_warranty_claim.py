# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Warranty Claim follows ADR-031.

This file reads the DocType JSON and the controller source, and it imports
``warranty_claim_rules``, which does not import Frappe. A bench that has
already loaded Frappe is left alone.
"""

import json
import unittest
from pathlib import Path

from autods.service.warranty_claim_rules import (
	DRAFT,
	SUBMITTED,
	WarrantyClaimError,
	evaluate_warranty_claim,
)

SERVICE = Path(__file__).resolve().parent
CLAIM_JSON = SERVICE / "doctype" / "warranty_claim" / "warranty_claim.json"
CLAIM_PY = SERVICE / "doctype" / "warranty_claim" / "warranty_claim.py"
RULES_PY = SERVICE / "warranty_claim_rules.py"

MONEY_WORDS = (
	"GL Entry",
	"Journal Entry",
	"Payment Entry",
	"Vehicle Cost Ledger",
	"grand_total",
)


def _meta():
	return json.loads(CLAIM_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _claim(**overrides):
	values = {
		"vehicle_unit": "UNIT-1",
		"vehicle_found": True,
		"vehicle_status": "Sold",
		"repair_order": "RO-1",
		"repair_found": True,
		"repair_vehicle_unit": "UNIT-1",
		"sales_invoice": None,
		"invoice_found": False,
		"invoice_docstatus": None,
		"invoice_vehicle_unit": None,
		"invoice_repair_order": None,
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_warranty_claim(**values)


class TestWarrantyClaimDocument(unittest.TestCase):
	def test_doctype_links_sold_unit_repair_order_and_sales_invoice(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Warranty Claim")
		self.assertEqual(meta["module"], "Service")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(_field(meta, "vehicle_unit")["options"], "Vehicle Unit")
		self.assertEqual(_field(meta, "vehicle_unit")["reqd"], 1)
		self.assertEqual(_field(meta, "repair_order")["options"], "Repair Order")
		self.assertEqual(_field(meta, "repair_order")["reqd"], 1)
		self.assertEqual(_field(meta, "sales_invoice")["options"], "Sales Invoice")
		status = _field(meta, "status")
		self.assertEqual(status["options"], "Draft\nSubmitted")
		self.assertEqual(status.get("default"), "Draft")
		self.assertFalse(status.get("allow_on_submit"))
		self.assertEqual(_field(meta, "naming_series")["options"], "WC-.YYYY.-")

	def test_claim_does_not_copy_identity_or_store_money(self):
		meta = _meta()
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		fieldtypes = {field["fieldtype"] for field in meta["fields"]}
		for copied in ("plate_no", "engine_number", "chassis_number", "code", "grand_total"):
			self.assertNotIn(copied, fieldnames)
		self.assertNotIn("Currency", fieldtypes)
		source = CLAIM_PY.read_text(encoding="utf-8")
		for word in MONEY_WORDS:
			self.assertNotIn(word, source)
		self.assertIn("evaluate_warranty_claim", source)
		self.assertNotIn("sys.modules", RULES_PY.read_text(encoding="utf-8"))

	def test_permission_is_service_submit_and_cancel(self):
		roles = [row["role"] for row in _meta()["permissions"]]
		self.assertEqual(roles, ["System Manager", "Service User", "Service Manager"])
		row = _meta()["permissions"][0]
		self.assertEqual(row["submit"], 1)
		self.assertEqual(row["cancel"], 1)
		self.assertNotIn("Warranty Officer", roles)


class TestWarrantyClaimRules(unittest.TestCase):
	def test_draft_accepts_a_sold_unit_and_the_same_repair_order(self):
		self.assertEqual(_claim(), DRAFT)

	def test_empty_status_becomes_draft(self):
		self.assertEqual(_claim(status=""), DRAFT)
		self.assertEqual(_claim(status=None), DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(WarrantyClaimError):
			_claim(status=SUBMITTED)

	def test_submit_sets_submitted_and_cancel_returns_to_draft(self):
		self.assertEqual(_claim(submitting=True), SUBMITTED)
		self.assertEqual(_claim(docstatus=1, status=DRAFT), SUBMITTED)
		self.assertEqual(_claim(docstatus=2, status=SUBMITTED), DRAFT)

	def test_unit_must_be_sold_and_found(self):
		with self.assertRaises(WarrantyClaimError):
			_claim(vehicle_status="Available")
		with self.assertRaises(WarrantyClaimError):
			_claim(vehicle_found=False)

	def test_repair_order_must_name_the_same_unit(self):
		with self.assertRaises(WarrantyClaimError):
			_claim(repair_vehicle_unit="UNIT-2")
		with self.assertRaises(WarrantyClaimError):
			_claim(repair_order="")

	def test_sales_invoice_must_match_when_those_fields_are_set(self):
		self.assertEqual(
			_claim(
				sales_invoice="SI-1",
				invoice_found=True,
				invoice_docstatus=0,
				invoice_vehicle_unit="UNIT-1",
				invoice_repair_order="RO-1",
			),
			DRAFT,
		)
		self.assertEqual(
			_claim(sales_invoice="SI-1", invoice_found=True, invoice_docstatus=1),
			DRAFT,
		)
		with self.assertRaises(WarrantyClaimError):
			_claim(sales_invoice="SI-1", invoice_found=False)
		with self.assertRaises(WarrantyClaimError):
			_claim(sales_invoice="SI-1", invoice_found=True, invoice_docstatus=2)
		with self.assertRaises(WarrantyClaimError):
			_claim(
				sales_invoice="SI-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_vehicle_unit="UNIT-2",
			)
		with self.assertRaises(WarrantyClaimError):
			_claim(
				sales_invoice="SI-1",
				invoice_found=True,
				invoice_docstatus=1,
				invoice_repair_order="RO-2",
			)
