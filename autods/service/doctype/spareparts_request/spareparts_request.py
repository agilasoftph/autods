# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils.data import getdate, now, nowdate

from autods.service.spareparts_company_rules import (
	SparepartsCompanyError,
	check_warehouses,
	service_company,
)
from autods.service.spareparts_job_card_company_rules import (
	SparepartsJobCardCompanyError,
	check_spareparts_job_card_company,
)
from autods.service.spareparts_job_card_order_rules import (
	SparepartsJobCardOrderError,
	check_spareparts_job_card_order,
)
from autods.service.spareparts_repair_order_company_rules import (
	SparepartsRepairOrderCompanyError,
	check_spareparts_repair_order_company,
)
from autods.service.template_charges import warehouse_state
from autods.service.template_warehouse_rules import TemplateWarehouseError, check_charge_warehouses


class SparepartsRequest(Document):
	def validate(self):
		if not self.requested_date:
			self.requested_date = now()
		if not self.requested_by:
			self.requested_by = frappe.session.user
		self._check_spareparts_job_card_company()
		self._check_spareparts_repair_order_company()
		self._set_service_company()
		self._check_spareparts_job_card_order()

	def before_submit(self):
		self._check_spareparts_job_card_company()
		self._check_spareparts_repair_order_company()
		self._check_spareparts_job_card_order()

	def _check_spareparts_job_card_company(self):
		"""Reject a Job Card of another company. Write nothing on the request or the Job Card."""
		name = (self.job_card or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Job Card", name, ["company"], as_dict=True)
		try:
			check_spareparts_job_card_company(
				name,
				row.company if row else None,
				self.company,
				bool(row),
			)
		except SparepartsJobCardCompanyError as exc:
			frappe.throw(_(str(exc)))

	def _check_spareparts_repair_order_company(self):
		"""Reject a Repair Order of another company. Write nothing on the request or the Repair Order."""
		name = (self.repair_order or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Repair Order", name, ["company"], as_dict=True)
		try:
			check_spareparts_repair_order_company(
				name,
				row.company if row else None,
				self.company,
				bool(row),
			)
		except SparepartsRepairOrderCompanyError as exc:
			frappe.throw(_(str(exc)))

	def _check_spareparts_job_card_order(self):
		"""Reject a Job Card of another Repair Order. Write nothing on the request or the Job Card."""
		job_card = (self.job_card or "").strip()
		repair_order = (self.repair_order or "").strip()
		if not job_card or not repair_order:
			return
		row = frappe.db.get_value("Job Card", job_card, ["repair_order"], as_dict=True)
		try:
			check_spareparts_job_card_order(
				job_card,
				row.repair_order if row else None,
				repair_order,
				bool(row),
			)
		except SparepartsJobCardOrderError as exc:
			frappe.throw(_(str(exc)))

	def _set_service_company(self):
		try:
			self.company = service_company(
				_linked_company("Repair Order", self.repair_order),
				_linked_company("Job Card", self.job_card),
			)
		except SparepartsCompanyError as exc:
			frappe.throw(_(str(exc)))

	@frappe.whitelist()
	def make_material_request(self):
		"""Create Material Request (Material Issue) from this Spareparts Request for Stock module.
		Sets job_card and spareparts_request on the Material Request for proper referencing.
		"""
		if not self.items:
			frappe.throw(_("Please add items to the request"))

		material_request = create_material_request_from_spareparts_request(
			self, job_card=getattr(self, "job_card", None)
		)
		frappe.msgprint(_("Material Request {0} created for issue.").format(
			frappe.bold(material_request.name)
		))
		return {"doctype": material_request.doctype, "name": material_request.name}


def create_material_request_from_spareparts_request(spareparts_request, job_card=None):
	"""Create a Material Request (Material Issue) from a Spareparts Request with proper references."""
	material_request = frappe.new_doc("Material Request")
	material_request.material_request_type = "Material Issue"
	material_request.job_card = job_card or getattr(spareparts_request, "job_card", None)
	material_request.spareparts_request = spareparts_request.name
	material_request.schedule_date = getdate(nowdate())

	try:
		company = service_company(
			_linked_company("Repair Order", getattr(spareparts_request, "repair_order", None)),
			_linked_company("Job Card", material_request.job_card),
		)
		company = check_warehouses(company, _warehouse_companies(spareparts_request.items))
		check_charge_warehouses(company, _warehouse_states(spareparts_request.items))
	except (SparepartsCompanyError, TemplateWarehouseError) as exc:
		frappe.throw(_(str(exc)))
	material_request.company = company

	for item in spareparts_request.items:
		uom = item.get("uom") or frappe.db.get_value("Item", item.item_code, "stock_uom")
		material_request.append("items", {
			"item_code": item.item_code,
			"qty": item.qty,
			"uom": uom,
			"warehouse": item.get("warehouse"),
			"schedule_date": material_request.schedule_date,
		})

	material_request.insert()
	return material_request


def _linked_company(doctype, name):
	if not isinstance(name, str) or not name.strip():
		return None
	company = frappe.db.get_value(doctype, name.strip(), "company")
	return company if isinstance(company, str) else None


def _warehouse_companies(items):
	rows = []
	for item in items or []:
		warehouse = item.get("warehouse") if hasattr(item, "get") else None
		if not isinstance(warehouse, str) or not warehouse.strip():
			continue
		company = frappe.db.get_value("Warehouse", warehouse, "company")
		rows.append((warehouse, company if isinstance(company, str) else None))
	return rows


def _warehouse_states(items):
	rows = []
	for item in items or []:
		warehouse = item.get("warehouse") if hasattr(item, "get") else None
		if not isinstance(warehouse, str) or not warehouse.strip():
			continue
		owner, disabled, is_group = warehouse_state(warehouse)
		rows.append((warehouse.strip(), owner, disabled, is_group))
	return rows
