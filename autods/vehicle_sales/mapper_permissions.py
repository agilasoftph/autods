# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read check for vehicle-sales mappers, before the source document is loaded.

Frappe ``get_mapped_doc`` loads the source and then calls ``check_permission``.
On version-16, ``get_role_permissions`` sets ``read`` to 1 for the list when the
only right is if_owner. That bit must not load the source. A DocShare read is
``frappe.share.get_shared`` after ``import frappe.share``; it is not an
attribute of the ``frappe`` package until that import.
"""

import frappe
from frappe import _
from frappe.permissions import get_role_permissions
from frappe.share import get_shared


def require_source_read(doctype, name):
	"""Raise PermissionError before the mapper reads ``doctype`` ``name``."""
	if not doctype or not name:
		frappe.throw(_("Source document is required"))

	user = frappe.session.user
	if user == "Administrator":
		return

	if _role_can_read_without_loading(doctype, name, user):
		return

	if get_shared(
		doctype,
		user,
		rights=["read"],
		filters=[["share_name", "=", name]],
		limit=1,
	):
		return

	frappe.throw(
		_("Not permitted to read {0} {1}").format(doctype, name),
		frappe.PermissionError,
	)


def _role_can_read_without_loading(doctype, name, user):
	"""Role read of this name that does not load the source document.

	When ``read`` is present under ``if_owner``, version-16 still reports
	list-level ``read`` as 1. Compare the owner column only in that case.
	"""
	perms = get_role_permissions(doctype, user=user) or {}
	if_owner = perms.get("if_owner") or {}
	if "read" in if_owner:
		owner = frappe.db.get_value(doctype, name, "owner")
		return bool(owner) and str(owner).lower() == str(user).lower()
	return bool(perms.get("read"))
