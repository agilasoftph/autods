# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt
"""Purchase Invoice debit for a vehicle that Vehicle Receiving already posted.

The receiving journal debits vehicle inventory and credits stock received but
not billed. The supplier invoice debits that clearing account only when that
journal is submitted. A draft journal leaves the account unchanged and stops
the invoice. Delivery still posts cost of goods on the Vehicle Delivery Note.
"""


def journal_debit_state(docstatus):
	"""Whether the receiving journal has posted the inventory debit.

	Integer 1 is posted. Integer 0 is draft. Cancelled, missing, and every
	other value do not own the debit.
	"""
	if isinstance(docstatus, bool) or not isinstance(docstatus, int):
		return "none"
	if docstatus == 1:
		return "posted"
	if docstatus == 0:
		return "draft"
	return "none"


def _serials(serial_no):
	if not serial_no:
		return []
	text = str(serial_no).replace(",", "\n")
	return [part.strip() for part in text.split("\n") if part.strip()]


def matching_receivings(
	receivings,
	*,
	item_code,
	company,
	purchase_order=None,
	supplier=None,
	serial_no=None,
):
	"""Submitted receivings whose journal owns the inventory debit for this line."""
	pool = [
		row
		for row in receivings or []
		if row.get("item") == item_code and row.get("company") == company and row.get("journal_owns_debit")
	]
	if not pool:
		return []
	serials = _serials(serial_no)
	if serials:
		return [
			row
			for row in pool
			if (row.get("chassis_number") or "").strip() in serials
			or (row.get("vehicle_unit") or "").strip() in serials
		]
	if purchase_order:
		po_matches = [row for row in pool if row.get("purchase_order") == purchase_order]
		if po_matches:
			return po_matches
	if supplier:
		return [row for row in pool if row.get("supplier") == supplier]
	return []


def debit_account(expense_account, receivings, company_inventory=None, company_clearing=None):
	"""Account a Purchase Invoice line should debit.

	Returns the clearing account when the line would debit vehicle inventory
	for a unit the receiving journal already posted. Returns None when that
	debit must be stopped and no clearing account is configured. Any other
	expense account is unchanged.
	"""
	if not receivings:
		return expense_account

	def _clearing(row):
		return row.get("stock_received_but_not_billed") or company_clearing

	for row in receivings:
		inventory = row.get("vehicle_inventory_account")
		if expense_account and inventory and expense_account == inventory:
			return _clearing(row) or None
	if company_inventory and expense_account == company_inventory:
		for row in receivings:
			clearing = _clearing(row)
			if clearing:
				return clearing
		return None
	return expense_account


def matching_drafts(
	receivings,
	*,
	item_code,
	company,
	purchase_order=None,
	supplier=None,
	serial_no=None,
):
	"""Receivings whose journal is still a draft for this line."""
	pool = [
		row
		for row in receivings or []
		if row.get("item") == item_code
		and row.get("company") == company
		and row.get("journal_debit_state") == "draft"
	]
	if not pool:
		return []
	serials = _serials(serial_no)
	if serials:
		return [
			row
			for row in pool
			if (row.get("chassis_number") or "").strip() in serials
			or (row.get("vehicle_unit") or "").strip() in serials
		]
	if purchase_order:
		po_matches = [row for row in pool if row.get("purchase_order") == purchase_order]
		if po_matches:
			return po_matches
	if supplier:
		return [row for row in pool if row.get("supplier") == supplier]
	return []


def inventory_hold(
	item_code,
	expense_account,
	receivings,
	*,
	company,
	purchase_order=None,
	supplier=None,
	serial_no=None,
	company_inventory=None,
):
	"""Draft journal that must stop this line before any clearing redirect.

	The hold names the item and the journal. Any other expense account is
	not a hold.
	"""
	if not expense_account:
		return None
	drafts = matching_drafts(
		receivings,
		item_code=item_code,
		company=company,
		purchase_order=purchase_order,
		supplier=supplier,
		serial_no=serial_no,
	)
	for row in drafts:
		inventory = row.get("vehicle_inventory_account")
		on_receiving = bool(inventory) and expense_account == inventory
		on_company = bool(company_inventory) and expense_account == company_inventory
		if on_receiving or on_company:
			return {"item_code": item_code, "journal_entry": row.get("journal_entry")}
	return None


