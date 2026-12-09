# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""The cost button method stays with the roles that already receive a vehicle."""

import json
import sys
import types
import unittest
from pathlib import Path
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
			if not hasattr(mod, key):
				setattr(mod, key, value)
		return mod

	def _flt(value, precision=None):
		if value in (None, ""):
			return 0.0
		return float(value)

	class PermissionError(Exception):
		pass

	def throw(message, exc=Exception, **kwargs):
		raise exc(message)

	def whitelist(*args, **kwargs):
		if args and callable(args[0]):
			return args[0]

		def decorator(fn):
			return fn

		return decorator

	# Fill only missing names. Do not replace throw, db, or a module another test already loaded.
	_module(
		"frappe",
		_=lambda message, *args, **kwargs: message,
		throw=throw,
		whitelist=whitelist,
		PermissionError=PermissionError,
		get_roles=lambda user=None: [],
		new_doc=lambda *args, **kwargs: None,
		db=MagicMock(),
	)
	_module("frappe.utils", flt=_flt, getdate=lambda value=None: value, nowtime=lambda: None)
	_module("frappe.utils.data", flt=_flt, getdate=lambda value=None: value, nowtime=lambda: None)


_install_import_stubs()

from autods.vehicle_sales.add_cost_to_vehicle_serial import (
	VEHICLE_SERIAL_COST_ROLES,
	add_cost_to_vehicle_serial,
)

_RECEIVING_JSON = Path(__file__).parent / "doctype" / "vehicle_receiving" / "vehicle_receiving.json"


class TestAddCostToVehicleSerialPermission(unittest.TestCase):
	def test_allowed_roles_are_the_vehicle_receiving_roles(self):
		permissions = json.loads(_RECEIVING_JSON.read_text())["permissions"]
		receiving_roles = {row["role"] for row in permissions}
		self.assertEqual(set(VEHICLE_SERIAL_COST_ROLES), receiving_roles)
		self.assertEqual(receiving_roles, {"System Manager", "Stock User"})

	def test_receiving_roles_pass_the_gate_and_do_not_post_stock(self):
		for roles in (
			["System Manager"],
			["Stock User"],
			["Stock User", "Sales User", "All"],
		):
			with self.subTest(roles=roles):
				self._assert_past_the_role_gate(roles)

	def test_other_roles_are_rejected_before_the_vehicle_is_read(self):
		for roles in (
			["Sales User"],
			["Accounts User"],
			["Service User"],
			["Service Manager"],
			["Stock Manager"],
			["Guest", "All"],
			[],
		):
			with self.subTest(roles=roles):
				self._assert_denied(roles)

	def test_zero_amount_still_rejects_a_role_that_cannot_receive(self):
		self._assert_denied(["Sales User"], amount=0)

	def _assert_denied(self, roles, amount=25):
		import frappe

		with (
			patch.object(frappe, "get_roles", return_value=list(roles)),
			patch.object(frappe.db, "get_value") as get_value,
			patch.object(frappe.db, "sql") as sql,
			patch.object(frappe, "new_doc") as new_doc,
		):
			with self.assertRaises(frappe.PermissionError) as raised:
				add_cost_to_vehicle_serial("VU-1", amount, reason="fitment")
		self.assertIn("Not permitted", str(raised.exception))
		get_value.assert_not_called()
		sql.assert_not_called()
		new_doc.assert_not_called()

	def _assert_past_the_role_gate(self, roles):
		import frappe

		with (
			patch.object(frappe, "get_roles", return_value=list(roles)),
			patch.object(frappe.db, "get_value", return_value=None) as get_value,
			patch.object(frappe.db, "sql") as sql,
			patch.object(frappe, "new_doc") as new_doc,
		):
			with self.assertRaises(Exception) as raised:
				add_cost_to_vehicle_serial("VU-1", 25)
		self.assertNotIsInstance(raised.exception, frappe.PermissionError)
		self.assertIn("Code", str(raised.exception))
		get_value.assert_called_once()
		sql.assert_not_called()
		new_doc.assert_not_called()
