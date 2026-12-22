# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Appointment follows ADR-152.

This file reads the Service Appointment controller source and imports
``appointment_repair_estimate_unit_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.appointment_repair_estimate_unit_rules import (
	AppointmentRepairEstimateUnitError,
	check_appointment_repair_estimate_unit,
)

REPO = Path(__file__).resolve().parents[2]
APPOINTMENT_PY = (
	REPO / "autods" / "service" / "doctype" / "service_appointment" / "service_appointment.py"
)
RULES_PY = REPO / "autods" / "service" / "appointment_repair_estimate_unit_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"estimate_name": "RE-1",
		"estimate_unit": "VU-1",
		"appointment_unit": "VU-1",
		"estimate_found": True,
	}
	values.update(overrides)
	return check_appointment_repair_estimate_unit(
		values["estimate_name"],
		values["estimate_unit"],
		values["appointment_unit"],
		values["estimate_found"],
	)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestAppointmentRepairEstimateUnitRules(unittest.TestCase):
	def test_same_unit_appointment_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(estimate_unit="  VU-1  ", appointment_unit=" VU-1"))

	def test_appointment_without_a_repair_estimate_stays(self):
		self.assertIsNone(_check(estimate_name="", estimate_found=False))
		self.assertIsNone(_check(estimate_name=None, estimate_unit="VU-2", estimate_found=False))

	def test_other_unit_is_rejected(self):
		with self.assertRaises(AppointmentRepairEstimateUnitError) as raised:
			_check(estimate_unit="VU-1", appointment_unit="VU-2")
		self.assertEqual(
			str(raised.exception),
			"Repair Estimate RE-1 names Vehicle Unit VU-1 and cannot be used on a Service Appointment for Vehicle Unit VU-2.",
		)

	def test_blank_unit_is_not_filled(self):
		self.assertIsNone(_check(estimate_unit="", appointment_unit="VU-1"))
		self.assertIsNone(_check(estimate_unit="VU-1", appointment_unit=""))
		self.assertIsNone(_check(estimate_unit=None, appointment_unit=None))

	def test_missing_estimate_is_reported(self):
		with self.assertRaises(AppointmentRepairEstimateUnitError) as raised:
			_check(estimate_found=False)
		self.assertEqual(str(raised.exception), "Repair Estimate RE-1 was not found.")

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


class TestAppointmentRepairEstimateUnitController(unittest.TestCase):
	def test_check_runs_on_validate_and_before_submit(self):
		source = APPOINTMENT_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_appointment_repair_estimate_unit", validate)
		self.assertLess(
			validate.index("_check_appointment_repair_order_unit"),
			validate.index("_check_appointment_repair_estimate_unit"),
		)
		submit = _method(source, "before_submit")
		self.assertIn("_check_appointment_repair_estimate_unit", submit)
		self.assertLess(
			submit.index("_check_appointment_repair_order_unit"),
			submit.index("_check_appointment_repair_estimate_unit"),
		)
		check = _method(source, "_check_appointment_repair_estimate_unit")
		for banned in (
			"set_value",
			"get_user_default",
			"self.vehicle_unit =",
			"self.repair_estimate =",
			"self.repair_order =",
		):
			self.assertNotIn(banned, check)
		self.assertNotIn("appointment_repair_estimate_unit_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_152_follows_the_appointment_repair_order_unit_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-134"), text.index("## ADR-135"))
			self.assertLess(text.index("## ADR-135"), text.index("## ADR-139"))
			self.assertLess(text.index("## ADR-139"), text.index("## ADR-150"))
			self.assertLess(text.index("## ADR-150"), text.index("## ADR-149"))
			self.assertLess(text.index("## ADR-149"), text.index("## ADR-152"))
			self.assertIn("## ADR-135 — Repair Estimate Repair Order company", text)
			self.assertIn("## ADR-149 — Repair Estimate Repair Order unit", text)
			self.assertIn("## ADR-150 — Service Appointment Repair Order unit", text)
			self.assertIn("## ADR-152 — Service Appointment Repair Estimate unit", text)
			self.assertIn("cannot be used on a Service Appointment for that Vehicle Unit", text)
			self.assertIn("blank unit is not filled", text)


if __name__ == "__main__":
	unittest.main()
