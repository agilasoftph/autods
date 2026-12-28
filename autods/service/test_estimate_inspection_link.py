# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Estimate conversion links the Service Inspection to the Repair Order. ADR-168.

This file reads the controller, the sync helper, and the decision logs,
and it imports ``estimate_inspection_link``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.estimate_inspection_link import (
	missing_inspection_rows,
	repair_order_to_store,
	sole_repair_order,
)

SERVICE = Path(__file__).resolve().parent
REPO = SERVICE.parents[1]
RULES = SERVICE / "estimate_inspection_link.py"
SYNC = SERVICE / "service_inspection_sync.py"
ESTIMATE = SERVICE / "doctype" / "repair_estimate" / "repair_estimate.py"
PATCH = REPO / "autods" / "patches" / "post_model_sync" / "link_estimate_service_inspections.py"
PATCHES_TXT = REPO / "autods" / "patches.txt"
HOOKS = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _method(source, name, class_name=None):
	tree = ast.parse(source)
	nodes = tree.body
	if class_name:
		nodes = []
		for node in tree.body:
			if isinstance(node, ast.ClassDef) and node.name == class_name:
				nodes = node.body
				break
	for node in nodes:
		if isinstance(node, ast.FunctionDef) and node.name == name:
			return ast.get_source_segment(source, node)
	raise AssertionError(f"{name} is missing")


class TestEstimateInspectionLinkRules(unittest.TestCase):
	def test_blank_inspection_takes_the_new_repair_order(self):
		self.assertEqual(repair_order_to_store("", "GR000000001"), "GR000000001")
		self.assertEqual(repair_order_to_store(None, " GR000000001 "), "GR000000001")

	def test_same_repair_order_stays(self):
		self.assertEqual(repair_order_to_store("GR000000001", "GR000000001"), "GR000000001")

	def test_different_repair_order_is_left_unchanged(self):
		self.assertIsNone(repair_order_to_store("GR000000002", "GR000000001"))

	def test_blank_target_writes_nothing(self):
		self.assertIsNone(repair_order_to_store("", ""))
		self.assertIsNone(repair_order_to_store("GR000000001", None))

	def test_one_repair_order_can_claim_the_inspection(self):
		self.assertEqual(sole_repair_order(["GR000000001", "GR000000001", ""]), "GR000000001")
		self.assertIsNone(sole_repair_order(["GR000000001", "GR000000002"]))
		self.assertIsNone(sole_repair_order([]))

	def test_missing_rows_skip_inspections_already_on_the_order(self):
		estimate_rows = [
			{"inspection_name": "Allied Matthew", "quality_inspection": "SI000000001"},
			{"inspection_name": "", "quality_inspection": ""},
			{"inspection_name": "Road test", "quality_inspection": "SI000000002"},
		]
		order_rows = [{"inspection_name": "Allied Matthew", "quality_inspection": "SI000000001"}]
		missing = missing_inspection_rows(estimate_rows, order_rows)
		self.assertEqual(len(missing), 1)
		self.assertEqual(missing[0]["quality_inspection"], "SI000000002")

	def test_rules_module_does_not_import_frappe(self):
		source = RULES.read_text(encoding="utf-8")
		for banned in ("import frappe", "session.user", "get_user_default", "sys.modules"):
			self.assertNotIn(banned, source)
		self.assertNotIn("estimate_inspection_link", HOOKS.read_text(encoding="utf-8"))


class TestEstimateInspectionLinkControllers(unittest.TestCase):
	def test_conversion_links_inspections_after_insert(self):
		source = ESTIMATE.read_text(encoding="utf-8")
		create = _method(source, "create_repair_order", "RepairEstimate")
		self.assertIn("link_estimate_inspections_to_repair_order", create)
		self.assertLess(
			create.index("ro.insert()"), create.index("link_estimate_inspections_to_repair_order")
		)
		self.assertIn('"quality_inspection": row.quality_inspection', create)
		self.assertLess(
			create.index('"quality_inspection": row.quality_inspection'),
			create.index("ro.insert()"),
		)

	def test_sync_writes_repair_order_only_when_the_rule_allows_it(self):
		source = SYNC.read_text(encoding="utf-8")
		link = _method(source, "link_estimate_inspections_to_repair_order")
		backfill = _method(source, "repair_estimate_inspection_links")
		self.assertIn("repair_order_to_store", link)
		self.assertIn("frappe.db.set_value", link)
		self.assertIn('"repair_order"', link)
		self.assertIn("sole_repair_order", backfill)
		self.assertIn("ensure_repair_order_inspection_rows", backfill)
		self.assertIn("docstatus", backfill)

	def test_patch_is_registered(self):
		self.assertIn(
			"autods.patches.post_model_sync.link_estimate_service_inspections",
			PATCHES_TXT.read_text(encoding="utf-8"),
		)
		self.assertIn("repair_estimate_inspection_links", PATCH.read_text(encoding="utf-8"))

	def test_adr_168_records_the_inspection_link(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-167"), text.index("## ADR-168"))
			self.assertIn("## ADR-168 — Repair Estimate inspection link", text)
			self.assertIn("sets Repair Order on that Service Inspection", text)
			self.assertIn("different Repair Order stays", text)


if __name__ == "__main__":
	unittest.main()
