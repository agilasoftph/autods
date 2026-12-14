# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Create the service Role records this app already names.

DocType permissions, report roles, and the estimate approval check name
Service Manager and Service User. Frappe and ERPNext do not ship those
records. Insert each one when it is missing. Leave an existing record as
the site saved it. Do not assign either role to a user, and do not add a
permission row.

Also create the Sales Invoice Repair Order link when that custom field is
missing. An existing field with the same fieldname is left as the site saved it.
"""

import frappe

# Desk access and the other Role fields stay on the DocType defaults.
SERVICE_ROLE_NAMES = ("Service Manager", "Service User")


def ensure_service_roles():
	"""Insert each missing service role on install and on migrate."""
	for role_name in SERVICE_ROLE_NAMES:
		if frappe.db.exists("Role", role_name):
			continue
		frappe.get_doc({"doctype": "Role", "role_name": role_name}).insert()


def install_repair_invoice_fields():
	"""Create the Sales Invoice Repair Order link when it is missing.

	``create_custom_fields`` with ``update=False`` does not change a custom
	field the site already has for this fieldname, including one created as
	an accounting dimension.
	"""
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	from autods.service.repair_invoice_fields import REPAIR_INVOICE_FIELDS

	create_custom_fields(REPAIR_INVOICE_FIELDS, ignore_validate=True, update=False)
