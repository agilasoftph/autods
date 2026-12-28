# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Copy valid Repair Estimate concern rows onto a Repair Order.

This module does not import Frappe. It decides which estimate rows are
valid to copy. It does not write a Repair Order, a charge, or an amount.
A blank row is skipped. Description stays as stored; the controller may
fill a blank description from Repair Concern.
"""

CONCERN_FIELDS = (
	"customer_concern",
	"concern_category",
	"concern",
	"description",
	"notes",
)
DIAGNOSTIC_FIELDS = (
	"customer_concern",
	"concern",
	"diagnostic",
	"notes",
)
CONCERN_VALUE_FIELDS = (
	"customer_concern",
	"concern_category",
	"concern",
	"notes",
)
DIAGNOSTIC_VALUE_FIELDS = DIAGNOSTIC_FIELDS


def _text(value):
	if value is None:
		return ""
	return str(value).strip()


def _get(row, fieldname):
	if row is None:
		return None
	if isinstance(row, dict):
		return row.get(fieldname)
	return getattr(row, fieldname, None)


def _copy_dict(row, fieldnames):
	return {fieldname: _get(row, fieldname) for fieldname in fieldnames}


def concern_row_is_valid(row):
	"""Return True when the row stores a complaint, a category, a code, or notes."""
	return any(_text(_get(row, fieldname)) for fieldname in CONCERN_VALUE_FIELDS)


def diagnostic_row_is_valid(row):
	"""Return True when the row stores a complaint, a code, a diagnostic, or notes."""
	return any(_text(_get(row, fieldname)) for fieldname in DIAGNOSTIC_VALUE_FIELDS)


def copied_concern_rows(rows):
	"""Return concern dictionaries for the valid estimate rows, in table order."""
	copied = []
	for row in rows or []:
		if concern_row_is_valid(row):
			copied.append(_copy_dict(row, CONCERN_FIELDS))
	return copied


def copied_diagnostic_rows(rows):
	"""Return diagnostic dictionaries for the valid estimate rows, in table order."""
	copied = []
	for row in rows or []:
		if diagnostic_row_is_valid(row):
			copied.append(_copy_dict(row, DIAGNOSTIC_FIELDS))
	return copied
