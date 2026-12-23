# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order follows ADR-137.

This file reads the Repair Order controller source and imports
``order_unit_company_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.order_unit_company_rules import (
	OrderUnitCompanyError,
	check_order_unit_company,
)

REPO = Path(__file__).resolve().parents[2]
ORDER_PY = REPO / "autods" / "service" / "doctype" / "repair_order" / "repair_order.py"
RULES_PY = REPO / "autods" / "service" / "order_unit_company_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"unit_name": "VU-1",
		"unit_company": "Acme",
		"order_company": "Acme",
		"unit_found": True,
	}
	values.update(overrides)
	return check_order_unit_company(
		values["unit_name"],
		values["unit_company"],
		values["order_company"],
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


class TestOrderUnitCompanyRules(unittest.TestCase):
	def test_same_company_order_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(unit_company="  Acme  ", order_company=" Acme"))

	def test_order_without_a_unit_stays(self):
		self.assertIsNone(_check(unit_name="", unit_found=False))
		self.assertIsNone(_check(unit_name=None, unit_company="Beta", unit_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(OrderUnitCompanyError) as raised:
			_check(unit_company="Acme", order_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit VU-1 belongs to Acme and cannot be used on a Repair Order for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(unit_company="", order_company="Acme"))
		self.assertIsNone(_check(unit_company="Acme", order_company=""))
		self.assertIsNone(_check(unit_company=None, order_company=None))

	def test_missing_unit_is_reported(self):
		with self.assertRaises(OrderUnitCompanyError) as raised:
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


class TestOrderUnitCompanyController(unittest.TestCase):
	def test_check_runs_before_submit_gate_pass(self):
		source = ORDER_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_order_unit_company", validate)
		submit = _method(source, "before_submit")
		self.assertIn("_check_order_unit_company", submit)
		guard = submit.index("_check_order_unit_company")
		self.assertLess(guard, submit.index("require_entry_gate_pass"))
		check = _method(source, "_check_order_unit_company")
		for banned in ("set_value", "get_user_default", "self.company =", "self.vehicle_unit ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("order_unit_company_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_137_follows_the_appointment_repair_order_unit(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-134"), text.index("## ADR-135"))
			self.assertLess(text.index("## ADR-135"), text.index("## ADR-138"))
			self.assertLess(text.index("## ADR-142"), text.index("## ADR-147"))
			self.assertLess(text.index("## ADR-147"), text.index("## ADR-150"))
			self.assertLess(text.index("## ADR-150"), text.index("## ADR-149"))
			self.assertLess(text.index("## ADR-149"), text.index("## ADR-152"))
			self.assertLess(text.index("## ADR-152"), text.index("## ADR-153"))
			self.assertLess(text.index("## ADR-153"), text.index("## ADR-136"))
			self.assertLess(text.index("## ADR-136"), text.index("## ADR-148"))
			self.assertLess(text.index("## ADR-148"), text.index("## ADR-145"))
			self.assertLess(text.index("## ADR-145"), text.index("## ADR-144"))
			self.assertLess(text.index("## ADR-144"), text.index("## ADR-140"))
			self.assertLess(text.index("## ADR-140"), text.index("## ADR-137"))
			self.assertIn("## ADR-135 — Repair Estimate Repair Order company", text)
			self.assertIn("## ADR-136 — Service Appointment Repair Order company", text)
			self.assertIn("## ADR-138 — Job Card Vehicle Unit company", text)
			self.assertIn("## ADR-140 — ShopFloor Schedule Vehicle Unit company", text)
			self.assertIn("## ADR-142 — Repair Estimate Vehicle Unit company", text)
			self.assertIn("## ADR-144 — Gate Pass Job Card company", text)
			self.assertIn("## ADR-145 — ShopFloor Schedule Job Card company", text)
			self.assertIn("## ADR-147 — Spareparts Request Repair Order company", text)
			self.assertIn("## ADR-148 — Warranty Claim Repair Order company", text)
			self.assertIn("## ADR-149 — Repair Estimate Repair Order unit", text)
			self.assertIn("## ADR-150 — Service Appointment Repair Order unit", text)
			self.assertIn("## ADR-152 — Service Appointment Repair Estimate unit", text)
			self.assertIn("## ADR-153 — Service Appointment Repair Estimate company", text)
			self.assertIn("## ADR-137 — Repair Order Vehicle Unit company", text)
			self.assertIn("cannot be used on a Repair Order for", text)
			self.assertIn("blank company is not filled", text)


if __name__ == "__main__":
	unittest.main()
