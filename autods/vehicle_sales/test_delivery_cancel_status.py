# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Delivery Note cancel follows the order linked on that delivery."""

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

	def whitelist(*args, **kwargs):
		if args and callable(args[0]):
			return args[0]

		def decorator(fn):
			return fn

		return decorator

	frappe = _module(
		"frappe",
		_=lambda message, *args, **kwargs: message,
		throw=lambda *args, **kwargs: (_ for _ in ()).throw(Exception(args[0] if args else "")),
		whitelist=whitelist,
		db=MagicMock(),
	)
	frappe.utils = _module(
		"frappe.utils", flt=_flt, getdate=lambda value=None: value, now_datetime=lambda: None
	)

	class Document:
		pass

	_module("frappe.model", Document=Document)
	_module("frappe.model.document", Document=Document)
	_module("frappe.utils.data", flt=_flt, getdate=lambda value=None: value, now_datetime=lambda: None)


_install_import_stubs()

from autods.vehicle_sales.doctype.vehicle_delivery_note.vehicle_delivery_note import VehicleDeliveryNote


class TestDeliveryCancelStatus(unittest.TestCase):
	def _note(self):
		doc = VehicleDeliveryNote.__new__(VehicleDeliveryNote)
		doc.name = "VDN-1"
		doc.vehicle_unit = "VU-1"
		doc.vehicle_sales_order = "VSO-HOLD"
		return doc

	def _run(self, doc, get_value, exists=None):
		import frappe

		with (
			patch.object(frappe.db, "get_value", return_value=get_value),
			patch.object(frappe.db, "exists", return_value=exists) as exists_mock,
			patch.object(frappe.db, "set_value") as set_value,
		):
			VehicleDeliveryNote._unlink_from_vehicle_unit(doc)
		return exists_mock, set_value

	def test_available_when_the_linked_order_is_not_submitted(self):
		exists, set_value = self._run(self._note(), "VDN-1", None)
		exists.assert_called_once_with(
			"Vehicle Sales Order",
			{"name": "VSO-HOLD", "docstatus": 1},
		)
		set_value.assert_called_once_with(
			"Vehicle Unit",
			"VU-1",
			{"vehicle_delivery_note": None, "status": "Available"},
		)

	def test_reserved_when_the_linked_order_is_still_submitted(self):
		exists, set_value = self._run(self._note(), "VDN-1", "VSO-HOLD")
		exists.assert_called_once_with(
			"Vehicle Sales Order",
			{"name": "VSO-HOLD", "docstatus": 1},
		)
		set_value.assert_called_once_with(
			"Vehicle Unit",
			"VU-1",
			{"vehicle_delivery_note": None, "status": "Reserved"},
		)

	def test_second_submitted_order_does_not_reserve_the_unit(self):
		doc = self._note()
		doc.vehicle_sales_order = None
		exists, set_value = self._run(doc, "VDN-1")
		exists.assert_not_called()
		set_value.assert_called_once_with(
			"Vehicle Unit",
			"VU-1",
			{"vehicle_delivery_note": None, "status": "Available"},
		)

	def test_leaves_status_when_the_unit_points_at_another_delivery(self):
		exists, set_value = self._run(self._note(), "VDN-OTHER")
		exists.assert_not_called()
		set_value.assert_not_called()
