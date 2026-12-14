# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Job Card company follows ADR-074.

This file reads controller source and imports ``job_card_company_rules``,
which does not import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import json
import unittest
from pathlib import Path

from autods.service.job_card_company_rules import job_card_company

SERVICE = Path(__file__).resolve().parent
REPO = SERVICE.parents[1]
RULES = SERVICE / "job_card_company_rules.py"
PLANNING = SERVICE / "job_card_planning.py"
JOB_CARD_JSON = SERVICE / "doctype" / "job_card" / "job_card.json"
HOOKS = SERVICE.parent / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


class TestJobCardCompany(unittest.TestCase):
	def test_order_company_a(self):
		self.assertEqual(job_card_company("A"), "A")
		self.assertEqual(job_card_company(" A "), "A")

	def test_order_company_b(self):
		self.assertEqual(job_card_company("B"), "B")
		self.assertEqual(job_card_company(" B "), "B")

	def test_user_default_different_from_the_order(self):
		self.assertEqual(job_card_company("B", user_default="A"), "B")
		self.assertEqual(job_card_company("A", user_default="Other"), "A")
		self.assertEqual(job_card_company("B", existing_company="Kept", user_default="A"), "Kept")
		self.assertIsNone(job_card_company("", user_default="A"))
		self.assertIsNone(job_card_company(None, user_default="A"))

	def test_create_job_cards_copies_the_order_company(self):
		source = PLANNING.read_text(encoding="utf-8")
		self.assertIn('frappe.new_doc("Job Card")', source)
		create = _method(source, "create_job_cards")
		self.assertIn("job_card_company", create)
		self.assertLess(create.index("job_card_company"), create.index("jc.insert"))
		self.assertNotIn("get_user_default", create)
		self.assertNotIn("default_company", create)
		rules = RULES.read_text(encoding="utf-8")
		for banned in ("import frappe", "session.user", "ownership", "vehicle_unit", "sys.modules"):
			self.assertNotIn(banned, rules)
		self.assertNotIn("job_card_company_rules", HOOKS.read_text(encoding="utf-8"))

	def test_company_field_does_not_require_vehicle_ownership(self):
		meta = json.loads(JOB_CARD_JSON.read_text(encoding="utf-8"))
		field = next(row for row in meta["fields"] if row["fieldname"] == "company")
		self.assertEqual(field["fieldtype"], "Link")
		self.assertEqual(field["options"], "Company")
		self.assertNotIn("reqd", field)
		self.assertNotIn("default", field)
		self.assertNotIn("fetch_from", field)
		self.assertIn("company", meta["field_order"])

	def test_adr_074_records_the_job_card_company(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-074", text)
			self.assertIn("AUTODS-008, AUTODS-009", text)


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
