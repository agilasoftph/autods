# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Sales Quote sold-unit check follows ADR-163.

This file reads the controller and form script, and imports
``vehicle_sales_quote_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_sales_quote_rules import (
	QuoteUnitError,
	check_quoted_unit_status,
)

REPO = Path(__file__).resolve().parents[2]
QUOTE_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_sales_quote" / "vehicle_sales_quote.py"
QUOTE_JS = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_sales_quote" / "vehicle_sales_quote.js"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_sales_quote_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = rest.find("\n\n@")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestVehicleSalesQuoteSoldRules(unittest.TestCase):
	def test_available_reserved_and_in_service_stay(self):
		self.assertIsNone(check_quoted_unit_status("UNIT-1", "Available"))
		self.assertIsNone(check_quoted_unit_status("UNIT-1", "Reserved"))
		self.assertIsNone(check_quoted_unit_status("UNIT-1", "In Service"))
		self.assertIsNone(check_quoted_unit_status("UNIT-1", "  Available  "))

	def test_quote_without_a_unit_stays(self):
		self.assertIsNone(check_quoted_unit_status("", "Sold"))
		self.assertIsNone(check_quoted_unit_status(None, "Sold"))

	def test_blank_status_is_not_treated_as_sold(self):
		self.assertIsNone(check_quoted_unit_status("UNIT-1", ""))
		self.assertIsNone(check_quoted_unit_status("UNIT-1", None))
		self.assertIsNone(check_quoted_unit_status("UNIT-1", "   "))

	def test_sold_unit_is_rejected(self):
		with self.assertRaises(QuoteUnitError) as raised:
			check_quoted_unit_status("UNIT-1", "Sold")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit UNIT-1 is already sold and cannot be quoted.",
		)
		with self.assertRaises(QuoteUnitError) as padded:
			check_quoted_unit_status("  UNIT-1  ", "  Sold  ")
		self.assertEqual(
			str(padded.exception),
			"Vehicle Unit UNIT-1 is already sold and cannot be quoted.",
		)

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
		for banned in ("set_value", "get_user_default", "reserve", "insert("):
			self.assertNotIn(banned, source)


class TestVehicleSalesQuoteSoldController(unittest.TestCase):
	def test_sold_check_runs_on_save_and_submit(self):
		source = QUOTE_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_quoted_unit", validate)
		submit = _method(source, "on_submit")
		self.assertLess(submit.index("_check_quoted_unit"), submit.index("db_set"))
		check = _method(source, "_check_quoted_unit")
		self.assertIn('"status"', check)
		self.assertIn("check_quoted_unit_status", check)
		self.assertLess(check.index("check_quoted_unit("), check.index("check_quoted_unit_status"))
		for banned in ("set_value", "get_user_default", "self.company =", "ownership =", "Reserved"):
			self.assertNotIn(banned, check)
		self.assertNotIn("vehicle_sales_quote_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_quote_list_hides_sold_units(self):
		js = QUOTE_JS.read_text(encoding="utf-8")
		self.assertIn("frm.set_query('vehicle_unit'", js)
		self.assertIn("status: ['!=', 'Sold']", js)
		self.assertIn("This cancelled quote stays. It is not deleted.", js)

	def test_adr_163_follows_the_quote_history_record(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-151"), text.index("## ADR-163"))
			self.assertIn("## ADR-163 — Vehicle Sales Quote sold unit", text)
			self.assertIn("already sold and cannot be quoted", text)
			self.assertIn("hides Sold units", text)
			self.assertIn("GitHub issue 121", text)


if __name__ == "__main__":
	unittest.main()
