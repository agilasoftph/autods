# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Appointment follows ADR-141.

This file reads the Service Appointment controller source and imports
``appointment_unit_company_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.appointment_unit_company_rules import (
	AppointmentUnitCompanyError,
	check_appointment_unit_company,
)

REPO = Path(__file__).resolve().parents[2]
APPOINTMENT_PY = REPO / "autods" / "service" / "doctype" / "service_appointment" / "service_appointment.py"
RULES_PY = REPO / "autods" / "service" / "appointment_unit_company_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"unit_name": "VU-1",
		"unit_company": "Acme",
		"appointment_company": "Acme",
		"unit_found": True,
	}
	values.update(overrides)
	return check_appointment_unit_company(
		values["unit_name"],
		values["unit_company"],
		values["appointment_company"],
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


class TestAppointmentUnitCompanyRules(unittest.TestCase):
	def test_same_company_appointment_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(unit_company="  Acme  ", appointment_company=" Acme"))

	def test_appointment_without_a_unit_stays(self):
		self.assertIsNone(_check(unit_name="", unit_found=False))
		self.assertIsNone(_check(unit_name=None, unit_company="Beta", unit_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(AppointmentUnitCompanyError) as raised:
			_check(unit_company="Acme", appointment_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit VU-1 belongs to Acme and cannot be used on a Service Appointment for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(unit_company="", appointment_company="Acme"))
		self.assertIsNone(_check(unit_company="Acme", appointment_company=""))
		self.assertIsNone(_check(unit_company=None, appointment_company=None))

	def test_missing_unit_is_reported(self):
		with self.assertRaises(AppointmentUnitCompanyError) as raised:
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


class TestAppointmentUnitCompanyController(unittest.TestCase):
	def test_check_runs_on_validate_and_before_submit(self):
		source = APPOINTMENT_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_appointment_unit_company", validate)
		submit = _method(source, "before_submit")
		self.assertIn("_check_appointment_unit_company", submit)
		check = _method(source, "_check_appointment_unit_company")
		for banned in ("set_value", "get_user_default", "self.company =", "self.vehicle_unit ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("appointment_unit_company_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_141_follows_the_spareparts_job_card_order_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-133"), text.index("## ADR-134"))
			self.assertLess(text.index("## ADR-134"), text.index("## ADR-141"))
			self.assertIn("## ADR-134 — Spareparts Request Job Card Repair Order", text)
			self.assertIn("## ADR-141 — Service Appointment Vehicle Unit company", text)
			self.assertIn("cannot be used on a Service Appointment for", text)
			self.assertIn("blank company is not filled", text)


if __name__ == "__main__":
	unittest.main()
