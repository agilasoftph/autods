# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Sales Quote history rules for ADR-151.

This module does not import Frappe. A cancelled quote stays. A draft may be
deleted. After a draft delete, the quote number is kept so the next quote
does not reuse it. Timeline rows belong to one quote name.
"""

import re

DRAFT = 0
SUBMITTED = 1
CANCELLED = 2

QUOTE_NAME = re.compile(r"^(VSQ-\d{4}-)(\d+)$")

# DocType, doctype field, name field. Same links Frappe clears after delete.
TIMELINE_LINKS = (
	("Version", "ref_doctype", "docname"),
	("Comment", "reference_doctype", "reference_name"),
	("View Log", "reference_doctype", "reference_name"),
	("Document Follow", "ref_doctype", "ref_docname"),
	("Notification Log", "document_type", "document_name"),
)


class QuoteHistoryError(Exception):
	"""This Vehicle Sales Quote cannot be deleted."""


def check_quote_delete(name, docstatus):
	"""Raise QuoteHistoryError when the quote must stay.

	A draft may be deleted. A submitted quote is already blocked by Frappe.
	A cancelled quote stays so its number and history are not reused.
	"""
	status = int(docstatus or 0)
	quote = (name or "").strip() or "this quote"
	if status == DRAFT:
		return None
	if status == SUBMITTED:
		raise QuoteHistoryError(
			f"Vehicle Sales Quote {quote} is submitted and cannot be deleted. Cancel it and keep the record."
		)
	if status == CANCELLED:
		raise QuoteHistoryError(
			f"Vehicle Sales Quote {quote} is cancelled and cannot be deleted. Keep the record."
		)
	raise QuoteHistoryError(f"Vehicle Sales Quote {quote} cannot be deleted.")


def quote_series_to_keep(name):
	"""Return (prefix, count) for a plain VSQ number, or None for any other name."""
	match = QUOTE_NAME.match((name or "").strip())
	if not match:
		return None
	return match.group(1), int(match.group(2))


def series_current_after_delete(current, deleted_count):
	"""Keep the deleted last number. A gap stays a gap. A later number stays."""
	if current is None or deleted_count is None:
		return current
	current = int(current)
	deleted_count = int(deleted_count)
	if current == deleted_count - 1:
		return deleted_count
	return current


def is_orphan_timeline_row(docname, existing_names):
	"""True when the timeline row names a quote that is no longer stored."""
	name = (docname or "").strip()
	if not name:
		return False
	return name not in set(existing_names or ())
