# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read check for vehicle-sales mappers, before the source document is loaded.

Frappe ``get_mapped_doc`` loads the source and then calls ``check_permission``.
A caller who cannot read that DocType, and who has no share of this name, must
fail before that load.
"""

import frappe
from frappe import _
from frappe.permissions import get_role_permissions


def require_source_read(doctype, name):
	"""Raise PermissionError before the mapper reads ``doctype`` ``name``."""
	if not doctype or not name:
		frappe.throw(_("Source document is required"))

	user = frappe.session.user
	if user == "Administrator":
		return

	if get_role_permissions(doctype, user=user).get("read"):
		return

	shared = []
	share_api = getattr(frappe, "share", None)
	if share_api is not None:
		shared = (
			share_api.get_shared(
				doctype,
				user,
				rights=["read"],
				filters=[["share_name", "=", name]],
				limit=1,
			)
			or []
		)
	if shared:
		return

	frappe.throw(
		_("Not permitted to read {0} {1}").format(doctype, name),
		frappe.PermissionError,
	)
