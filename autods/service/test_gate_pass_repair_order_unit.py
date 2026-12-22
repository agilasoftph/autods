# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Gate Pass follows ADR-132.

This file reads the Gate Pass controller source and imports
``gate_pass_repair_order_unit_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.gate_pass_repair_order_unit_rules import (
	GatePassRepairOrderUnitError,
	check_gate_pass_repair_order_unit,
)

REPO = Path(__file__).resolve().parents[2]
GATE_PASS_PY = REPO / "autods" / "service" / "doctype" / "gate_pass" / "gate_pass.py"
RULES_PY = REPO / "autods" / "service" / "gate_pass_repair_order_unit_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"repair_order_name": "RO-1",
		"repair_order_unit": "VU-1",
		"gate_pass_unit": "VU-1",
		"repair_order_found": True,
	}
	values.update(overrides)
	return check_gate_pass_repair_order_unit(
		values["repair_order_name"],
		values["repair_order_unit"],
		values["gate_pass_unit"],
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


class TestGatePassRepairOrderUnitRules(unittest.TestCase):
	def test_same_unit_gate_pass_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(repair_order_unit="  VU-1  ", gate_pass_unit=" VU-1"))

	def test_gate_pass_without_a_repair_order_stays(self):
		self.assertIsNone(_check(repair_order_name="", repair_order_found=False))
		self.assertIsNone(_check(repair_order_name=None, repair_order_unit="VU-2", repair_order_found=False))

	def test_other_unit_is_rejected(self):
		with self.assertRaises(GatePassRepairOrderUnitError) as raised:
			_check(repair_order_unit="VU-1", gate_pass_unit="VU-2")
		self.assertEqual(
			str(raised.exception),
			"Repair Order RO-1 names Vehicle Unit VU-1 and cannot be used on a Gate Pass for Vehicle Unit VU-2.",
		)

	def test_blank_unit_is_not_filled(self):
		self.assertIsNone(_check(repair_order_unit="", gate_pass_unit="VU-1"))
		self.assertIsNone(_check(repair_order_unit="VU-1", gate_pass_unit=""))
		self.assertIsNone(_check(repair_order_unit=None, gate_pass_unit=None))

	def test_missing_repair_order_is_reported(self):
		with self.assertRaises(GatePassRepairOrderUnitError) as raised:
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


class TestGatePassRepairOrderUnitController(unittest.TestCase):
	def test_check_runs_on_save_and_before_submit(self):
		source = GATE_PASS_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_gate_pass_repair_order_unit", validate)
		submit = _method(source, "before_submit")
		self.assertIn("_check_gate_pass_repair_order_unit", submit)
		guard = submit.index("_check_gate_pass_repair_order_unit")
		self.assertGreaterEqual(guard, 0)
		check = _method(source, "_check_gate_pass_repair_order_unit")
		for banned in ("set_value", "get_user_default", "self.vehicle_unit =", "self.repair_order ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("gate_pass_repair_order_unit_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_132_follows_the_shopfloor_job_card_order(self):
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
			self.assertIn("ADR-131 is the Gate Pass Job Card unit on develop", text)
			self.assertIn("cannot be used on a Gate Pass for that Vehicle Unit", text)
			self.assertIn("blank unit is not filled", text)


if __name__ == "__main__":
	unittest.main()
