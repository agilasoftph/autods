# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils.data import flt, get_datetime, getdate, now, time_diff_in_hours

from autods.service.charge_service_row import (
	service_line_index_for_charge_row_name,
	sparepart_rows_for_material_request,
)
from autods.service.gate_pass_utils import require_entry_gate_pass
from autods.service.job_card_order_company_rules import (
	JobCardOrderCompanyError,
	check_job_card_order_company,
)
from autods.service.job_card_repair_order_rules import (
	JobCardRepairOrderError,
	check_job_card_repair_order,
)
from autods.service.job_card_order_unit_rules import (
	JobCardOrderUnitError,
	check_job_card_order_unit,
)
from autods.service.job_card_unit_company_rules import (
	JobCardUnitCompanyError,
	check_job_card_unit_company,
)
from autods.service.settings_default_rules import SettingsDefaultError, settings_default
from autods.service.spareparts_company_rules import (
	SparepartsCompanyError,
	check_warehouses,
	service_company,
)
from autods.service.template_charges import warehouse_state
from autods.service.template_warehouse_rules import TemplateWarehouseError, check_charge_warehouses
from autods.service.vehicle_schedule_utils import (
	intervals_overlap,
	job_card_schedule_window,
	validate_vehicle_job_card_conflict,
)


class JobCard(Document):
	def before_insert(self):
		self.populate_spareparts_from_charges()

	def validate(self):
		self._check_job_card_repair_order()
		self.sync_expected_completion_from_repair_order()
		self.calculate_total_hours()
		self.set_work_details_total_hours()
		self.set_completion_timestamps()
		self.validate_entry_gate_pass()
		self.validate_unique_job_card_per_service_line()
		validate_vehicle_job_card_conflict(self)
		self._check_job_card_order_company()
		self._check_job_card_order_unit()
		self._check_job_card_unit_company()

	def sync_expected_completion_from_repair_order(self):
		if not self.repair_order:
			return
		if self.expected_completion_date and self.has_value_changed("expected_completion_date"):
			return
		if not self.expected_completion_date or self.has_value_changed("repair_order"):
			completion = frappe.db.get_value(
				"Repair Order", self.repair_order, "expected_completion_date"
			)
			if completion:
				self.expected_completion_date = completion

	def populate_spareparts_from_charges(self, ro=None):
		"""Copy Repair Order sparepart charge lines into spareparts_requests."""
		if not self.repair_order:
			return
		if self.spareparts_requests:
			return
		if ro is None:
			ro = frappe.get_doc("Repair Order", self.repair_order)
		service_charge_row = (self.service_charge_row or "").strip() or None
		for charge_row in sparepart_rows_for_material_request(ro, service_charge_row, None):
			row = charge_row_to_jc_spareparts_request_row(charge_row, self.technician)
			if row:
				self.append("spareparts_requests", row)

	def set_work_details_total_hours(self):
		total = 0.0
		for row in self.work_details or []:
			total += flt(row.hours_spent)
		self.work_details_total_hours = total

	def set_completion_timestamps(self):
		if self.status != "Completed":
			return
		if not self.actual_completion_date:
			self.actual_completion_date = now()
		if not self.end_time:
			self.end_time = self.actual_completion_date

	def mark_completed_for_close(self):
		"""Mark this Job Card and pending work rows Completed before submit/close."""
		self.status = "Completed"
		self.set_completion_timestamps()
		for row in self.work_details or []:
			if row.status != "Completed":
				row.status = "Completed"

	def validate_entry_gate_pass(self):
		if self.status in ("Completed", "Cancelled"):
			return
		if not (self.vehicle_unit or self.customer):
			return
		require_entry_gate_pass(
			vehicle_unit=self.vehicle_unit,
			repair_order=self.repair_order,
			customer=self.customer,
			context=_("Job Card work"),
		)

	def validate_unique_job_card_per_service_line(self):
		if not self.repair_order or self.status == "Cancelled":
			return

		service_charge_row = (self.service_charge_row or "").strip()
		if service_charge_row:
			existing = frappe.get_all(
				"Job Card",
				filters={
					"repair_order": self.repair_order,
					"service_charge_row": service_charge_row,
					"status": ("!=", "Cancelled"),
					"name": ("!=", self.name or ""),
				},
				pluck="name",
				limit=1,
			)
			if existing:
				frappe.throw(
					_(
						"Repair Order {0} already has Job Card {1} for this service line."
					).format(frappe.bold(self.repair_order), frappe.bold(existing[0])),
				)
			return

		existing = frappe.get_all(
			"Job Card",
			filters={
				"repair_order": self.repair_order,
				"status": ("!=", "Cancelled"),
				"name": ("!=", self.name or ""),
			},
			or_filters=[
				["service_charge_row", "is", "not set"],
				["service_charge_row", "=", ""],
			],
			pluck="name",
			limit=1,
		)
		if existing:
			frappe.throw(
				_(
					"Repair Order {0} already has Job Card {1}. Only one consolidated Job Card is allowed per Repair Order."
				).format(frappe.bold(self.repair_order), frappe.bold(existing[0])),
			)

	@frappe.whitelist()
	def calculate_total_hours(self):
		"""Calculate total hours from start and end time"""
		if self.start_time and self.end_time:
			start = get_datetime(self.start_time)
			end = get_datetime(self.end_time)
			if end > start:
				self.total_hours = time_diff_in_hours(end, start)
			else:
				frappe.throw(_("End Time must be greater than Start Time"))

	def before_submit(self):
		self._check_job_card_repair_order()
		self._check_job_card_order_company()
		self._check_job_card_order_unit()
		self._check_job_card_unit_company()
		self.mark_completed_for_close()

	def _check_job_card_repair_order(self):
		"""Reject a blank or missing Repair Order. Write nothing on the Job Card."""
		name = (self.repair_order or "").strip()
		found = bool(name) and bool(frappe.db.exists("Repair Order", name))
		try:
			check_job_card_repair_order(name, found)
		except JobCardRepairOrderError as exc:
			frappe.throw(_(str(exc)))

	def on_submit(self):
		if self.status != "Completed":
			frappe.db.set_value("Job Card", self.name, "status", "Completed")
			self.status = "Completed"
		if not self.actual_completion_date:
			completed_at = now()
			frappe.db.set_value("Job Card", self.name, "actual_completion_date", completed_at)
			self.actual_completion_date = completed_at
		if not self.end_time:
			frappe.db.set_value("Job Card", self.name, "end_time", self.actual_completion_date)
			self.end_time = self.actual_completion_date

	def _check_job_card_order_company(self):
		"""Reject a Repair Order of another company. Write nothing on the Job Card or the order."""
		name = (self.repair_order or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Repair Order", name, ["company"], as_dict=True)
		try:
			check_job_card_order_company(
				name,
				row.company if row else None,
				self.company,
				bool(row),
			)
		except JobCardOrderCompanyError as exc:
			frappe.throw(_(str(exc)))

	def _check_job_card_order_unit(self):
		"""Reject a Repair Order that names another unit. Write nothing on the Job Card or the order."""
		name = (self.repair_order or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Repair Order", name, ["vehicle_unit"], as_dict=True)
		try:
			check_job_card_order_unit(
				name,
				row.vehicle_unit if row else None,
				self.vehicle_unit,
				bool(row),
			)
		except JobCardOrderUnitError as exc:
			frappe.throw(_(str(exc)))

	def _check_job_card_unit_company(self):
		"""Reject a Vehicle Unit of another company. Write nothing on the Job Card or the unit."""
		name = (self.vehicle_unit or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Vehicle Unit", name, ["company"], as_dict=True)
		try:
			check_job_card_unit_company(
				name,
				row.company if row else None,
				self.company,
				bool(row),
			)
		except JobCardUnitCompanyError as exc:
			frappe.throw(_(str(exc)))

	def on_cancel(self):
		frappe.db.set_value("Job Card", self.name, "status", "Cancelled")
		self.status = "Cancelled"

	def validate_incoming_material_demand(self, material_request=None):
		"""ERPNext Material Request submit calls this when `job_card` is set.

		The manufacturing check reads the hidden `job_card_item` link. Service
		rows do not have that link. Parts leave stock only on Stock Entry submit.
		"""
		return None

	def set_requested_qty(self):
		"""ERPNext Material Request submit calls this to store manufacturing qty."""
		return None

	@frappe.whitelist()
	def assign_technician_by_skills(self):
		"""Rank active employees by skill coverage, same-skills-group history, bay presence, and daily load."""
		if not self.technician_skills_group:
			frappe.throw(_("Please select Required Skills Group first"))

		skills_group = frappe.get_doc("Technician Skills Group", self.technician_skills_group)
		required_skills = [(skill.skill_name or "").strip() for skill in (skills_group.skills or []) if (skill.skill_name or "").strip()]

		if not required_skills:
			frappe.msgprint(_("No skills defined in the selected skills group"))
			return []

		return rank_technicians_for_job_card(self, required_skills)

	@frappe.whitelist()
	def get_material_request_candidates(self):
		"""Spareparts lines for MR: scoped to this Job Card's service line when possible, else full RO list."""
		if not self.repair_order:
			return {
				"mode": "none",
				"lines": [],
				"fallback_lines": [],
				"message": _("Repair Order is not set on this Job Card."),
			}

		already_msg = _(
			"Material Request already created for the spareparts on this Job Card. "
			"Add a spareparts row without a Material Request to create another."
		)

		ro = frappe.get_doc("Repair Order", self.repair_order)
		all_spare = sparepart_rows_for_material_request(ro, None, None)
		all_payload = _filter_material_request_payloads(
			_material_request_line_payloads(ro, all_spare), self
		)

		if self.service_charge_row:
			idx = service_line_index_for_charge_row_name(ro, self.service_charge_row)
			if idx is None:
				fallback = _merge_payloads_with_unlinked_jc_rows(all_payload, self)
				if not fallback:
					return {
						"mode": "none",
						"lines": [],
						"fallback_lines": [],
						"message": already_msg if _item_codes_already_requested(self) else _(
							"This Job Card's service line is not on the Repair Order. Pick sparepart lines manually or relink the Job Card."
						),
					}
				return {
					"mode": "invalid_service_line",
					"lines": [],
					"fallback_lines": fallback,
					"message": _(
						"This Job Card's service line is not on the Repair Order. Pick sparepart lines manually or relink the Job Card."
					),
				}
			scoped = sparepart_rows_for_material_request(ro, self.service_charge_row, None)
			scoped_payload = _filter_material_request_payloads(
				_material_request_line_payloads(ro, scoped), self
			)
			if not scoped_payload and all_payload:
				fallback = _merge_payloads_with_unlinked_jc_rows(all_payload, self)
				if not fallback:
					return {
						"mode": "none",
						"lines": [],
						"fallback_lines": [],
						"message": already_msg,
					}
				return {
					"mode": "scoped_empty",
					"lines": [],
					"fallback_lines": fallback,
					"message": _("No spareparts are linked to this Job Card's service line on the Repair Order."),
				}
			lines = _merge_payloads_with_unlinked_jc_rows(scoped_payload, self)
			if not lines:
				return {
					"mode": "none",
					"lines": [],
					"fallback_lines": [],
					"message": already_msg if _item_codes_already_requested(self) else _(
						"No sparepart lines on this Repair Order."
					),
				}
			return {"mode": "scoped", "lines": lines, "fallback_lines": [], "message": None}

		lines = _merge_payloads_with_unlinked_jc_rows(all_payload, self)
		if not lines:
			return {
				"mode": "none",
				"lines": [],
				"fallback_lines": [],
				"message": already_msg if _item_codes_already_requested(self) else _(
					"No sparepart lines on this Repair Order."
				),
			}
		return {
			"mode": "picker",
			"lines": lines,
			"fallback_lines": [],
			"message": None,
		}

	@frappe.whitelist()
	def create_material_request(self, charge_row_names=None):
		"""Create one Material Request (Material Issue) from Job Card spareparts.

		``charge_row_names``: optional list of ``Repair Order Charges`` row names (Spareparts) to include.
		When omitted, spareparts are scoped to :py:attr:`service_charge_row` when set, otherwise all RO spareparts.
		Skips items whose Job Card spareparts_requests rows are already linked to a Material Request,
		unless an unlinked spareparts_requests row still exists for that item.
		Submits that request when the caller has Material Request submit permission.
		Otherwise the same draft stays for a manual submit. This does not issue stock.
		"""
		if not self.name:
			frappe.throw(_("Please save the Job Card first"))
		if not self.repair_order:
			frappe.throw(_("Repair Order is required to create a Material Request"))

		ro = frappe.get_doc("Repair Order", self.repair_order)
		ro_names, _jc_row_names = _split_charge_row_names(charge_row_names)

		if charge_row_names is not None and charge_row_names != "":
			if ro_names:
				spareparts = resolve_sparepart_charge_rows(ro, self.service_charge_row, ro_names)
			else:
				spareparts = []
		else:
			spareparts = resolve_sparepart_charge_rows(ro, self.service_charge_row, None)

		had_ro_spareparts = bool(spareparts)
		spareparts = _filter_spareparts_not_yet_requested(spareparts, self)
		covered = {
			getattr(row, "item", None)
			for row in spareparts
			if getattr(row, "item", None)
		}
		extra = _mr_items_from_unlinked_jc_rows(self, covered)
		items = list(spareparts) + extra

		if not items:
			if had_ro_spareparts or _item_codes_already_requested(self):
				frappe.throw(
					_(
						"Material Request already created for the spareparts on this Job Card. "
						"Add a spareparts row without a Material Request to create another."
					)
				)
			frappe.throw(
				_("Add sparepart lines in the Repair Order Charges table first, or link parts to this service line.")
			)

		material_request = _create_material_request_from_repair_order(
			repair_order=self.repair_order,
			job_card=self.name,
			items=items,
		)
		item_codes = {
			getattr(row, "item", None)
			for row in items
			if getattr(row, "item", None)
		}
		_link_material_request_to_spareparts_rows(self.name, material_request.name, item_codes)
		_submit_material_request_for_issue(material_request)
		if material_request.docstatus == 1:
			frappe.msgprint(_("Material Request {0} submitted for issue.").format(
				frappe.bold(material_request.name)
			))
		else:
			frappe.msgprint(
				_(
					"Material Request {0} saved as a draft. Submit it before issuing parts."
				).format(frappe.bold(material_request.name))
			)
		return {
			"doctype": material_request.doctype,
			"name": material_request.name,
			"docstatus": material_request.docstatus,
		}

	@frappe.whitelist()
	def create_shopfloor_schedule(self):
		"""Create ShopFloor Schedule from Job Card"""
		if not self.name:
			frappe.throw(_("Please save the Job Card first"))
		if not self.work_area:
			frappe.throw(_("Please select Work Area first"))
		if not self.repair_date:
			frappe.throw(_("Please select Repair Date first"))

		shopfloor_schedule = frappe.new_doc("ShopFloor Schedule")
		shopfloor_schedule.job_card = self.name
		shopfloor_schedule.repair_order = self.repair_order
		shopfloor_schedule.work_area = self.work_area
		shopfloor_schedule.vehicle_unit = self.vehicle_unit
		shopfloor_schedule.plate_no = self.plate_no
		shopfloor_schedule.technician = self.technician
		shopfloor_schedule.scheduled_date = self.repair_date

		start_dt, end_dt = job_card_schedule_window(self)
		if start_dt and end_dt:
			shopfloor_schedule.scheduled_date = getdate(start_dt)
			shopfloor_schedule.scheduled_start_time = start_dt.time()
			shopfloor_schedule.scheduled_end_time = end_dt.time()

		shopfloor_schedule.status = "Scheduled"
		shopfloor_schedule.insert()

		frappe.msgprint(_("ShopFloor Schedule {0} created").format(
			frappe.bold(shopfloor_schedule.name)
		))
		return {"doctype": shopfloor_schedule.doctype, "name": shopfloor_schedule.name}

	@frappe.whitelist()
	def check_technician_availability(self, technician, start_date, end_date):
		"""Check if technician is available for the given time period"""
		return check_technician_availability(technician, start_date, end_date, self.name)

	@frappe.whitelist()
	def complete_job_card(self):
		"""Close this Job Card by marking it Completed and submitting."""
		if not self.name:
			frappe.throw(_("Please save the Job Card first"))
		if self.docstatus == 1:
			frappe.msgprint(_("Job Card {0} is already submitted.").format(frappe.bold(self.name)))
			return {"doctype": self.doctype, "name": self.name, "docstatus": self.docstatus}

		self.mark_completed_for_close()
		self.save()
		if self.docstatus == 0:
			self.submit()

		frappe.msgprint(_("Job Card {0} submitted and closed.").format(frappe.bold(self.name)))
		return {"doctype": self.doctype, "name": self.name, "docstatus": self.docstatus}


def resolve_sparepart_charge_rows(ro, service_charge_row, charge_row_names=None):
	"""Return Repair Order Spareparts charge rows for MR or Job Card spareparts_requests."""
	explicit = _parse_charge_row_names(charge_row_names)
	if explicit is not None:
		if not explicit:
			frappe.throw(_("Select at least one sparepart line."))
		_validate_explicit_sparepart_rows(ro, explicit)
		return sparepart_rows_for_material_request(ro, None, explicit)
	if service_charge_row:
		if service_line_index_for_charge_row_name(ro, service_charge_row) is None:
			frappe.throw(
				_(
					"This Job Card's service line is missing on the Repair Order. Select sparepart lines explicitly or fix the Job Card link."
				)
			)
	return sparepart_rows_for_material_request(ro, service_charge_row, None)


def charge_row_to_jc_spareparts_request_row(charge_row, technician=None):
	"""Map a Repair Order Spareparts charge row to a Job Card Spareparts Request child row."""
	item_code = getattr(charge_row, "item", None)
	if not item_code:
		return None
	item_name = getattr(charge_row, "item_name", None)
	if not item_name:
		item_name = frappe.db.get_value("Item", item_code, "item_name")
	uom = getattr(charge_row, "uom", None) or frappe.db.get_value("Item", item_code, "stock_uom")
	return {
		"item_code": item_code,
		"item_name": item_name,
		"qty": flt(getattr(charge_row, "qty", None)) or 1,
		"uom": uom,
		"requested_by": technician,
		"requested_date": now(),
		"status": "Requested",
	}


def _parse_charge_row_names(charge_row_names):
	if charge_row_names is None or charge_row_names == "":
		return None
	if isinstance(charge_row_names, str):
		charge_row_names = frappe.parse_json(charge_row_names)
	if not isinstance(charge_row_names, (list, tuple)):
		frappe.throw(_("charge_row_names must be a list of Repair Order charge row names."))
	return [str(x) for x in charge_row_names if x]


def _validate_explicit_sparepart_rows(ro, names: list[str]):
	if not names:
		frappe.throw(_("Select at least one sparepart line."))
	valid = {
		r.name
		for r in (ro.get("charges") or [])
		if (getattr(r, "service_item_type", None) or "").strip() == "Spareparts"
	}
	bad = set(names) - valid
	if bad:
		frappe.throw(_("Invalid sparepart row(s): {0}").format(", ".join(sorted(bad))))


def _material_request_line_payloads(ro, rows):
	payloads = []
	for r in rows:
		item_code = getattr(r, "item", None)
		item_name = getattr(r, "item_name", None)
		if not item_name and item_code:
			item_name = frappe.db.get_value("Item", item_code, "item_name")
		payloads.append(
			{
				"name": r.name,
				"item_code": item_code,
				"item_name": item_name,
				"qty": flt(getattr(r, "qty", None)),
				"service_row": getattr(r, "service_row", None) or "",
				"warehouse": getattr(r, "warehouse", None) or "",
			}
		)
	return payloads


JC_SPAREPARTS_CHARGE_PREFIX = "jc:"


def _item_codes_already_requested(job_card_doc):
	"""Item codes whose spareparts_requests rows are all already linked to a Material Request.

	An item remains creatable when at least one spareparts_requests row for it has an empty
	material_request (e.g. a newly added row).
	"""
	linked = set()
	unlinked = set()
	for row in getattr(job_card_doc, "spareparts_requests", None) or []:
		item_code = getattr(row, "item_code", None)
		if not item_code:
			continue
		if getattr(row, "material_request", None):
			linked.add(item_code)
		else:
			unlinked.add(item_code)
	return linked - unlinked


def _unlinked_spareparts_request_rows(job_card_doc):
	"""Return spareparts_requests rows with empty material_request."""
	rows = []
	for row in getattr(job_card_doc, "spareparts_requests", None) or []:
		if getattr(row, "item_code", None) and not getattr(row, "material_request", None):
			rows.append(row)
	return rows


def _filter_spareparts_not_yet_requested(spareparts, job_card_doc):
	"""Drop RO charge rows whose item is fully linked on Job Card spareparts_requests."""
	already = _item_codes_already_requested(job_card_doc)
	if not already:
		return list(spareparts or [])
	return [
		row
		for row in (spareparts or [])
		if getattr(row, "item", None) and getattr(row, "item", None) not in already
	]


def _filter_material_request_payloads(payloads, job_card_doc):
	"""Drop candidate payloads for items already fully linked to a Material Request."""
	already = _item_codes_already_requested(job_card_doc)
	if not already:
		return list(payloads or [])
	return [
		p for p in (payloads or [])
		if p.get("item_code") and p.get("item_code") not in already
	]


def _jc_spareparts_payload(row):
	"""Synthetic candidate line for an unlinked Job Card spareparts_requests row."""
	return {
		"name": f"{JC_SPAREPARTS_CHARGE_PREFIX}{row.name}",
		"item_code": row.item_code,
		"item_name": getattr(row, "item_name", None) or "",
		"qty": flt(getattr(row, "qty", None)),
		"service_row": "",
		"warehouse": "",
	}


def _merge_payloads_with_unlinked_jc_rows(payloads, job_card_doc):
	"""Append synthetic lines for unlinked JC rows whose item is not already in payloads."""
	payloads = list(payloads or [])
	covered = {p.get("item_code") for p in payloads if p.get("item_code")}
	for row in _unlinked_spareparts_request_rows(job_card_doc):
		if row.item_code in covered:
			continue
		if not getattr(row, "name", None):
			continue
		payloads.append(_jc_spareparts_payload(row))
		covered.add(row.item_code)
	return payloads


def _split_charge_row_names(charge_row_names):
	"""Split charge_row_names into RO charge names and JC spareparts child row names."""
	if charge_row_names is None or charge_row_names == "":
		return None, None
	if isinstance(charge_row_names, str):
		charge_row_names = frappe.parse_json(charge_row_names)
	if not isinstance(charge_row_names, (list, tuple)):
		frappe.throw(_("charge_row_names must be a list of Repair Order charge row names."))
	ro_names = []
	jc_names = []
	for name in charge_row_names:
		if name is None or name == "":
			continue
		name = str(name)
		if name.startswith(JC_SPAREPARTS_CHARGE_PREFIX):
			jc_names.append(name[len(JC_SPAREPARTS_CHARGE_PREFIX):])
		else:
			ro_names.append(name)
	return ro_names, jc_names


def _mr_items_from_unlinked_jc_rows(job_card_doc, covered_item_codes=None, only_row_names=None):
	"""Build MR line objects from unlinked spareparts_requests rows not already covered."""
	covered_item_codes = set(covered_item_codes or [])
	only_row_names = set(only_row_names) if only_row_names is not None else None
	items = []
	for row in _unlinked_spareparts_request_rows(job_card_doc):
		if only_row_names is not None and getattr(row, "name", None) not in only_row_names:
			continue
		if row.item_code in covered_item_codes:
			continue
		items.append(
			frappe._dict(
				{
					"item": row.item_code,
					"qty": flt(getattr(row, "qty", None)) or 1,
					"uom": getattr(row, "uom", None),
					"warehouse": None,
				}
			)
		)
		covered_item_codes.add(row.item_code)
	return items


def _norm_skill(value: str | None) -> str:
	return (value or "").strip().lower()


def _open_job_count(employee: str, on_date, exclude_job_card: str | None) -> int:
	if not employee or not on_date:
		return 0
	q = """
		SELECT COUNT(*)
		FROM `tabJob Card`
		WHERE technician = %s
		  AND repair_date = %s
		  AND status NOT IN ('Completed', 'Cancelled')
	"""
	params: list = [employee, on_date]
	if exclude_job_card:
		q += " AND name != %s"
		params.append(exclude_job_card)
	return int(frappe.db.sql(q, tuple(params))[0][0] or 0)


def rank_technicians_for_job_card(jc_doc, required_skill_names: list[str]):
	"""Return active employees sorted by fit for ``jc_doc`` and ``required_skill_names``."""
	required_set = {_norm_skill(s) for s in required_skill_names}
	sg = jc_doc.technician_skills_group
	employees = frappe.get_all("Employee", filters={"status": "Active"}, fields=["name", "employee_name"])
	if not employees:
		return []

	skill_rows = frappe.db.sql(
		"""
		SELECT employee, skill_name FROM `tabEmployee Service Skill`
		WHERE IFNULL(employee, '') != '' AND IFNULL(skill_name, '') != ''
		""",
		as_dict=True,
	)
	by_emp: dict[str, set[str]] = {}
	for sr in skill_rows:
		by_emp.setdefault(sr.employee, set()).add(_norm_skill(sr.skill_name))

	completed_rows = frappe.db.sql(
		"""
		SELECT technician, COUNT(*)
		FROM `tabJob Card`
		WHERE technician_skills_group = %s AND status = %s AND IFNULL(technician, '') != ''
		GROUP BY technician
		""",
		(sg, "Completed"),
	)
	completed = {r[0]: int(r[1] or 0) for r in completed_rows}

	any_group = set(
		frappe.get_all(
			"Job Card",
			filters={"technician_skills_group": sg, "technician": ("is", "set")},
			pluck="technician",
		)
	)

	rd = getdate(jc_doc.repair_date) if jc_doc.repair_date else None
	wa = jc_doc.work_area
	jc_name = jc_doc.name or ""

	bay_counts: dict[str, int] = {}
	if wa and rd:
		q = """
			SELECT technician, COUNT(*)
			FROM `tabJob Card`
			WHERE work_area = %s
			  AND repair_date = %s
			  AND status NOT IN ('Completed', 'Cancelled')
			  AND IFNULL(technician, '') != ''
		"""
		params: list = [wa, rd]
		if jc_name:
			q += " AND name != %s"
			params.append(jc_name)
		q += " GROUP BY technician"
		bay_counts = {r[0]: int(r[1] or 0) for r in frappe.db.sql(q, tuple(params))}

	ranked = []
	for emp in employees:
		eid = emp.name
		emp_skills = by_emp.get(eid, set())
		if required_set and emp_skills:
			coverage = len(required_set & emp_skills) / len(required_set)
		elif required_set:
			if completed.get(eid, 0) > 0:
				coverage = 0.85
			elif eid in any_group:
				coverage = 0.45
			else:
				coverage = 0.0
		else:
			coverage = 1.0

		open_jc = _open_job_count(eid, rd, jc_name) if rd else 0
		bay_other = int(bay_counts.get(eid, 0) or 0)
		score = (
			coverage * 1000.0
			+ min(completed.get(eid, 0), 20) * 5.0
			+ bay_other * 15.0
			- open_jc * 25.0
		)
		ranked.append(
			{
				"employee": eid,
				"employee_name": emp.employee_name or eid,
				"skills_match_pct": round(coverage * 100.0, 1),
				"open_jobs_today": open_jc,
				"bay_jobs_same_area": bay_other,
				"score": round(score, 2),
			}
		)

	ranked.sort(key=lambda r: (-r["score"], r["employee_name"], r["employee"]))
	return ranked


def _link_material_request_to_spareparts_rows(job_card_name, material_request_name, item_codes):
	"""Set material_request on Job Card spareparts_requests rows matching item_codes (when empty)."""
	if not job_card_name or not material_request_name or not item_codes:
		return
	item_codes = set(item_codes)
	job_doc = frappe.get_doc("Job Card", job_card_name)
	if not getattr(job_doc, "spareparts_requests", None):
		return
	updated = False
	for row in job_doc.spareparts_requests:
		if row.item_code in item_codes and not row.material_request:
			row.material_request = material_request_name
			updated = True
	if updated:
		if job_doc.docstatus == 1:
			job_doc.flags.ignore_validate_update_after_submit = True
		job_doc.save(ignore_permissions=True)


def _submit_material_request_for_issue(material_request):
	"""Submit the draft Material Issue when the caller may submit it.

	Does not create a Stock Entry and does not post a journal. A caller without
	submit permission keeps the draft and submits that same request manually.
	"""
	if getattr(material_request, "docstatus", 0) != 0:
		return material_request
	if not frappe.has_permission("Material Request", "submit", material_request):
		return material_request
	material_request.submit()
	return material_request


def _create_material_request_from_repair_order(repair_order, job_card, items):
	"""Create Material Request (Material Issue) from Repair Order spareparts. References: job_card, repair_order."""
	from frappe.utils.data import getdate, nowdate

	material_request = frappe.new_doc("Material Request")
	material_request.material_request_type = "Material Issue"
	material_request.job_card = job_card
	material_request.repair_order = repair_order
	material_request.schedule_date = getdate(nowdate())

	raw_default = frappe.db.get_single_value("Service Settings", "default_warehouse")

	try:
		company = service_company(
			_linked_company("Repair Order", repair_order),
			_linked_company("Job Card", job_card),
		)
		default_warehouse = None
		if _line_without_warehouse(items):
			default_warehouse = settings_default(company, raw_default, _warehouse_company(raw_default))
		company = check_warehouses(company, _material_request_warehouses(items, default_warehouse))
		check_charge_warehouses(company, _material_request_warehouse_states(items, default_warehouse))
	except (SparepartsCompanyError, SettingsDefaultError, TemplateWarehouseError) as exc:
		frappe.throw(_(str(exc)))
	material_request.company = company

	for row in items:
		item_code = getattr(row, "item", None)
		if not item_code:
			continue
		warehouse = getattr(row, "warehouse", None) or default_warehouse
		if not warehouse and frappe.db.get_value("Item", item_code, "is_stock_item"):
			frappe.throw(
				_("Warehouse is required for stock item {0}. Set a Warehouse on the Repair Order sparepart line or Default Warehouse in Service Settings.").format(
					frappe.bold(item_code),
				),
			)
		uom = getattr(row, "uom", None) or frappe.db.get_value("Item", item_code, "stock_uom")
		material_request.append("items", {
			"item_code": item_code,
			"qty": row.qty or 1,
			"uom": uom,
			"warehouse": warehouse,
			"schedule_date": material_request.schedule_date,
		})

	material_request.insert()
	return material_request


def _linked_company(doctype, name):
	if not isinstance(name, str) or not name.strip():
		return None
	company = frappe.db.get_value(doctype, name.strip(), "company")
	return company if isinstance(company, str) else None


def _material_request_warehouses(items, default_warehouse):
	rows = []
	for row in items or []:
		warehouse = getattr(row, "warehouse", None) or default_warehouse
		if not isinstance(warehouse, str) or not warehouse.strip():
			continue
		company = frappe.db.get_value("Warehouse", warehouse, "company")
		rows.append((warehouse, company if isinstance(company, str) else None))
	return rows


def _material_request_warehouse_states(items, default_warehouse):
	rows = []
	for row in items or []:
		warehouse = getattr(row, "warehouse", None) or default_warehouse
		if not isinstance(warehouse, str) or not warehouse.strip():
			continue
		owner, disabled, is_group = warehouse_state(warehouse)
		rows.append((warehouse.strip(), owner, disabled, is_group))
	return rows


def _line_without_warehouse(items):
	for row in items or []:
		warehouse = getattr(row, "warehouse", None)
		if not isinstance(warehouse, str) or not warehouse.strip():
			return True
	return False


def _warehouse_company(warehouse):
	if not isinstance(warehouse, str) or not warehouse.strip():
		return None
	company = frappe.db.get_value("Warehouse", warehouse.strip(), "company")
	return company if isinstance(company, str) else None


@frappe.whitelist()
def check_technician_availability(technician, start_date, end_date, docname=None):
	"""Check if technician is available for the given time period (module-level for RPC)."""
	if not technician or not start_date or not end_date:
		return {"available": True, "overlapping_jobs": []}

	start_dt = get_datetime(start_date)
	end_dt = get_datetime(end_date)
	if end_dt <= start_dt:
		return {"available": False, "overlapping_jobs": []}

	filters = [
		["Job Card", "technician", "=", technician],
		["Job Card", "repair_date", "=", getdate(start_dt)],
		["Job Card", "status", "not in", ("Completed", "Cancelled")],
	]
	if docname:
		filters.append(["Job Card", "name", "!=", docname])
	jobs = frappe.get_all(
		"Job Card",
		filters=filters,
		fields=["name", "status", "start_time", "end_time", "expected_completion_date"],
	)
	overlapping = []
	for job in jobs:
		job_start, job_end = job_card_schedule_window(job)
		if not job_start or not job_end:
			continue
		if intervals_overlap(start_dt, end_dt, job_start, job_end):
			overlapping.append((job.name, job.status))

	return {
		"available": len(overlapping) == 0,
		"overlapping_jobs": overlapping
	}


def job_card_window(doc):
	"""Backward-compatible alias for schedule window helpers."""
	return job_card_schedule_window(doc)


def row_window(row, repair_date=None):
	"""Backward-compatible alias; ``repair_date`` is ignored (date comes from row fields)."""
	return job_card_schedule_window(row)
