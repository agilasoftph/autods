# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.model.mapper import get_mapped_doc
from frappe.utils.data import flt, getdate

from autods.vehicle_sales.mapper_permissions import require_source_read
from autods.vehicle_sales.sales_reporting import SALES_INVOICE_FOR_VSO, billing_status_for_amounts
from autods.vehicle_sales.vehicle_reservation_rules import (
	RESERVE,
	ReservationError,
	other_submitted_order_query,
	reservation_action,
	status_after_order_cancel,
)
from autods.vehicle_sales.vehicle_sales_order_quote_rules import OrderQuoteError, check_order_quote
from autods.vehicle_sales.vehicle_sales_order_quote_unit_rules import (
	OrderQuoteUnitError,
	check_order_quote_unit,
)
from autods.vehicle_sales.vehicle_sales_order_rules import OrderUnitError, check_ordered_unit


class VehicleSalesOrder(Document):
	def validate(self):
		self._set_currency_defaults()
		self._compute_accessory_lines()
		self._compute_totals()
		self._validate_vehicle_unit_status()
		self._check_ordered_unit()
		self._check_order_quote()
		self._check_order_quote_unit()

	def on_submit(self):
		self._check_ordered_unit()
		self._check_order_quote()
		self._check_order_quote_unit()
		self.db_set("status", self._compute_overall_status())
		self._reserve_vehicle_unit()

	def on_cancel(self):
		self.db_set("status", "Cancelled")
		self._release_vehicle_unit()

	def _set_currency_defaults(self):
		if not self.currency and self.company:
			self.currency = frappe.db.get_value("Company", self.company, "default_currency")
		if not self.price_list_currency and self.selling_price_list:
			self.price_list_currency = frappe.db.get_value(
				"Price List", self.selling_price_list, "currency"
			) or self.currency
		if not self.conversion_rate:
			self.conversion_rate = 1
		if not self.plc_conversion_rate:
			self.plc_conversion_rate = 1

	def _compute_accessory_lines(self):
		for row in self.get("accessories") or []:
			qty = flt(row.qty, 2) or 1
			row.qty = qty
			row.amount = flt(qty * flt(row.rate, 2) + flt(row.installation_cost, 2), 2)

	def _compute_totals(self):
		acc_total = sum(flt(r.amount, 2) for r in (self.get("accessories") or []))
		self.accessories_total = acc_total
		self.net_total = flt(self.base_price, 2) + acc_total

		discount = flt(self.discount_amount, 2)
		if not discount and flt(self.additional_discount_percentage):
			discount = flt(self.net_total * flt(self.additional_discount_percentage) / 100, 2)
			self.discount_amount = discount

		taxable = max(self.net_total - discount, 0)
		self.total_taxes_and_charges = self._calculate_taxes(taxable)
		self.grand_total = flt(taxable + self.total_taxes_and_charges, 2)
		try:
			from frappe.utils.data import money_in_words

			self.in_words = money_in_words(self.grand_total, self.currency)
		except Exception:
			self.in_words = None

	def _calculate_taxes(self, taxable):
		total = 0.0
		for row in self.get("taxes") or []:
			rate = flt(row.rate, 6)
			if row.charge_type == "On Net Total":
				row.tax_amount = flt(taxable * rate / 100, 2)
			elif row.charge_type == "Actual":
				row.tax_amount = flt(row.tax_amount, 2)
			else:
				row.tax_amount = flt(row.tax_amount, 2)
			row.base_tax_amount = flt(row.tax_amount * flt(self.conversion_rate or 1), 2)
			total += flt(row.tax_amount, 2)
			row.total = flt(taxable + total, 2)
			row.base_total = flt(row.total * flt(self.conversion_rate or 1), 2)
		return flt(total, 2)

	def _check_ordered_unit(self):
		"""Reject another company's unit or a customer-owned unit. Write nothing on the unit."""
		name = (self.vehicle_unit or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Vehicle Unit", name, ["ownership", "company"], as_dict=True)
		try:
			check_ordered_unit(
				name,
				row.ownership if row else None,
				row.company if row else None,
				self.company,
				bool(row),
			)
		except OrderUnitError as exc:
			frappe.throw(_(str(exc)))

	def _check_order_quote(self):
		"""Reject a quote of another company. Write nothing on the order or the quote."""
		name = (self.vehicle_sales_quote or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Vehicle Sales Quote", name, ["company"], as_dict=True)
		try:
			check_order_quote(
				name,
				row.company if row else None,
				self.company,
				bool(row),
			)
		except OrderQuoteError as exc:
			frappe.throw(_(str(exc)))

	def _check_order_quote_unit(self):
		"""Reject a quote that names another unit. Write nothing on the order or the quote."""
		name = (self.vehicle_sales_quote or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Vehicle Sales Quote", name, ["vehicle_unit"], as_dict=True)
		try:
			check_order_quote_unit(
				name,
				row.vehicle_unit if row else None,
				self.vehicle_unit,
				bool(row),
			)
		except OrderQuoteUnitError as exc:
			frappe.throw(_(str(exc)))

	def _validate_vehicle_unit_status(self):
		if not self.vehicle_unit:
			if self.docstatus == 1:
				frappe.throw(_("Select a Vehicle Unit before reserving this order."))
			return
		self._assert_vehicle_reservation(lock=self.docstatus == 1)

	def _reserve_vehicle_unit(self):
		if not self.vehicle_unit:
			frappe.throw(_("Select a Vehicle Unit before reserving this order."))
		action = self._assert_vehicle_reservation(lock=True)
		if action == RESERVE:
			frappe.db.set_value(
				"Vehicle Unit",
				self.vehicle_unit,
				{"status": "Reserved", "customer": self.customer},
			)

	def _assert_vehicle_reservation(self, lock):
		"""Reject a second submitted order for this Vehicle Unit.

		Submit locks the unit row first, then locks the other submitted order
		row when one exists. A concurrent submit waits and then sees that order.
		"""
		status = frappe.db.get_value(
			"Vehicle Unit",
			self.vehicle_unit,
			"status",
			for_update=lock,
		)
		rows = frappe.db.sql(
			other_submitted_order_query(lock),
			(self.vehicle_unit, getattr(self, "name", None) or ""),
		)
		try:
			return reservation_action(self.vehicle_unit, status, [row[0] for row in rows])
		except ReservationError as exc:
			frappe.throw(_(str(exc)))

	def _release_vehicle_unit(self):
		"""Release this order's hold only when no other submitted order remains.

		Submitted Vehicle Sales Orders that name the unit are the reservation
		source. Sold and every status other than Reserved stay as they are.
		The customer on the unit is left in place.
		"""
		if not self.vehicle_unit:
			return
		current = frappe.db.get_value(
			"Vehicle Unit",
			self.vehicle_unit,
			"status",
			for_update=True,
		)
		other_submitted_order = False
		if current == "Reserved":
			rows = frappe.db.sql(
				other_submitted_order_query(True),
				(self.vehicle_unit, getattr(self, "name", None) or ""),
			)
			other_submitted_order = bool(rows)
		next_status = status_after_order_cancel(current, other_submitted_order)
		if next_status:
			frappe.db.set_value("Vehicle Unit", self.vehicle_unit, {"status": next_status})

	def _compute_overall_status(self):
		"""Compute overall status from delivery_status + billing_status."""
		ds = self.delivery_status or "Not Delivered"
		bs = self.billing_status or "Not Billed"
		if ds == "Delivered" and bs == "Fully Billed":
			return "Completed"
		if ds == "Delivered" and bs != "Fully Billed":
			return "To Bill"
		if ds != "Delivered" and bs == "Fully Billed":
			return "To Deliver"
		return "To Deliver and Bill"

	def update_delivery_status(self):
		"""Recompute delivery_status from existing Vehicle Delivery Notes."""
		delivered = frappe.db.exists(
			"Vehicle Delivery Note",
			{"vehicle_sales_order": self.name, "docstatus": 1},
		)
		new_status = "Delivered" if delivered else "Not Delivered"
		self.db_set("delivery_status", new_status)
		self.db_set("status", self._compute_overall_status())

	def update_billing_status(self):
		"""Recompute billing_status from Sales Invoices linked to this VSO."""
		if not frappe.get_meta("Sales Invoice").has_field("vehicle_sales_order"):
			return
		billed = frappe.db.sql(SALES_INVOICE_FOR_VSO, {"name": self.name})
		billed_total = flt(billed[0][0]) if billed else 0
		new_status = billing_status_for_amounts(billed_total, self.grand_total)
		self.db_set("billing_status", new_status)
		self.db_set("status", self._compute_overall_status())


@frappe.whitelist()
def make_vehicle_delivery_note(source_name, target_doc=None):
	"""Map a Vehicle Sales Order to a Vehicle Delivery Note."""
	require_source_read("Vehicle Sales Order", source_name)

	def update_item(source, target, source_parent):
		target.amount = source.amount

	def postprocess(source, target):
		target.posting_date = frappe.utils.getdate()
		target.vehicle_sales_order = source.name
		target.naming_series = "VDN-.YYYY.-"
		target.status = "Draft"

	doc = get_mapped_doc(
		"Vehicle Sales Order",
		source_name,
		{
			"Vehicle Sales Order": {
				"doctype": "Vehicle Delivery Note",
				"field_map": {
					"name": "vehicle_sales_order",
				},
				"validation": {"docstatus": ["=", 1]},
			},
			"Vehicle Sales Order Accessory": {
				"doctype": "Vehicle Delivery Note Accessory",
				"field_map": {},
				"postprocess": update_item,
			},
		},
		target_doc,
		postprocess,
	)
	return doc


@frappe.whitelist()
def make_sales_invoice(source_name, target_doc=None):
	"""Map a Vehicle Sales Order to a standard Sales Invoice (one item line: vehicle item)."""
	from frappe.model.mapper import get_mapped_doc

	require_source_read("Vehicle Sales Order", source_name)

	def postprocess(src, target):
		target.vehicle_unit = src.vehicle_unit
		target.vehicle_sales_order = src.name
		target.custom_vehicle_sales = 1
		target.update_stock = 0
		target.due_date = frappe.utils.add_days(frappe.utils.getdate(), 30)
		# Single line for the vehicle (qty=1, rate=grand_total - taxes ideally; here we use net_total after discount)
		taxable = max(flt(src.net_total) - flt(src.discount_amount), 0)
		target.append(
			"items",
			{
				"item_code": src.item,
				"item_name": src.item_name,
				"description": "{0} - VIN {1}".format(src.item_name or src.item, src.chassis_number or src.vehicle_unit),
				"qty": 1,
				"uom": frappe.db.get_value("Item", src.item, "stock_uom") if src.item else "Nos",
				"rate": taxable,
				"amount": taxable,
			},
		)
		# Carry tax template
		if src.taxes_and_charges:
			target.taxes_and_charges = src.taxes_and_charges

	doc = get_mapped_doc(
		"Vehicle Sales Order",
		source_name,
		{
			"Vehicle Sales Order": {
				"doctype": "Sales Invoice",
				"field_map": {
					"customer": "customer",
					"company": "company",
					"currency": "currency",
					"conversion_rate": "conversion_rate",
					"selling_price_list": "selling_price_list",
					"price_list_currency": "price_list_currency",
					"plc_conversion_rate": "plc_conversion_rate",
					"customer_address": "customer_address",
					"contact_person": "contact_person",
					"shipping_address_name": "shipping_address_name",
					"name": "vehicle_sales_order",
				},
				"validation": {"docstatus": ["=", 1]},
			},
		},
		target_doc,
		postprocess,
	)
	return doc
