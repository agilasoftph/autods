# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate follows ADR-142.

This file reads the Repair Estimate controller source and imports
``estimate_unit_company_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.estimate_unit_company_rules import (
	EstimateUnitCompanyError,
	check_estimate_unit_company,
)

REPO = Path(__file__).resolve().parents[2]
ESTIMATE_PY = REPO / "autods" / "service" / "doctype" / "repair_estimate" / "repair_estimate.py"
RULES_PY = REPO / "autods" / "service" / "estimate_unit_company_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"unit_name": "VU-1",
		"unit_company": "Acme",
		"estimate_company": "Acme",
		"unit_found": True,
	}
	values.update(overrides)
	return check_estimate_unit_company(
		values["unit_name"],
		values["unit_company"],
		values["estimate_company"],
		values["unit_found"],
	)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestEstimateUnitCompanyRules(unittest.TestCase):
	def test_same_company_estimate_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(unit_company="  Acme  ", estimate_company=" Acme"))

	def test_estimate_without_a_unit_stays(self):
		self.assertIsNone(_check(unit_name="", unit_found=False))
		self.assertIsNone(_check(unit_name=None, unit_company="Beta", unit_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(EstimateUnitCompanyError) as raised:
			_check(unit_company="Acme", estimate_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit VU-1 belongs to Acme and cannot be used on a Repair Estimate for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(unit_company="", estimate_company="Acme"))
		self.assertIsNone(_check(unit_company="Acme", estimate_company=""))
		self.assertIsNone(_check(unit_company=None, estimate_company=None))

	def test_missing_unit_is_reported(self):
		with self.assertRaises(EstimateUnitCompanyError) as raised:
			_check(unit_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Unit VU-1 was not found.")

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


class TestEstimateUnitCompanyController(unittest.TestCase):
	def test_check_runs_on_validate_and_before_submit(self):
		source = ESTIMATE_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_estimate_unit_company", validate)
		submit = _method(source, "before_submit")
		self.assertIn("_check_estimate_unit_company", submit)
		guard = submit.index("_check_estimate_unit_company")
		self.assertLess(guard, submit.index("_charge_rows"))
		check = _method(source, "_check_estimate_unit_company")
		for banned in ("set_value", "get_user_default", "self.company =", "self.vehicle_unit ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("estimate_unit_company_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_142_follows_the_spareparts_job_card_order_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-133"), text.index("## ADR-134"))
			self.assertLess(text.index("## ADR-134"), text.index("## ADR-142"))
			self.assertIn("## ADR-134 — Spareparts Request Job Card Repair Order", text)
			self.assertIn("## ADR-142 — Repair Estimate Vehicle Unit company", text)
			self.assertIn("cannot be used on a Repair Estimate for", text)
			self.assertIn("blank company is not filled", text)


if __name__ == "__main__":
	unittest.main()
