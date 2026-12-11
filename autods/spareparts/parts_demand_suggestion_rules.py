# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Parts Demand Suggestion rules for ADR-053.

This module does not import Frappe. The DocType controller loads the Item and
passes the values in. The suggested quantity is a count. This record stores
no amount and does not read Parts Compatibility.
"""

from typing import NamedTuple

DRAFT = "Draft"
SUBMITTED = "Submitted"

ITEM_REQUIRED = "Item is required."
ITEM_MISSING = "Item was not found."
QUANTITY_REQUIRED = "Suggested Quantity is required."
QUANTITY_WHOLE = "Suggested Quantity must be a whole number of zero or more."
DRAFT_ONLY = "A draft Parts Demand Suggestion stays Draft until it is submitted."


class PartsDemandSuggestionError(Exception):
	"""A Parts Demand Suggestion cannot be saved as given."""


class PartsDemandSuggestionDecision(NamedTuple):
	status: str
	item: str
	suggested_quantity: int


def evaluate_parts_demand_suggestion(
	*,
	item,
	item_found,
	suggested_quantity,
	status,
	docstatus,
	submitting,
):
	"""Return the item and the count. Raise when the record cannot be saved."""
	part = _text(item)
	if not part:
		raise PartsDemandSuggestionError(ITEM_REQUIRED)
	if not item_found:
		raise PartsDemandSuggestionError(ITEM_MISSING)
	return PartsDemandSuggestionDecision(
		_status(status, docstatus, submitting),
		part,
		_quantity(suggested_quantity),
	)


def _text(value):
	if value is None or isinstance(value, bool):
		return ""
	return str(value).strip()


def _quantity(value):
	if value is None or isinstance(value, bool):
		raise PartsDemandSuggestionError(QUANTITY_REQUIRED)
	if isinstance(value, int):
		if value < 0:
			raise PartsDemandSuggestionError(QUANTITY_WHOLE)
		return value
	if isinstance(value, float):
		if not value.is_integer() or value < 0:
			raise PartsDemandSuggestionError(QUANTITY_WHOLE)
		return int(value)
	text = str(value).strip()
	if not text:
		raise PartsDemandSuggestionError(QUANTITY_REQUIRED)
	if text.isdigit():
		return int(text)
	raise PartsDemandSuggestionError(QUANTITY_WHOLE)


def _status(status, docstatus, submitting):
	if submitting or docstatus == 1:
		return SUBMITTED
	if docstatus == 2:
		return DRAFT
	if _text(status) in ("", DRAFT):
		return DRAFT
	raise PartsDemandSuggestionError(DRAFT_ONLY)
