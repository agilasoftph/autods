# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import unittest

from autods.vehicle_sales.sales_reporting import (
	DELIVERY_DATE,
	SALES_INVOICE_FOR_VSO,
	SOLD_UNIT_FROM,
	SOLD_WITH_DELIVERY,
	billing_status_for_amounts,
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
