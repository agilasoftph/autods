# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Receiving ownership check for ADR-063.

This module does not import Frappe. It does not return fields to write on the
Vehicle Unit. Blank ownership is not treated as Dealership or Customer.
"""

DEALERSHIP = "Dealership"
CUSTOMER = "Customer"


class ReceivingUnitError(Exception):
	"""This Vehicle Unit cannot be received."""


def check_received_unit(unit_name, ownership, unit_company, receiving_company, unit_found):
	"""Raise ReceivingUnitError when the named unit must not be received.

	Return None when receiving may continue. A blank ownership returns None.
	"""
	name = (unit_name or "").strip()
	if not name:
		return None
	if not unit_found:
		raise ReceivingUnitError(f"Vehicle Unit {name} was not found.")
	ownership = (ownership or "").strip()
	unit_company = (unit_company or "").strip()
	receiving_company = (receiving_company or "").strip()
	if ownership == CUSTOMER:
		raise ReceivingUnitError(f"Vehicle Unit {name} is customer-owned and cannot be received.")
	if ownership == DEALERSHIP:
		if unit_company and receiving_company and unit_company != receiving_company:
			raise ReceivingUnitError(
				f"Vehicle Unit {name} belongs to {unit_company} and cannot be received for {receiving_company}."
			)
		return None
	if ownership == "":
		return None
	raise ReceivingUnitError("Ownership must be Dealership or Customer.")
