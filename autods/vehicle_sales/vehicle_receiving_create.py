# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Values Vehicle Receiving stores on a Vehicle Unit it creates.

This module does not import Frappe. It does not read a user default company.
A unit that already exists is not described here. ADR-063 still checks that unit
and writes nothing on it.
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import NamedTuple

from autods.vehicle_sales.vehicle_unit_ownership_rules import DEALERSHIP

_CENT = Decimal("0.01")


class NewReceivedUnit(NamedTuple):
	ownership: str
	company: str
	customer: str


def new_received_unit(company):
	"""Ownership for a Vehicle Unit Vehicle Receiving is about to insert.

	The new unit is dealership-owned by the receiving company. Customer is
	cleared. A blank company stays blank so Vehicle Unit validation still
	rejects it. Nothing here copies another company.
	"""
	return NewReceivedUnit(DEALERSHIP, (company or "").strip(), "")


def receiving_total_cost(base_cost, freight, other_landed_cost):
	"""Base cost plus freight plus other landed cost, in currency cents."""
	return _money(base_cost) + _money(freight) + _money(other_landed_cost)


def _money(value):
	if isinstance(value, Decimal):
		return value.quantize(_CENT, rounding=ROUND_HALF_UP)
	if value is None or value is False:
		return Decimal("0.00")
	text = str(value).strip().replace(",", "")
	if not text:
		return Decimal("0.00")
	try:
		return Decimal(text).quantize(_CENT, rounding=ROUND_HALF_UP)
	except InvalidOperation:
		return Decimal("0.00")
