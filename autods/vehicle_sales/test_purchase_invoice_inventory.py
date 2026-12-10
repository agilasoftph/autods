# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import unittest
from pathlib import Path

from autods.vehicle_sales.purchase_invoice_inventory import (
	apply_inventory_guard,
	debit_account,
	journal_debit_state,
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

	def test_journal_debit_state_maps_docstatus(self):
		self.assertEqual(journal_debit_state(1), "posted")
		self.assertEqual(journal_debit_state(0), "draft")
		self.assertEqual(journal_debit_state(2), "none")
		self.assertEqual(journal_debit_state(None), "none")

	def test_posted_inventory_account_with_clearing_redirects(self):
		vehicle = _Line(
			item_code="VIOS",
			expense_account="Vehicle Inventory - A",
			purchase_order="PO-1",
		)
		doc = _Doc(company="Agila", supplier="Toyota", items=[vehicle])
		blocked = apply_inventory_guard(
			doc,
			[_receiving(journal_debit_state="posted", journal_entry="JE-POSTED")],
			{"VIOS"},
		)
		self.assertIsNone(blocked)
		self.assertEqual(vehicle.expense_account, "Stock Received But Not Billed - A")

	def test_posted_inventory_account_without_clearing_blocks(self):
		vehicle = _Line(
			item_code="VIOS",
			expense_account="Vehicle Inventory - A",
			purchase_order="PO-1",
		)
		doc = _Doc(company="Agila", supplier="Toyota", items=[vehicle])
		blocked = apply_inventory_guard(
			doc,
			[
				_receiving(
					journal_debit_state="posted",
					journal_entry="JE-POSTED",
					stock_received_but_not_billed=None,
				)
			],
			{"VIOS"},
		)
		self.assertEqual(blocked, "VIOS")
		self.assertEqual(vehicle.expense_account, "Vehicle Inventory - A")

	def test_draft_on_the_receiving_inventory_account_holds(self):
		vehicle = _Line(
			item_code="VIOS",
			expense_account="Vehicle Inventory - A",
			purchase_order="PO-1",
		)
		doc = _Doc(company="Agila", supplier="Toyota", items=[vehicle])
		blocked = apply_inventory_guard(
			doc,
			[
				_receiving(
					journal_owns_debit=False,
					journal_debit_state="draft",
					journal_entry="JE-DRAFT",
				)
			],
			{"VIOS"},
		)
		self.assertEqual(blocked["item_code"], "VIOS")
		self.assertEqual(blocked["journal_entry"], "JE-DRAFT")
		self.assertEqual(vehicle.expense_account, "Vehicle Inventory - A")

	def test_draft_on_the_company_inventory_account_holds_when_clearing_is_present(self):
		vehicle = _Line(
			item_code="VIOS",
			expense_account="Vehicle Inventory - A",
			purchase_order="PO-1",
		)
		doc = _Doc(company="Agila", supplier="Toyota", items=[vehicle])
		blocked = apply_inventory_guard(
			doc,
			[
				_receiving(
					journal_owns_debit=False,
					journal_debit_state="draft",
					journal_entry="JE-DRAFT",
					vehicle_inventory_account="Old Inventory - A",
				)
			],
			{"VIOS"},
			company_inventory="Vehicle Inventory - A",
			company_clearing="Stock Received But Not Billed - A",
		)
		self.assertEqual(blocked["journal_entry"], "JE-DRAFT")
		self.assertEqual(vehicle.expense_account, "Vehicle Inventory - A")

	def test_draft_wins_over_a_posted_journal_on_the_same_line(self):
		vehicle = _Line(
			item_code="VIOS",
			expense_account="Vehicle Inventory - A",
			purchase_order="PO-1",
		)
		doc = _Doc(company="Agila", supplier="Toyota", items=[vehicle])
		blocked = apply_inventory_guard(
			doc,
			[
				_receiving(
					journal_owns_debit=True,
					journal_debit_state="posted",
					journal_entry="JE-POSTED",
				),
				_receiving(
					journal_owns_debit=False,
					journal_debit_state="draft",
					journal_entry="JE-DRAFT",
				),
			],
			{"VIOS"},
		)
		self.assertEqual(blocked["journal_entry"], "JE-DRAFT")
		self.assertNotEqual(blocked["journal_entry"], "JE-POSTED")
		self.assertEqual(vehicle.expense_account, "Vehicle Inventory - A")

	def test_draft_on_another_expense_account_does_not_hold(self):
		vehicle = _Line(
			item_code="VIOS",
			expense_account="Freight Clearing - A",
			purchase_order="PO-1",
		)
		doc = _Doc(company="Agila", supplier="Toyota", items=[vehicle])
		blocked = apply_inventory_guard(
			doc,
			[
				_receiving(
					journal_owns_debit=False,
					journal_debit_state="draft",
					journal_entry="JE-DRAFT",
				)
			],
			{"VIOS"},
		)
		self.assertIsNone(blocked)
		self.assertEqual(vehicle.expense_account, "Freight Clearing - A")

	def test_cancelled_and_missing_journals_do_not_hold(self):
		for journal_name in ("JE-CANCELLED", None):
			vehicle = _Line(
				item_code="VIOS",
				expense_account="Vehicle Inventory - A",
				purchase_order="PO-1",
			)
			doc = _Doc(company="Agila", supplier="Toyota", items=[vehicle])
			blocked = apply_inventory_guard(
				doc,
				[
					_receiving(
						journal_owns_debit=False,
						journal_debit_state="none",
						journal_entry=journal_name,
					)
				],
				{"VIOS"},
			)
			self.assertIsNone(blocked)
			self.assertEqual(vehicle.expense_account, "Vehicle Inventory - A")

	def test_source_does_not_treat_a_draft_as_posted_or_insert_a_general_ledger(self):
		source = (Path(__file__).resolve().parent / "purchase_invoice_inventory.py").read_text(
			encoding="utf-8"
		)
		self.assertNotIn("in (0, 1)", source)
		self.assertNotIn("GL Entry", source)
		self.assertIn("Submit it or cancel it, then bill again.", source)
		self.assertIn('journal_owns_debit": state == "posted"', source)
