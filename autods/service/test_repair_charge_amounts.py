# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order header and payer amounts come from charges. Legacy tables stay."""

import sys
import types
import unittest


def _install_import_stubs():
	# A bench install lives under apps/frappe, not site-packages. Leave that module alone.
	if "frappe" in sys.modules and getattr(sys.modules["frappe"], "__file__", None):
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

	frappe = _module(
		"frappe",
		_=lambda message, *args, **kwargs: message,
		throw=lambda *args, **kwargs: (_ for _ in ()).throw(Exception(args[0] if args else "")),
		whitelist=lambda *args, **kwargs: (lambda fn: fn),
		bold=lambda value: value,
	)
	if not hasattr(frappe, "whitelist") or not callable(frappe.whitelist):
		frappe.whitelist = lambda *args, **kwargs: (lambda fn: fn)

	def whitelist(*args, **kwargs):
		if args and callable(args[0]):
			return args[0]

		def decorator(fn):
			return fn

		return decorator

	frappe.whitelist = whitelist
	frappe.db = types.SimpleNamespace()

	class Document:
		pass

	_module("frappe.model", Document=Document)
	_module("frappe.model.document", Document=Document)
	_module(
		"frappe.utils",
		flt=_flt,
		cint=lambda value, *args, **kwargs: int(value or 0),
		getdate=lambda value=None, *args, **kwargs: value,
		nowdate=lambda: "2026-12-09",
		nowtime=lambda: "00:00:00",
	)
	_module(
		"frappe.utils.data",
		flt=_flt,
		cint=lambda value, *args, **kwargs: int(value or 0),
		getdate=lambda value=None, *args, **kwargs: value,
		nowdate=lambda: "2026-12-09",
		nowtime=lambda: "00:00:00",
		add_to_date=lambda *args, **kwargs: None,
		get_datetime=lambda value=None, *args, **kwargs: value,
		today=lambda: "2026-12-09",
	)
	_module("erpnext")
	_module("erpnext.stock")
	_module("erpnext.stock.utils", get_combine_datetime=lambda *args, **kwargs: None)


_install_import_stubs()

from autods.service.doctype.repair_order.repair_order import RepairOrder
from autods.service.repair_order_invoice import build_invoice_groups


class _Row:
	def __init__(self, **values):
		self.__dict__.update(values)


class TestRepairAmountsComeFromCharges(unittest.TestCase):
	def _order(self):
		customer = _Row(
			service_item_type="Service", item="LABOR", qty=2, rate=50, amount=0, bill_type="Customer"
		)
		insurance = _Row(
			service_item_type="Spareparts", item="PART", qty=1, rate=40, amount=0, bill_type="Insurance"
		)
		warranty = _Row(
			service_item_type="Overhead", item="SHOP", qty=3, rate=20, amount=0, bill_type="Warranty"
		)
		legacy_customer = _Row(qty=9, rate=100, amount=1)
		legacy_insurance = _Row(qty=8, rate=100, amount=2)
		doc = RepairOrder.__new__(RepairOrder)
		doc.charges = [customer, insurance, warranty]
		doc.table_wlxj = [legacy_customer]
		doc.insurance_bills = [legacy_insurance]
		doc.sales_taxes_and_charges = []
		doc.customer = "CUST-1"
		doc.insurance_company = "INS-1"
		doc.warranty = "WAR-1"
		doc.insurance_participation_fee = 0
		doc.insurance_depreciation_fee = 0
		doc.insurance_other_fees_customer = 0
		return doc, customer, insurance, warranty, legacy_customer, legacy_insurance

	def test_header_and_invoice_use_charges_and_keep_legacy_tables(self):
		doc, customer, insurance, warranty, legacy_customer, legacy_insurance = self._order()

		RepairOrder.calculate_child_table_amounts(doc)
		RepairOrder.calculate_totals(doc)
		RepairOrder.calculate_insurance_rollups(doc)
		RepairOrder.calculate_sales_taxes(doc)
		RepairOrder.calculate_bill_to_summaries(doc)

		self.assertEqual(customer.amount, 100)
		self.assertEqual(insurance.amount, 40)
		self.assertEqual(warranty.amount, 60)
		self.assertEqual(doc.total_net_customer, 100)
		self.assertEqual(doc.total_net_insurance, 40)
		self.assertEqual(doc.total_net_warranty, 60)
		self.assertEqual(doc.net_total, 200)
		self.assertEqual(doc.grand_total, 200)
		self.assertEqual(doc.summary_customer_net, 100)
		self.assertEqual(doc.summary_insurance_net, 40)
		self.assertEqual(doc.summary_warranty_net, 60)
		self.assertEqual(doc.summary_customer_grand, 100)
		self.assertEqual(doc.summary_insurance_grand, 40)
		self.assertEqual(doc.summary_warranty_grand, 60)

		self.assertEqual(len(doc.table_wlxj), 1)
		self.assertEqual(len(doc.insurance_bills), 1)
		self.assertEqual(legacy_customer.amount, 1)
		self.assertEqual(legacy_insurance.amount, 2)

		groups = build_invoice_groups(doc, doc.charges)
		by_type = {group["bill_type"]: group["charge_net"] for group in groups}
		self.assertEqual(by_type["Customer"], 100)
		self.assertEqual(by_type["Insurance"], 40)
		self.assertEqual(by_type["Warranty"], 60)
