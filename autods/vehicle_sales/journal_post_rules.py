# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Journal insert and submit for Vehicle Receiving and Vehicle Delivery Note.

This module does not import Frappe. A failure propagates. The caller stores
the journal and marks the source complete only after ``run_journal_post``
returns. A name already stored on that source is reused.
"""


def run_journal_post(existing_name, insert, submit):
	"""Return the journal name. Call insert and submit only when none is stored.

	``insert`` returns the new journal name. ``submit`` receives that name.
	Either exception propagates unchanged.
	"""
	kept = _stored_journal(existing_name)
	if kept:
		return kept
	name = insert()
	submit(name)
	return name


def apply_source_posting(source, existing_name, insert, submit):
	"""Mark the source submitted only after the journal step returns.

	On insert or submit failure the source dict is left as the caller passed it.
	"""
	name = run_journal_post(existing_name, insert, submit)
	source["journal_entry"] = name
	source["docstatus"] = 1
	source["vehicle_complete"] = True
	source["ledger_complete"] = True
	return source


def _stored_journal(existing_name):
	if not isinstance(existing_name, str):
		return None
	text = existing_name.strip()
	return text or None
