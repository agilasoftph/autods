# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""ShopFloor Schedule follows ADR-140.

This file reads the ShopFloor Schedule controller source and imports
``shopfloor_unit_company_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.shopfloor_unit_company_rules import (
	ShopFloorUnitCompanyError,
	check_shopfloor_unit_company,
)

REPO = Path(__file__).resolve().parents[2]
SCHEDULE_PY = REPO / "autods" / "service" / "doctype" / "shopfloor_schedule" / "shopfloor_schedule.py"
RULES_PY = REPO / "autods" / "service" / "shopfloor_unit_company_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"unit_name": "VU-1",
		"unit_company": "Acme",
		"repair_order_name": "RO-1",
		"repair_order_company": "Acme",
		"unit_found": True,
		"repair_order_found": True,
	}
	values.update(overrides)
	return check_shopfloor_unit_company(
		values["unit_name"],
		values["unit_company"],
		values["repair_order_name"],
		values["repair_order_company"],
		values["unit_found"],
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


class TestShopFloorUnitCompanyRules(unittest.TestCase):
	def test_same_company_schedule_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(unit_company="  Acme  ", repair_order_company=" Acme"))

	def test_schedule_without_a_unit_stays(self):
		self.assertIsNone(_check(unit_name="", unit_found=False))
		self.assertIsNone(_check(unit_name=None, unit_company="Beta", unit_found=False))

	def test_schedule_without_a_repair_order_stays(self):
		self.assertIsNone(_check(repair_order_name="", repair_order_found=False))
		self.assertIsNone(_check(repair_order_name=None, repair_order_company="Beta", repair_order_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(ShopFloorUnitCompanyError) as raised:
			_check(unit_company="Acme", repair_order_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit VU-1 belongs to Acme and cannot be used on a ShopFloor Schedule for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(unit_company="", repair_order_company="Acme"))
		self.assertIsNone(_check(unit_company="Acme", repair_order_company=""))
		self.assertIsNone(_check(unit_company=None, repair_order_company=None))

	def test_missing_unit_is_reported(self):
		with self.assertRaises(ShopFloorUnitCompanyError) as raised:
			_check(unit_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Unit VU-1 was not found.")

	def test_missing_repair_order_is_reported(self):
		with self.assertRaises(ShopFloorUnitCompanyError) as raised:
			_check(repair_order_found=False)
		self.assertEqual(str(raised.exception), "Repair Order RO-1 was not found.")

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


class TestShopFloorUnitCompanyController(unittest.TestCase):
	def test_check_runs_on_validate_and_before_submit(self):
		source = SCHEDULE_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_shopfloor_unit_company", validate)
		self.assertLess(validate.index("_check_shopfloor_job_card_order"), validate.index("_check_shopfloor_unit_company"))
		submit = _method(source, "before_submit")
		self.assertIn("_check_shopfloor_unit_company", submit)
		self.assertLess(submit.index("_check_shopfloor_job_card_order"), submit.index("_check_shopfloor_unit_company"))
		check = _method(source, "_check_shopfloor_unit_company")
		for banned in (
			"set_value",
			"get_user_default",
			"self.vehicle_unit =",
			"self.repair_order =",
			"self.job_card =",
		):
			self.assertNotIn(banned, check)
		self.assertNotIn("shopfloor_unit_company_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_140_follows_the_spareparts_job_card_repair_order(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-134"), text.index("## ADR-140"))
			self.assertIn("## ADR-140 — ShopFloor Schedule Vehicle Unit company", text)
			self.assertIn("cannot be used on a ShopFloor Schedule for", text)
			self.assertIn("blank company is not filled", text)
			self.assertIn("## ADR-134 — Spareparts Request Job Card Repair Order", text)


if __name__ == "__main__":
	unittest.main()
