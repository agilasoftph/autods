# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""VIN Decode (ADR-052).

The desk names a Vehicle Unit. The controller writes that unit's make, model,
and year as text. This record stores no amount. The controller does not change
the unit.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.vehicle_sales.vin_decode_rules import (
	DRAFT,
	VinDecodeError,
	evaluate_vin_decode,
)


class VINDecode(Document):
	def validate(self):
		self._apply(submitting=False)

	def before_submit(self):
		self._apply(submitting=True)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _apply(self, submitting):
		unit = _clean(self.vehicle_unit)
		found = bool(unit) and bool(frappe.db.exists("Vehicle Unit", unit))
		try:
			decision = evaluate_vin_decode(
				vehicle_unit=self.vehicle_unit,
				unit_found=found,
				unit_make=self._value(unit, "make") if found else None,
				unit_model=self._value(unit, "model") if found else None,
				unit_year=self._value(unit, "year_model") if found else None,
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
			)
		except VinDecodeError as exc:
			frappe.throw(_(str(exc)))
		self.status = decision.status
		self.vehicle_unit = decision.vehicle_unit
		self.decoded_make = decision.decoded_make
		self.decoded_model = decision.decoded_model
		self.decoded_year = decision.decoded_year

	def _value(self, name, fieldname):
		cleaned = _clean(name)
		if not cleaned:
			return None
		return frappe.db.get_value("Vehicle Unit", cleaned, fieldname)


def _clean(value):
	if value is None or isinstance(value, bool):
		return ""
	return str(value).strip()
