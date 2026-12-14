# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Settings default warehouse follows ADR-076.

This file reads controller source and imports ``settings_default_rules``,
which does not import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import unittest
from pathlib import Path

from autods.service.settings_default_rules import SettingsDefaultError, settings_default

SERVICE = Path(__file__).resolve().parent
REPO = SERVICE.parents[1]
RULES = SERVICE / "settings_default_rules.py"
JOB_CARD = SERVICE / "doctype" / "job_card" / "job_card.py"
HOOKS = SERVICE.parent / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


class TestSettingsDefault(unittest.TestCase):
	def test_matching_company(self):
		self.assertEqual(settings_default("A", "WH-A", "A"), "WH-A")
		self.assertEqual(settings_default("A", " WH-A ", " A "), "WH-A")
		self.assertEqual(settings_default("A", "CC-A", "A"), "CC-A")

	def test_other_company(self):
		with self.assertRaises(SettingsDefaultError) as raised:
			settings_default("A", "WH-B", "B")
		self.assertIn("WH-B", str(raised.exception))
		self.assertIn("B", str(raised.exception))
		with self.assertRaises(SettingsDefaultError) as blank_owner:
			settings_default("A", "WH-B", None)
		self.assertIn("none", str(blank_owner.exception))
		self.assertNotEqual(str(raised.exception), "WH-A")

	def test_missing_default(self):
		self.assertIsNone(settings_default("A", None, "B"))
		self.assertIsNone(settings_default("A", "", "B"))
		self.assertIsNone(settings_default("A", "  ", None))
		self.assertIsNone(settings_default("B", None, "A"))

	def test_job_card_material_request_uses_the_settings_default(self):
		create = _method(JOB_CARD.read_text(encoding="utf-8"), "_create_material_request_from_repair_order")
		self.assertIn("settings_default", create)
		self.assertLess(create.index("settings_default"), create.index("material_request.company"))
		self.assertLess(create.index("material_request.company"), create.index("material_request.insert"))
		for banned in (
			"get_default_company",
			"get_user_default",
			"default_company",
			"Global Defaults",
			"Spareparts Settings",
			"default_spareparts_warehouse",
			"default_spareparts_cost_center",
			"default_cost_center",
			"default_parts_warehouse",
		):
			self.assertNotIn(banned, create)
		rules = RULES.read_text(encoding="utf-8")
		for banned in ("import frappe", "session.user", "sys.modules"):
			self.assertNotIn(banned, rules)
		self.assertNotIn("settings_default_rules", HOOKS.read_text(encoding="utf-8"))

	def test_adr_076_records_the_settings_default(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-076", text)
			self.assertIn("AUTODS-009", text)
			self.assertIn("Spareparts Settings", text)


def _method(source, name):
	tree = ast.parse(source)
	for node in ast.walk(tree):
		if isinstance(node, ast.FunctionDef) and node.name == name:
			segment = ast.get_source_segment(source, node)
			if segment:
				return segment
	raise AssertionError(name)


if __name__ == "__main__":
	unittest.main()
