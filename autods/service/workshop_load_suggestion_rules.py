# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Workshop Load Suggestion rules for ADR-054.

This module does not import Frappe. The desk names a date and a suggested job
count. The count is a number of jobs. This record stores no amount.
"""

from datetime import date, datetime
from typing import NamedTuple

DRAFT = "Draft"
SUBMITTED = "Submitted"

DATE_REQUIRED = "Date is required."
DATE_INVALID = "Date must be a date."
COUNT_REQUIRED = "Suggested Job Count is required."
COUNT_WHOLE = "Suggested Job Count must be a whole number of zero or more."
DRAFT_ONLY = "A draft Workshop Load Suggestion stays Draft until it is submitted."


class WorkshopLoadSuggestionError(Exception):
	"""A Workshop Load Suggestion cannot be saved as given."""


class WorkshopLoadSuggestionDecision(NamedTuple):
	status: str
	load_date: str
	suggested_job_count: int


def evaluate_workshop_load_suggestion(
	*,
	load_date,
	suggested_job_count,
	status,
	docstatus,
	submitting,
):
	"""Return the date and the count. Raise when the record cannot be saved."""
	return WorkshopLoadSuggestionDecision(
		_status(status, docstatus, submitting),
		_date_text(load_date),
		_count(suggested_job_count),
	)


def _date_text(value):
	if value is None or isinstance(value, bool):
		raise WorkshopLoadSuggestionError(DATE_REQUIRED)
	if isinstance(value, datetime):
		return value.date().isoformat()
	if isinstance(value, date):
		return value.isoformat()
	text = str(value).strip()
	if not text:
		raise WorkshopLoadSuggestionError(DATE_REQUIRED)
	if " " in text:
		text = text.split(" ", 1)[0]
	if len(text) != 10 or text[4] != "-" or text[7] != "-":
		raise WorkshopLoadSuggestionError(DATE_INVALID)
	try:
		return date.fromisoformat(text).isoformat()
	except ValueError:
		raise WorkshopLoadSuggestionError(DATE_INVALID) from None


def _count(value):
	if value is None or isinstance(value, bool):
		raise WorkshopLoadSuggestionError(COUNT_REQUIRED)
	if isinstance(value, int):
		if value < 0:
			raise WorkshopLoadSuggestionError(COUNT_WHOLE)
		return value
	if isinstance(value, float):
		if not value.is_integer() or value < 0:
			raise WorkshopLoadSuggestionError(COUNT_WHOLE)
		return int(value)
	text = str(value).strip()
	if not text:
		raise WorkshopLoadSuggestionError(COUNT_REQUIRED)
	if text.isdigit():
		return int(text)
	raise WorkshopLoadSuggestionError(COUNT_WHOLE)


def _text(value):
	if value is None or isinstance(value, bool):
		return ""
	return str(value).strip()


def _status(status, docstatus, submitting):
	if submitting or docstatus == 1:
		return SUBMITTED
	if docstatus == 2:
		return DRAFT
	if _text(status) in ("", DRAFT):
		return DRAFT
	raise WorkshopLoadSuggestionError(DRAFT_ONLY)
