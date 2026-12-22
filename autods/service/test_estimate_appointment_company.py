# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate follows ADR-119.

This file reads the Repair Estimate controller source and imports
``estimate_appointment_company_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.estimate_appointment_company_rules import (
	EstimateAppointmentCompanyError,
	check_estimate_appointment_company,
)

REPO = Path(__file__).resolve().parents[2]
ESTIMATE_PY = REPO / "autods" / "service" / "doctype" / "repair_estimate" / "repair_estimate.py"
RULES_PY = REPO / "autods" / "service" / "estimate_appointment_company_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"appointment_name": "SA-1",
		"appointment_company": "Acme",
		"estimate_company": "Acme",
		"appointment_found": True,
	}
	values.update(overrides)
	return check_estimate_appointment_company(
		values["appointment_name"],
		values["appointment_company"],
		values["estimate_company"],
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


class TestEstimateAppointmentCompanyRules(unittest.TestCase):
	def test_same_company_estimate_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(appointment_company="  Acme  ", estimate_company=" Acme"))

	def test_estimate_without_an_appointment_stays(self):
		self.assertIsNone(_check(appointment_name="", appointment_found=False))
		self.assertIsNone(_check(appointment_name=None, appointment_company="Beta", appointment_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(EstimateAppointmentCompanyError) as raised:
			_check(appointment_company="Acme", estimate_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Service Appointment SA-1 belongs to Acme and cannot be used on a Repair Estimate for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(appointment_company="", estimate_company="Acme"))
		self.assertIsNone(_check(appointment_company="Acme", estimate_company=""))
		self.assertIsNone(_check(appointment_company=None, estimate_company=None))

	def test_missing_appointment_is_reported(self):
		with self.assertRaises(EstimateAppointmentCompanyError) as raised:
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


class TestEstimateAppointmentCompanyController(unittest.TestCase):
	def test_check_runs_before_submit_charges(self):
		source = ESTIMATE_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_estimate_appointment_company", validate)
		submit = _method(source, "before_submit")
		self.assertIn("_check_estimate_appointment_company", submit)
		guard = submit.index("_check_estimate_appointment_company")
		self.assertLess(guard, submit.index("_charge_rows"))
		check = _method(source, "_check_estimate_appointment_company")
		for banned in ("set_value", "get_user_default", "self.company =", "self.service_appointment ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("estimate_appointment_company_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_119_follows_the_principal_webhook(self):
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
			self.assertIn("cannot be used on a Repair Estimate for", text)
			self.assertIn("blank company is not filled", text)


if __name__ == "__main__":
	unittest.main()
