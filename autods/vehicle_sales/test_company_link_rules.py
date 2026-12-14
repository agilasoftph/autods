# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Settings company rows follow ADR-066.

This file reads DocType JSON and controller source. It imports
``company_link_rules``, which does not import Frappe. It does not patch
``frappe.session.user``.
"""

import ast
import json
import unittest
from pathlib import Path

from autods.vehicle_sales.company_link_rules import (
	VEHICLE_SALES_COMPANY_FIELD,
	VEHICLE_SALES_COMPANY_LINKS,
	VEHICLE_SALES_COMPANY_REQUIRED,
	CompanyLinkError,
	check_company_rows,
	company_link_specs,
)

REPO = Path(__file__).resolve().parents[2]
RULES_PY = REPO / "autods" / "vehicle_sales" / "company_link_rules.py"
SETTINGS_PY = (
	REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_sales_settings" / "vehicle_sales_settings.py"
)
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)
SCHEMAS = {
	"vehicle_sales": REPO
	/ "autods"
	/ "vehicle_sales"
	/ "doctype"
	/ "vehicle_sales_company_settings"
	/ "vehicle_sales_company_settings.json",
	"service": REPO / "autods" / "service" / "doctype" / "service_settings" / "service_settings.json",
	"spareparts": REPO
	/ "autods"
	/ "spareparts"
	/ "doctype"
	/ "spareparts_settings"
	/ "spareparts_settings.json",
}
SERVICE_PY = REPO / "autods" / "service" / "doctype" / "service_settings" / "service_settings.py"
SPAREPARTS_PY = REPO / "autods" / "spareparts" / "doctype" / "spareparts_settings" / "spareparts_settings.py"


def _fields(key):
	return json.loads(SCHEMAS[key].read_text(encoding="utf-8"))["fields"]


def _link(label, name, kind, company, disabled=0, is_group=0, found=True, required=False):
	return {
		"label": label,
		"name": name,
		"kind": kind,
		"required": required,
		"found": found,
		"company": company,
		"disabled": disabled,
		"is_group": is_group,
	}


def _row(company, links=None, found=True):
	return {
		"company": company,
		"company_required": True,
		"company_found": found,
		"links": links or [],
	}


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = rest.find("\ndef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestCompanyLinkRules(unittest.TestCase):
	def test_valid_company_a_and_company_b(self):
		rows = [
			_row(
				"Acme",
				[
					_link("Vehicle Inventory Account", "Inv-A", "Account", "Acme"),
					_link("Default Vehicle Warehouse (Display Only)", "WH-A", "Warehouse", "Acme"),
					_link("Default Cost Center", "CC-A", "Cost Center", "Acme"),
				],
			),
			_row(
				"Beta",
				[
					_link("Vehicle Inventory Account", "Inv-B", "Account", "Beta"),
					_link("Default Vehicle Warehouse (Display Only)", "WH-B", "Warehouse", "Beta"),
					_link("Default Cost Center", "CC-B", "Cost Center", "Beta"),
				],
			),
		]
		self.assertIsNone(check_company_rows(rows))
		self.assertIsNone(
			check_company_rows(
				[_row(" Acme ", [_link("Vehicle Inventory Account", " Inv-A ", "Account", " Acme ")])]
			)
		)

	def test_duplicate_company_row_stays_rejected(self):
		with self.assertRaises(CompanyLinkError) as raised:
			check_company_rows([_row("Acme"), _row(" Acme ")])
		self.assertEqual(
			str(raised.exception), "Company Acme appears more than once in Per-Company Settings."
		)

	def test_other_company_account_warehouse_and_cost_center_fail(self):
		with self.assertRaises(CompanyLinkError) as account:
			check_company_rows(
				[_row("Beta", [_link("Vehicle Inventory Account", "Inv-A", "Account", "Acme")])]
			)
		self.assertEqual(
			str(account.exception),
			"Vehicle Inventory Account Inv-A belongs to Acme and cannot be used for Beta.",
		)
		with self.assertRaises(CompanyLinkError) as warehouse:
			check_company_rows(
				[
					_row(
						"Beta",
						[_link("Default Vehicle Warehouse (Display Only)", "WH-A", "Warehouse", "Acme")],
					)
				]
			)
		self.assertEqual(
			str(warehouse.exception),
			"Default Vehicle Warehouse (Display Only) WH-A belongs to Acme and cannot be used for Beta.",
		)
		with self.assertRaises(CompanyLinkError) as center:
			check_company_rows([_row("Beta", [_link("Default Cost Center", "CC-A", "Cost Center", "Acme")])])
		self.assertEqual(
			str(center.exception),
			"Default Cost Center CC-A belongs to Acme and cannot be used for Beta.",
		)

	def test_disabled_or_group_record_fails(self):
		with self.assertRaises(CompanyLinkError) as disabled:
			check_company_rows(
				[_row("Acme", [_link("Vehicle Inventory Account", "Inv-A", "Account", "Acme", disabled=1)])]
			)
		self.assertEqual(str(disabled.exception), "Vehicle Inventory Account Inv-A is disabled.")
		with self.assertRaises(CompanyLinkError) as group:
			check_company_rows(
				[_row("Acme", [_link("Cost of Goods Sold Account", "COGS-A", "Account", "Acme", is_group=1)])]
			)
		self.assertEqual(str(group.exception), "Cost of Goods Sold Account COGS-A is a group account.")
		with self.assertRaises(CompanyLinkError) as warehouse:
			check_company_rows(
				[
					_row(
						"Acme",
						[
							_link(
								"Default Vehicle Warehouse (Display Only)",
								"WH-A",
								"Warehouse",
								"Acme",
								is_group=1,
							)
						],
					)
				]
			)
		self.assertEqual(
			str(warehouse.exception),
			"Default Vehicle Warehouse (Display Only) WH-A is a group and cannot be used.",
		)

	def test_missing_mandatory_company_is_not_guessed(self):
		with self.assertRaises(CompanyLinkError) as raised:
			check_company_rows(
				[
					{
						"company": "  ",
						"company_required": True,
						"company_found": False,
						"links": [_link("Vehicle Inventory Account", "Inv-A", "Account", "Acme")],
					}
				]
			)
		self.assertEqual(str(raised.exception), "Company is required.")
		self.assertNotIn("Acme", str(raised.exception))
		self.assertIsNone(
			check_company_rows([_row("Acme", [_link("Default Cost Center", "", "Cost Center", "")])])
		)

	def test_schema_links_and_no_frappe_import(self):
		company_field, specs = company_link_specs(_fields("vehicle_sales"))
		self.assertEqual(company_field, VEHICLE_SALES_COMPANY_FIELD)
		self.assertEqual(specs, VEHICLE_SALES_COMPANY_LINKS)
		self.assertTrue(VEHICLE_SALES_COMPANY_REQUIRED)
		company = next(field for field in _fields("vehicle_sales") if field["fieldname"] == "company")
		self.assertEqual(company["reqd"], 1)
		for key in ("service", "spareparts"):
			self.assertEqual(company_link_specs(_fields(key)), (None, ()))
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
		for banned in ("default_company", "session.user", "sys.modules"):
			self.assertNotIn(banned, source)


class TestCompanyLinkControllers(unittest.TestCase):
	def test_vehicle_sales_settings_checks_rows_on_the_server(self):
		source = SETTINGS_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_validate_company_rows", validate)
		check = _method(source, "_validate_company_rows")
		self.assertIn("VEHICLE_SALES_COMPANY_LINKS", check)
		self.assertIn("check_company_rows", check)
		self.assertIn("company_required", check)
		self.assertLess(check.index("company_name"), check.index("exists"))
		self.assertIn("if company_name", check)
		for banned in ("default_company", "session.user", "insert(", "set_value"):
			self.assertNotIn(banned, check)
		self.assertNotIn("check_company_rows", HOOKS_PY.read_text(encoding="utf-8"))
		for path in (SERVICE_PY, SPAREPARTS_PY):
			text = path.read_text(encoding="utf-8")
			self.assertNotIn("check_company_rows", text)
			self.assertNotIn("default_company", text)

	def test_adr_066_leaves_the_later_items(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-066 — Company link check", text)
			self.assertIn("AUTODS-005 through AUTODS-009", text)
			self.assertIn("AUTODS-011", text)


if __name__ == "__main__":
	unittest.main()
