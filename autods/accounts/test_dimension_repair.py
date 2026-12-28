# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order dimension columns follow ADR-166.

This file reads the repair helper, the patches, and the hooks. It does not
import Frappe.
"""

import ast
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REPAIR_PY = REPO / "autods" / "accounts" / "dimension_repair.py"
ADD_RO_PY = REPO / "autods" / "patches" / "add_repair_order_accounting_dimension.py"
REPAIR_RO_PY = (
	REPO / "autods" / "patches" / "post_model_sync" / "repair_repair_order_accounting_dimension.py"
)
PATCHES_TXT = REPO / "autods" / "patches.txt"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


class TestDimensionRepairSources(unittest.TestCase):
	def test_helper_repairs_both_dimensions_and_missing_columns(self):
		source = REPAIR_PY.read_text(encoding="utf-8")
		self.assertIn('("Vehicle Unit", "vehicle_unit")', source)
		self.assertIn('("Repair Order", "repair_order")', source)
		self.assertIn("make_dimension_in_accounting_doctypes", source)
		self.assertIn("has_column", source)
		self.assertIn("updatedb", source)
		self.assertIn("Budget", source)
		for banned in ("INSERT INTO `tabGL Entry`", "commit_submitted", "PUR-ORD-2026-00017"):
			self.assertNotIn(banned, source)

	def test_repair_patch_runs_after_the_repair_order_dimension_exists(self):
		patches = PATCHES_TXT.read_text(encoding="utf-8")
		add_at = patches.index("autods.patches.add_repair_order_accounting_dimension")
		repair_at = patches.index(
			"autods.patches.post_model_sync.repair_repair_order_accounting_dimension"
		)
		self.assertLess(add_at, repair_at)
		self.assertTrue(REPAIR_RO_PY.exists())
		repair_source = REPAIR_RO_PY.read_text(encoding="utf-8")
		self.assertIn('repair_dimension_columns(("Repair Order",))', repair_source)

	def test_existing_repair_order_dimension_is_not_skipped(self):
		source = ADD_RO_PY.read_text(encoding="utf-8")
		self.assertIn("repair_dimension_columns", source)
		self.assertNotIn("if frappe.db.exists(\"Accounting Dimension\", {\"document_type\": \"Repair Order\"}):\n\t\treturn", source)

	def test_install_and_migrate_recheck_both_dimensions(self):
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertEqual(
			hooks.count("autods.accounts.dimension_repair.repair_accounting_dimensions"),
			2,
		)
		self.assertIn("after_install", hooks)
		self.assertIn("after_migrate", hooks)

	def test_adr_166_keeps_the_budget_check_and_the_repair_order_tag(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-166 — Repair Order budget column", text)
			self.assertIn("Unknown column 'repair_order'", text)
			self.assertIn("does not skip the budget check", text)
			self.assertIn("does not remove the Repair Order dimension", text)

	def test_this_file_does_not_import_frappe(self):
		tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
		for node in ast.walk(tree):
			if isinstance(node, ast.Import):
				names = [alias.name.split(".")[0] for alias in node.names]
			elif isinstance(node, ast.ImportFrom):
				names = [(node.module or "").split(".")[0]]
			else:
				continue
			self.assertNotIn("frappe", names)
