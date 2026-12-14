# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order status follows the document, except a real Completed value.

This module does not import Frappe. Submit sets Submitted. Cancel sets
Cancelled. Completed stays Completed on submit and on an ordinary save.
Invoicing does not choose the status. The statements below change only the
known blank or Draft mismatch, and a cancelled document still marked Draft
or Submitted. They do not rewrite Completed.
"""

STATUSES = ("Draft", "Submitted", "Completed", "Cancelled")

SUBMITTED_STATUS_UPDATE = """
update `tabRepair Order`
set status = 'Submitted'
where docstatus = 1
	and ifnull(status, '') in ('', 'Draft')
""".strip()

CANCELLED_STATUS_UPDATE = """
update `tabRepair Order`
set status = 'Cancelled'
where docstatus = 2
	and ifnull(status, '') in ('', 'Draft', 'Submitted')
""".strip()

AMBIGUOUS_STATUS_NAMES = """
select name
from `tabRepair Order`
where (docstatus = 0 and ifnull(status, '') not in ('', 'Draft', 'Completed'))
	or (docstatus = 1 and ifnull(status, '') not in ('', 'Draft', 'Submitted', 'Completed'))
	or (docstatus = 2 and ifnull(status, '') not in ('', 'Draft', 'Submitted', 'Cancelled'))
""".strip()


class RepairOrderStatusError(Exception):
	"""The Repair Order status cannot make this transition."""


def status_for_submit(current):
	"""Status written by before_submit. Completed is kept."""
	current = _clean(current) or "Draft"
	_require_known(current)
	if current == "Completed":
		return "Completed"
	if current == "Cancelled":
		raise RepairOrderStatusError("A cancelled Repair Order cannot be submitted.")
	return "Submitted"


def status_for_cancel():
	"""Status written by before_cancel."""
	return "Cancelled"


def status_for_validate(docstatus, current, previous_docstatus=0):
	"""Raise when the status does not match the document. Return the status to keep.

	The returned value is not a new lifecycle. Submit still runs validate while
	the status is Draft, and before_submit sets Submitted after that.
	"""
	current = _clean(current) or "Draft"
	_require_known(current)
	document = _as_docstatus(docstatus)
	previous = _as_docstatus(previous_docstatus)
	if document == 0:
		if current in ("Submitted", "Cancelled"):
			raise RepairOrderStatusError(
				"Save the Repair Order as Draft or Completed. "
				"Submitted and Cancelled follow submit and cancel."
			)
		return current
	if document == 1:
		if previous == 0:
			if current == "Cancelled":
				raise RepairOrderStatusError("A cancelled Repair Order cannot be submitted.")
			return current
		if current == "Draft":
			raise RepairOrderStatusError("A submitted Repair Order cannot return to Draft.")
		if current == "Cancelled":
			raise RepairOrderStatusError("Cancel the Repair Order to set status to Cancelled.")
		return current
	return "Cancelled"


def _require_known(current):
	if current not in STATUSES:
		raise RepairOrderStatusError("Status must be Draft, Submitted, Completed, or Cancelled.")


def _clean(current):
	if current is None:
		return ""
	if not isinstance(current, str):
		raise RepairOrderStatusError("Status must be Draft, Submitted, Completed, or Cancelled.")
	return current.strip()


def _as_docstatus(value):
	if value is None or value == "":
		return 0
	try:
		number = int(value)
	except (TypeError, ValueError):
		raise RepairOrderStatusError("Repair Order document status is not valid.") from None
	if number not in (0, 1, 2):
		raise RepairOrderStatusError("Repair Order document status is not valid.")
	return number
