# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.model.mapper import get_mapped_doc
from frappe.utils.data import flt, getdate

from autods.vehicle_sales.mapper_permissions import require_source_read
from autods.vehicle_sales.vehicle_sales_quote_history_rules import (
	TIMELINE_LINKS,
	QuoteHistoryError,
	check_quote_delete,
	quote_series_to_keep,
	series_current_after_delete,
)
from autods.vehicle_sales.vehicle_sales_quote_rules import (
	QuoteUnitError,
	check_quoted_unit,
	check_quoted_unit_status,
)


class VehicleSalesQuote(Document):
	def validate(self):
		self._set_allocation_status()
		self._set_currency_defaults()
		self._compute_accessory_lines()
		self._compute_totals()
		self._set_status_on_validate()
		self._check_quoted_unit()

	def _set_allocation_status(self):
		"""Unallocated until a Vehicle Unit is chosen. The order still reserves a unit."""
		self.allocation_status = "Allocated" if self.vehicle_unit else "Unallocated"

	def on_submit(self):
		self._check_quoted_unit()
		self.db_set("status", "Open")
		self._update_opportunity_status("Quotation")

	def on_cancel(self):
		self.db_set("status", "Cancelled")
		self._update_opportunity_status("Open")

	def on_trash(self):
		"""Keep a cancelled quote. History is cleared only after the delete succeeds."""
		if frappe.flags.in_migrate or frappe.flags.in_patch:
			return
		try:
			check_quote_delete(self.name, self.docstatus)
		except QuoteHistoryError as exc:
			frappe.throw(_(str(exc)))

	def after_delete(self):
		"""Clear this quote's history and keep the deleted draft number."""
		self._clear_quote_history()
		kept = quote_series_to_keep(self.name)
		if not kept:
			return
		prefix, count = kept
		current = frappe.db.sql("SELECT `current` FROM `tabSeries` WHERE `name`=%s", prefix)
		if not current:
			return
		kept_current = series_current_after_delete(current[0][0], count)
		if kept_current != current[0][0]:
			frappe.db.sql("UPDATE `tabSeries` SET `current`=%s WHERE `name`=%s", (kept_current, prefix))

	def _clear_quote_history(self):
		"""Drop timeline rows for this quote name in the same delete."""
		for doctype, doctype_field, name_field in TIMELINE_LINKS:
			if not frappe.db.table_exists(doctype):
				continue
			frappe.db.delete(doctype, {doctype_field: self.doctype, name_field: self.name})

	def _update_opportunity_status(self, status):
		if not self.opportunity or not frappe.db.exists("Opportunity", self.opportunity):
			return
		opp = frappe.get_doc("Opportunity", self.opportunity)
		opp.set_status(status=status, update=True)

	def _check_quoted_unit(self):
		"""Reject another company's unit, a customer-owned unit, or a Sold unit. Write nothing on the unit."""
		name = (self.vehicle_unit or "").strip()
		if not name:
			return
		row = frappe.db.get_value(
			"Vehicle Unit", name, ["ownership", "company", "status"], as_dict=True
		)
		try:
			check_quoted_unit(
				name,
				row.ownership if row else None,
				row.company if row else None,
				self.company,
				bool(row),
			)
			check_quoted_unit_status(name, row.status if row else None)
		except QuoteUnitError as exc:
			frappe.throw(_(str(exc)))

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
		"""Calculate row tax_amount and total for the simple ad-valorem rows."""
		total = 0.0
		for row in self.get("taxes") or []:
			rate = flt(row.rate, 6)
			if row.charge_type in ("On Net Total", "Actual"):
				if row.charge_type == "On Net Total":
					row.tax_amount = flt(taxable * rate / 100, 2)
				else:
					row.tax_amount = flt(row.tax_amount, 2)
			else:
				row.tax_amount = flt(row.tax_amount, 2)
			row.base_tax_amount = flt(row.tax_amount * flt(self.conversion_rate or 1), 2)
			total += flt(row.tax_amount, 2)
			row.total = flt(taxable + total, 2)
			row.base_total = flt(row.total * flt(self.conversion_rate or 1), 2)
		return flt(total, 2)

	def _set_status_on_validate(self):
		if self.docstatus == 0 and not self.status:
			self.status = "Draft"
		if self.valid_till and getdate(self.valid_till) < getdate() and self.status not in ("Ordered", "Cancelled", "Lost"):
			self.status = "Expired"


