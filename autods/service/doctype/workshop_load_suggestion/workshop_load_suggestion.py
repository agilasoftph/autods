# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Workshop Load Suggestion (ADR-054).

The desk names a date and a suggested job count. The count is a number of
jobs. This record stores no amount. The controller does not change the
schedule.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.service.workshop_load_suggestion_rules import (
	DRAFT,
	WorkshopLoadSuggestionError,
	evaluate_workshop_load_suggestion,
)


class WorkshopLoadSuggestion(Document):
	def validate(self):
		self._apply(submitting=False)

	def before_submit(self):
		self._apply(submitting=True)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _apply(self, submitting):
		try:
			decision = evaluate_workshop_load_suggestion(
				load_date=self.load_date,
				suggested_job_count=self.suggested_job_count,
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
			)
		except WorkshopLoadSuggestionError as exc:
			frappe.throw(_(str(exc)))
		self.status = decision.status
		self.load_date = decision.load_date
		self.suggested_job_count = decision.suggested_job_count
