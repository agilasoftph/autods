# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""VIN fields stay put once a submitted receiving, order, or delivery holds the unit."""

import sys
import types
import unittest
from unittest.mock import MagicMock, patch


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

	def throw(message, exc=ValidationError, **kwargs):
		raise exc(message)

	_module(
		"frappe",
		_=lambda message, *args, **kwargs: message,
		throw=throw,
		bold=lambda value: value,
		ValidationError=ValidationError,
		db=MagicMock(),
	)

	class Document:
		def is_new(self):
			return False

		def get(self, key, default=None):
			return getattr(self, key, default)

	_module("frappe.model", Document=Document)
	_module("frappe.model.document", Document=Document)
	_module("frappe.utils", flt=_flt)
	_module("frappe.utils.data", flt=_flt)


_install_import_stubs()

from autods.vehicle_sales.doctype.vehicle_unit.vehicle_unit import VehicleUnit


class TestVinLock(unittest.TestCase):
	def _unit(self, **values):
		doc = VehicleUnit.__new__(VehicleUnit)
		doc.is_new = lambda: False
		doc.name = "VU-1"
		doc.code = "VIN-1"
		doc.chassis_number = "VIN-1"
		for key, value in values.items():
			setattr(doc, key, value)
		return doc

	def test_cost_methods_remain_on_the_unit(self):
		self.assertTrue(callable(VehicleUnit.update_current_cost))
		self.assertTrue(callable(VehicleUnit.update_cost_summary))

	def test_chassis_change_is_rejected_after_submitted_receiving(self):
		import frappe

		doc = self._unit(chassis_number="VIN-2")
		with (
			patch.object(frappe.db, "get_value", return_value={"code": "VIN-1", "chassis_number": "VIN-1"}),
			patch.object(
				frappe.db,
				"exists",
				side_effect=lambda doctype, filters: "VRC-1" if doctype == "Vehicle Receiving" else None,
			),
		):
			with self.assertRaises(frappe.ValidationError) as raised:
				VehicleUnit._reject_vin_change_after_transaction(doc)
		self.assertIn("Chassis Number", str(raised.exception))
		self.assertIn("Vehicle Receiving", str(raised.exception))
		self.assertIn("VRC-1", str(raised.exception))

	def test_code_change_is_rejected_after_submitted_order(self):
		import frappe

		def exists(doctype, filters):
			if doctype == "Vehicle Sales Order":
				return "VSO-1"
			return None

		doc = self._unit(code="VIN-2")
		with (
			patch.object(frappe.db, "get_value", return_value={"code": "VIN-1", "chassis_number": "VIN-1"}),
			patch.object(frappe.db, "exists", side_effect=exists),
		):
			with self.assertRaises(frappe.ValidationError) as raised:
				VehicleUnit._reject_vin_change_after_transaction(doc)
		self.assertIn("Code", str(raised.exception))
		self.assertIn("VSO-1", str(raised.exception))

	def test_blank_chassis_can_be_filled_after_a_transaction(self):
		import frappe

		doc = self._unit(code="VU-1", chassis_number="VIN-NEW")
		with (
			patch.object(frappe.db, "get_value", return_value={"code": "VU-1", "chassis_number": ""}),
			patch.object(frappe.db, "exists") as exists,
		):
			VehicleUnit._reject_vin_change_after_transaction(doc)
		exists.assert_not_called()

	def test_unchanged_vin_does_not_look_for_a_transaction(self):
		import frappe

		with (
			patch.object(frappe.db, "get_value", return_value={"code": " vin-1 ", "chassis_number": "VIN-1"}),
			patch.object(frappe.db, "exists") as exists,
		):
			VehicleUnit._reject_vin_change_after_transaction(self._unit())
		exists.assert_not_called()

	def test_change_is_allowed_when_no_submitted_transaction_holds_the_unit(self):
		import frappe

		with (
			patch.object(frappe.db, "get_value", return_value={"code": "VIN-1", "chassis_number": "VIN-1"}),
			patch.object(frappe.db, "exists", side_effect=lambda doctype, filters: None) as exists,
		):
			VehicleUnit._reject_vin_change_after_transaction(self._unit(chassis_number="VIN-2"))
		called = [call.args[0] for call in exists.call_args_list]
		self.assertEqual(
			called,
			["Vehicle Receiving", "Vehicle Sales Order", "Vehicle Delivery Note"],
		)
