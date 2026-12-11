# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order warranty facts for ADR-045.

This module does not import Frappe. RepairOrder.validate passes the values in.
principal_decision is not the order status. Partial does not add an amount.
Mileage stays on the existing odometer field.
"""

from datetime import date, datetime

DECISIONS = ("Accepted", "Partial", "Rejected")


class RepairOrderRulesError(Exception):
	"""A Repair Order cannot be saved with these facts."""


def check_repair_order_facts(
	*,
	failure_date,
	coverage,
	campaign,
	failed_part_return,
	principal_decision,
):
	"""Raise RepairOrderRulesError when the facts cannot be saved.

	The return value is always None. Partial does not add an amount, and this
	function does not choose the order status.
	"""
	_check_failure_date(failure_date)
	_check_optional_text(coverage, "Coverage")
	_check_optional_text(campaign, "Campaign")
	_check_failed_part_return(failed_part_return)
	_check_principal_decision(principal_decision)
	return None


def _check_failure_date(value):
	_as_calendar_date(value, "Failure Date")


def _as_calendar_date(value, label):
	if value is None or value == "":
		return None
	if isinstance(value, datetime):
		return value.date()
	if isinstance(value, date):
		return value
	if isinstance(value, str):
		text = value.strip()
		if not text:
			return None
		if len(text) != 10 or text[4] != "-" or text[7] != "-":
			raise RepairOrderRulesError(f"{label} must be a date.")
		try:
			return date.fromisoformat(text)
		except ValueError:
			raise RepairOrderRulesError(f"{label} must be a date.") from None
	raise RepairOrderRulesError(f"{label} must be a date.")


def _check_optional_text(value, label):
	if value is None or value == "":
		return
	if not isinstance(value, str):
		raise RepairOrderRulesError(f"{label} must be text.")
	if not value.strip():
		return


def _check_failed_part_return(value):
	if value in (None, "", 0, 1, False, True):
		return
	if isinstance(value, str) and value.strip() in ("0", "1"):
		return
	raise RepairOrderRulesError("Failed Part Return must be checked or clear.")


def _check_principal_decision(value):
	if value is None:
		return
	if not isinstance(value, str) or value.strip() not in ("", *DECISIONS):
		raise RepairOrderRulesError("Principal Decision must be Accepted, Partial, or Rejected.")
