# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""One submitted Vehicle Sales Order can reserve a Vehicle Unit. ADR-092."""

import ast
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from autods.vehicle_sales.vehicle_reservation_rules import (
	LEAVE,
	RESERVE,
	ReservationError,
	other_submitted_order_query,
	reservation_action,
)

REPO = Path(__file__).resolve().parents[2]
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_reservation_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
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

	class ValidationError(Exception):
		pass

	def throw(message, exc=None, **kwargs):
		raise (exc or ValidationError)(message)

	from unittest.mock import MagicMock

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
	_module(
		"frappe.utils",
		flt=lambda value, precision=None: float(value or 0),
		getdate=lambda value=None: value,
	)
	_module(
		"frappe.utils.data",
		flt=lambda value, precision=None: float(value or 0),
		getdate=lambda value=None: value,
	)
	_module("frappe.permissions", get_role_permissions=lambda *args, **kwargs: {"read": 0})
	share = _module("frappe.share", get_shared=lambda *args, **kwargs: [])
	frappe.share = share


_install_import_stubs()

from autods.vehicle_sales.doctype.vehicle_sales_order.vehicle_sales_order import VehicleSalesOrder


def _action(status, others=None, unit="VU-1"):
	return reservation_action(unit, status, others or [])


class TestReservationRules(unittest.TestCase):
	def test_available_unit_with_no_submitted_order_can_be_reserved(self):
		self.assertEqual(_action("Available"), RESERVE)
		self.assertEqual(_action(None), RESERVE)

	def test_in_service_is_left_unchanged(self):
		self.assertEqual(_action("In Service"), LEAVE)
		self.assertEqual(_action(""), LEAVE)

	def test_sold_unit_is_rejected(self):
		with self.assertRaises(ReservationError) as raised:
			_action("Sold")
		self.assertEqual(str(raised.exception), "Vehicle Unit VU-1 is already sold.")

	def test_reserved_unit_is_rejected_without_another_order_name(self):
		with self.assertRaises(ReservationError) as raised:
			_action("Reserved", [])
		self.assertEqual(str(raised.exception), "Vehicle Unit VU-1 is already reserved.")

	def test_same_customer_order_and_different_customer_order_are_rejected(self):
		for holder in ("VSO-A", "VSO-B"):
			with self.assertRaises(ReservationError) as raised:
				_action("Available", [holder])
			self.assertEqual(
				str(raised.exception),
				f"Vehicle Unit VU-1 is already reserved by Vehicle Sales Order {holder}.",
			)

	def test_named_order_is_reported_before_the_reserved_status(self):
		with self.assertRaises(ReservationError) as raised:
			_action("Reserved", ["VSO-HOLD"])
		self.assertIn("VSO-HOLD", str(raised.exception))

	def test_a_blank_other_order_name_is_not_a_holder(self):
		self.assertEqual(_action("Available", ["", "  "]), RESERVE)

	def test_locking_query_is_the_submit_query_plus_row_lock(self):
		plain = other_submitted_order_query(False)
		locked = other_submitted_order_query(True)
		self.assertNotIn("for update", plain)
		self.assertTrue(locked.endswith(" for update"))
		for query in (plain, locked):
			self.assertIn("docstatus = 1", query)
			self.assertIn("name != %s", query)
			self.assertIn("`tabVehicle Sales Order`", query)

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
		self.assertNotIn("vehicle_reservation_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_092_follows_receiving_create(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-091"), text.index("## ADR-092"))
			self.assertIn("## ADR-092 — One submitted order per Vehicle Unit", text)
			self.assertIn("at most one submitted Vehicle Sales Order", text)
			self.assertIn("Cancelling the submitted order sets a Reserved unit back to Available", text)


