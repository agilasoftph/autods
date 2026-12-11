# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""VIN Decode rules for ADR-052.

This module does not import Frappe. The DocType controller loads the Vehicle
Unit and passes the make, the model, and the year in. Those three are stored
as text. The unit code stays the chassis. This module does not read VINCheck.
"""

from typing import NamedTuple

DRAFT = "Draft"
SUBMITTED = "Submitted"

UNIT_REQUIRED = "Vehicle Unit is required."
UNIT_MISSING = "Vehicle Unit was not found."
YEAR_WHOLE = "Year on the Vehicle Unit is not a whole number."
DRAFT_ONLY = "A draft VIN Decode stays Draft until it is submitted."


class VinDecodeError(Exception):
	"""A VIN Decode cannot be saved as given."""


class VinDecodeDecision(NamedTuple):
	status: str
	vehicle_unit: str
	decoded_make: str
	decoded_model: str
	decoded_year: str


def evaluate_vin_decode(
	*,
	vehicle_unit,
	unit_found,
	unit_make,
	unit_model,
	unit_year,
	status,
	docstatus,
	submitting,
):
	"""Return the decode texts. Raise when the record cannot be saved."""
	unit = _text(vehicle_unit)
	if not unit:
		raise VinDecodeError(UNIT_REQUIRED)
	if not unit_found:
		raise VinDecodeError(UNIT_MISSING)
	return VinDecodeDecision(
		_status(status, docstatus, submitting),
		unit,
		_text(unit_make),
		_text(unit_model),
		_year_text(unit_year),
	)


def _text(value):
	if value is None or isinstance(value, bool):
		return ""
	return str(value).strip()


def _year_text(value):
	if value is None or isinstance(value, bool):
		return ""
	if isinstance(value, int):
		if value == 0:
			return ""
		if value < 0:
			raise VinDecodeError(YEAR_WHOLE)
		return str(value)
	if isinstance(value, float):
		if not value.is_integer() or value <= 0:
			raise VinDecodeError(YEAR_WHOLE)
		return str(int(value))
	text = str(value).strip()
	if not text:
		return ""
	if text.isdigit():
		number = int(text)
		return "" if number <= 0 else str(number)
	raise VinDecodeError(YEAR_WHOLE)


def _status(status, docstatus, submitting):
	if submitting or docstatus == 1:
		return SUBMITTED
	if docstatus == 2:
		return DRAFT
	if _text(status) in ("", DRAFT):
		return DRAFT
	raise VinDecodeError(DRAFT_ONLY)
