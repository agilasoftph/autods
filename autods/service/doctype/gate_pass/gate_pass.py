# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from autods.service.gate_pass_job_card_company_rules import (
	GatePassJobCardCompanyError,
	check_gate_pass_job_card_company,
)
from autods.service.gate_pass_job_card_order_rules import (
	GatePassJobCardOrderError,
	check_gate_pass_job_card_order,
)
from autods.service.gate_pass_job_card_unit_rules import (
	GatePassJobCardUnitError,
	check_gate_pass_job_card_unit,
)
from autods.service.gate_pass_repair_order_unit_rules import (
	GatePassRepairOrderUnitError,
	check_gate_pass_repair_order_unit,
)
from autods.service.gate_pass_unit_company_rules import (
	GatePassUnitCompanyError,
	check_gate_pass_unit_company,
)
from autods.service.gate_pass_utils import EXIT_STATUSES, is_exit_gate_pass, require_completed_job_cards_for_exit


class GatePass(Document):
	def validate(self):
		self.set_missing_vehicle_details()
		self.validate_entry_exit_status()
		self._check_gate_pass_job_card_unit()
		self._check_gate_pass_job_card_order()
		self._check_gate_pass_repair_order_unit()
		self._check_gate_pass_job_card_company()
		self._check_gate_pass_unit_company()

	def before_submit(self):
		self._check_gate_pass_job_card_unit()
		self._check_gate_pass_job_card_order()
		self._check_gate_pass_repair_order_unit()
		self._check_gate_pass_job_card_company()
		self._check_gate_pass_unit_company()

	def _check_gate_pass_job_card_unit(self):
		"""Reject a Job Card of another Vehicle Unit. Write nothing on the Gate Pass or the Job Card."""
		name = (self.job_card or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Job Card", name, ["vehicle_unit"], as_dict=True)
		try:
			check_gate_pass_job_card_unit(
				name,
				row.vehicle_unit if row else None,
				self.vehicle_unit,
				bool(row),
			)
		except GatePassJobCardUnitError as exc:
			frappe.throw(_(str(exc)))

	def _check_gate_pass_job_card_order(self):
		"""Reject a Job Card of another Repair Order. Write nothing on the Gate Pass or the Job Card."""
		job_card = (self.job_card or "").strip()
		repair_order = (self.repair_order or "").strip()
		if not job_card or not repair_order:
			return
		row = frappe.db.get_value("Job Card", job_card, ["repair_order"], as_dict=True)
		try:
			check_gate_pass_job_card_order(
				job_card,
				row.repair_order if row else None,
				repair_order,
				bool(row),
			)
		except GatePassJobCardOrderError as exc:
			frappe.throw(_(str(exc)))

	def _check_gate_pass_repair_order_unit(self):
		"""Reject a Repair Order of another Vehicle Unit. Write nothing on the Gate Pass or the Repair Order."""
		name = (self.repair_order or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Repair Order", name, ["vehicle_unit"], as_dict=True)
		try:
			check_gate_pass_repair_order_unit(
				name,
				row.vehicle_unit if row else None,
				self.vehicle_unit,
				bool(row),
			)
		except GatePassRepairOrderUnitError as exc:
			frappe.throw(_(str(exc)))

	def _check_gate_pass_job_card_company(self):
		"""Reject a Job Card of another company. Write nothing on the Gate Pass, the Job Card, or the Repair Order."""
		job_card_name = (self.job_card or "").strip()
		order_name = (self.repair_order or "").strip()
		if not job_card_name or not order_name:
			return
		job_card_row = frappe.db.get_value("Job Card", job_card_name, ["company"], as_dict=True)
		order_row = frappe.db.get_value("Repair Order", order_name, ["company"], as_dict=True)
		try:
			check_gate_pass_job_card_company(
				job_card_name,
				job_card_row.company if job_card_row else None,
				order_name,
				order_row.company if order_row else None,
				bool(job_card_row),
				bool(order_row),
			)
		except GatePassJobCardCompanyError as exc:
			frappe.throw(_(str(exc)))

	def _check_gate_pass_unit_company(self):
		"""Reject a Vehicle Unit of another company. Write nothing on the Gate Pass, the unit, or the Repair Order."""
		unit_name = (self.vehicle_unit or "").strip()
		order_name = (self.repair_order or "").strip()
		if not unit_name or not order_name:
			return
		unit_row = frappe.db.get_value("Vehicle Unit", unit_name, ["company"], as_dict=True)
		order_row = frappe.db.get_value("Repair Order", order_name, ["company"], as_dict=True)
		try:
			check_gate_pass_unit_company(
				unit_name,
				unit_row.company if unit_row else None,
				order_name,
				order_row.company if order_row else None,
				bool(unit_row),
				bool(order_row),
			)
		except GatePassUnitCompanyError as exc:
			frappe.throw(_(str(exc)))

	def set_missing_vehicle_details(self):
		if self.job_card:
			values = frappe.db.get_value(
				"Job Card",
				self.job_card,
				["repair_order", "customer", "vehicle_unit", "plate_no"],
				as_dict=True,
			)
			if values:
				self.repair_order = self.repair_order or values.repair_order
				self.customer = self.customer or values.customer
				self.vehicle_unit = self.vehicle_unit or values.vehicle_unit
				self.plate_no = self.plate_no or values.plate_no
		if self.repair_order:
			values = frappe.db.get_value(
				"Repair Order",
				self.repair_order,
				["customer", "vehicle_unit", "plate_no"],
				as_dict=True,
			)
			if values:
				self.customer = self.customer or values.customer
				self.vehicle_unit = self.vehicle_unit or values.vehicle_unit
				self.plate_no = self.plate_no or values.plate_no

	def validate_entry_exit_status(self):
		status = (self.status or "").strip()
		gate_pass_type = (self.gate_pass_type or "").strip()
		if gate_pass_type == "Entry" and status in EXIT_STATUSES:
			frappe.throw(_("Gate Pass Type Entry cannot be saved as {0}.").format(status))
		if gate_pass_type == "Exit" and status == "Entry Only":
			frappe.throw(_("Gate Pass Type Exit cannot be saved as Entry Only."))
		if not is_exit_gate_pass(gate_pass_type=gate_pass_type, status=status):
			return
		require_completed_job_cards_for_exit(job_card=self.job_card, repair_order=self.repair_order)
