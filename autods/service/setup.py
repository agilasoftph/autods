# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Create the service Role records this app already names.

DocType permissions, report roles, and the estimate approval check name
Service Manager and Service User. Frappe and ERPNext do not ship those
records. Insert each one when it is missing. Leave an existing record as
the site saved it. Do not assign either role to a user, and do not add a
permission row.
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
