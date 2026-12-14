# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Cancel linked journal and cost ledger rows before the source is cancelled."""


def cancel_submitted(docstatus, cancel):
	"""Cancel a submitted linked document. ``cancel`` may raise, and that error propagates.

	A missing document and a document that is not submitted are left alone.
	"""
	if int(docstatus or 0) != 1:
		return False
	cancel()
	return True


def finish_source_cancel(journal_cancel, ledger_cancel):
	"""Cancel the journal, then the cost ledger.

	The source counts as cancelled only when both return. Either failure propagates,
	and the later step does not run.
	"""
	journal_cancel()
	ledger_cancel()
	return "cancelled"
