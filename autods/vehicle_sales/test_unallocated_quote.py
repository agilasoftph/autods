# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""A quote saves with no unit. An order still requires one before reserve."""

import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch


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
	_module("frappe.utils", flt=_flt, getdate=lambda value=None: value)
	_module("frappe.utils.data", flt=_flt, getdate=lambda value=None: value)
	_module("frappe.permissions", get_role_permissions=lambda *args, **kwargs: {"read": 0})
	share = _module("frappe.share", get_shared=lambda *args, **kwargs: [])
	frappe.share = share


_install_import_stubs()

from autods.vehicle_sales.doctype.vehicle_sales_order.vehicle_sales_order import VehicleSalesOrder
from autods.vehicle_sales.doctype.vehicle_sales_quote.vehicle_sales_quote import VehicleSalesQuote

_QUOTE_JSON = Path(__file__).parent / "doctype" / "vehicle_sales_quote" / "vehicle_sales_quote.json"
_ORDER_JSON = Path(__file__).parent / "doctype" / "vehicle_sales_order" / "vehicle_sales_order.json"


def _field(path, fieldname):
	meta = json.loads(path.read_text())
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


class TestUnallocatedQuote(unittest.TestCase):
	def test_quote_vehicle_unit_is_optional_and_allocation_is_visible(self):
		unit = _field(_QUOTE_JSON, "vehicle_unit")
		allocation = _field(_QUOTE_JSON, "allocation_status")
		self.assertFalse(unit.get("reqd"))
		self.assertEqual(allocation["default"], "Unallocated")
		self.assertEqual(allocation["options"], "Unallocated\nAllocated")
		self.assertEqual(allocation["read_only"], 1)
		self.assertEqual(allocation["in_list_view"], 1)
		meta = json.loads(_QUOTE_JSON.read_text())
		self.assertIn("allocation_status", meta["field_order"])

	def test_quote_without_a_unit_is_unallocated(self):
		doc = VehicleSalesQuote.__new__(VehicleSalesQuote)
		doc.vehicle_unit = None
		VehicleSalesQuote._set_allocation_status(doc)
		self.assertEqual(doc.allocation_status, "Unallocated")

	def test_quote_with_a_unit_is_allocated(self):
		doc = VehicleSalesQuote.__new__(VehicleSalesQuote)
		doc.vehicle_unit = "VU-1"
		VehicleSalesQuote._set_allocation_status(doc)
		self.assertEqual(doc.allocation_status, "Allocated")

	def test_order_form_still_requires_a_unit(self):
		self.assertEqual(_field(_ORDER_JSON, "vehicle_unit")["reqd"], 1)

	def test_submit_without_a_unit_does_not_reserve(self):
		import frappe

		doc = VehicleSalesOrder.__new__(VehicleSalesOrder)
		doc.vehicle_unit = None
		doc.docstatus = 1
		doc.customer = "CUST-1"
		with patch.object(frappe.db, "set_value") as set_value:
			with self.assertRaises(frappe.ValidationError) as raised:
				VehicleSalesOrder._validate_vehicle_unit_status(doc)
			self.assertIn("Vehicle Unit", str(raised.exception))
			with self.assertRaises(frappe.ValidationError):
				VehicleSalesOrder._reserve_vehicle_unit(doc)
		set_value.assert_not_called()

	def test_draft_without_a_unit_does_not_throw(self):
		doc = VehicleSalesOrder.__new__(VehicleSalesOrder)
		doc.vehicle_unit = None
		doc.docstatus = 0
		VehicleSalesOrder._validate_vehicle_unit_status(doc)

	def test_reserve_sets_available_unit_to_reserved(self):
		import frappe

		doc = VehicleSalesOrder.__new__(VehicleSalesOrder)
		doc.vehicle_unit = "VU-1"
		doc.customer = "CUST-1"
		with (
			patch.object(frappe.db, "get_value", return_value="Available"),
			patch.object(frappe.db, "sql", return_value=[]),
			patch.object(frappe.db, "set_value") as set_value,
		):
			VehicleSalesOrder._reserve_vehicle_unit(doc)
		set_value.assert_called_once_with(
			"Vehicle Unit", "VU-1", {"status": "Reserved", "customer": "CUST-1"}
		)

	def test_cancel_without_a_unit_does_not_change_a_vehicle(self):
		import frappe

		doc = VehicleSalesOrder.__new__(VehicleSalesOrder)
		doc.vehicle_unit = None
		with patch.object(frappe.db, "set_value") as set_value:
			VehicleSalesOrder._release_vehicle_unit(doc)
		set_value.assert_not_called()
