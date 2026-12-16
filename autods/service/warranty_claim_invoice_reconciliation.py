# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read-only warranty claim and Sales Invoice link comparison for ADR-086.

This module does not import Frappe. It does not post a ledger or an invoice,
and it does not change a submitted document. The claim stores no amount.
A blank invoice link is not filled from the claim. A blank company is not
filled from the invoice.
"""

from typing import NamedTuple


class WarrantyClaimInvoiceComparison(NamedTuple):
	compared: bool
	mismatch: bool
	mismatches: tuple

	def as_dict(self):
		return {
			"compared": self.compared,
			"mismatch": self.mismatch,
			"mismatches": list(self.mismatches),
		}


def reconcile_warranty_claim_invoice(claim, repair_order, invoice):
	"""Compare one submitted claim's stored links with its Sales Invoice.

	A claim with no Sales Invoice is not compared. The result describes a
	disagreement. It does not rewrite any record.
	"""
	claim = claim or {}
	repair_order = repair_order or {}
	if int(claim.get("docstatus") or 0) != 1:
		return _skipped()
	invoice_name = _text(claim.get("sales_invoice"))
	if not invoice_name:
		return _skipped()

	messages = []
	if not invoice or not invoice.get("found"):
		messages.append(f"Sales Invoice {invoice_name} was not found.")
		return _done(messages)

	if int(invoice.get("docstatus") or 0) == 2:
		messages.append(f"Sales Invoice {invoice_name} is cancelled.")

	_links(
		invoice_name,
		_text(claim.get("vehicle_unit")),
		_text(invoice.get("vehicle_unit")),
		"Vehicle Unit",
		messages,
	)
	_links(
		invoice_name,
		_text(claim.get("repair_order")),
		_text(invoice.get("repair_order")),
		"Repair Order",
		messages,
	)
	_company(invoice_name, _text(repair_order.get("company")), _text(invoice.get("company")), messages)
	return _done(messages)


def _skipped():
	return WarrantyClaimInvoiceComparison(False, False, ())


def _done(messages):
	mismatches = tuple(sorted(set(messages)))
	return WarrantyClaimInvoiceComparison(True, bool(mismatches), mismatches)


def _links(invoice_name, claim_value, invoice_value, label, messages):
	if not invoice_value or not claim_value or invoice_value == claim_value:
		return
	messages.append(f"Sales Invoice {invoice_name} names {label} {invoice_value}, not {claim_value}.")


def _company(invoice_name, repair_company, invoice_company, messages):
	if not repair_company or repair_company == invoice_company:
		return
	owner = invoice_company or "a blank company"
	messages.append(f"Sales Invoice {invoice_name} belongs to {owner}, not {repair_company}.")


def _text(value):
	return str(value or "").strip()
