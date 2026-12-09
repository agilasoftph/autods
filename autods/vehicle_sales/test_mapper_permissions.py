# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle-sales mappers check read permission before they load the source."""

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

	class PermissionError(Exception):
		pass

	frappe = _module(
		"frappe",
		_=lambda message, *args, **kwargs: message,
		whitelist=whitelist,
		PermissionError=PermissionError,
		db=MagicMock(),
		session=types.SimpleNamespace(user="sales@example.com"),
		share=types.SimpleNamespace(get_shared=lambda *args, **kwargs: []),
	)

	def throw(message, exc=Exception, **kwargs):
		raise exc(message)

	frappe.throw = throw

	class Document:
		pass

	_module("frappe.model", Document=Document)
	_module("frappe.model.document", Document=Document)
	_module("frappe.model.mapper", get_mapped_doc=lambda *args, **kwargs: None)
	_module("frappe.utils", flt=_flt, getdate=lambda value=None: value)
	_module("frappe.utils.data", flt=_flt, getdate=lambda value=None: value)
	_module("frappe.permissions", get_role_permissions=lambda *args, **kwargs: {"read": 0})
	share = _module("frappe.share", get_shared=lambda *args, **kwargs: [])
	frappe.share = share


_install_import_stubs()

from autods.vehicle_sales.doctype.vehicle_receiving.vehicle_receiving import (
	make_vehicle_receiving_from_purchase_order,
)
from autods.vehicle_sales.doctype.vehicle_sales_order.vehicle_sales_order import (
	make_sales_invoice,
	make_vehicle_delivery_note,
)
from autods.vehicle_sales.doctype.vehicle_sales_quote.vehicle_sales_quote import (
	make_from_customer,
	make_from_lead,
	make_from_opportunity,
	make_from_prospect,
	make_sales_order,
)


QUOTE_MAPPER = "autods.vehicle_sales.doctype.vehicle_sales_quote.vehicle_sales_quote.get_mapped_doc"
ORDER_MAPPER = "autods.vehicle_sales.doctype.vehicle_sales_order.vehicle_sales_order.get_mapped_doc"
LOCAL_MAPPER = "frappe.model.mapper.get_mapped_doc"


