# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import frappe
from frappe import _

from autods.vehicle_sales.sales_reporting import DELIVERY_DATE, SOLD_UNIT_FROM, SOLD_WITH_DELIVERY


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	return [
		{"fieldname": "period", "label": _("Period"), "fieldtype": "Data", "width": 120},
		{"fieldname": "units_sold", "label": _("Units Sold"), "fieldtype": "Int", "width": 100},
		{"fieldname": "total_cost", "label": _("Total Unit Cost"), "fieldtype": "Currency", "width": 130},
	]


def get_data(filters):
	filters = filters or {}
	conditions = [SOLD_WITH_DELIVERY]
	values = {}
	if filters.get("from_date"):
		conditions.append(f"{DELIVERY_DATE} >= %(from_date)s")
		values["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		conditions.append(f"{DELIVERY_DATE} <= %(to_date)s")
		values["to_date"] = filters["to_date"]
	where = " and ".join(conditions)
	query = (
		f"select date_format({DELIVERY_DATE}, '%%Y-%%m') as period, count(*) as units_sold, "
		"sum(ifnull(v.total_unit_cost, v.current_cost)) as total_cost "
		f"{SOLD_UNIT_FROM} "
		f"where {where} group by period order by period desc"
	)
	return frappe.db.sql(query, values, as_dict=1)
