# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Receiving follows ADR-063 and ADR-091.

This file reads the controller source and imports the receiving rule modules,
which do not import Frappe.
"""

import ast
import inspect
import unittest
from decimal import Decimal
from pathlib import Path

from autods.vehicle_sales.vehicle_receiving_create import new_received_unit, receiving_total_cost
from autods.vehicle_sales.vehicle_receiving_rules import (
	CUSTOMER,
	DEALERSHIP,
	ReceivingUnitError,
	check_received_unit,
)
from autods.vehicle_sales.vehicle_unit_ownership_rules import OwnershipError, resolve_vehicle_unit_ownership

REPO = Path(__file__).resolve().parents[2]
RECEIVING_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_receiving" / "vehicle_receiving.py"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_receiving_rules.py"
CREATE_PY = REPO / "autods" / "vehicle_sales" / "vehicle_receiving_create.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"unit_name": "UNIT-1",
		"ownership": DEALERSHIP,
		"unit_company": "Acme",
		"receiving_company": "Acme",
		"unit_found": True,
	}
	values.update(overrides)
	return check_received_unit(
		values["unit_name"],
		values["ownership"],
		values["unit_company"],
		values["receiving_company"],
		values["unit_found"],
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


class TestVehicleReceivingUnitRules(unittest.TestCase):
	def test_same_company_receiving_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(unit_company="  Acme  ", receiving_company=" Acme"))

	def test_other_company_is_rejected_without_a_write(self):
		with self.assertRaises(ReceivingUnitError) as raised:
			_check(unit_company="Acme", receiving_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit UNIT-1 belongs to Acme and cannot be received for Beta.",
		)

	def test_customer_owned_unit_is_rejected(self):
		with self.assertRaises(ReceivingUnitError) as raised:
			_check(ownership=CUSTOMER, unit_company="", receiving_company="Acme")
		self.assertEqual(
			str(raised.exception),
			"Vehicle Unit UNIT-1 is customer-owned and cannot be received.",
		)
		with self.assertRaises(ReceivingUnitError):
			_check(ownership=" Customer ", unit_company="Acme", receiving_company="Acme")

	def test_blank_ownership_is_not_guessed(self):
		self.assertIsNone(_check(ownership="   ", unit_company="", receiving_company="Acme"))
		self.assertIsNone(_check(ownership=None, unit_company="Acme", receiving_company="Beta"))

	def test_rules_module_does_not_import_frappe_or_write_the_unit(self):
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
		for banned in (
			"set_value",
			"warehouse",
			"purchase_price",
			"default_company",
			"Journal Entry",
			"insert(",
		):
			self.assertNotIn(banned, source)


class TestVehicleReceivingController(unittest.TestCase):
	def test_check_runs_before_any_unit_write(self):
		source = RECEIVING_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertLess(
			validate.index("_validate_or_link_vehicle_unit"), validate.index("_check_received_unit")
		)
		submit = _method(source, "on_submit")
		guard = submit.index("_check_received_unit")
		self.assertLess(submit.index("_ensure_vehicle_unit"), guard)
		self.assertLess(guard, submit.index("_post_cost_ledger"))
		self.assertLess(guard, submit.index("_update_vehicle_unit_links"))
		check = _method(source, "_check_received_unit")
		for banned in ("set_value", "warehouse", "purchase_price", "default_company", "ownership ="):
			self.assertNotIn(banned, check)
		links = _method(source, "_update_vehicle_unit_links")
		self.assertIn('"warehouse"', links)
		self.assertIn('"purchase_price"', links)
		self.assertNotIn("ownership", links)
		self.assertNotIn('"company"', links)
		created = _method(source, "_ensure_vehicle_unit")
		self.assertLess(created.index("if self.vehicle_unit"), created.index("new_received_unit"))
		self.assertLess(created.index("new_received_unit"), created.index(".insert("))
		self.assertLess(created.index("vu.ownership = created.ownership"), created.index(".insert("))
		self.assertLess(created.index("vu.company = created.company"), created.index(".insert("))
		self.assertLess(created.index("vu.customer = created.customer"), created.index(".insert("))
		self.assertLess(created.index(".insert("), created.index('db_set("vehicle_unit"'))
		self.assertNotIn("ignore_validate", created)
		self.assertNotIn("get_user_default", created)
		self.assertNotIn("default_company", created)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("check_received_unit", hooks)
		self.assertNotIn("new_received_unit", hooks)

	def test_landed_cost_still_posts_and_cancel_does_not_rewrite_ownership(self):
		source = RECEIVING_PY.read_text(encoding="utf-8")
		cost = _method(source, "_compute_total_cost")
		self.assertIn("receiving_total_cost(self.base_cost, self.freight, self.other_landed_cost)", cost)
		self.assertIn("amount=self.total_cost", _method(source, "_post_cost_ledger"))
		journal = _method(source, "_post_journal_entry")
		self.assertIn('"debit_in_account_currency": flt(self.total_cost, 2)', journal)
		self.assertIn('"credit_in_account_currency": flt(self.total_cost, 2)', journal)
		for name in (
			"before_cancel",
			"on_cancel",
			"_unlink_from_vehicle_unit",
			"_cancel_journal_entry",
			"_cancel_cost_ledger",
		):
			body = _method(source, name)
			self.assertNotIn("ownership", body)
			self.assertNotIn("new_received_unit", body)
		unlink = _method(source, "_unlink_from_vehicle_unit")
		self.assertIn('"vehicle_receiving"', unlink)
		self.assertNotIn('"company"', unlink)

	def test_adr_063_leaves_the_later_items(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-063 — Vehicle Receiving ownership check", text)
			self.assertIn("AUTODS-003 through AUTODS-011", text)

	def test_adr_091_follows_the_sales_order_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-090"), text.index("## ADR-091"))
			self.assertIn("## ADR-091 — Vehicle Receiving creates a dealership unit", text)
			self.assertIn("Customer is cleared before insert.", text)
			self.assertIn("That validation is not skipped.", text)


class TestNewReceivedUnit(unittest.TestCase):
	def test_new_vin_is_dealership_owned_by_the_receiving_company(self):
		created = new_received_unit("Acme")
		self.assertEqual(created.ownership, DEALERSHIP)
		self.assertEqual(created.company, "Acme")
		self.assertEqual(created.customer, "")
		decision = resolve_vehicle_unit_ownership(
			created.ownership, created.company, True, created.customer, False
		)
		self.assertEqual(decision.ownership, DEALERSHIP)
		self.assertEqual(decision.company, "Acme")
		self.assertEqual(decision.customer, "")
		self.assertEqual(decision.ownership_ambiguous, 0)

	def test_blank_company_is_not_replaced_and_validation_still_rejects_it(self):
		for company in ("", "   ", None):
			created = new_received_unit(company)
			self.assertEqual(created.ownership, DEALERSHIP)
			self.assertEqual(created.company, "")
			self.assertEqual(created.customer, "")
			with self.assertRaises(OwnershipError) as raised:
				resolve_vehicle_unit_ownership(
					created.ownership, created.company, False, created.customer, False
				)
			self.assertEqual(str(raised.exception), "Dealership ownership requires a Company.")

	def test_company_whitespace_is_stripped_and_customer_cannot_be_passed(self):
		self.assertEqual(new_received_unit("  Acme  ").company, "Acme")
		self.assertEqual(list(inspect.signature(new_received_unit).parameters), ["company"])

	def test_existing_dealership_unit_is_not_described_by_creation(self):
		self.assertIsNone(_check())
		source = CREATE_PY.read_text(encoding="utf-8")
		self.assertNotIn("set_value", source)
		self.assertNotIn("insert(", source)

	def test_landed_cost_adds_freight_and_other_cost(self):
		self.assertEqual(receiving_total_cost(100, 20, 5), Decimal("125.00"))
		self.assertEqual(receiving_total_cost("100.005", "1.00", "0.004"), Decimal("101.01"))
		self.assertEqual(receiving_total_cost(None, "", "2.50"), Decimal("2.50"))
		self.assertEqual(receiving_total_cost("1,000.00", "10", None), Decimal("1010.00"))

	def test_create_module_does_not_import_frappe_or_a_user_default(self):
		source = CREATE_PY.read_text(encoding="utf-8")
		tree = ast.parse(source)
		for node in ast.walk(tree):
			if isinstance(node, ast.Import):
				names = [alias.name.split(".")[0] for alias in node.names]
			elif isinstance(node, ast.ImportFrom):
				names = [(node.module or "").split(".")[0]]
			else:
				continue
			self.assertNotIn("frappe", names)
		for banned in ("get_user_default", "default_company", "ignore_permissions", "ignore_validate", "set_value"):
			self.assertNotIn(banned, source)


if __name__ == "__main__":
	unittest.main()
