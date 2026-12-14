# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Align Repair Order status with the document where the mismatch is known.

Submitted orders still marked blank or Draft become Submitted. Cancelled
orders still marked blank, Draft, or Submitted become Cancelled. Completed
stays Completed. Any other mismatch is reported and left unchanged. A second
run matches no rows for the updates.
"""

import frappe

from autods.service.repair_order_status_rules import (
	AMBIGUOUS_STATUS_NAMES,
	CANCELLED_STATUS_UPDATE,
	SUBMITTED_STATUS_UPDATE,
)


def execute():
	if not frappe.db.table_exists("Repair Order"):
		return
	if not frappe.db.has_column("Repair Order", "status"):
		return
	if not frappe.db.has_column("Repair Order", "docstatus"):
		return
	frappe.db.sql(SUBMITTED_STATUS_UPDATE)
	frappe.db.sql(CANCELLED_STATUS_UPDATE)
	rows = frappe.db.sql(AMBIGUOUS_STATUS_NAMES)
	if not rows:
		return
	frappe.log_error(
		"\n".join(row[0] for row in rows),
		"Repair Order status left unchanged",
	)
