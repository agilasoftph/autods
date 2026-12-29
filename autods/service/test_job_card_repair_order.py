# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Job Card follows ADR-170.

This file reads the Job Card DocType, controller, and desk page, and imports
``job_card_repair_order_rules``, which does not import Frappe.
"""

import ast
import json
import unittest
from pathlib import Path

from autods.service.job_card_repair_order_rules import (
	JobCardRepairOrderError,
	check_job_card_repair_order,
)

REPO = Path(__file__).resolve().parents[2]
JOB_CARD_JSON = REPO / "autods" / "service" / "doctype" / "job_card" / "job_card.json"
JOB_CARD_PY = REPO / "autods" / "service" / "doctype" / "job_card" / "job_card.py"
JOB_CARD_DOC = REPO / "autods" / "www" / "autods-docs" / "job-card.md"
RULES_PY = REPO / "autods" / "service" / "job_card_repair_order_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"order_name": "RO-1",
		"order_found": True,
	}
	values.update(overrides)
	return check_job_card_repair_order(values["order_name"], values["order_found"])


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestJobCardRepairOrderRules(unittest.TestCase):
	def test_existing_repair_order_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(order_name="  RO-1  "))

	def test_blank_repair_order_is_required(self):
		for order_name in ("", "   ", None):
			with self.assertRaises(JobCardRepairOrderError) as raised:
				_check(order_name=order_name, order_found=False)
			self.assertEqual(str(raised.exception), "Repair Order is required.")

	def test_missing_repair_order_is_reported(self):
		with self.assertRaises(JobCardRepairOrderError) as raised:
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
		for banned in ("set_value", "get_user_default", "insert("):
			self.assertNotIn(banned, source)


class TestJobCardRepairOrderController(unittest.TestCase):
	def test_repair_order_is_required_on_the_doctype(self):
		meta = json.loads(JOB_CARD_JSON.read_text(encoding="utf-8"))
		field = next(row for row in meta["fields"] if row["fieldname"] == "repair_order")
		self.assertEqual(field["fieldtype"], "Link")
		self.assertEqual(field["options"], "Repair Order")
		self.assertEqual(field["reqd"], 1)

	def test_check_runs_on_save_and_before_submit(self):
		source = JOB_CARD_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_job_card_repair_order", validate)
		self.assertLess(
			validate.index("_check_job_card_repair_order"),
			validate.index("sync_expected_completion_from_repair_order"),
		)
		submit = _method(source, "before_submit")
		self.assertIn("_check_job_card_repair_order", submit)
		self.assertLess(
			submit.index("_check_job_card_repair_order"),
			submit.index("mark_completed_for_close"),
		)
		check = _method(source, "_check_job_card_repair_order")
		self.assertIn("check_job_card_repair_order", check)
		self.assertIn("frappe.db.exists", check)
		for banned in ("set_value", "get_user_default", "self.repair_order ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("job_card_repair_order_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_desk_page_says_repair_order_is_required(self):
		page = JOB_CARD_DOC.read_text(encoding="utf-8")
		self.assertIn("Create these records first.", page)
		self.assertIn("[Repair Order](/autods-docs/repair-order)", page)
		self.assertIn("Repair Order is required.", page)
		self.assertNotIn("No other record is required.", page)

	def test_adr_170_follows_principal_identity(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-169"), text.index("## ADR-170"))
			self.assertIn("## ADR-170 — Job Card Repair Order required", text)
			self.assertIn("Repair Order is required.", text)
			self.assertIn("GitHub issue 251", text)
			self.assertIn("## ADR-168 — Repair Estimate inspection link", text)


if __name__ == "__main__":
	unittest.main()
