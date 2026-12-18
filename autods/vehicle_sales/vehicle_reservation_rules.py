# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""One submitted Vehicle Sales Order may reserve a Vehicle Unit.

This module does not import Frappe. It does not write a company, an ownership,
or a cost. The caller locks the Vehicle Unit row before the locking query.
"""

RESERVE = "reserve"
LEAVE = "leave"

_OTHER_SUBMITTED_ORDER = (
	"select name from `tabVehicle Sales Order` "
	"where vehicle_unit = %s and docstatus = 1 and name != %s "
	"order by name limit 1"
)


class ReservationError(Exception):
	"""This Vehicle Unit cannot be reserved for this order."""


def other_submitted_order_query(lock):
	"""Return the query for another submitted order on the same unit.

	The locking form is used on submit. A draft check does not lock.
	"""
	if lock:
		return _OTHER_SUBMITTED_ORDER + " for update"
	return _OTHER_SUBMITTED_ORDER


def reservation_action(unit_name, unit_status, other_submitted_orders):
	"""Return ``reserve`` or ``leave``.

	Raise ReservationError when another submitted order names the unit, or
	when the unit is Reserved or Sold. ``reserve`` stores Reserved and the
	order customer. ``leave`` keeps the current status, including In Service.
	A cancelled order is not included in ``other_submitted_orders``.
	"""
	name = (unit_name or "").strip()
	if not name:
		raise ReservationError("Select a Vehicle Unit before reserving this order.")
	others = []
	for order in other_submitted_orders or []:
		order_name = (order or "").strip()
		if order_name and order_name not in others:
			others.append(order_name)
	if others:
		raise ReservationError(
			f"Vehicle Unit {name} is already reserved by Vehicle Sales Order {others[0]}."
		)
	if unit_status is None:
		return RESERVE
	status = str(unit_status).strip()
	if status == "Sold":
		raise ReservationError(f"Vehicle Unit {name} is already sold.")
	if status == "Reserved":
		raise ReservationError(f"Vehicle Unit {name} is already reserved.")
	if status == "Available":
		return RESERVE
	return LEAVE
