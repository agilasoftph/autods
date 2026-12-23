# Copyright (c) 2025, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import json
import datetime

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils.data import get_time, getdate, today

from autods.service.appointment_company_rules import appointment_company, child_company
from autods.service.appointment_repair_order_rules import existing_appointment_repair_order
from autods.service.appointment_repair_order_company_rules import (
	AppointmentRepairOrderCompanyError,
	check_appointment_repair_order_company,
)
from autods.service.appointment_repair_estimate_company_rules import (
	AppointmentRepairEstimateCompanyError,
	check_appointment_repair_estimate_company,
)
from autods.service.appointment_repair_estimate_unit_rules import (
	AppointmentRepairEstimateUnitError,
	check_appointment_repair_estimate_unit,
)
from autods.service.appointment_repair_order_unit_rules import (
	AppointmentRepairOrderUnitError,
	check_appointment_repair_order_unit,
)
from autods.service.appointment_unit_company_rules import (
	AppointmentUnitCompanyError,
	check_appointment_unit_company,
)
from autods.service.service_appointment_amend_rules import (
	amended_draft_cancellation_reason,
	amended_draft_status,
)
from autods.service.service_appointment_cancel_rules import (
	ServiceAppointmentCancelError,
	cleaned_cancellation_reason,
)
from autods.service.service_appointment_utils import get_expected_completion_datetime
from autods.service.vehicle_schedule_utils import validate_vehicle_service_appointment_conflict


