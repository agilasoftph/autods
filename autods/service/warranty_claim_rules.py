# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Warranty Claim rules for ADR-031.

This module does not import Frappe. The DocType controller loads the documents
and passes the values in.
"""

DRAFT = "Draft"
SUBMITTED = "Submitted"
SOLD = "Sold"


class WarrantyClaimError(Exception):
	"""A Warranty Claim cannot be saved as given."""


def evaluate_warranty_claim(
	*,
	vehicle_unit,
	vehicle_found,
	vehicle_status,
	repair_order,
	repair_found,
	repair_vehicle_unit,
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	invoice_vehicle_unit,
	invoice_repair_order,
	status,
	docstatus,
	submitting,
):
	"""Return the status to store. Raise WarrantyClaimError when the claim cannot be saved."""
	vehicle_unit = _required(vehicle_unit, "Vehicle Unit")
	repair_order = _required(repair_order, "Repair Order")
	if not vehicle_found:
		raise WarrantyClaimError("Vehicle Unit was not found.")
	if (vehicle_status or "").strip() != SOLD:
		raise WarrantyClaimError("Vehicle Unit must be Sold.")
	if not repair_found:
		raise WarrantyClaimError("Repair Order was not found.")
	if (repair_vehicle_unit or "").strip() != vehicle_unit:
		raise WarrantyClaimError("Repair Order must name the same Vehicle Unit.")
	_check_sales_invoice(
		sales_invoice,
		invoice_found,
		invoice_docstatus,
		invoice_vehicle_unit,
		invoice_repair_order,
		vehicle_unit,
		repair_order,
	)
	return _status(status, docstatus, submitting)


def _required(value, label):
	cleaned = (value or "").strip()
	if not cleaned:
		raise WarrantyClaimError(f"{label} is required.")
	return cleaned


def _check_sales_invoice(
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	invoice_vehicle_unit,
	invoice_repair_order,
	vehicle_unit,
	repair_order,
):
	if not (sales_invoice or "").strip():
		return
	if not invoice_found:
		raise WarrantyClaimError("Sales Invoice was not found.")
	if invoice_docstatus == 2:
		raise WarrantyClaimError("Sales Invoice is cancelled.")
	if (invoice_vehicle_unit or "").strip() and invoice_vehicle_unit.strip() != vehicle_unit:
		raise WarrantyClaimError("Sales Invoice must name the same Vehicle Unit.")
	if (invoice_repair_order or "").strip() and invoice_repair_order.strip() != repair_order:
		raise WarrantyClaimError("Sales Invoice must name the same Repair Order.")


def _status(status, docstatus, submitting):
	if submitting or docstatus == 1:
		return SUBMITTED
	if docstatus == 2:
		return DRAFT
	if (status or "").strip() in ("", DRAFT):
		return DRAFT
	raise WarrantyClaimError("A draft Warranty Claim stays Draft until it is submitted.")