def apply_inventory_guard(
	doc,
	receivings,
	vehicle_item_codes,
	company_inventory=None,
	company_clearing=None,
):
	"""Point received-vehicle lines at the clearing account.

	Returns a hold when a draft journal matches a line that would debit
	vehicle inventory. That line keeps its account. A draft wins over a
	posted journal on the same line. Returns the item code when a posted
	journal would debit vehicle inventory and no clearing account exists.
	Returns None when the invoice can post.
	"""
	vehicle_item_codes = set(vehicle_item_codes or [])
	for row in doc.get("items") or []:
		item_code = row.get("item_code")
		if item_code not in vehicle_item_codes:
			continue
		hold = inventory_hold(
			item_code,
			row.get("expense_account"),
			receivings,
			company=doc.get("company"),
			purchase_order=row.get("purchase_order"),
			supplier=doc.get("supplier"),
			serial_no=row.get("serial_no"),
			company_inventory=company_inventory,
		)
		if hold:
			return hold
		matched = matching_receivings(
			receivings,
			item_code=item_code,
			company=doc.get("company"),
			purchase_order=row.get("purchase_order"),
			supplier=doc.get("supplier"),
			serial_no=row.get("serial_no"),
		)
		revised = debit_account(
			row.get("expense_account"),
			matched,
			company_inventory=company_inventory,
			company_clearing=company_clearing,
		)
		if revised is None:
			return item_code
		if revised != row.get("expense_account"):
			row.expense_account = revised
	return None


def guard_purchase_invoice_inventory(doc, event=None):
	"""Validate hook: a received vehicle is not debited to inventory again."""
	import frappe
	from frappe import _

	from autods.vehicle_sales.doctype.vehicle_sales_settings.vehicle_sales_settings import (
		get_company_settings,
	)

	items = [row for row in (doc.get("items") or []) if row.get("item_code")]
	if not items or not doc.get("company"):
		return
	if not frappe.get_meta("Item").has_field("custom_vehicle_item"):
		return
	codes = list({row.item_code for row in items})
	vehicle_codes = set(
		frappe.get_all(
			"Item",
			filters={"name": ["in", codes], "custom_vehicle_item": 1},
			pluck="name",
		)
	)
	if not vehicle_codes:
		return
	raw = frappe.get_all(
		"Vehicle Receiving",
		filters={
			"docstatus": 1,
			"company": doc.company,
			"item": ["in", list(vehicle_codes)],
			"journal_entry": ["is", "set"],
		},
		fields=[
			"item",
			"company",
			"supplier",
			"purchase_order",
			"vehicle_unit",
			"chassis_number",
			"journal_entry",
			"vehicle_inventory_account",
			"stock_received_but_not_billed",
		],
	)
	if not raw:
		return
	journal_names = [row.journal_entry for row in raw if row.journal_entry]
	if not journal_names:
		return
	journal_status = {
		row.name: row.docstatus
		for row in frappe.get_all(
			"Journal Entry",
			filters={"name": ["in", journal_names]},
			fields=["name", "docstatus"],
		)
	}
	receivings = []
	for row in raw:
		state = journal_debit_state(journal_status.get(row.journal_entry))
		receivings.append(
			{
				"item": row.item,
				"company": row.company,
				"supplier": row.supplier,
				"purchase_order": row.purchase_order,
				"vehicle_unit": row.vehicle_unit,
				"chassis_number": row.chassis_number,
				"vehicle_inventory_account": row.vehicle_inventory_account,
				"stock_received_but_not_billed": row.stock_received_but_not_billed,
				"journal_entry": row.journal_entry,
				"journal_debit_state": state,
				"journal_owns_debit": state == "posted",
			}
		)
	company = get_company_settings(doc.company)
	blocked = apply_inventory_guard(
		doc,
		receivings,
		vehicle_codes,
		company_inventory=company.get("default_vehicle_inventory_account"),
		company_clearing=company.get("default_stock_received_but_not_billed"),
	)
	if isinstance(blocked, dict):
		frappe.throw(
			_("Journal Entry {0} is a draft for {1}. Submit it or cancel it, then bill again.").format(
				blocked.get("journal_entry"), blocked.get("item_code")
			)
		)
	if blocked:
		frappe.throw(
			_(
				"Purchase Invoice for {0} cannot debit vehicle inventory. "
				"Vehicle Receiving already posted that debit. "
				"Set Stock Received But Not Billed, then bill that account."
			).format(blocked)
		)
