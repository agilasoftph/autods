# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Warranty Claim follows ADR-148.

This file reads the Warranty Claim controller source and imports
``warranty_claim_repair_order_company_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.warranty_claim_repair_order_company_rules import (
	WarrantyClaimRepairOrderCompanyError,
	check_warranty_claim_repair_order_company,
)

REPO = Path(__file__).resolve().parents[2]
CLAIM_PY = REPO / "autods" / "service" / "doctype" / "warranty_claim" / "warranty_claim.py"
RULES_PY = REPO / "autods" / "service" / "warranty_claim_repair_order_company_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"repair_order_name": "GR-1",
		"repair_order_company": "Acme",
		"claim_company": "Acme",
		"repair_order_found": True,
	}
	values.update(overrides)
	return check_warranty_claim_repair_order_company(
		values["repair_order_name"],
		values["repair_order_company"],
		values["claim_company"],
		values["repair_order_found"],
	)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestWarrantyClaimRepairOrderCompanyRules(unittest.TestCase):
	def test_same_company_claim_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(repair_order_company="  Acme  ", claim_company=" Acme"))

	def test_claim_without_a_repair_order_stays(self):
		self.assertIsNone(_check(repair_order_name="", repair_order_found=False))
		self.assertIsNone(_check(repair_order_name=None, repair_order_company="Beta", repair_order_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(WarrantyClaimRepairOrderCompanyError) as raised:
			_check(repair_order_company="Acme", claim_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Repair Order GR-1 belongs to Acme and cannot be used on a Warranty Claim for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(repair_order_company="", claim_company="Acme"))
		self.assertIsNone(_check(repair_order_company="Acme", claim_company=""))
		self.assertIsNone(_check(repair_order_company=None, claim_company=None))

	def test_missing_repair_order_is_reported(self):
		with self.assertRaises(WarrantyClaimRepairOrderCompanyError) as raised:
			_check(repair_order_found=False)
		self.assertEqual(str(raised.exception), "Repair Order GR-1 was not found.")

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
		for banned in ("set_value", "get_user_default", "current_cost", "insert("):
			self.assertNotIn(banned, source)


class TestWarrantyClaimRepairOrderCompanyController(unittest.TestCase):
	def test_check_runs_on_validate_and_before_submit(self):
		source = CLAIM_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_warranty_claim_repair_order_company", validate)
		self.assertLess(
			validate.index("_check_warranty_claim_repair_order_company"),
			validate.index("_show_principal_fields"),
		)
		submit = _method(source, "before_submit")
		self.assertIn("_check_warranty_claim_repair_order_company", submit)
		self.assertLess(
			submit.index("_check_warranty_claim_repair_order_company"),
			submit.index("_show_principal_fields"),
		)
		check = _method(source, "_check_warranty_claim_repair_order_company")
		for banned in ("set_value", "get_user_default", "self.company =", "self.repair_order ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("warranty_claim_repair_order_company_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_148_follows_the_spareparts_job_card_repair_order(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-134"), text.index("## ADR-148"))
			self.assertIn("## ADR-148 — Warranty Claim Repair Order company", text)
			self.assertIn("cannot be used on a Warranty Claim for", text)
			self.assertIn("blank company is not filled", text)
			self.assertIn("## ADR-134 — Spareparts Request Job Card Repair Order", text)


if __name__ == "__main__":
	unittest.main()
