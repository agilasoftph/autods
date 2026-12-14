# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Cost Ledger company follows ADR-067.

This file reads controller source and imports ``cost_ledger_company_rules``,
which does not import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import json
import unittest
from pathlib import Path

from autods.vehicle_sales.cost_ledger_company_rules import (
	SUBMITTED_REFERENCE_TYPES,
	CostLedgerCompanyError,
	resolve_cost_ledger_company,
)
from autods.vehicle_sales.vehicle_unit_ownership_rules import CUSTOMER, DEALERSHIP

REPO = Path(__file__).resolve().parents[2]
RULES_PY = REPO / "autods" / "vehicle_sales" / "cost_ledger_company_rules.py"
LEDGER_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_cost_ledger" / "vehicle_cost_ledger.py"
LEDGER_JSON = (
	REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_cost_ledger" / "vehicle_cost_ledger.json"
)
PATCH_PY = REPO / "autods" / "patches" / "post_model_sync" / "backfill_vehicle_cost_ledger.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)
COST_TYPES = "Base\nFreight\nLanded Cost\nAccessory\nInstallation\nAdjustment\nCOGS\nOpening"


def _resolve(**overrides):
	values = {
		"company": None,
		"reference_company": None,
		"reference_submitted": False,
		"ownership": None,
		"unit_company": None,
	}
	values.update(overrides)
	return resolve_cost_ledger_company(
		values["company"],
		values["reference_company"],
		values["reference_submitted"],
		values["ownership"],
		values["unit_company"],
	)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = rest.find("\ndef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestCostLedgerCompanyRules(unittest.TestCase):
	def test_valid_company_a_and_company_b(self):
		self.assertEqual(
			_resolve(
				company="Acme",
				reference_company="Acme",
				reference_submitted=True,
				ownership=DEALERSHIP,
				unit_company="Acme",
			),
			"Acme",
		)
		self.assertEqual(
			_resolve(
				company="",
				reference_company="Beta",
				reference_submitted=True,
				ownership=DEALERSHIP,
				unit_company="Beta",
			),
			"Beta",
		)
		self.assertEqual(
			_resolve(company=None, ownership=DEALERSHIP, unit_company="Beta"),
			"Beta",
		)

	def test_missing_company_is_not_taken_from_a_blank_ownership(self):
		with self.assertRaises(CostLedgerCompanyError) as raised:
			_resolve(ownership="  ", unit_company="Acme")
		self.assertEqual(str(raised.exception), "Company is required.")
		self.assertNotIn("Acme", str(raised.exception))
		with self.assertRaises(CostLedgerCompanyError) as customer:
			_resolve(
				ownership=CUSTOMER, unit_company="Acme", reference_company="Acme", reference_submitted=False
			)
		self.assertEqual(str(customer.exception), "Company is required.")
		self.assertNotIn("Acme", str(customer.exception))

	def test_conflicting_company_is_rejected(self):
		with self.assertRaises(CostLedgerCompanyError) as reference:
			_resolve(
				company="Acme",
				reference_company="Beta",
				reference_submitted=True,
				ownership="",
				unit_company="Acme",
			)
		self.assertEqual(
			str(reference.exception),
			"Company Acme conflicts with the reference document's company Beta.",
		)
		with self.assertRaises(CostLedgerCompanyError) as owning:
			_resolve(company="Acme", ownership=DEALERSHIP, unit_company="Beta")
		self.assertEqual(str(owning.exception), "Company Acme conflicts with the vehicle's company Beta.")
		with self.assertRaises(CostLedgerCompanyError) as both:
			_resolve(
				company="",
				reference_company="Acme",
				reference_submitted=True,
				ownership=DEALERSHIP,
				unit_company="Beta",
			)
		self.assertEqual(
			str(both.exception),
			"Company Acme conflicts with the vehicle's company Beta.",
		)

	def test_rules_do_not_read_a_user_default(self):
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
		for banned in ("get_user_default", "default_company", "session.user", "sys.modules"):
			self.assertNotIn(banned, source)
		self.assertNotIn("Manual", SUBMITTED_REFERENCE_TYPES)
		fields = json.loads(LEDGER_JSON.read_text(encoding="utf-8"))["fields"]
		cost_type = next(field for field in fields if field["fieldname"] == "cost_type")
		self.assertEqual(cost_type["options"], COST_TYPES)


class TestCostLedgerCompanyController(unittest.TestCase):
	def test_ledger_does_not_fall_back_to_the_user_default(self):
		source = LEDGER_PY.read_text(encoding="utf-8")
		self.assertNotIn("get_user_default", source)
		self.assertNotIn("default_company", source)
		self.assertNotIn("session.user", source)
		validate = _method(source, "validate")
		self.assertIn("_resolve_cost_company", validate)
		add_entry = _method(source, "add_entry")
		self.assertIn("doc.company = company", add_entry)
		self.assertNotIn("get_user_default", add_entry)
		resolve = _method(source, "_resolve_cost_company")
		self.assertIn("SUBMITTED_REFERENCE_TYPES", resolve)
		self.assertIn("reference_submitted", resolve)
		for banned in ("get_user_default", "default_company", "set_value", "insert("):
			self.assertNotIn(banned, resolve)
		patch = PATCH_PY.read_text(encoding="utf-8")
		self.assertNotIn("get_user_default", patch)
		self.assertNotIn("default_company", patch)
		self.assertIn("DEALERSHIP", patch)
		self.assertNotIn("resolve_cost_ledger_company", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_067_leaves_the_later_items(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-067 — Vehicle Cost Ledger company", text)
			self.assertIn("AUTODS-005 through AUTODS-009", text)


if __name__ == "__main__":
	unittest.main()
