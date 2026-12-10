# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt
"""COGS journal amount from the delivery's Vehicle Cost Ledger row."""


def cogs_journal_amount(ledger):
	"""Positive ledger amount, rounded to two decimals, or None to skip the journal.

	The amount is the row passed into delivery submit. ``current_cost`` on the
	same object is not read.
	"""
	if ledger is None:
		return None
	amount = _row_amount(ledger)
	if amount is None or amount == "":
		return None
	try:
		value = float(amount)
	except (TypeError, ValueError):
		return None
	if value <= 0:
		return None
	return round(value, 2)


def _row_amount(ledger):
	if isinstance(ledger, dict):
		return ledger.get("amount")
	getter = getattr(ledger, "get", None)
	if callable(getter):
		try:
			return getter("amount")
		except TypeError:
			return getattr(ledger, "amount", None)
	return getattr(ledger, "amount", None)
