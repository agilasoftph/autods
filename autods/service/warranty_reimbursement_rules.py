# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Warranty reimbursement Payment Entry match for ADR-158.

This module does not import Frappe. Money stays on the Sales Invoice and the
Payment Entry. The Warranty Claim stores no Currency amount. A blank invoice
link is not filled from the Payment Entry.
"""


class WarrantyReimbursementError(Exception):
	"""This Payment Entry does not match the warranty Sales Invoice on the claim."""


def check_warranty_reimbursement_payment(
	*,
	payment_entry,
	payment_type,
	party_is_warranty,
	claim_invoices,
	referenced_invoices,
):
	"""Raise WarrantyReimbursementError when a reimbursement does not match a claim invoice.

	Return None when the Payment Entry may continue. A Payment Entry that is
	not a warranty Receive is left alone. A warranty customer with no Sales
	Invoice already linked on a claim is left alone. A blank invoice link is
	not filled.
	"""
	if (payment_type or "").strip() != "Receive":
		return None
	if not party_is_warranty:
		return None
	invoices = _unique(claim_invoices)
	if not invoices:
		return None
	references = _unique(referenced_invoices)
	if not references:
		return None
	unmatched = [name for name in references if name not in invoices]
	if unmatched:
		claim_invoice = invoices[0]
		payment_name = (payment_entry or "").strip() or "Payment Entry"
		raise WarrantyReimbursementError(
			f"Payment Entry {payment_name} does not match Sales Invoice {claim_invoice} linked on the Warranty Claim."
		)
	return None


def _unique(values):
	seen = []
	for value in values or ():
		name = str(value or "").strip()
		if name and name not in seen:
			seen.append(name)
	return seen
