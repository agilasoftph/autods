# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Parts Demand Suggestion (ADR-053).

The desk names an Item and a suggested quantity. The quantity is a count.
This record stores no amount. The controller does not change the Item.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.spareparts.parts_demand_suggestion_rules import (
	DRAFT,
	PartsDemandSuggestionError,
	evaluate_parts_demand_suggestion,
)


class PartsDemandSuggestion(Document):
	def validate(self):
		self._apply(submitting=False)

	def before_submit(self):
		self._apply(submitting=True)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _apply(self, submitting):
		part = _clean(self.item)
		found = bool(part) and bool(frappe.db.exists("Item", part))
		try:
			decision = evaluate_parts_demand_suggestion(
				item=self.item,
				item_found=found,
				suggested_quantity=self.suggested_quantity,
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
			)
		except PartsDemandSuggestionError as exc:
			frappe.throw(_(str(exc)))
		self.status = decision.status
		self.item = decision.item
		self.suggested_quantity = decision.suggested_quantity


def _clean(value):
	if value is None or isinstance(value, bool):
		return ""
	return str(value).strip()
