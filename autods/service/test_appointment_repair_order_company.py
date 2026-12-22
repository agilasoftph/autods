# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Appointment follows ADR-136.

This file reads the Service Appointment controller source and imports
``appointment_repair_order_company_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.appointment_repair_order_company_rules import (
	AppointmentRepairOrderCompanyError,
	check_appointment_repair_order_company,
)

REPO = Path(__file__).resolve().parents[2]
APPOINTMENT_PY = REPO / "autods" / "service" / "doctype" / "service_appointment" / "service_appointment.py"
RULES_PY = REPO / "autods" / "service" / "appointment_repair_order_company_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"order_name": "RO-1",
		"order_company": "Acme",
		"appointment_company": "Acme",
		"order_found": True,
	}
	values.update(overrides)
	return check_appointment_repair_order_company(
		values["order_name"],
		values["order_company"],
		values["appointment_company"],
		values["order_found"],
	)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestAppointmentRepairOrderCompanyRules(unittest.TestCase):
	def test_same_company_appointment_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(order_company="  Acme  ", appointment_company=" Acme"))

	def test_appointment_without_a_repair_order_stays(self):
		self.assertIsNone(_check(order_name="", order_found=False))
		self.assertIsNone(_check(order_name=None, order_company="Beta", order_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(AppointmentRepairOrderCompanyError) as raised:
			_check(order_company="Acme", appointment_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Repair Order RO-1 belongs to Acme and cannot be used on a Service Appointment for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(order_company="", appointment_company="Acme"))
		self.assertIsNone(_check(order_company="Acme", appointment_company=""))
		self.assertIsNone(_check(order_company=None, appointment_company=None))

	def test_missing_repair_order_is_reported(self):
		with self.assertRaises(AppointmentRepairOrderCompanyError) as raised:
			_check(order_found=False)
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


class TestAppointmentRepairOrderCompanyController(unittest.TestCase):
	def test_check_runs_on_save_and_before_submit(self):
		source = APPOINTMENT_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_appointment_repair_order_company", validate)
		submit = _method(source, "before_submit")
		self.assertIn("_check_appointment_repair_order_company", submit)
		check = _method(source, "_check_appointment_repair_order_company")
		for banned in ("set_value", "get_user_default", "self.company =", "self.repair_order ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("appointment_repair_order_company_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_136_follows_the_gate_pass_checks(self):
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
			self.assertLess(text.index("## ADR-122"), text.index("## ADR-123"))
			self.assertLess(text.index("## ADR-123"), text.index("## ADR-124"))
			self.assertLess(text.index("## ADR-124"), text.index("## ADR-125"))
			self.assertLess(text.index("## ADR-125"), text.index("## ADR-126"))
			self.assertLess(text.index("## ADR-126"), text.index("## ADR-127"))
			self.assertLess(text.index("## ADR-127"), text.index("## ADR-128"))
			self.assertLess(text.index("## ADR-128"), text.index("## ADR-129"))
			self.assertLess(text.index("## ADR-129"), text.index("## ADR-130"))
			self.assertLess(text.index("## ADR-130"), text.index("## ADR-131"))
			self.assertLess(text.index("## ADR-131"), text.index("## ADR-132"))
			self.assertLess(text.index("## ADR-132"), text.index("## ADR-133"))
			self.assertLess(text.index("## ADR-133"), text.index("## ADR-134"))
			self.assertLess(text.index("## ADR-134"), text.index("## ADR-135"))
			self.assertLess(text.index("## ADR-135"), text.index("## ADR-138"))
			self.assertLess(text.index("## ADR-138"), text.index("## ADR-139"))
			self.assertLess(text.index("## ADR-139"), text.index("## ADR-142"))
			self.assertLess(text.index("## ADR-142"), text.index("## ADR-147"))
			self.assertLess(text.index("## ADR-147"), text.index("## ADR-150"))
			self.assertLess(text.index("## ADR-150"), text.index("## ADR-149"))
			self.assertLess(text.index("## ADR-149"), text.index("## ADR-152"))
			self.assertLess(text.index("## ADR-152"), text.index("## ADR-153"))
			self.assertLess(text.index("## ADR-153"), text.index("## ADR-136"))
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
			self.assertIn("## ADR-123 — Repair Order appointment company", text)
			self.assertIn("## ADR-124 — Repair Order estimate company", text)
			self.assertIn("## ADR-125 — Repair Order estimate unit", text)
			self.assertIn("## ADR-126 — ShopFloor Schedule Job Card unit", text)
			self.assertIn("## ADR-127 — Service Appointment amend", text)
			self.assertIn("## ADR-128 — Service Appointment cancel reason", text)
			self.assertIn("## ADR-129 — ShopFloor Schedule Repair Order unit", text)
			self.assertIn("## ADR-130 — ShopFloor Schedule Job Card Repair Order", text)
			self.assertIn("## ADR-131 — Gate Pass Job Card unit", text)
			self.assertIn("## ADR-132 — Gate Pass Repair Order unit", text)
			self.assertIn("## ADR-133 — Gate Pass Job Card Repair Order", text)
			self.assertIn("## ADR-134 — Spareparts Request Job Card Repair Order", text)
			self.assertIn("## ADR-135 — Repair Estimate Repair Order company", text)
			self.assertIn("## ADR-138 — Job Card Vehicle Unit company", text)
			self.assertIn("## ADR-139 — Warranty Claim Vehicle Unit company", text)
			self.assertIn("## ADR-142 — Repair Estimate Vehicle Unit company", text)
			self.assertIn("## ADR-147 — Spareparts Request Repair Order company", text)
			self.assertIn("## ADR-150 — Service Appointment Repair Order unit", text)
			self.assertIn("## ADR-149 — Repair Estimate Repair Order unit", text)
			self.assertIn("## ADR-152 — Service Appointment Repair Estimate unit", text)
			self.assertIn("## ADR-153 — Service Appointment Repair Estimate company", text)
			self.assertIn("## ADR-136 — Service Appointment Repair Order company", text)
			self.assertIn("ADR-150 is the Service Appointment Repair Order unit on develop", text)
			self.assertIn("cannot be used on a Service Appointment for that company", text)
			self.assertIn("blank company is not filled", text)


if __name__ == "__main__":
	unittest.main()
