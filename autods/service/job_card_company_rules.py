# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Keep a Repair Order company on the Job Card created from that order."""


def job_card_company(order_company, existing_company=None, user_default=None):
	"""Use the order company. Keep a company already on the Job Card.

	``user_default`` is accepted so a caller can pass it, and it is not applied.
	This does not look at who owns the vehicle.
	"""
	existing = _text(existing_company)
	if existing:
		return existing
	# A blank order stays blank. The user default is not a company source.
	del user_default
	return _text(order_company) or None


def _text(value):
	if not isinstance(value, str):
		return ""
	return value.strip()
