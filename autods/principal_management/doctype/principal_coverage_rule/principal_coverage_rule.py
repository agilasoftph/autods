# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal Coverage Rule stores agreement text. It stores no amount."""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.principal_management.principal_sync_rules import DRAFT, SUBMITTED


class PrincipalCoverageRule(Document):
	def validate(self):
		if not self.vehicle_make:
			frappe.throw(_("Vehicle Make is required."))
		if not self.coverage:
			frappe.throw(_("Coverage is required."))
		if self.docstatus == 0:
			self.status = DRAFT

	def before_submit(self):
		self.status = SUBMITTED

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)
