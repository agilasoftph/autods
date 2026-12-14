# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Delivery ownership check for ADR-064.

This module does not import Frappe. It does not return fields to write on the
Vehicle Unit, and it does not post a cost. Blank ownership is not treated as
Dealership or Customer.
"""

DEALERSHIP = "Dealership"
CUSTOMER = "Customer"


class DeliveryUnitError(Exception):
	"""This Vehicle Unit cannot be delivered."""


def check_delivered_unit(unit_name, ownership, unit_company, delivery_company, unit_found):
	"""Raise DeliveryUnitError when the named unit must not be delivered.

	Return None when delivery may continue. A blank ownership returns None.
	"""
	name = (unit_name or "").strip()
	if not name:
		return None
	if not unit_found:
		raise DeliveryUnitError(f"Vehicle Unit {name} was not found.")
	ownership = (ownership or "").strip()
	unit_company = (unit_company or "").strip()
	delivery_company = (delivery_company or "").strip()
	if ownership == CUSTOMER:
		raise DeliveryUnitError(f"Vehicle Unit {name} is customer-owned and cannot be delivered as stock.")
	if ownership == DEALERSHIP:
		if unit_company and delivery_company and unit_company != delivery_company:
			raise DeliveryUnitError(
				f"Vehicle Unit {name} belongs to {unit_company} and cannot be delivered for {delivery_company}."
			)
		return None
	if ownership == "":
		return None
	raise DeliveryUnitError("Ownership must be Dealership or Customer.")
