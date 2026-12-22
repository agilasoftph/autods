# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order follows ADR-124.

This file reads the Repair Order controller source and imports
``order_estimate_company_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.order_estimate_company_rules import (
	OrderEstimateCompanyError,
	check_order_estimate_company,
)

REPO = Path(__file__).resolve().parents[2]
ORDER_PY = REPO / "autods" / "service" / "doctype" / "repair_order" / "repair_order.py"
RULES_PY = REPO / "autods" / "service" / "order_estimate_company_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"estimate_name": "RE-1",
		"estimate_company": "Acme",
		"order_company": "Acme",
		"estimate_found": True,
	}
	values.update(overrides)
	return check_order_estimate_company(
		values["estimate_name"],
		values["estimate_company"],
		values["order_company"],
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


class TestOrderEstimateCompanyRules(unittest.TestCase):
	def test_same_company_order_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(estimate_company="  Acme  ", order_company=" Acme"))

	def test_order_without_an_estimate_stays(self):
		self.assertIsNone(_check(estimate_name="", estimate_found=False))
		self.assertIsNone(_check(estimate_name=None, estimate_company="Beta", estimate_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(OrderEstimateCompanyError) as raised:
			_check(estimate_company="Acme", order_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Repair Estimate RE-1 belongs to Acme and cannot be used on a Repair Order for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(estimate_company="", order_company="Acme"))
		self.assertIsNone(_check(estimate_company="Acme", order_company=""))
		self.assertIsNone(_check(estimate_company=None, order_company=None))

	def test_missing_estimate_is_reported(self):
		with self.assertRaises(OrderEstimateCompanyError) as raised:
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


class TestOrderEstimateCompanyController(unittest.TestCase):
	def test_check_runs_on_save_and_before_submit(self):
		source = ORDER_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_order_estimate_company", validate)
		submit = _method(source, "before_submit")
		self.assertIn("_check_order_estimate_company", submit)
		guard = submit.index("_check_order_estimate_company")
		self.assertLess(guard, submit.index("require_entry_gate_pass"))
		check = _method(source, "_check_order_estimate_company")
		for banned in ("set_value", "get_user_default", "self.company =", "self.repair_estimate ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("order_estimate_company_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_124_follows_the_order_appointment_unit(self):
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
			self.assertIn("ADR-123 is the Repair Order appointment company", text)
			self.assertNotIn("open pull request 317", text)
			self.assertIn("cannot be used on a Repair Order for", text)
			self.assertIn("blank company is not filled", text)


if __name__ == "__main__":
	unittest.main()
