# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read-only insurance fee comparison for ADR-081.

This module does not import Frappe. It does not post a ledger or rewrite a
Repair Order, a fee, or a Sales Invoice. A fee with no stored item is not
given one. A blank company is not filled in.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

_CENT = Decimal("0.01")
_CUSTOMER = "Customer"
_FEES = (
	("insurance_participation_fee", "insurance_participation_item", "Insurance participation fee"),
	("insurance_depreciation_fee", "insurance_depreciation_item", "Insurance depreciation fee"),
	("insurance_other_fees_customer", "insurance_other_fee_item", "Insurance other fees"),
)


class FeeComparison(NamedTuple):
	fee: str
	item: object
	order_amount: object
	invoice_amount: object


class InsuranceFeeComparison(NamedTuple):
	compared: bool
	mismatch: bool
	fees: tuple
	mismatches: tuple

	def as_dict(self):
		return {
			"compared": self.compared,
			"mismatch": self.mismatch,
			"fees": [
				{
					"fee": row.fee,
					"item": row.item,
					"order_amount": _plain(row.order_amount),
					"invoice_amount": _plain(row.invoice_amount),
				}
				for row in self.fees
			],
			"mismatches": list(self.mismatches),
		}


def reconcile_insurance_fees(order, invoices, fee_items=None, charges=None):
	"""Compare stored insurance fee amounts with the customer invoice lines.

	Only a submitted Repair Order that already stores a company is compared.
	A fee amount is placed on the customer already stored on the order. The
	result describes a mismatch. It does not rewrite any record.
	"""
	order = order or {}
	company = _text(order.get("company"))
	order_name = _text(order.get("name"))
	if int(order.get("docstatus") or 0) != 1 or not company or not order_name:
		return _skipped()

	customer = _text(order.get("customer"))
	stored = _stored_fees(order, fee_items)
	if not customer and any(fee["amount"] != Decimal("0.00") for fee in stored):
		return _skipped()

	messages = []
	totals, unknown = _customer_fee_totals(
		invoices,
		order_name,
		company,
		_text(order.get("currency")),
		customer,
		{fee["item"] for fee in stored if fee["item"]},
		messages,
	)
	blocked = _blocked_items(stored, totals, unknown, _charge_items(charges), messages)
	rows = []
	for fee in stored:
		row = _fee_row(fee, totals, unknown, blocked, messages)
		if row is not None:
			rows.append(row)
	return InsuranceFeeComparison(True, bool(messages), tuple(rows), tuple(sorted(set(messages))))


def _skipped():
	return InsuranceFeeComparison(False, False, (), ())


def _stored_fees(order, fee_items):
	items = fee_items or {}
	stored = []
	for amount_field, item_field, label in _FEES:
		stored.append(
			{
				"label": label,
				"amount": _amount(order.get(amount_field)),
				"item": _text(items.get(item_field)),
			}
		)
	return stored


def _fee_row(fee, totals, unknown, blocked, messages):
	amount = fee["amount"]
	item = fee["item"]
	label = fee["label"]
	if not item and amount == Decimal("0.00"):
		return None
	if not item:
		messages.append(f"{label} has no item.")
		return FeeComparison(label, None, amount, None)
	if item in blocked:
		return None
	if item in unknown:
		return FeeComparison(label, item, amount, None)
	invoice_amount = _money(totals.get(item, 0))
	if amount == Decimal("0.00") and invoice_amount == Decimal("0.00"):
		return None
	if amount != invoice_amount:
		messages.append(f"{label} does not match the Sales Invoices.")
	return FeeComparison(label, item, amount, invoice_amount)


def _blocked_items(stored, totals, unknown, charge_items, messages):
	users = {}
	for fee in stored:
		item = fee["item"]
		if not item:
			continue
		if fee["amount"] == Decimal("0.00") and item not in totals and item not in unknown:
			continue
		users.setdefault(item, []).append(fee["label"])
	blocked = set()
	for item, labels in users.items():
		if item not in charge_items and len(labels) < 2:
			continue
		blocked.add(item)
		reason = "a charge" if item in charge_items else "another fee"
		for label in labels:
			messages.append(f"{label} uses {item}, which is also used by {reason}.")
	return blocked


