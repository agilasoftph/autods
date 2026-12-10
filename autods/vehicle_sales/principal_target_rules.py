# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal Target rules for ADR-041 and ADR-042.

This module does not import Frappe. The DocType controller loads the documents
and passes the values in. The target quantity is a count. Incentive and
holdback stay off this record. Any money stays on the Sales Invoice.
"""

DRAFT = "Draft"
SUBMITTED = "Submitted"


class PrincipalTargetError(Exception):
	"""A Principal Target cannot be saved as given."""


def evaluate_principal_target(
	*,
	vehicle_make,
	make_found,
	quantity,
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	status,
	docstatus,
	submitting,
):
	"""Return the status to store. Raise PrincipalTargetError when the record cannot be saved."""
	make = _clean(vehicle_make)
	if not make:
		raise PrincipalTargetError("Vehicle Make is required.")
	if not make_found:
		raise PrincipalTargetError("Vehicle Make was not found.")
	_check_quantity(quantity)
	invoice = _clean(sales_invoice)
	if invoice:
		if not invoice_found:
			raise PrincipalTargetError("Sales Invoice was not found.")
		if invoice_docstatus == 2:
			raise PrincipalTargetError("Sales Invoice is cancelled.")
	return _status(status, docstatus, submitting)


def _check_quantity(value):
	if value is None or value == "":
		return
	if isinstance(value, bool) or not isinstance(value, int) or value < 0:
		raise PrincipalTargetError("Quantity must be a whole number of zero or more.")


def _clean(value):
	return (value or "").strip()


def _status(status, docstatus, submitting):
	if submitting or docstatus == 1:
		return SUBMITTED
	if docstatus == 2:
		return DRAFT
	if _clean(status) in ("", DRAFT):
		return DRAFT
	raise PrincipalTargetError("A draft Principal Target stays Draft until it is submitted.")
