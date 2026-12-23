# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Warranty reimbursement match follows ADR-159.

This file reads the Payment Entry hook source and imports
``warranty_reimbursement_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.warranty_reimbursement_rules import (
	WarrantyReimbursementError,
	check_warranty_reimbursement_payment,
)

REPO = Path(__file__).resolve().parents[2]
HOOKS_PY = REPO / "autods" / "hooks.py"
HOOK_PY = REPO / "autods" / "service" / "warranty_reimbursement.py"
RULES_PY = REPO / "autods" / "service" / "warranty_reimbursement_rules.py"
CLAIM_PY = REPO / "autods" / "service" / "doctype" / "warranty_claim" / "warranty_claim.py"
CLAIM_JSON = REPO / "autods" / "service" / "doctype" / "warranty_claim" / "warranty_claim.json"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"payment_entry": "PE-1",
		"payment_type": "Receive",
		"party_is_warranty": True,
		"claim_invoices": ["SINV-WARRANTY"],
		"referenced_invoices": ["SINV-WARRANTY"],
	}
	values.update(overrides)
	return check_warranty_reimbursement_payment(**values)


class TestWarrantyReimbursementRules(unittest.TestCase):
	def test_matching_invoice_stays(self):
		self.assertIsNone(_check())

	def test_unmatched_invoice_is_rejected(self):
		with self.assertRaises(WarrantyReimbursementError) as raised:
			_check(referenced_invoices=["SINV-OTHER"])
		self.assertEqual(
			str(raised.exception),
			"Payment Entry PE-1 does not match Sales Invoice SINV-WARRANTY linked on the Warranty Claim.",
		)

	def test_blank_invoice_is_not_filled(self):
		self.assertIsNone(_check(claim_invoices=[], referenced_invoices=["SINV-OTHER"]))
		self.assertIsNone(_check(referenced_invoices=[]))
		self.assertIsNone(_check(party_is_warranty=False, referenced_invoices=["SINV-OTHER"]))
		self.assertIsNone(_check(payment_type="Pay", referenced_invoices=["SINV-OTHER"]))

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


class TestWarrantyReimbursementHook(unittest.TestCase):
	def test_payment_entry_lifecycle_hook_is_registered(self):
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertIn('"Payment Entry"', hooks)
		self.assertIn("autods.service.warranty_reimbursement.check_warranty_reimbursement_payment_entry", hooks)
		source = HOOK_PY.read_text(encoding="utf-8")
		self.assertIn("frappe.throw", source)
		for banned in ("insert(", "get_user_default", "GL Entry"):
			self.assertNotIn(banned, source)
		claim = CLAIM_PY.read_text(encoding="utf-8")
		self.assertNotIn("Payment Entry", claim)
		self.assertNotIn("Currency", CLAIM_JSON.read_text(encoding="utf-8"))

	def test_adr_159_records_the_reimbursement_match(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-159 — Warranty coverage and reimbursement", text)
			self.assertIn("does not match that invoice is rejected", text)
			self.assertIn("stores no Currency amount", text)
			self.assertIn("No reimbursement ledger", text)
			self.assertIn("## ADR-141 — Service Appointment Vehicle Unit company", text)


if __name__ == "__main__":
	unittest.main()
