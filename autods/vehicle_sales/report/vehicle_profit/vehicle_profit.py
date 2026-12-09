# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""One row per delivered unit: invoice grand total minus COGS cost-ledger amount."""

import frappe
from frappe import _

from autods.vehicle_sales.sales_reporting import vehicle_profit_query


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	return [
		{
			"fieldname": "name",
			"label": _("Vehicle Unit"),
			"fieldtype": "Link",
			"options": "Vehicle Unit",
			"width": 140,
		},
		{"fieldname": "code", "label": _("Serial / VIN"), "fieldtype": "Data", "width": 140},
		{
			"fieldname": "company",
			"label": _("Company"),
			"fieldtype": "Link",
			"options": "Company",
			"width": 140,
		},
		{"fieldname": "delivery_date", "label": _("Delivery Date"), "fieldtype": "Date", "width": 110},
		{
			"fieldname": "vehicle_delivery_note",
			"label": _("Vehicle Delivery Note"),
			"fieldtype": "Link",
			"options": "Vehicle Delivery Note",
			"width": 160,
		},
		{
			"fieldname": "sales_invoice",
			"label": _("Sales Invoice"),
			"fieldtype": "Link",
			"options": "Sales Invoice",
			"width": 140,
		},
		{
			"fieldname": "invoice_total",
			"label": _("Invoice Total"),
			"fieldtype": "Currency",
			"width": 120,
		},
		{
			"fieldname": "vehicle_cost_ledger",
			"label": _("COGS Cost Ledger"),
			"fieldtype": "Link",
			"options": "Vehicle Cost Ledger",
			"width": 150,
		},
		{"fieldname": "cogs_amount", "label": _("COGS"), "fieldtype": "Currency", "width": 120},
		{
			"fieldname": "gross_profit",
			"label": _("Gross Profit"),
			"fieldtype": "Currency",
			"width": 120,
		},
	]


def get_data(filters):
	query, values = vehicle_profit_query(filters)
	return frappe.db.sql(query, values, as_dict=1)
