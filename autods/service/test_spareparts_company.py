# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Spareparts Request company follows ADR-075.

This file reads controller source and imports ``spareparts_company_rules``,
which does not import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import json
import unittest
from pathlib import Path

from autods.service.spareparts_company_rules import (
	SparepartsCompanyError,
	check_warehouses,
	service_company,
)

SERVICE = Path(__file__).resolve().parent
REPO = SERVICE.parents[1]
RULES = SERVICE / "spareparts_company_rules.py"
REQUEST = SERVICE / "doctype" / "spareparts_request" / "spareparts_request.py"
JOB_CARD = SERVICE / "doctype" / "job_card" / "job_card.py"
REQUEST_JSON = SERVICE / "doctype" / "spareparts_request" / "spareparts_request.json"
PAGE = SERVICE.parent.parent / "autods" / "www" / "autods-docs" / "spareparts-request.md"
HOOKS = SERVICE.parent / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


class TestSparepartsCompany(unittest.TestCase):
	def test_warehouses_of_the_service_company(self):
		self.assertEqual(service_company("A", "A"), "A")
		self.assertEqual(check_warehouses("A", [("Bin-1", "A"), ("Bin-2", " A ")]), "A")

	def test_warehouses_of_another_company(self):
		with self.assertRaises(SparepartsCompanyError) as raised:
			check_warehouses("A", [("Bin-1", "A"), ("Bin-2", "B")])
		self.assertIn("Bin-2", str(raised.exception))
		self.assertIn("B", str(raised.exception))

	def test_user_default_different_from_the_service_company(self):
		self.assertEqual(service_company("A", None, user_default="B"), "A")
		self.assertEqual(service_company(None, "B", user_default="A"), "B")
		self.assertEqual(service_company("B", "B", user_default="A"), "B")
		self.assertIsNone(service_company("", "", user_default="A"))
		self.assertEqual(
			check_warehouses(service_company("B", None, user_default="A"), [("Bin-1", "B")]), "B"
		)

	def test_controller_uses_the_service_company_for_the_material_request(self):
		source = REQUEST.read_text(encoding="utf-8")
		create = _method(source, "create_material_request_from_spareparts_request")
		setter = _method(source, "_set_service_company")
		self.assertIn("service_company", setter)
		self.assertIn("service_company", create)
		self.assertIn("check_warehouses", create)
		self.assertLess(create.index("check_warehouses"), create.index("material_request.company"))
		self.assertLess(create.index("material_request.company"), create.index("material_request.insert"))
		for banned in ("get_default_company", "get_user_default", "default_company", "Global Defaults"):
			self.assertNotIn(banned, create)
			self.assertNotIn(banned, setter)
		rules = RULES.read_text(encoding="utf-8")
		for banned in ("import frappe", "session.user", "ownership", "vehicle_unit", "sys.modules"):
			self.assertNotIn(banned, rules)
		self.assertNotIn("spareparts_company_rules", HOOKS.read_text(encoding="utf-8"))

	def test_job_card_material_request_uses_the_service_company(self):
		create = _method(JOB_CARD.read_text(encoding="utf-8"), "_create_material_request_from_repair_order")
		self.assertIn("service_company", create)
		self.assertIn("check_warehouses", create)
		self.assertLess(create.index("check_warehouses"), create.index("material_request.company"))
		self.assertLess(create.index("material_request.company"), create.index("material_request.insert"))
		for banned in (
			"get_default_company",
			"get_user_default",
			"default_company",
			"Global Defaults",
			"erpnext",
		):
			self.assertNotIn(banned, create)

	def test_company_field_and_documentation_sentence(self):
		meta = json.loads(REQUEST_JSON.read_text(encoding="utf-8"))
		field = next(row for row in meta["fields"] if row["fieldname"] == "company")
		self.assertEqual(field["fieldtype"], "Link")
		self.assertEqual(field["options"], "Company")
		self.assertNotIn("reqd", field)
		self.assertNotIn("default", field)
		self.assertNotIn("fetch_from", field)
		self.assertIn("company", meta["field_order"])
		self.assertIn("Company names Company.", PAGE.read_text(encoding="utf-8"))

	def test_adr_075_records_the_spareparts_company(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-075", text)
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