class TestVehicleReservationController(unittest.TestCase):
	def _order(self, name, customer, docstatus=1):
		doc = VehicleSalesOrder.__new__(VehicleSalesOrder)
		doc.name = name
		doc.vehicle_unit = "VU-1"
		doc.customer = customer
		doc.docstatus = docstatus
		return doc

	def _run(self, doc, store, method):
		import frappe

		calls = []

		def get_value(doctype, name, fieldname="name", for_update=False, **kwargs):
			calls.append(("get_value", doctype, name, for_update))
			self.assertEqual((doctype, name), ("Vehicle Unit", "VU-1"))
			return store["status"]

		def sql(query, values, *args, **kwargs):
			calls.append(("sql", query, values))
			unit, own = values
			self.assertEqual(unit, "VU-1")
			holders = [order for order in store["orders"] if order != own]
			return [(holders[0],)] if holders else []

		def set_value(doctype, name, values, *args, **kwargs):
			calls.append(("set_value", values))
			self.assertEqual((doctype, name), ("Vehicle Unit", "VU-1"))
			store["status"] = values["status"]
			if "customer" in values:
				store["customer"] = values["customer"]

		self.calls = calls
		with (
			patch.object(frappe.db, "get_value", get_value),
			patch.object(frappe.db, "sql", sql),
			patch.object(frappe.db, "set_value", set_value),
		):
			method(doc)
		return calls

	def test_first_reservation_locks_then_reserves(self):
		store = {"status": "Available", "customer": None, "orders": []}
		doc = self._order("VSO-1", "CUST-A")
		calls = self._run(doc, store, VehicleSalesOrder._reserve_vehicle_unit)
		self.assertEqual(store["status"], "Reserved")
		self.assertEqual(store["customer"], "CUST-A")
		self.assertEqual([call[0] for call in calls], ["get_value", "sql", "set_value"])
		self.assertTrue(calls[0][3])
		self.assertTrue(calls[1][1].endswith(" for update"))
		self.assertEqual(calls[1][2], ("VU-1", "VSO-1"))

	def test_second_order_for_another_customer_does_not_reserve(self):
		store = {"status": "Reserved", "customer": "CUST-A", "orders": ["VSO-1"]}
		doc = self._order("VSO-2", "CUST-B")
		with self.assertRaises(Exception) as raised:
			self._run(doc, store, VehicleSalesOrder._reserve_vehicle_unit)
		self.assertIn("VSO-1", str(raised.exception))
		self.assertEqual(store["customer"], "CUST-A")
		self.assertEqual(store["status"], "Reserved")

	def test_second_order_for_the_same_customer_does_not_reserve(self):
		store = {"status": "Available", "customer": "CUST-A", "orders": ["VSO-1"]}
		doc = self._order("VSO-2", "CUST-A")
		with self.assertRaises(Exception) as raised:
			self._run(doc, store, VehicleSalesOrder._reserve_vehicle_unit)
		self.assertIn("Vehicle Sales Order VSO-1", str(raised.exception))
		self.assertEqual(store["customer"], "CUST-A")
		self.assertNotIn("set_value", [call[0] for call in self.calls])

	def test_serialized_submit_lets_the_second_order_see_the_first(self):
		"""The row lock runs the second submit after the first write is visible."""
		store = {"status": "Available", "customer": None, "orders": []}
		first = self._order("VSO-1", "CUST-A")
		second = self._order("VSO-2", "CUST-B")
		self._run(first, store, VehicleSalesOrder._reserve_vehicle_unit)
		store["orders"].append(first.name)
		with self.assertRaises(Exception):
			self._run(second, store, VehicleSalesOrder._reserve_vehicle_unit)
		self.assertEqual(store["orders"], ["VSO-1"])
		self.assertEqual(store["customer"], "CUST-A")

	def test_reserved_status_blocks_when_the_other_row_is_not_visible_yet(self):
		store = {"status": "Reserved", "customer": "CUST-A", "orders": []}
		doc = self._order("VSO-2", "CUST-B")
		with self.assertRaises(Exception) as raised:
			self._run(doc, store, VehicleSalesOrder._reserve_vehicle_unit)
		self.assertEqual(str(raised.exception), "Vehicle Unit VU-1 is already reserved.")
		self.assertEqual(store["customer"], "CUST-A")

	def test_cancel_releases_the_unit_and_a_later_order_can_reserve(self):
		store = {"status": "Reserved", "customer": "CUST-A", "orders": []}
		held = self._order("VSO-1", "CUST-A")
		self._run(held, store, VehicleSalesOrder._release_vehicle_unit)
		self.assertEqual(store["status"], "Available")
		later = self._order("VSO-2", "CUST-B")
		self._run(later, store, VehicleSalesOrder._reserve_vehicle_unit)
		self.assertEqual(store["status"], "Reserved")
		self.assertEqual(store["customer"], "CUST-B")

	def test_in_service_submit_does_not_rewrite_the_unit(self):
		store = {"status": "In Service", "customer": None, "orders": []}
		doc = self._order("VSO-1", "CUST-A")
		calls = self._run(doc, store, VehicleSalesOrder._reserve_vehicle_unit)
		self.assertEqual(store["status"], "In Service")
		self.assertNotIn("set_value", [call[0] for call in calls])

	def test_draft_rejects_sold_reserved_and_a_submitted_holder(self):
		for status, orders, fragment in (
			("Sold", [], "already sold"),
			("Reserved", [], "already reserved"),
			("Available", ["VSO-1"], "VSO-1"),
		):
			store = {"status": status, "customer": None, "orders": orders}
			doc = self._order("VSO-2", "CUST-B", docstatus=0)
			with self.assertRaises(Exception) as raised:
				self._run(doc, store, VehicleSalesOrder._validate_vehicle_unit_status)
			self.assertIn(fragment, str(raised.exception))
			self.assertFalse(self.calls[0][3])
			self.assertNotIn("for update", self.calls[1][1])

	def test_draft_available_unit_does_not_reserve(self):
		store = {"status": "Available", "customer": None, "orders": []}
		doc = self._order("VSO-2", "CUST-B", docstatus=0)
		calls = self._run(doc, store, VehicleSalesOrder._validate_vehicle_unit_status)
		self.assertEqual(store["status"], "Available")
		self.assertNotIn("set_value", [call[0] for call in calls])
		self.assertFalse(calls[0][3])

	def test_submit_validation_locks_before_the_order_query(self):
		store = {"status": "Available", "customer": None, "orders": []}
		doc = self._order("VSO-1", "CUST-A", docstatus=1)
		calls = self._run(doc, store, VehicleSalesOrder._validate_vehicle_unit_status)
		self.assertEqual([call[0] for call in calls], ["get_value", "sql"])
		self.assertTrue(calls[0][3])
		self.assertTrue(calls[1][1].endswith(" for update"))


if __name__ == "__main__":
	unittest.main()
