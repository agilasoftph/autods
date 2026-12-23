# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Warranty Claim coverage follows ADR-159.

This file reads the Warranty Claim controller source and imports
``warranty_claim_coverage_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.warranty_claim_coverage_rules import (
	WarrantyClaimCoverageError,
	check_warranty_claim_coverage,
	select_coverage_rule,
)

REPO = Path(__file__).resolve().parents[2]
CLAIM_PY = REPO / "autods" / "service" / "doctype" / "warranty_claim" / "warranty_claim.py"
RULES_PY = REPO / "autods" / "service" / "warranty_claim_coverage_rules.py"
CLAIM_JSON = REPO / "autods" / "service" / "doctype" / "warranty_claim" / "warranty_claim.json"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _rule(**overrides):
	row = {
		"name": "PCR-1",
		"vehicle_make": "Toyota",
		"vehicle_model": "Vios",
		"coverage": "Standard",
		"months": 36,
		"distance": 100000,
		"docstatus": 1,
	}
	row.update(overrides)
	return row


def _check(**overrides):
	values = {
		"claim_name": "WC-1",
		"rule": _rule(),
		"start_date": "2024-01-15",
		"failure_date": "2025-01-15",
		"odometer": "20000",
	}
	values.update(overrides)
	return check_warranty_claim_coverage(**values)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestWarrantyClaimCoverageRules(unittest.TestCase):
	def test_inside_months_and_distance_stays(self):
		self.assertIsNone(_check())

	def test_months_outside_the_rule_are_rejected(self):
		with self.assertRaises(WarrantyClaimCoverageError) as raised:
			_check(failure_date="2028-01-16")
		self.assertEqual(
			str(raised.exception),
			"WC-1 is outside the 36 coverage months on Principal Coverage Rule PCR-1.",
		)

	def test_distance_outside_the_rule_is_rejected(self):
		with self.assertRaises(WarrantyClaimCoverageError) as raised:
			_check(odometer="100001")
		self.assertEqual(
			str(raised.exception),
			"WC-1 is outside the 100000 coverage distance on Principal Coverage Rule PCR-1.",
		)

	def test_blank_coverage_values_are_not_filled(self):
		self.assertIsNone(_check(rule=_rule(months=0, distance=0), failure_date="2028-01-16", odometer="200000"))
		self.assertIsNone(_check(rule=_rule(months=None, distance=None), failure_date="", odometer=""))
		self.assertIsNone(_check(start_date="", failure_date="2028-01-16"))
		self.assertIsNone(_check(odometer=""))
		self.assertIsNone(_check(rule=None, failure_date="2028-01-16", odometer="200000"))

	def test_model_rule_wins_and_blank_coverage_is_not_filled(self):
		make_rule = _rule(name="PCR-MAKE", vehicle_model="", coverage="Make")
		model_rule = _rule(name="PCR-MODEL", vehicle_model="Vios", coverage="Standard")
		chosen = select_coverage_rule("Toyota", "Vios", "", [make_rule, model_rule])
		self.assertEqual(chosen["name"], "PCR-MODEL")
		blank = select_coverage_rule("Toyota", "Vios", "", [make_rule])
		self.assertEqual(blank["name"], "PCR-MAKE")
		self.assertIsNone(select_coverage_rule("Toyota", "Vios", "Campaign", [model_rule]))

	def test_rules_module_does_not_import_frappe(self):
		source = RULES_PY.read_text(encoding="utf-8")
		tree = ast.parse(source)
		for node in ast.walk(tree):
			if isinstance(node, ast.Import):
				names = [alias.name.split(".")[0] for alias in node.names]
			elif isinstance(node, ast.ImportFrom):
				names = [(node.module or "").split(".")[0]]
			else:
				continue
			self.assertNotIn("frappe", names)
		for banned in ("set_value", "get_user_default", "insert("):
			self.assertNotIn(banned, source)


class TestWarrantyClaimCoverageController(unittest.TestCase):
	def test_check_runs_on_submit_only(self):
		source = CLAIM_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertNotIn("_check_warranty_claim_coverage", validate)
		submit = _method(source, "before_submit")
		self.assertIn("_check_warranty_claim_coverage", submit)
		check = _method(source, "_check_warranty_claim_coverage")
		for banned in (
			"set_value",
			"get_user_default",
			"self.company =",
			"coverage =",
			"repair.coverage =",
		):
			self.assertNotIn(banned, check)
		self.assertNotIn("Currency", CLAIM_JSON.read_text(encoding="utf-8"))

	def test_adr_159_records_the_coverage_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-159 — Warranty coverage and reimbursement", text)
			self.assertIn("A claim outside that coverage is rejected", text)
			self.assertIn("blank coverage value stays blank", text)
			self.assertIn("does not guess a company", text)
			self.assertIn("## ADR-086 — Warranty claim and invoice links", text)
			self.assertIn("## ADR-141 — Service Appointment Vehicle Unit company", text)


if __name__ == "__main__":
	unittest.main()
