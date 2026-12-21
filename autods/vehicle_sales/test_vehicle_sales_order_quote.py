# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Sales Order follows ADR-100.

This file reads the controller source and imports ``vehicle_sales_order_quote_rules``,
which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_sales_order_quote_rules import OrderQuoteError, check_order_quote

REPO = Path(__file__).resolve().parents[2]
ORDER_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_sales_order" / "vehicle_sales_order.py"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_sales_order_quote_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"quote_name": "QUOTE-1",
		"quote_company": "Acme",
		"order_company": "Acme",
		"quote_found": True,
	}
	values.update(overrides)
	return check_order_quote(
		values["quote_name"],
		values["quote_company"],
		values["order_company"],
		values["quote_found"],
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


class TestVehicleSalesOrderQuoteRules(unittest.TestCase):
	def test_same_company_order_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(quote_company="  Acme  ", order_company=" Acme"))

	def test_order_without_a_quote_stays(self):
		self.assertIsNone(_check(quote_name="", quote_found=False))
		self.assertIsNone(_check(quote_name=None, quote_company="Beta", quote_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(OrderQuoteError) as raised:
			_check(quote_company="Acme", order_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Sales Quote QUOTE-1 belongs to Acme and cannot be ordered for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(quote_company="", order_company="Acme"))
		self.assertIsNone(_check(quote_company="Acme", order_company=""))
		self.assertIsNone(_check(quote_company=None, order_company=None))

	def test_missing_quote_is_reported(self):
		with self.assertRaises(OrderQuoteError) as raised:
			_check(quote_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Sales Quote QUOTE-1 was not found.")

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
		for banned in ("set_value", "get_user_default", "reserve", "current_cost", "insert("):
			self.assertNotIn(banned, source)


class TestVehicleSalesOrderQuoteController(unittest.TestCase):
	def test_check_runs_before_submit_reserves(self):
		source = ORDER_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertLess(validate.index("_check_ordered_unit"), validate.index("_check_order_quote"))
		submit = _method(source, "on_submit")
		guard = submit.index("_check_order_quote")
		self.assertLess(guard, submit.index("db_set"))
		self.assertLess(guard, submit.index("_reserve_vehicle_unit"))
		check = _method(source, "_check_order_quote")
		for banned in ("set_value", "get_user_default", "self.company =", "ownership ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("vehicle_sales_order_quote_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_100_follows_the_connections_tab(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-099"), text.index("## ADR-100"))
			self.assertIn("## ADR-100 — Vehicle Sales Order quote company", text)
			self.assertIn("cannot be ordered for", text)
			self.assertIn("blank company is not filled", text)


if __name__ == "__main__":
	unittest.main()
