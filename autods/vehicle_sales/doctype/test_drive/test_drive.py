# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Test Drive (ADR-050).

The desk names the unit, one Customer or a prospect name, the User, and when
the drive starts. This record stores no amount. The controller does not change
the unit.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.vehicle_sales.test_drive_rules import (
	DRAFT,
	TestDriveError,
	evaluate_test_drive,
)


class TestDrive(Document):
	def validate(self):
		self._apply(submitting=False)

	def before_submit(self):
		self._apply(submitting=True)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _apply(self, submitting):
		try:
			decision = evaluate_test_drive(
				vehicle_unit=self.vehicle_unit,
				unit_found=self._exists("Vehicle Unit", self.vehicle_unit),
				customer=self.customer,
				customer_found=self._exists("Customer", self.customer),
				prospect_name=self.prospect_name,
				salesperson=self.salesperson,
				user_found=self._exists("User", self.salesperson),
				starts_on=self.starts_on,
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
			)
		except TestDriveError as exc:
			frappe.throw(_(str(exc)))
		self.status = decision.status
		self.vehicle_unit = decision.vehicle_unit
		self.customer = decision.customer
		self.prospect_name = decision.prospect_name
		self.salesperson = decision.salesperson
		self.starts_on = decision.starts_on

	def _exists(self, doctype, name):
		cleaned = _clean(name)
		return bool(cleaned) and bool(frappe.db.exists(doctype, cleaned))


def _clean(value):
	return (value or "").strip()