class ServiceAppointment(Document):
	def validate(self):
		self._set_appointment_company()
		self._reset_amended_draft()
		self.validate_expected_completion()
		self.validate_time_range()
		self.validate_vehicle_schedule()
		self._check_appointment_repair_order_unit()
		self._check_appointment_repair_estimate_company()
		self._check_appointment_repair_estimate_unit()
		self._check_appointment_repair_order_company()
		self._check_appointment_unit_company()

	def before_submit(self):
		self._check_appointment_repair_order_unit()
		self._check_appointment_repair_estimate_company()
		self._check_appointment_repair_estimate_unit()
		self._check_appointment_repair_order_company()
		self._check_appointment_unit_company()

	def _check_appointment_repair_estimate_company(self):
		"""Reject a Repair Estimate of another company. Write nothing on the appointment or the estimate."""
		name = (self.repair_estimate or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Repair Estimate", name, ["company"], as_dict=True)
		try:
			check_appointment_repair_estimate_company(
				name,
				row.company if row else None,
				self.company,
				bool(row),
			)
		except AppointmentRepairEstimateCompanyError as exc:
			frappe.throw(_(str(exc)))

	def _check_appointment_repair_order_unit(self):
		"""Reject a Repair Order of another Vehicle Unit. Write nothing on the appointment or the order."""
		name = (self.repair_order or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Repair Order", name, ["vehicle_unit"], as_dict=True)
		try:
			check_appointment_repair_order_unit(
				name,
				row.vehicle_unit if row else None,
				self.vehicle_unit,
				bool(row),
			)
		except AppointmentRepairOrderUnitError as exc:
			frappe.throw(_(str(exc)))

	def _check_appointment_repair_estimate_unit(self):
		"""Reject a Repair Estimate of another Vehicle Unit. Write nothing on the appointment or the estimate."""
		name = (self.repair_estimate or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Repair Estimate", name, ["vehicle_unit"], as_dict=True)
		try:
			check_appointment_repair_estimate_unit(
				name,
				row.vehicle_unit if row else None,
				self.vehicle_unit,
				bool(row),
			)
		except AppointmentRepairEstimateUnitError as exc:
			frappe.throw(_(str(exc)))

	def _reset_amended_draft(self):
		self.status = amended_draft_status(self.docstatus, self.amended_from, self.status)
		self.cancellation_reason = amended_draft_cancellation_reason(
			self.is_new(),
			self.amended_from,
			self.cancellation_reason,
		)

	def _set_appointment_company(self):
		company = self.company if isinstance(self.company, str) else None
		user_default = None
		if self.is_new() and not (company or "").strip():
			user_default = frappe.defaults.get_user_default("Company")
		self.company = appointment_company(company, user_default, bool(self.is_new()))

	def validate_expected_completion(self):
		if not self.expected_completion_date:
			frappe.throw(_("Expected Completion Date is required"))

	def validate_time_range(self):
		if not self.appointment_start_time or not self.appointment_end_time:
			return
		if get_time(self.appointment_end_time) <= get_time(self.appointment_start_time):
			frappe.throw(_("End Time must be after Start Time"))

	def validate_vehicle_schedule(self):
		if self.vehicle_unit:
			self.plate_no = frappe.db.get_value("Vehicle Unit", self.vehicle_unit, "plate_no")
		validate_vehicle_service_appointment_conflict(self)

	def _check_appointment_repair_order_company(self):
		"""Reject a Repair Order of another company. Write nothing on the appointment or the order."""
		name = (self.repair_order or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Repair Order", name, ["company"], as_dict=True)
		try:
			check_appointment_repair_order_company(
				name,
				row.company if row else None,
				self.company,
				bool(row),
			)
		except AppointmentRepairOrderCompanyError as exc:
			frappe.throw(_(str(exc)))

	def _check_appointment_unit_company(self):
		"""Reject a Vehicle Unit of another company. Write nothing on the appointment or the unit."""
		name = (self.vehicle_unit or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Vehicle Unit", name, ["company"], as_dict=True)
		try:
			check_appointment_unit_company(
				name,
				row.company if row else None,
				self.company,
				bool(row),
			)
		except AppointmentUnitCompanyError as exc:
			frappe.throw(_(str(exc)))

	def on_submit(self):
		if self.status == "Scheduled":
			self.db_set("status", "Confirmed")

	def before_cancel(self):
		try:
			self.cancellation_reason = cleaned_cancellation_reason(self.cancellation_reason)
		except ServiceAppointmentCancelError as exc:
			frappe.throw(_(str(exc)))

	def on_cancel(self):
		self.db_set("status", "Cancelled")

	@frappe.whitelist()
	def set_cancellation_reason(self, reason):
		"""Store the cancellation reason on a submitted appointment before cancel.

		Desk cancel sends only the document name, so the reason is written here
		first. Cancel itself still requires that stored reason.
		"""
		if self.docstatus != 1:
			frappe.throw(_("Only a submitted Service Appointment can be cancelled"))
		self.check_permission("cancel")
		try:
			cleaned = cleaned_cancellation_reason(reason)
		except ServiceAppointmentCancelError as exc:
			frappe.throw(_(str(exc)))
		self.db_set("cancellation_reason", cleaned)
		self.cancellation_reason = cleaned
		return cleaned

	@frappe.whitelist()
	def create_repair_estimate(self):
		"""Create Repair Estimate from this appointment (header fields only).

		Allowed when submitted and status is Confirmed/In Progress.
		Does not load a Service Template or populate charges — leave charges empty
		for Actions → Load Service Template or manual entry on the estimate.
		"""
		if self.docstatus != 1:
			frappe.throw(_("Submit this Service Appointment before creating a Repair Estimate"))
		allowed_statuses = ("Confirmed", "In Progress")
		if self.status not in allowed_statuses:
			frappe.throw(_("Create Repair Estimate only when status is Confirmed or In Progress"))
		if self.repair_estimate:
			frappe.throw(_("Repair Estimate already linked: {0}").format(self.repair_estimate))
		if not self.customer:
			frappe.throw(_("Customer is required to create Repair Estimate"))
		if not self.vehicle_unit:
			frappe.throw(_("Vehicle Unit is required to create Repair Estimate"))

		estimate = frappe.new_doc("Repair Estimate")
		estimate.service_appointment = self.name
		estimate.company = child_company(self.company if isinstance(self.company, str) else None)
		if estimate.company:
			estimate.currency = frappe.db.get_value("Company", estimate.company, "default_currency")
		estimate.customer = self.customer
		estimate.vehicle_unit = self.vehicle_unit
		estimate.service_advisor = self.service_advisor
		estimate.service_type = self.service_type
		estimate.repair_type = self.repair_type
		estimate.estimate_date = today()
		estimate.status = "Draft"
		estimate.expected_completion_date = get_expected_completion_datetime(self)
		# Header only — do not fetch_template_items / append charges on convert
		estimate.flags.ignore_mandatory = True
		estimate.insert()

		self.db_set("repair_estimate", estimate.name)
		frappe.msgprint(_("Repair Estimate {0} created").format(frappe.bold(estimate.name)))
		return estimate.name

	@frappe.whitelist()
	def create_repair_order(self):
		"""Create Repair Order from this appointment.

		If an Approved Repair Estimate exists, create RO from that estimate (charges
		carry over from the estimate). Otherwise create a blank RO from appointment
		header only — do not load a Service Template or populate charges.
		"""
		if self.docstatus != 1:
			frappe.throw(_("Submit this Service Appointment before creating a Repair Order"))
		allowed_statuses = ("Confirmed", "In Progress")
		if self.status not in allowed_statuses:
			frappe.throw(_("Create Repair Order only when status is Confirmed or In Progress"))
		existing_order = self._existing_repair_order()
		if existing_order:
			if not (self.repair_order or "").strip():
				self.db_set("repair_order", existing_order)
			frappe.throw(_("Repair Order already linked: {0}").format(existing_order))
		if not self.customer:
			frappe.throw(_("Customer is required to create Repair Order"))
		if not self.vehicle_unit:
			frappe.throw(_("Vehicle Unit is required to create Repair Order"))

		ro_name = None
		if self.repair_estimate:
			est = frappe.get_doc("Repair Estimate", self.repair_estimate)
			if est.status == "Approved" and not est.repair_order:
				ro_name = est.create_repair_order()
				if frappe.db.has_column("Repair Order", "service_appointment"):
					frappe.db.set_value("Repair Order", ro_name, "service_appointment", self.name)
				self.db_set("repair_order", ro_name)
				frappe.msgprint(_("Repair Order {0} created from estimate").format(frappe.bold(ro_name)))
				return ro_name

		ro = frappe.new_doc("Repair Order")
		ro.repair_date = self.appointment_date
		ro.company = child_company(self.company if isinstance(self.company, str) else None)
		ro.customer = self.customer
		ro.vehicle_unit = self.vehicle_unit
		ro.service_advisor = self.service_advisor
		if ro.meta.get_field("service_type"):
			ro.service_type = self.service_type
		ro.repair_type = self.repair_type
		ro.status = "Draft"
		if frappe.db.has_column("Repair Order", "service_appointment"):
			ro.service_appointment = self.name
		ro.expected_completion_date = get_expected_completion_datetime(self)
		# Header only — do not fetch_template_items / append charges on convert
		ro.insert()
		ro_name = ro.name

		self.db_set("repair_order", ro_name)
		frappe.msgprint(_("Repair Order {0} created from appointment").format(frappe.bold(ro_name)))
		return ro_name

	def _existing_repair_order(self):
		"""Return the Repair Order this appointment already has, including one the estimate created."""
		estimate_order = None
		if self.repair_estimate:
			estimate_order = frappe.db.get_value("Repair Estimate", self.repair_estimate, "repair_order")
		order_names = []
		if frappe.db.has_column("Repair Order", "service_appointment"):
			order_names = frappe.get_all(
				"Repair Order",
				filters={"service_appointment": self.name, "docstatus": ["<", 2]},
				pluck="name",
				order_by="creation asc",
				limit_page_length=20,
			)
		return existing_appointment_repair_order(self.repair_order, estimate_order, order_names)


@frappe.whitelist()
def get_events(start, end, filters=None):
	"""Return events for calendar view. start/end are date strings."""
	from frappe.desk.calendar import get_event_conditions

	if filters and isinstance(filters, str):
		filters = json.loads(filters) if filters else []
	else:
		filters = filters or []
	conditions = get_event_conditions("Service Appointment", filters)

	# Parse start/end to date for range (calendar may send datetime strings)
	start_date = getdate(start)
	end_date = getdate(end)

	appointments = frappe.db.sql(
		"""
		SELECT name, appointment_date, appointment_start_time, appointment_end_time,
			customer, plate_no, vehicle_unit, status, service_advisor, subject
		FROM `tabService Appointment`
		WHERE (appointment_date BETWEEN %(start_date)s AND %(end_date)s)
		AND docstatus < 2
		{conditions}
		ORDER BY appointment_date, appointment_start_time
		""".format(conditions=conditions),
		{"start_date": start_date, "end_date": end_date},
		as_dict=1,
	)

	events = []
	for d in appointments:
		dt_date = getdate(d.appointment_date)
		start_time = get_time(d.appointment_start_time or "00:00:00")
		end_time = get_time(d.appointment_end_time or "23:59:59")
		start_dt = datetime.datetime.combine(dt_date, start_time)
		end_dt = datetime.datetime.combine(dt_date, end_time)
		customer_name = frappe.db.get_value("Customer", d.customer, "customer_name") if d.customer else ""
		title = f"{customer_name or d.customer or 'N/A'}"
		if d.plate_no:
			title += f" - {d.plate_no}"
		if d.subject:
			title += f" ({d.subject[:30]}{'...' if len((d.subject or '')) > 30 else ''})"
		events.append({
			"id": d.name,
			"name": d.name,
			"start": start_dt.isoformat() if hasattr(start_dt, "isoformat") else str(start_dt),
			"end": end_dt.isoformat() if hasattr(end_dt, "isoformat") else str(end_dt),
			"title": title.strip(),
			"status": d.status or "Scheduled",
			"allDay": 0,
		})
	return events
