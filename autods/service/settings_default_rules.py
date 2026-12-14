# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""A Service Settings or Spareparts Settings default must match the transaction company."""


class SettingsDefaultError(Exception):
	pass


def settings_default(transaction_company, record, record_company):
	"""Return the settings warehouse or cost center when it belongs to the transaction company.

	A blank record stays blank. A record of another company is rejected.
	This does not substitute a different record.
	"""
	name = _text(record)
	if not name:
		return None
	company = _text(transaction_company)
	if not company:
		raise SettingsDefaultError(
			"Set the transaction company before using a Service Settings or Spareparts Settings default."
		)
	owner = _text(record_company)
	if owner != company:
		shown = owner or "none"
		raise SettingsDefaultError(f"{name} belongs to company {shown}, not {company}.")
	return name


def _text(value):
	if not isinstance(value, str):
		return ""
	return value.strip()
