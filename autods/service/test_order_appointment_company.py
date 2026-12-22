# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order follows ADR-123.

This file reads the Repair Order controller source and imports
``order_appointment_company_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.order_appointment_company_rules import (
	OrderAppointmentCompanyError,
	check_order_appointment_company,
)

REPO = Path(__file__).resolve().parents[2]
ORDER_PY = REPO / "autods" / "service" / "doctype" / "repair_order" / "repair_order.py"
RULES_PY = REPO / "autods" / "service" / "order_appointment_company_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"appointment_name": "SA-1",
		"appointment_company": "Acme",
		"order_company": "Acme",
		"appointment_found": True,
	}
	values.update(overrides)
	return check_order_appointment_company(
		values["appointment_name"],
		values["appointment_company"],
		values["order_company"],
		values["appointment_found"],
	)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestOrderAppointmentCompanyRules(unittest.TestCase):
	def test_same_company_order_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(appointment_company="  Acme  ", order_company=" Acme"))

	def test_order_without_an_appointment_stays(self):
		self.assertIsNone(_check(appointment_name="", appointment_found=False))
		self.assertIsNone(_check(appointment_name=None, appointment_company="Beta", appointment_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(OrderAppointmentCompanyError) as raised:
			_check(appointment_company="Acme", order_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Service Appointment SA-1 belongs to Acme and cannot be used on a Repair Order for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(appointment_company="", order_company="Acme"))
		self.assertIsNone(_check(appointment_company="Acme", order_company=""))
		self.assertIsNone(_check(appointment_company=None, order_company=None))

	def test_missing_appointment_is_reported(self):
		with self.assertRaises(OrderAppointmentCompanyError) as raised:
			_check(appointment_found=False)
		self.assertEqual(str(raised.exception), "Service Appointment SA-1 was not found.")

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


class TestOrderAppointmentCompanyController(unittest.TestCase):
	def test_check_runs_before_submit_gate_pass(self):
		source = ORDER_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_order_appointment_company", validate)
		submit = _method(source, "before_submit")
		self.assertIn("_check_order_appointment_company", submit)
		guard = submit.index("_check_order_appointment_company")
		self.assertLess(guard, submit.index("require_entry_gate_pass"))
		check = _method(source, "_check_order_appointment_company")
		for banned in ("set_value", "get_user_default", "self.company =", "self.service_appointment ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("order_appointment_company_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_123_follows_the_repair_order_appointment_unit(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-118"), text.index("## ADR-119"))
			self.assertLess(text.index("## ADR-119"), text.index("## ADR-120"))
			self.assertLess(text.index("## ADR-120"), text.index("## ADR-122"))
			self.assertLess(text.index("## ADR-122"), text.index("## ADR-123"))
			self.assertIn("## ADR-119 — Repair Estimate appointment company", text)
			self.assertIn("## ADR-120 — Repair Estimate appointment unit", text)
			self.assertIn("## ADR-122 — Repair Order appointment unit", text)
			self.assertIn("## ADR-123 — Repair Order appointment company", text)
			self.assertIn("ADR-122 is the Repair Order appointment unit", text)
			self.assertIn("cannot be used on a Repair Order for", text)
			self.assertIn("blank company is not filled", text)


if __name__ == "__main__":
	unittest.main()