class TestMapperReadBeforeLoad(unittest.TestCase):
	def setUp(self):
		import frappe

		previous = frappe.session.user
		frappe.session.user = "sales@example.com"
		self.addCleanup(setattr, frappe.session, "user", previous)
		self.perm = patch(
			"autods.vehicle_sales.mapper_permissions.get_role_permissions",
			side_effect=lambda doctype, user=None: {"read": 1},
		)
		self.share = patch(
			"autods.vehicle_sales.mapper_permissions.get_shared",
			return_value=[],
		)
		self.role_perms = self.perm.start()
		self.share.start()
		self.addCleanup(self.perm.stop)
		self.addCleanup(self.share.stop)

	def _only(self, doctype, allowed):
		def perms(checked, user=None):
			if checked == doctype:
				return {"read": 1 if allowed else 0}
			return {"read": 0 if allowed else 1}

		self.role_perms.side_effect = perms

	def _assert_denies_source(self, caller, read_target, doctype, name):
		import frappe

		self._only(doctype, allowed=False)
		with patch(read_target, create=True) as read:
			with self.assertRaises(frappe.PermissionError) as raised:
				caller(name)
			read.assert_not_called()
		self.assertIn(doctype, str(raised.exception))
		self.assertIn(name, str(raised.exception))

	def _assert_loads_source(self, caller, read_target, doctype, name):
		import frappe

		self._only(doctype, allowed=True)
		source = types.SimpleNamespace(opportunity_from="Lead", party_name=None, customer_name=None)
		with patch(read_target, create=True, return_value="mapped") as read:
			with patch.object(frappe, "get_doc", return_value=source, create=True):
				self.assertEqual(caller(name), "mapped")
		read.assert_called_once()
		self.assertEqual(read.call_args.args[0], doctype)
		self.assertEqual(read.call_args.args[1], name)

	def test_make_sales_order_names_the_quote(self):
		self._assert_denies_source(make_sales_order, QUOTE_MAPPER, "Vehicle Sales Quote", "VSQ-1")
		self._assert_loads_source(make_sales_order, QUOTE_MAPPER, "Vehicle Sales Quote", "VSQ-1")

	def test_sibling_mappers_name_their_source(self):
		cases = (
			(make_from_opportunity, QUOTE_MAPPER, "Opportunity", "OPP-1"),
			(make_from_lead, QUOTE_MAPPER, "Lead", "LEAD-1"),
			(make_from_prospect, QUOTE_MAPPER, "Prospect", "PROSPECT-1"),
			(make_from_customer, QUOTE_MAPPER, "Customer", "CUST-1"),
			(make_vehicle_delivery_note, ORDER_MAPPER, "Vehicle Sales Order", "VSO-1"),
			(make_sales_invoice, LOCAL_MAPPER, "Vehicle Sales Order", "VSO-1"),
			(make_vehicle_receiving_from_purchase_order, LOCAL_MAPPER, "Purchase Order", "PO-1"),
		)
		for caller, read_target, doctype, name in cases:
			with self.subTest(caller=caller.__name__, doctype=doctype, name=name):
				self._assert_denies_source(caller, read_target, doctype, name)
				self._assert_loads_source(caller, read_target, doctype, name)

	def test_if_owner_list_read_does_not_load_the_quote(self):
		import frappe

		def perms(doctype, user=None):
			if doctype == "Vehicle Sales Quote":
				return {"read": 1, "has_if_owner_enabled": 1, "if_owner": {"read": 0}}
			return {"read": 1}

		self.role_perms.side_effect = perms
		with patch.object(frappe.db, "get_value", return_value="other@example.com") as owner:
			with patch(QUOTE_MAPPER) as read:
				with patch.object(frappe, "get_doc", create=True) as loaded:
					with self.assertRaises(frappe.PermissionError):
						make_sales_order("VSQ-1")
					read.assert_not_called()
					loaded.assert_not_called()
		owner.assert_called_with("Vehicle Sales Quote", "VSQ-1", "owner")

	def test_if_owner_of_the_quote_may_load_it(self):
		import frappe

		events = []

		def perms(doctype, user=None):
			if doctype == "Vehicle Sales Quote":
				return {"read": 1, "has_if_owner_enabled": 1, "if_owner": {"read": 0}}
			return {"read": 0}

		def owner(doctype, name, field):
			events.append(("owner", doctype, name, field))
			return "sales@example.com"

		def mapped(*args, **kwargs):
			events.append(("load", args[0], args[1]))
			return "mapped"

		self.role_perms.side_effect = perms
		with patch.object(frappe.db, "get_value", side_effect=owner):
			with patch(QUOTE_MAPPER, side_effect=mapped):
				self.assertEqual(make_sales_order("VSQ-1"), "mapped")
		self.assertEqual(
			events,
			[
				("owner", "Vehicle Sales Quote", "VSQ-1", "owner"),
				("load", "Vehicle Sales Quote", "VSQ-1"),
			],
		)

	def test_read_share_allows_the_quote_before_load(self):
		events = []

		def perms(doctype, user=None):
			if doctype == "Vehicle Sales Quote":
				return {"read": 0}
			return {"read": 1}

		def shared(doctype, user, rights=None, filters=None, limit=None):
			events.append(
				(
					"share",
					doctype,
					user,
					tuple(rights or ()),
					tuple(tuple(row) for row in filters or []),
				)
			)
			return ["VSQ-1"] if doctype == "Vehicle Sales Quote" else []

		def mapped(*args, **kwargs):
			events.append(("load", args[0], args[1]))
			return "mapped"

		self.role_perms.side_effect = perms
		with patch("autods.vehicle_sales.mapper_permissions.get_shared", side_effect=shared):
			with patch(QUOTE_MAPPER, side_effect=mapped):
				self.assertEqual(make_sales_order("VSQ-1"), "mapped")
		self.assertEqual(
			events,
			[
				(
					"share",
					"Vehicle Sales Quote",
					"sales@example.com",
					("read",),
					(("share_name", "=", "VSQ-1"),),
				),
				("load", "Vehicle Sales Quote", "VSQ-1"),
			],
		)
