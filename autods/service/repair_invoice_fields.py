# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Sales Invoice link back to the Repair Order that created it.

This module does not import Frappe. The fieldname is the one the invoice
mapper and the accounting dimension already use. There is no second link.
"""

REPAIR_INVOICE_FIELDS = {
	"Sales Invoice": [
		{
			"fieldname": "repair_order",
			"label": "Repair Order",
			"fieldtype": "Link",
			"options": "Repair Order",
			"insert_after": "customer",
			"read_only": 1,
			"no_copy": 1,
			"in_standard_filter": 1,
		}
	]
}


def repair_order_fieldnames():
	"""Fieldnames this app adds on Sales Invoice for the Repair Order link."""
	names = []
	for row in REPAIR_INVOICE_FIELDS["Sales Invoice"]:
		names.append(row["fieldname"])
	return tuple(names)
