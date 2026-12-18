# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Cancelling one Vehicle Sales Order must not release another order's unit."""

import ast
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from autods.vehicle_sales.vehicle_reservation_rules import status_after_order_cancel

REPO = Path(__file__).resolve().parents[2]
ORDER_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_sales_order" / "vehicle_sales_order.py"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_reservation_rules.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _install_import_stubs():
	frappe_mod = sys.modules.get("frappe")
	# A bench install lives under apps/frappe, not site-packages. Leave that module alone.
	if frappe_mod is not None and getattr(frappe_mod, "__file__", None):
		return

	def _module(name, **attrs):
		mod = sys.modules.get(name)
		if mod is None:
			mod = types.ModuleType(name)
			sys.modules[name] = mod
		for key, value in attrs.items():
			setattr(mod, key, value)
		return mod

	def _flt(value, precision=None):
		if value in (None, ""):
			return 0.0
		return float(value)

	class ValidationError(Exception):
		pass

	def throw(message, exc=None, **kwargs):
		raise (exc or ValidationError)(message)

	frappe = _module(
		"frappe",
		_=lambda message, *args, **kwargs: message,
		throw=throw,
		ValidationError=ValidationError,
		db=MagicMock(),
		whitelist=lambda *args, **kwargs: (args[0] if args and callable(args[0]) else (lambda fn: fn)),
	)

	class Document:
		def get(self, key, default=None):
			return getattr(self, key, default)

	_module("frappe.model", Document=Document)
	_module("frappe.model.document", Document=Document)
	_module("frappe.model.mapper", get_mapped_doc=lambda *args, **kwargs: None)
	_module("frappe.utils", flt=_flt, getdate=lambda value=None: value)
	_module("frappe.utils.data", flt=_flt, getdate=lambda value=None: value)
	_module("frappe.permissions", get_role_permissions=lambda *args, **kwargs: {"read": 0})
	share = _module("frappe.share", get_shared=lambda *args, **kwargs: [])
	frappe.share = share


_install_import_stubs()

from autods.vehicle_sales.doctype.vehicle_sales_order.vehicle_sales_order import VehicleSalesOrder


class TestReservationReleaseRule(unittest.TestCase):
	def test_sole_reservation_becomes_available(self):
		self.assertEqual(status_after_order_cancel("Reserved", False), "Available")

	def test_surviving_order_keeps_reserved(self):
		self.assertIsNone(status_after_order_cancel("Reserved", True))
		self.assertIsNone(status_after_order_cancel("Reserved", "VSO-KEEP"))

	def test_sold_and_other_statuses_stay(self):
		for status in ("Sold", "In Service", "Available", None, ""):
			self.assertIsNone(status_after_order_cancel(status, False))
			self.assertIsNone(status_after_order_cancel(status, True))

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
		for banned in ("set_value", "get_value", "exists("):
			self.assertNotIn(banned, source)


class TestOrderReservationController(unittest.TestCase):
	def _order(self, name="VSO-CANCEL"):
		doc = VehicleSalesOrder.__new__(VehicleSalesOrder)
		doc.name = name
		doc.vehicle_unit = "VU-1"
		doc.customer = "CUST-1"
		return doc

	def _run_release(self, doc, status, holders=None):
		import frappe

		holders = list(holders or [])
		calls = []

		def get_value(doctype, name, fieldname="name", for_update=False, **kwargs):
			calls.append(("lock", (doctype, name, fieldname), {"for_update": for_update}))
			return status

		def sql(query, values, *args, **kwargs):
			calls.append(("orders", query, values))
			unit, own = values
			self.assertEqual(unit, doc.vehicle_unit)
			found = [order for order in holders if order != own]
			return [(found[0],)] if found else []

		with (
			patch.object(frappe.db, "get_value", side_effect=get_value),
			patch.object(frappe.db, "sql", side_effect=sql),
			patch.object(frappe.db, "set_value") as set_value,
		):
			VehicleSalesOrder._release_vehicle_unit(doc)
		return calls, set_value

	def test_cancel_without_a_unit_does_not_lock_or_write(self):
		import frappe

		doc = self._order()
		doc.vehicle_unit = None
		with (
			patch.object(frappe.db, "get_value") as get_value,
			patch.object(frappe.db, "set_value") as set_value,
		):
			VehicleSalesOrder._release_vehicle_unit(doc)
		get_value.assert_not_called()
		set_value.assert_not_called()

	def test_sole_reservation_is_released_after_the_lock(self):
		calls, set_value = self._run_release(self._order(), "Reserved")
		self.assertEqual([name for name, _query, _payload in calls], ["lock", "orders"])
		_name, args, kwargs = calls[0]
		self.assertEqual(args, ("Vehicle Unit", "VU-1", "status"))
		self.assertTrue(kwargs.get("for_update"))
		self.assertTrue(calls[1][1].endswith(" for update"))
		self.assertEqual(calls[1][2], ("VU-1", "VSO-CANCEL"))
		set_value.assert_called_once_with("Vehicle Unit", "VU-1", {"status": "Available"})

	def test_surviving_submitted_order_is_not_released(self):
		calls, set_value = self._run_release(self._order(), "Reserved", ["VSO-KEEP"])
		self.assertEqual([name for name, _query, _payload in calls], ["lock", "orders"])
		set_value.assert_not_called()

	def test_sold_status_is_preserved_without_reading_orders(self):
		calls, set_value = self._run_release(self._order(), "Sold")
		self.assertEqual([name for name, _query, _payload in calls], ["lock"])
		self.assertTrue(calls[0][2].get("for_update"))
		set_value.assert_not_called()

	def test_controller_keeps_the_submit_guard_and_the_cancel_rule(self):
		source = ORDER_PY.read_text(encoding="utf-8")
		self.assertIn("reservation_action", source)
		self.assertIn("status_after_order_cancel", source)
		release = source.split("def _release_vehicle_unit", 1)[1].split("def _compute_overall_status", 1)[0]
		reserve = source.split("def _reserve_vehicle_unit", 1)[1].split("def _release_vehicle_unit", 1)[0]
		self.assertIn("other_submitted_order_query(True)", release)
		self.assertIn("for_update=True", release)
		self.assertIn("_assert_vehicle_reservation", reserve)
		self.assertNotIn('"customer"', release)

	def test_adr_093_follows_one_order_per_unit(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-092"), text.index("## ADR-093"))
			self.assertIn("## ADR-092 — One submitted order per Vehicle Unit", text)
			section = text[text.index("## ADR-093") :]
			self.assertIn("no other submitted Vehicle Sales Order", section)
			self.assertIn("Sold", section)
			self.assertIn("locks the Vehicle Unit row", section)


if __name__ == "__main__":
	unittest.main()
