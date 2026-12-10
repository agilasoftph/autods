# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import unittest

from autods.vehicle_sales.purchase_invoice_inventory import (
	apply_inventory_guard,
	debit_account,
	matching_receivings,
)


class _Line:
	def __init__(self, **kwargs):
		self.__dict__.update(kwargs)

	def get(self, key, default=None):
		return getattr(self, key, default)


class _Doc:
	def __init__(self, **kwargs):
		self.__dict__.update(kwargs)

	def get(self, key, default=None):
		return getattr(self, key, default)


def _receiving(**kwargs):
	row = {
		"item": "VIOS",
		"company": "Agila",
		"supplier": "Toyota",
		"purchase_order": "PO-1",
		"vehicle_unit": "VU-1",
		"chassis_number": "VIN-1",
		"vehicle_inventory_account": "Vehicle Inventory - A",
		"stock_received_but_not_billed": "Stock Received But Not Billed - A",
		"journal_owns_debit": True,
	}
	row.update(kwargs)
	return row


class TestPurchaseInvoiceInventoryDebit(unittest.TestCase):
	def test_received_unit_bills_stock_received_but_not_billed(self):
		vehicle = _Line(
			item_code="VIOS",
			expense_account="Vehicle Inventory - A",
			purchase_order="PO-1",
		)
		part = _Line(
			item_code="FILTER",
			expense_account="Parts Expense - A",
			purchase_order="PO-1",
		)
		doc = _Doc(company="Agila", supplier="Toyota", items=[vehicle, part])
		blocked = apply_inventory_guard(doc, [_receiving()], {"VIOS"})
		self.assertIsNone(blocked)
		self.assertEqual(vehicle.expense_account, "Stock Received But Not Billed - A")
		self.assertEqual(part.expense_account, "Parts Expense - A")

	def test_other_expense_account_stays(self):
		matched = matching_receivings(
			[_receiving()],
			item_code="VIOS",
			company="Agila",
			purchase_order="PO-1",
			supplier="Toyota",
		)
		self.assertEqual(
			debit_account("Freight Clearing - A", matched),
			"Freight Clearing - A",
		)

	def test_invoice_before_the_receiving_journal_keeps_its_account(self):
		matched = matching_receivings(
			[_receiving(journal_owns_debit=False)],
			item_code="VIOS",
			company="Agila",
			purchase_order="PO-1",
			supplier="Toyota",
		)
		self.assertEqual(matched, [])
		self.assertEqual(
			debit_account("Vehicle Inventory - A", matched),
			"Vehicle Inventory - A",
		)

	def test_missing_clearing_account_blocks_the_inventory_debit(self):
		vehicle = _Line(
			item_code="VIOS",
			expense_account="Vehicle Inventory - A",
			purchase_order="PO-1",
		)
		doc = _Doc(company="Agila", supplier="Toyota", items=[vehicle])
		blocked = apply_inventory_guard(
			doc,
			[_receiving(stock_received_but_not_billed=None)],
			{"VIOS"},
		)
		self.assertEqual(blocked, "VIOS")
		self.assertEqual(vehicle.expense_account, "Vehicle Inventory - A")

	def test_company_clearing_account_is_used_when_the_receiving_has_none(self):
		account = debit_account(
			"Vehicle Inventory - A",
			[_receiving(stock_received_but_not_billed=None)],
			company_clearing="Stock Received But Not Billed - A",
		)
		self.assertEqual(account, "Stock Received But Not Billed - A")

	def test_same_supplier_still_clears_when_the_purchase_order_differs(self):
		matched = matching_receivings(
			[_receiving()],
			item_code="VIOS",
			company="Agila",
			purchase_order="PO-OTHER",
			supplier="Toyota",
		)
		self.assertEqual(
			debit_account("Vehicle Inventory - A", matched),
			"Stock Received But Not Billed - A",
		)

	def test_other_supplier_is_not_this_unit(self):
		matched = matching_receivings(
			[_receiving()],
			item_code="VIOS",
			company="Agila",
			purchase_order="PO-OTHER",
			supplier="Other",
		)
		self.assertEqual(matched, [])

	def test_other_chassis_is_not_this_unit(self):
		matched = matching_receivings(
			[_receiving()],
			item_code="VIOS",
			company="Agila",
			purchase_order="PO-1",
			supplier="Toyota",
			serial_no="VIN-OTHER",
		)
		self.assertEqual(matched, [])

	def test_supplier_bill_without_a_purchase_order_clears_the_received_unit(self):
		vehicle = _Line(item_code="VIOS", expense_account="Vehicle Inventory - A")
		doc = _Doc(company="Agila", supplier="Toyota", items=[vehicle])
		blocked = apply_inventory_guard(doc, [_receiving()], {"VIOS"})
		self.assertIsNone(blocked)
		self.assertEqual(vehicle.expense_account, "Stock Received But Not Billed - A")

	def test_chassis_selects_that_units_clearing_account(self):
		rows = [
			_receiving(),
			_receiving(
				vehicle_unit="VU-2",
				chassis_number="VIN-2",
				stock_received_but_not_billed="Stock Received But Not Billed - B",
			),
		]
		matched = matching_receivings(
			rows,
			item_code="VIOS",
			company="Agila",
			purchase_order="PO-1",
			supplier="Toyota",
			serial_no="VIN-2",
		)
		self.assertEqual(
			debit_account("Vehicle Inventory - A", matched),
			"Stock Received But Not Billed - B",
		)

	def test_company_inventory_account_clears_when_the_line_uses_it(self):
		account = debit_account(
			"Vehicle Inventory - A",
			[_receiving(vehicle_inventory_account="Old Inventory - A")],
			company_inventory="Vehicle Inventory - A",
			company_clearing="Stock Received But Not Billed - A",
		)
		self.assertEqual(account, "Stock Received But Not Billed - A")
