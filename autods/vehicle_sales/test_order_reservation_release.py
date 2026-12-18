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

	def _run_release(self, doc, status, other=None):
		import frappe

		calls = []

		def get_value(*args, **kwargs):
			calls.append(("lock", args, kwargs))
			return status

		def exists(*args, **kwargs):
			calls.append(("orders", args, kwargs))
			return other

		with (
			patch.object(frappe.db, "get_value", side_effect=get_value),
			patch.object(frappe.db, "exists", side_effect=exists),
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
		calls, set_value = self._run_release(self._order(), "Reserved", None)
		self.assertEqual([name for name, _args, _kwargs in calls], ["lock", "orders"])
		_name, args, kwargs = calls[0]
		self.assertEqual(args, ("Vehicle Unit", "VU-1", "status"))
		self.assertTrue(kwargs.get("for_update"))
		self.assertEqual(
			calls[1][1],
			(
				"Vehicle Sales Order",
				{
					"vehicle_unit": "VU-1",
					"docstatus": 1,
					"name": ["!=", "VSO-CANCEL"],
				},
			),
		)
		set_value.assert_called_once_with("Vehicle Unit", "VU-1", {"status": "Available"})

	def test_surviving_submitted_order_is_not_released(self):
		calls, set_value = self._run_release(self._order(), "Reserved", "VSO-KEEP")
		self.assertEqual([name for name, _args, _kwargs in calls], ["lock", "orders"])
		set_value.assert_not_called()

	def test_sold_status_is_preserved_without_reading_orders(self):
		calls, set_value = self._run_release(self._order(), "Sold", None)
		self.assertEqual([name for name, _args, _kwargs in calls], ["lock"])
		self.assertTrue(calls[0][2].get("for_update"))
		set_value.assert_not_called()

	def test_reserve_locks_the_unit_before_it_writes(self):
		import frappe

		doc = self._order()
		calls = []

		def get_value(*args, **kwargs):
			calls.append(("lock", kwargs))
			return "Available"

		def set_value(*args, **kwargs):
			calls.append(("write", args))

		with (
			patch.object(frappe.db, "get_value", side_effect=get_value),
			patch.object(frappe.db, "set_value", side_effect=set_value),
		):
			VehicleSalesOrder._reserve_vehicle_unit(doc)
		self.assertEqual([name for name, _payload in calls], ["lock", "write"])
		self.assertTrue(calls[0][1].get("for_update"))
		self.assertEqual(
			calls[1][1],
			("Vehicle Unit", "VU-1", {"status": "Reserved", "customer": "CUST-1"}),
		)

	def test_controller_uses_the_rule_and_the_lock(self):
		source = ORDER_PY.read_text(encoding="utf-8")
		self.assertIn("status_after_order_cancel", source)
		self.assertEqual(source.count("for_update=True"), 1)
		self.assertIn("def _locked_unit_status", source)
		release = source.split("def _release_vehicle_unit", 1)[1].split("def _locked_unit_status", 1)[0]
		reserve = source.split("def _reserve_vehicle_unit", 1)[1].split("def _release_vehicle_unit", 1)[0]
		self.assertIn("_locked_unit_status", release)
		self.assertIn("_locked_unit_status", reserve)
		self.assertNotIn('"customer"', release)

	def test_adr_092_follows_the_receiving_unit(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-091"), text.index("## ADR-092"))
			section = text[text.index("## ADR-092") :]
			self.assertIn("no other submitted Vehicle Sales Order", section)
			self.assertIn("Sold", section)
			self.assertIn("lock the Vehicle Unit row", section)
			self.assertIn("Vehicle Receiving creates a dealership unit", text)


if __name__ == "__main__":
	unittest.main()
