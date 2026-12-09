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


# Vehicle profit. Invoice amount is Sales Invoice.grand_total. COGS is the stored
# Vehicle Cost Ledger.amount on submitted rows whose cost_type is COGS. The
# delivery controller writes that amount as a positive number. Profit subtracts
# the stored amount. Journal Entry is not a source.
VEHICLE_PROFIT_INVOICE_SUM = (
	"select si.vehicle_unit, si.company, "
	"sum(si.grand_total) as invoice_total, "
	"substring_index("
	"group_concat(si.name order by si.posting_date desc, si.name desc separator ','), "
	"',', 1) as sales_invoice "
	"from `tabSales Invoice` si "
	"where si.docstatus = 1 "
	"and ifnull(si.custom_vehicle_sales, 0) = 1 "
	"and ifnull(si.vehicle_unit, '') != '' "
	"group by si.vehicle_unit, si.company"
)

VEHICLE_PROFIT_COGS_SUM = (
	"select vcl.vehicle_unit, vcl.company, "
	"sum(vcl.amount) as cogs_amount, "
	"substring_index("
	"group_concat(vcl.name order by vcl.posting_date desc, vcl.name desc separator ','), "
	"',', 1) as vehicle_cost_ledger "
	"from `tabVehicle Cost Ledger` vcl "
	"where vcl.docstatus = 1 "
	"and vcl.cost_type = 'COGS' "
	"group by vcl.vehicle_unit, vcl.company"
)

DELIVERY_COMPANY = "coalesce(vdn.company, dn.company)"


def vehicle_gross_profit(invoice_total, cogs_amount) -> float:
	"""Invoice grand total minus the stored COGS cost-ledger amount."""
	return round(float(invoice_total or 0) - float(cogs_amount or 0), 2)


def vehicle_profit_query(filters=None):
	"""One row per delivered unit. Date filters use the delivery posting date.

	Invoice and COGS sums are the submitted rows for that unit and the delivery
	company. They are not sliced by their own posting dates.
	"""
	filters = filters or {}
	conditions = [SOLD_WITH_DELIVERY]
	values = {}
	if filters.get("company"):
		conditions.append(f"{DELIVERY_COMPANY} = %(company)s")
		values["company"] = filters["company"]
	if filters.get("from_date"):
		conditions.append(f"{DELIVERY_DATE} >= %(from_date)s")
		values["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		conditions.append(f"{DELIVERY_DATE} <= %(to_date)s")
		values["to_date"] = filters["to_date"]
	where = " and ".join(conditions)
	query = f"""
		select
			v.name,
			v.code,
			{DELIVERY_COMPANY} as company,
			{DELIVERY_DATE} as delivery_date,
			v.vehicle_delivery_note,
			inv.sales_invoice,
			ifnull(inv.invoice_total, 0) as invoice_total,
			cogs.vehicle_cost_ledger,
			ifnull(cogs.cogs_amount, 0) as cogs_amount,
			round(ifnull(inv.invoice_total, 0) - ifnull(cogs.cogs_amount, 0), 2) as gross_profit
		{SOLD_UNIT_FROM}
		left join ({VEHICLE_PROFIT_INVOICE_SUM}) inv
			on inv.vehicle_unit = v.name and inv.company = {DELIVERY_COMPANY}
		left join ({VEHICLE_PROFIT_COGS_SUM}) cogs
			on cogs.vehicle_unit = v.name and cogs.company = {DELIVERY_COMPANY}
		where {where}
		order by delivery_date desc, v.name
	"""
	return query, values


def billing_status_for_amounts(billed_total, grand_total) -> str:
	"""Map invoiced and order totals to Vehicle Sales Order billing_status."""
	billed = float(billed_total or 0)
	grand = float(grand_total or 0)
	if billed <= 0:
		return "Not Billed"
	if billed >= grand:
		return "Fully Billed"
	return "Partly Billed"