@frappe.whitelist()
def make_from_opportunity(source_name, target_doc=None):
	"""Map an Opportunity to a Vehicle Sales Quote.

	Customer (`party_name`) is copied only when Opportunity From is Customer.
	Lead / Prospect party names are never written into the Customer Link field.
	"""
	require_source_read("Opportunity", source_name)

	def postprocess(source, target):
		target.naming_series = target.naming_series or "VSQ-.YYYY.-"
		target.transaction_date = target.transaction_date or frappe.utils.getdate()
		target.status = target.status or "Draft"
		target.order_type = target.order_type or "Sales"
		target.opportunity = source.name

		if source.opportunity_from != "Customer":
			target.party_name = None
			target.customer_name = None

	doc = get_mapped_doc(
		"Opportunity",
		source_name,
		{
			"Opportunity": {
				"doctype": "Vehicle Sales Quote",
				"field_map": {
					"name": "opportunity",
					"company": "company",
					"currency": "currency",
					"conversion_rate": "conversion_rate",
					"contact_person": "contact_person",
					"customer_address": "customer_address",
					"contact_email": "contact_email",
					"contact_mobile": "contact_mobile",
				},
				"field_no_map": ["party_name", "customer_name"],
			},
		},
		target_doc,
		postprocess,
	)

	# Map Customer only when Opportunity From is Customer (after field_no_map).
	source = frappe.get_doc("Opportunity", source_name)
	if source.opportunity_from == "Customer" and source.party_name:
		doc.party_name = source.party_name
		doc.customer_name = source.customer_name

	return doc


@frappe.whitelist()
def make_from_lead(source_name, target_doc=None):
	"""Map a Lead to a Vehicle Sales Quote.

	Customer (`party_name`) is left empty — Lead is not a Customer.
	Contact email / mobile are copied when present.
	"""
	require_source_read("Lead", source_name)

	def postprocess(source, target):
		target.naming_series = target.naming_series or "VSQ-.YYYY.-"
		target.transaction_date = target.transaction_date or frappe.utils.getdate()
		target.status = target.status or "Draft"
		target.order_type = target.order_type or "Sales"
		target.company = target.company or frappe.defaults.get_user_default("Company")
		target.party_name = None
		target.customer_name = None
		target.contact_email = source.email_id or target.contact_email
		target.contact_mobile = source.mobile_no or target.contact_mobile

	return get_mapped_doc(
		"Lead",
		source_name,
		{
			"Lead": {
				"doctype": "Vehicle Sales Quote",
				"field_no_map": ["party_name", "customer_name", "opportunity"],
			},
		},
		target_doc,
		postprocess,
	)


@frappe.whitelist()
def make_from_prospect(source_name, target_doc=None):
	"""Map a Prospect to a Vehicle Sales Quote.

	Customer (`party_name`) is left empty — Prospect is not a Customer.
	"""
	require_source_read("Prospect", source_name)

	def postprocess(source, target):
		target.naming_series = target.naming_series or "VSQ-.YYYY.-"
		target.transaction_date = target.transaction_date or frappe.utils.getdate()
		target.status = target.status or "Draft"
		target.order_type = target.order_type or "Sales"
		target.company = source.company or target.company or frappe.defaults.get_user_default("Company")
		target.party_name = None
		target.customer_name = None

	return get_mapped_doc(
		"Prospect",
		source_name,
		{
			"Prospect": {
				"doctype": "Vehicle Sales Quote",
				"field_no_map": ["party_name", "customer_name", "opportunity"],
			},
		},
		target_doc,
		postprocess,
	)


@frappe.whitelist()
def make_from_customer(source_name, target_doc=None):
	"""Map a Customer to a Vehicle Sales Quote with party_name prefilled."""
	require_source_read("Customer", source_name)

	def postprocess(source, target):
		target.naming_series = target.naming_series or "VSQ-.YYYY.-"
		target.transaction_date = target.transaction_date or frappe.utils.getdate()
		target.status = target.status or "Draft"
		target.order_type = target.order_type or "Sales"
		target.company = target.company or frappe.defaults.get_user_default("Company")
		target.party_name = source.name
		target.customer_name = source.customer_name
		if source.default_currency:
			target.currency = source.default_currency

	return get_mapped_doc(
		"Customer",
		source_name,
		{
			"Customer": {
				"doctype": "Vehicle Sales Quote",
				"field_map": {"name": "party_name"},
				"field_no_map": ["opportunity"],
			},
		},
		target_doc,
		postprocess,
	)


@frappe.whitelist()
def make_sales_order(source_name, target_doc=None):
	"""Map a Vehicle Sales Quote to a Vehicle Sales Order."""
	require_source_read("Vehicle Sales Quote", source_name)

	def update_item(source, target, source_parent):
		target.amount = source.amount

	def postprocess(source, target):
		target.transaction_date = frappe.utils.getdate()
		target.delivery_date = frappe.utils.add_days(frappe.utils.getdate(), 7)
		target.vehicle_sales_quote = source.name
		target.naming_series = "VSO-.YYYY.-"
		target.status = "Draft"
		target.delivery_status = "Not Delivered"
		target.billing_status = "Not Billed"

	doc = get_mapped_doc(
		"Vehicle Sales Quote",
		source_name,
		{
			"Vehicle Sales Quote": {
				"doctype": "Vehicle Sales Order",
				"field_map": {
					"name": "vehicle_sales_quote",
					"party_name": "customer",
				},
				"validation": {"docstatus": ["=", 1]},
			},
			"Vehicle Sales Quote Accessory": {
				"doctype": "Vehicle Sales Order Accessory",
				"field_map": {},
				"postprocess": update_item,
			},
		},
		target_doc,
		postprocess,
	)
	return doc
