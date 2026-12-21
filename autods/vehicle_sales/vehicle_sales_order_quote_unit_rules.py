# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Sales Order quote unit check for ADR-107.

This module does not import Frappe. It does not return a unit to write on
the order or the quote. An order with no Vehicle Sales Quote is left alone.
A quote with no Vehicle Unit is left alone. A blank unit is not filled from
the other document.
"""


class OrderQuoteUnitError(Exception):
	"""This Vehicle Sales Quote cannot be ordered for this Vehicle Unit."""


def check_order_quote_unit(quote_name, quote_unit, order_unit, quote_found):
	"""Raise OrderQuoteUnitError when the named quote must not be ordered.

	Return None when the order may continue. A blank quote name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (quote_name or "").strip()
	if not name:
		return None
	if not quote_found:
		raise OrderQuoteUnitError(f"Vehicle Sales Quote {name} was not found.")
	quote_unit = (quote_unit or "").strip()
	order_unit = (order_unit or "").strip()
	if quote_unit and order_unit and quote_unit != order_unit:
		raise OrderQuoteUnitError(
			f"Vehicle Sales Quote {name} names Vehicle Unit {quote_unit} and cannot be ordered as Vehicle Unit {order_unit}."
		)
	return None
