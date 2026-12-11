# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Test Drive rules for ADR-050.

This module does not import Frappe. The DocType controller loads the unit, the
Customer, and the User and passes the values in. The drive names the unit, one
Customer or a typed prospect name, the User, and when it starts. It stores no
amount.
"""

from typing import NamedTuple

DRAFT = "Draft"
SUBMITTED = "Submitted"

NEED_ONE = "Set a Customer or a prospect name."
NOT_BOTH = "Set a Customer or a prospect name, not both."
CUSTOMER_MISSING = "Customer was not found."
UNIT_REQUIRED = "Vehicle Unit is required."
UNIT_MISSING = "Vehicle Unit was not found."
SALESPERSON_REQUIRED = "Salesperson is required."
USER_MISSING = "Salesperson was not found."
START_REQUIRED = "Starts On is required."
DRAFT_ONLY = "A draft Test Drive stays Draft until it is submitted."


class TestDriveError(Exception):
	"""A Test Drive cannot be saved as given."""


class TestDriveDecision(NamedTuple):
	status: str
	vehicle_unit: str
	customer: str
	prospect_name: str
	salesperson: str
	starts_on: str


def evaluate_test_drive(
	*,
	vehicle_unit,
	unit_found,
	customer,
	customer_found,
	prospect_name,
	salesperson,
	user_found,
	starts_on,
	status,
	docstatus,
	submitting,
):
	"""Return the drive facts. Raise when the record cannot be saved."""
	party_customer = _clean(customer)
	party_name = _clean(prospect_name)
	if party_customer and party_name:
		raise TestDriveError(NOT_BOTH)
	if not party_customer and not party_name:
		raise TestDriveError(NEED_ONE)
	if party_customer and not customer_found:
		raise TestDriveError(CUSTOMER_MISSING)
	unit = _clean(vehicle_unit)
	if not unit:
		raise TestDriveError(UNIT_REQUIRED)
	if not unit_found:
		raise TestDriveError(UNIT_MISSING)
	responsible = _clean(salesperson)
	if not responsible:
		raise TestDriveError(SALESPERSON_REQUIRED)
	if not user_found:
		raise TestDriveError(USER_MISSING)
	start = _clean(starts_on)
	if not start:
		raise TestDriveError(START_REQUIRED)
	return TestDriveDecision(
		_status(status, docstatus, submitting),
		unit,
		party_customer,
		party_name,
		responsible,
		start,
	)


def _clean(value):
	if value is None:
		return ""
	return str(value).strip()


def _status(status, docstatus, submitting):
	if submitting or docstatus == 1:
		return SUBMITTED
	if docstatus == 2:
		return DRAFT
	if _clean(status) in ("", DRAFT):
		return DRAFT
	raise TestDriveError(DRAFT_ONLY)
