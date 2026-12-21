# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Unit ownership for ADR-062 and ADR-097.

This module does not import Frappe. The DocType controller checks that a
Company or a Customer exists and passes that in. A blank ownership stores no
company. Nothing in this module reads a user or site company. The insert
helper only chooses which Company value already on the document to keep.
"""

from typing import NamedTuple

DEALERSHIP = "Dealership"
CUSTOMER = "Customer"

AMBIGUOUS_OWNERSHIP_UPDATE = """
UPDATE `tabVehicle Unit`
SET `ownership_ambiguous` = 1
WHERE TRIM(COALESCE(`ownership`, '')) = ''
  AND COALESCE(`ownership_ambiguous`, 0) = 0
"""


class OwnershipError(Exception):
	"""A Vehicle Unit cannot be saved with this ownership."""


class OwnershipDecision(NamedTuple):
	ownership: str
	company: str
	customer: str
	ownership_ambiguous: int


def blank_ownership(value) -> bool:
	return not (value or "").strip()


def company_after_insert_default(ownership, company_before, company_after):
	"""Return the Company to keep after missing values have been filled.

	None means the caller omitted Company, which is the same as null. An empty
	string was sent on purpose and is not missing. Customer ownership does not
	keep a Company the caller left unset. Any other explicit value is restored
	so validation can still reject it. Any other ownership keeps a filled value
	only when the caller omitted Company.
	"""
	if company_before is not None:
		return company_before
	if (ownership or "").strip() == CUSTOMER:
		return ""
	return company_after


def resolve_vehicle_unit_ownership(ownership, company, company_exists, customer, customer_exists):
	"""Return the ownership to store. Raise OwnershipError when the row cannot be saved.

	A Customer already filled is kept for every ownership value. Company is stored
	only for Dealership.
	"""
	ownership = (ownership or "").strip()
	company = (company or "").strip()
	customer = (customer or "").strip()
	if ownership == DEALERSHIP:
		return _dealership(company, company_exists, customer)
	if ownership == CUSTOMER:
		return _customer_owned(company, customer, customer_exists)
	if ownership == "":
		return _blank(company, customer)
	raise OwnershipError("Ownership must be Dealership or Customer.")


def _dealership(company, company_exists, customer):
	if not company:
		raise OwnershipError("Dealership ownership requires a Company.")
	if not company_exists:
		raise OwnershipError(f"Company {company} does not exist.")
	return OwnershipDecision(DEALERSHIP, company, customer, 0)


def _customer_owned(company, customer, customer_exists):
	if company:
		raise OwnershipError("A customer-owned unit cannot name a Company.")
	if not customer:
		raise OwnershipError("Customer ownership requires a Customer.")
	if not customer_exists:
		raise OwnershipError(f"Customer {customer} does not exist.")
	return OwnershipDecision(CUSTOMER, "", customer, 0)


def _blank(company, customer):
	if company:
		raise OwnershipError("A unit with no ownership cannot name a Company.")
	return OwnershipDecision("", "", customer, 1)
