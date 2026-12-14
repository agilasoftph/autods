# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Cost Ledger company for ADR-067.

This module does not import Frappe. It does not read a user default, and it
does not treat a blank ownership as Dealership. It does not post a second ledger.
"""

from autods.vehicle_sales.vehicle_unit_ownership_rules import DEALERSHIP

SUBMITTED_REFERENCE_TYPES = (
	"Vehicle Receiving",
	"Vehicle Delivery Note",
	"Job Card",
	"Stock Entry",
	"Purchase Invoice",
	"Sales Invoice",
)


class CostLedgerCompanyError(Exception):
	"""This cost row has no usable company."""


def resolve_cost_ledger_company(
	company,
	reference_company,
	reference_submitted,
	ownership,
	unit_company,
):
	"""Return the company to store, or raise CostLedgerCompanyError.

	A submitted reference document supplies its company. A Dealership unit
	supplies its company only when that company is already stored. A blank
	ownership is not a source and is not a conflict.
	"""
	explicit = (company or "").strip()
	reference = (reference_company or "").strip() if reference_submitted else ""
	ownership = (ownership or "").strip()
	stored_unit_company = (unit_company or "").strip()
	owning = stored_unit_company if ownership == DEALERSHIP and stored_unit_company else ""
	if reference and owning and reference != owning:
		raise CostLedgerCompanyError(f"Company {reference} conflicts with the vehicle's company {owning}.")
	resolved = explicit or reference or owning
	if not resolved:
		raise CostLedgerCompanyError("Company is required.")
	if owning and resolved != owning:
		raise CostLedgerCompanyError(f"Company {resolved} conflicts with the vehicle's company {owning}.")
	if reference and resolved != reference:
		raise CostLedgerCompanyError(
			f"Company {resolved} conflicts with the reference document's company {reference}."
		)
	return resolved
