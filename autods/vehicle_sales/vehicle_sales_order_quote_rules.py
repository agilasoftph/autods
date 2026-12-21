# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Sales Order quote company check for ADR-100.

This module does not import Frappe. It does not return a company to write on
the order or the quote. An order with no Vehicle Sales Quote is left alone.
A blank company is not filled from the other document.
"""


class OrderQuoteError(Exception):
	"""This Vehicle Sales Quote cannot be ordered."""


def check_order_quote(quote_name, quote_company, order_company, quote_found):
	"""Raise OrderQuoteError when the named quote must not be ordered.

	Return None when the order may continue. A blank quote name returns None.
	A blank company is not filled from the other document.
	"""
	name = (quote_name or "").strip()
	if not name:
		return None
	if not quote_found:
		raise OrderQuoteError(f"Vehicle Sales Quote {name} was not found.")
	quote_company = (quote_company or "").strip()
	order_company = (order_company or "").strip()
	if quote_company and order_company and quote_company != order_company:
		raise OrderQuoteError(
			f"Vehicle Sales Quote {name} belongs to {quote_company} and cannot be ordered for {order_company}."
		)
	return None