def _charge_items(charges):
	items = set()
	for charge in charges or []:
		if not _billable(charge):
			continue
		item = _text(charge.get("item") or charge.get("item_code"))
		if item:
			items.add(item)
	return items


def _customer_fee_totals(invoices, order_name, company, currency, customer, fee_items, messages):
	totals = {}
	unknown = set()
	if not customer:
		return totals, unknown
	for invoice in invoices or []:
		if _text(invoice.get("repair_order")) != order_name:
			continue
		if not _open_invoice(invoice) or _is_return(invoice):
			continue
		label = _text(invoice.get("name")) or "unnamed"
		if not _same_company(invoice, company, label, messages):
			continue
		if not _same_currency(invoice, currency, label, messages):
			continue
		bill_type = _text(invoice.get("custom_repair_bill_type"))
		invoice_customer = _text(invoice.get("customer"))
		if bill_type != _CUSTOMER or not invoice_customer:
			_note_other_payer(invoice, fee_items, label, bill_type, invoice_customer, messages)
			continue
		if invoice_customer != customer:
			_note_other_customer(invoice, fee_items, label, invoice_customer, messages)
			continue
		_add_fee_lines(invoice, fee_items, label, totals, unknown, messages)
	return totals, unknown


def _same_company(invoice, company, label, messages):
	invoice_company = _text(invoice.get("company"))
	if invoice_company == company:
		return True
	owner = invoice_company or "a blank company"
	messages.append(f"Sales Invoice {label} belongs to {owner}, not {company}.")
	return False


def _same_currency(invoice, currency, label, messages):
	invoice_currency = _text(invoice.get("currency"))
	if not currency or not invoice_currency or invoice_currency == currency:
		return True
	messages.append(f"Sales Invoice {label} is in {invoice_currency}, not {currency}.")
	return False


def _note_other_payer(invoice, fee_items, label, bill_type, invoice_customer, messages):
	if not _has_fee_line(invoice, fee_items):
		return
	if not bill_type or not invoice_customer:
		messages.append(f"Sales Invoice {label} does not store a payer.")
		return
	messages.append(f"Sales Invoice {label} stores a fee item for {bill_type}.")


def _note_other_customer(invoice, fee_items, label, invoice_customer, messages):
	if _has_fee_line(invoice, fee_items):
		messages.append(f"Sales Invoice {label} is for {invoice_customer}.")


def _add_fee_lines(invoice, fee_items, label, totals, unknown, messages):
	for line in invoice.get("items") or []:
		item = _text(line.get("item_code") or line.get("item"))
		if item not in fee_items:
			continue
		value = line.get("amount")
		if value is None or (isinstance(value, str) and not value.strip()):
			unknown.add(item)
			messages.append(f"Sales Invoice {label} has a fee line with no amount.")
			continue
		totals[item] = totals.get(item, Decimal("0.00")) + _money(value)


def _has_fee_line(invoice, fee_items):
	for line in invoice.get("items") or []:
		if _text(line.get("item_code") or line.get("item")) in fee_items:
			return True
	return False


def _billable(charge):
	value = charge.get("amount")
	if value is None or (isinstance(value, str) and not value.strip()):
		return False
	return _money(value) != Decimal("0.00")


def _open_invoice(invoice):
	status = invoice.get("docstatus")
	if status is None or status == "":
		return False
	return int(status) in (0, 1)


def _is_return(invoice):
	return invoice.get("is_return") in (1, True, "1")


def _amount(value):
	if value is None or (isinstance(value, str) and not value.strip()):
		return Decimal("0.00")
	return _money(value)


def _text(value):
	return str(value or "").strip()


def _money(value):
	if isinstance(value, Decimal):
		return value.quantize(_CENT, rounding=ROUND_HALF_UP)
	text = str(0 if value is None else value).strip()
	if not text:
		return Decimal("0.00")
	return Decimal(text).quantize(_CENT, rounding=ROUND_HALF_UP)


def _plain(value):
	if value is None:
		return None
	return format(value, "f")
