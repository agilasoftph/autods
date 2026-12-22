# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order follows ADR-122.

This file reads the Repair Order controller source and imports
``order_appointment_unit_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.order_appointment_unit_rules import (
	OrderAppointmentUnitError,
	check_order_appointment_unit,
)

REPO = Path(__file__).resolve().parents[2]
ORDER_PY = REPO / "autods" / "service" / "doctype" / "repair_order" / "repair_order.py"
RULES_PY = REPO / "autods" / "service" / "order_appointment_unit_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"appointment_name": "SA-1",
		"appointment_unit": "VU-1",
		"order_unit": "VU-1",
		"appointment_found": True,
	}
	values.update(overrides)
	return check_order_appointment_unit(
		values["appointment_name"],
		values["appointment_unit"],
		values["order_unit"],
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


class TestOrderAppointmentUnitRules(unittest.TestCase):
	def test_same_unit_order_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(appointment_unit="  VU-1  ", order_unit=" VU-1"))

	def test_order_without_an_appointment_stays(self):
		self.assertIsNone(_check(appointment_name="", appointment_found=False))
		self.assertIsNone(_check(appointment_name=None, appointment_unit="VU-2", appointment_found=False))

	def test_other_unit_is_rejected(self):
		with self.assertRaises(OrderAppointmentUnitError) as raised:
			_check(appointment_unit="VU-1", order_unit="VU-2")
		self.assertEqual(
			str(raised.exception),
			"Service Appointment SA-1 names Vehicle Unit VU-1 and cannot be used on a Repair Order for Vehicle Unit VU-2.",
		)

	def test_blank_unit_is_not_filled(self):
		self.assertIsNone(_check(appointment_unit="", order_unit="VU-1"))
		self.assertIsNone(_check(appointment_unit="VU-1", order_unit=""))
		self.assertIsNone(_check(appointment_unit=None, order_unit=None))

	def test_missing_appointment_is_reported(self):
		with self.assertRaises(OrderAppointmentUnitError) as raised:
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


class TestOrderAppointmentUnitController(unittest.TestCase):
	def test_check_runs_on_save_and_before_submit(self):
		source = ORDER_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_order_appointment_unit", validate)
		submit = _method(source, "before_submit")
		self.assertIn("_check_order_appointment_unit", submit)
		guard = submit.index("_check_order_appointment_unit")
		self.assertLess(guard, submit.index("require_entry_gate_pass"))
		check = _method(source, "_check_order_appointment_unit")
		for banned in ("set_value", "get_user_default", "self.vehicle_unit =", "self.service_appointment ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("order_appointment_unit_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_122_follows_the_estimate_appointment_unit(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-110"), text.index("## ADR-111"))
			self.assertLess(text.index("## ADR-111"), text.index("## ADR-112"))
			self.assertLess(text.index("## ADR-112"), text.index("## ADR-113"))
			self.assertLess(text.index("## ADR-113"), text.index("## ADR-114"))
			self.assertLess(text.index("## ADR-114"), text.index("## ADR-115"))
			self.assertLess(text.index("## ADR-115"), text.index("## ADR-116"))
			self.assertLess(text.index("## ADR-116"), text.index("## ADR-117"))
			self.assertLess(text.index("## ADR-117"), text.index("## ADR-118"))
			self.assertLess(text.index("## ADR-118"), text.index("## ADR-119"))
			self.assertLess(text.index("## ADR-119"), text.index("## ADR-120"))
			self.assertLess(text.index("## ADR-120"), text.index("## ADR-122"))
			self.assertIn("## ADR-110 — Principal Settings brand", text)
			self.assertIn("## ADR-111 — Sales Invoice delivery order", text)
			self.assertIn("## ADR-112 — Job Card Repair Order company", text)
			self.assertIn("## ADR-113 — Job Card Repair Order unit", text)
			self.assertIn("## ADR-114 — Principal Management connection", text)
			self.assertIn("## ADR-115 — Pre-Delivery Inspection checklist", text)
			self.assertIn("## ADR-116 — Vehicle Unit photo gallery", text)
			self.assertIn("## ADR-117 — Principal app API and webhook", text)
			self.assertIn("## ADR-118 — Principal webhook replaces generic claim upsert", text)
			self.assertIn("## ADR-119 — Repair Estimate appointment company", text)
			self.assertIn("## ADR-120 — Repair Estimate appointment unit", text)
			self.assertIn("## ADR-122 — Repair Order appointment unit", text)
			self.assertIn("ADR-123 is the Repair Order appointment company", text)
			self.assertIn("The Repair Order appointment company check is on develop", text)
			self.assertNotIn("ADR-121 is the Repair Order appointment company", text)
			self.assertIn("cannot be used on a Repair Order for that Vehicle Unit", text)
			self.assertIn("blank unit is not filled", text)


if __name__ == "__main__":
	unittest.main()
