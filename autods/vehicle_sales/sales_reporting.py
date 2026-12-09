# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Shared vehicle-sales reporting rules.

This module does not import Frappe so the billing and delivery rules can be
unit-tested without a site. Script Reports and Vehicle Sales Order use it.
"""

# Submitted Sales Invoices linked on the header. Sales Invoice Item.sales_order
# is an ERPNext Sales Order link and is not a Vehicle Sales Order.
SALES_INVOICE_FOR_VSO = (
	"select coalesce(sum(grand_total), 0) as total "
	"from `tabSales Invoice` "
	"where docstatus = 1 and vehicle_sales_order = %(name)s"
)

# Current deliveries are Vehicle Delivery Notes. delivery_note is the legacy
# ERPNext Delivery Note link kept hidden on Vehicle Unit.
SOLD_UNIT_FROM = (
	"from `tabVehicle Unit` v "
	"left join `tabVehicle Delivery Note` vdn "
	"on vdn.name = v.vehicle_delivery_note and vdn.docstatus = 1 "
	"left join `tabDelivery Note` dn "
	"on dn.name = v.delivery_note and dn.docstatus = 1"
)

DELIVERY_DATE = "coalesce(vdn.posting_date, dn.posting_date)"
SOLD_WITH_DELIVERY = "v.status = 'Sold' and (vdn.name is not null or dn.name is not null)"


def billing_status_for_amounts(billed_total, grand_total) -> str:
	"""Map invoiced and order totals to Vehicle Sales Order billing_status."""
	billed = float(billed_total or 0)
	grand = float(grand_total or 0)
	if billed <= 0:
		return "Not Billed"
	if billed >= grand:
		return "Fully Billed"
	return "Partly Billed"
