# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import unittest

from autods.vehicle_sales.sales_reporting import (
	DELIVERY_DATE,
	SALES_INVOICE_FOR_VSO,
	SOLD_UNIT_FROM,
	SOLD_WITH_DELIVERY,
	billing_status_for_amounts,
	vehicle_gross_profit,
	vehicle_profit_query,
)


class TestSalesReporting(unittest.TestCase):
	def test_billing_status_thresholds(self):
		self.assertEqual(billing_status_for_amounts(0, 1000), "Not Billed")
		self.assertEqual(billing_status_for_amounts(None, 1000), "Not Billed")
		self.assertEqual(billing_status_for_amounts(400, 1000), "Partly Billed")
		self.assertEqual(billing_status_for_amounts(1000, 1000), "Fully Billed")
		self.assertEqual(billing_status_for_amounts(1000.01, 1000), "Fully Billed")

	def test_zero_grand_total_is_fully_billed_once_any_invoice_exists(self):
		self.assertEqual(billing_status_for_amounts(1, 0), "Fully Billed")

	def test_invoice_query_uses_the_vehicle_sales_order_header_only(self):
		self.assertIn("vehicle_sales_order = %(name)s", SALES_INVOICE_FOR_VSO)
		self.assertNotIn("tabSales Invoice Item", SALES_INVOICE_FOR_VSO)
		self.assertNotIn("sii.sales_order", SALES_INVOICE_FOR_VSO)

	def test_sold_unit_query_prefers_vehicle_delivery_note_and_keeps_legacy(self):
		self.assertIn("tabVehicle Delivery Note", SOLD_UNIT_FROM)
		self.assertIn("v.vehicle_delivery_note", SOLD_UNIT_FROM)
		self.assertIn("tabDelivery Note", SOLD_UNIT_FROM)
		self.assertIn("v.delivery_note", SOLD_UNIT_FROM)
		self.assertIn("vdn.posting_date", DELIVERY_DATE)
		self.assertIn("dn.posting_date", DELIVERY_DATE)
		self.assertIn("v.status = 'Sold'", SOLD_WITH_DELIVERY)
		self.assertIn("vdn.name is not null or dn.name is not null", SOLD_WITH_DELIVERY)

	def test_vehicle_profit_subtracts_stored_cogs_amount_from_invoice_total(self):
		self.assertEqual(vehicle_gross_profit(1000, 400), 600)
		self.assertEqual(vehicle_gross_profit(1000, 0), 1000)
		self.assertEqual(vehicle_gross_profit(None, None), 0)
		self.assertEqual(vehicle_gross_profit(800, -50), 850)

	def test_vehicle_profit_query_uses_invoice_grand_total_and_cogs_ledger_rows(self):
		query, values = vehicle_profit_query(
			{"company": "Co", "from_date": "2026-01-01", "to_date": "2026-01-31"}
		)
		self.assertIn("sum(si.grand_total)", query)
		self.assertIn("si.custom_vehicle_sales", query)
		self.assertIn("si.docstatus = 1", query)
		self.assertIn("group by si.vehicle_unit, si.company", query)
		self.assertIn("sum(vcl.amount)", query)
		self.assertIn("vcl.cost_type = 'COGS'", query)
		self.assertIn("vcl.docstatus = 1", query)
		self.assertIn("group by vcl.vehicle_unit, vcl.company", query)
		self.assertIn("ifnull(inv.invoice_total, 0) - ifnull(cogs.cogs_amount, 0)", query)
		self.assertIn(SOLD_WITH_DELIVERY, query)
		self.assertIn(f"{DELIVERY_DATE} >= %(from_date)s", query)
		self.assertIn(f"{DELIVERY_DATE} <= %(to_date)s", query)
		self.assertIn("coalesce(vdn.company, dn.company) = %(company)s", query)
		self.assertNotIn("si.posting_date >=", query)
		self.assertNotIn("vcl.posting_date >=", query)
		self.assertNotIn("tabGL Entry", query)
		self.assertNotIn("tabJournal Entry", query)
		self.assertNotIn("journal_entry", query)
		self.assertEqual(values["company"], "Co")
		self.assertEqual(values["from_date"], "2026-01-01")
		self.assertEqual(values["to_date"], "2026-01-31")

	def test_vehicle_profit_query_omits_company_when_the_filter_is_empty(self):
		query, values = vehicle_profit_query({})
		self.assertNotIn("%(company)s", query)
		self.assertNotIn("company", values)
		self.assertIn("inv.vehicle_unit = v.name", query)
		self.assertIn("cogs.vehicle_unit = v.name", query)
