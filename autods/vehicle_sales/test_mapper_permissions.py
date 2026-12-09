# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle-sales mappers check read permission before they load the source."""

import sys
import types
import unittest
from unittest.mock import MagicMock, patch


def _install_import_stubs():
	frappe_mod = sys.modules.get("frappe")
	if (
		frappe_mod is not None
		and getattr(frappe_mod, "__file__", None)
		and "site-packages" in frappe_mod.__file__
	):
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
from autods.vehicle_sales.mapper_permissions import require_source_read


class TestMapperReadBeforeLoad(unittest.TestCase):
	def setUp(self):
		import frappe

		frappe.session.user = "sales@example.com"
		self.perm = patch(
			"autods.vehicle_sales.mapper_permissions.get_role_permissions",
			return_value={"read": 0},
		)
		self.share = patch(
			"autods.vehicle_sales.mapper_permissions.frappe.share.get_shared",
			return_value=[],
		)
		self.role_perms = self.perm.start()
		self.share.start()
		self.addCleanup(self.perm.stop)
		self.addCleanup(self.share.stop)

	def _assert_denied_before_read(self, caller, read_target):
		import frappe

		with patch(read_target, create=True) as read:
			with self.assertRaises(frappe.PermissionError):
				caller("SRC-1")
			read.assert_not_called()

	def test_make_sales_order_denies_a_user_who_cannot_read_the_quote(self):
		self._assert_denied_before_read(
			make_sales_order,
			"autods.vehicle_sales.doctype.vehicle_sales_quote.vehicle_sales_quote.get_mapped_doc",
		)

	def test_quote_source_mappers_check_before_load(self):
		cases = (
			(make_from_opportunity, "Opportunity"),
			(make_from_lead, "Lead"),
			(make_from_prospect, "Prospect"),
			(make_from_customer, "Customer"),
		)
		for caller, _doctype in cases:
			with self.subTest(caller=caller.__name__):
				self._assert_denied_before_read(
					caller,
					"autods.vehicle_sales.doctype.vehicle_sales_quote.vehicle_sales_quote.get_mapped_doc",
				)

	def test_order_and_receiving_mappers_check_before_load(self):
		self._assert_denied_before_read(
			make_vehicle_delivery_note,
			"autods.vehicle_sales.doctype.vehicle_sales_order.vehicle_sales_order.get_mapped_doc",
		)
		self._assert_denied_before_read(
			make_sales_invoice,
			"frappe.model.mapper.get_mapped_doc",
		)
		self._assert_denied_before_read(
			make_vehicle_receiving_from_purchase_order,
			"frappe.model.mapper.get_mapped_doc",
		)

	def test_role_read_allows_the_mapper_to_load_the_quote(self):
		self.role_perms.return_value = {"read": 1}
		with patch(
			"autods.vehicle_sales.doctype.vehicle_sales_quote.vehicle_sales_quote.get_mapped_doc",
			return_value="mapped",
		) as read:
			self.assertEqual(make_sales_order("VSQ-1"), "mapped")
			read.assert_called_once()
			self.assertEqual(read.call_args.args[0], "Vehicle Sales Quote")
			self.assertEqual(read.call_args.args[1], "VSQ-1")

	def test_require_source_read_does_not_load_a_shared_name(self):
		import frappe

		events = []

		def shared(*args, **kwargs):
			events.append("share")
			return ["VSQ-1"]

		def get_doc(*args, **kwargs):
			events.append("read")

		with patch("autods.vehicle_sales.mapper_permissions.frappe.share.get_shared", side_effect=shared):
			with patch.object(frappe, "get_doc", side_effect=get_doc, create=True):
				require_source_read("Vehicle Sales Quote", "VSQ-1")
		self.assertEqual(events, ["share"])
