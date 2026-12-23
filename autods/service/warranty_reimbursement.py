# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Match a reimbursement Payment Entry to the warranty Sales Invoice on the claim.

This hook does not insert a ledger, a Sales Invoice, or a Payment Entry. It
does not write a Currency amount on the Warranty Claim. A blank invoice link
stays blank. A blank company is not filled.
"""

import frappe
from frappe import _

from autods.service.warranty_reimbursement_rules import (
	WarrantyReimbursementError,
	check_warranty_reimbursement_payment,
)


def check_warranty_reimbursement_payment_entry(doc, method=None):
	"""Reject a warranty Receive that does not match a claim Sales Invoice."""
	party = (doc.get("party") or "").strip()
	party_type = (doc.get("party_type") or "").strip()
	party_is_warranty = False
	if party_type == "Customer" and party and frappe.db.exists("Customer", party):
		party_is_warranty = bool(frappe.db.get_value("Customer", party, "custom_is_warranty"))
	try:
		check_warranty_reimbursement_payment(
			payment_entry=doc.get("name"),
			payment_type=doc.get("payment_type"),
			party_is_warranty=party_is_warranty,
			claim_invoices=_claim_invoices(party) if party_is_warranty else (),
			referenced_invoices=_referenced_invoices(doc),
		)
	except WarrantyReimbursementError as exc:
		frappe.throw(_(str(exc)))


def _claim_invoices(warranty_customer):
	rows = frappe.db.sql(
		"""
		select claim.sales_invoice
		from `tabWarranty Claim` claim
		inner join `tabSales Invoice` invoice on invoice.name = claim.sales_invoice
		where claim.docstatus < 2
			and ifnull(claim.sales_invoice, '') != ''
			and invoice.customer = %s
		""",
		warranty_customer,
	)
	return [row[0] for row in rows]


def _referenced_invoices(doc):
	names = []
	for row in doc.get("references") or ():
		if (row.get("reference_doctype") or "").strip() != "Sales Invoice":
			continue
		name = (row.get("reference_name") or "").strip()
		if name:
			names.append(name)
	return names
