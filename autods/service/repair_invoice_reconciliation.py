# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read-only repair charge and Sales Invoice comparison for ADR-080.

This module does not import Frappe. It does not post a ledger or rewrite a
Repair Order, a charge, or a Sales Invoice. A charge with no stored payer is
not given one. A blank company is not filled in.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

from autods.service.repair_charge_payer import ChargePayerError, payers_by_charge

_CENT = Decimal("0.01")
_BILL_TYPES = ("Customer", "Insurance", "Warranty")
_HEADER_PARTY = {
	"Customer": "customer",
	"Insurance": "insurance_company",
	"Warranty": "warranty",
}


class PayerComparison(NamedTuple):
	bill_type: str
	bill_to: str
	charge_amount: object
	invoice_amount: object


class RepairInvoiceComparison(NamedTuple):
	compared: bool
	mismatch: bool
	payers: tuple
	mismatches: tuple

	def as_dict(self):
		return {
			"compared": self.compared,
			"mismatch": self.mismatch,
			"payers": [
				{
					"bill_type": row.bill_type,
					"bill_to": row.bill_to,
					"charge_amount": _plain(row.charge_amount),
					"invoice_amount": _plain(row.invoice_amount),
				}
				for row in self.payers
			],
			"mismatches": list(self.mismatches),
		}


def reconcile_repair_invoices(order, charges, invoices, collectible_items=None):
	"""Compare placed charge amounts with Sales Invoices that store this order.

	Only a submitted Repair Order that already stores a company is compared,
	and only when every charge amount is already placed on one payer. The
	result describes a mismatch. It does not rewrite any record.
	"""
	order = order or {}
	company = (order.get("company") or "").strip()
	order_name = (order.get("name") or "").strip()
	if int(order.get("docstatus") or 0) != 1 or not company or not order_name:
		return _skipped()

	placed, assignments = _placed_charges(order, charges)
	if placed is None:
		return _skipped()
	try:
		payers_by_charge(assignments)
	except ChargePayerError:
		return _skipped()

	collectible = {_text(item) for item in (collectible_items or [])}
	collectible.discard("")
	charge_items = {_charge_item(charge) for charge, _payer in placed}
	charge_items.discard("")
	if charge_items & collectible:
		return _skipped()

	charge_totals = {}
	for charge, payer in placed:
		charge_totals[payer] = charge_totals.get(payer, Decimal("0.00")) + _money(charge.get("amount"))

	invoice_totals, messages = _invoice_totals(
		invoices, order_name, company, (order.get("currency") or "").strip(), collectible
	)
	payers = []
	for payer in sorted(set(charge_totals) | set(invoice_totals), key=_payer_sort):
		charge_amount = _money(charge_totals.get(payer, 0))
		invoice_amount = _money(invoice_totals.get(payer, 0))
		payers.append(PayerComparison(payer[0], payer[1], charge_amount, invoice_amount))
		if charge_amount != invoice_amount:
			messages.append(f"{payer[0]} charges for {payer[1]} do not match the Sales Invoices.")
	return RepairInvoiceComparison(True, bool(messages), tuple(payers), tuple(sorted(set(messages))))


def _skipped():
	return RepairInvoiceComparison(False, False, (), ())


def _placed_charges(order, charges):
	placed = []
	assignments = []
	for charge in charges or []:
		if not _billable(charge):
			continue
		payer = _placed_payer(order, charge)
		if payer is None:
			return None, None
		placed.append((charge, payer))
		assignments.append((_text(charge.get("name")), payer))
	return placed, assignments


def _placed_payer(order, charge):
	bill_type = _text(charge.get("bill_type"))
	if bill_type not in _HEADER_PARTY:
		return None
	party = _text(charge.get("bill_to")) or _text(order.get(_HEADER_PARTY[bill_type]))
	if not party:
		return None
	return (bill_type, party)


def _billable(charge):
	value = charge.get("amount")
	if value is None or (isinstance(value, str) and not value.strip()):
		return False
	return _money(value) != Decimal("0.00")


def _invoice_totals(invoices, order_name, company, currency, collectible):
	totals = {}
	messages = []
	for invoice in invoices or []:
		if _text(invoice.get("repair_order")) != order_name:
			continue
		if not _open_invoice(invoice) or _is_return(invoice):
			continue
		label = _text(invoice.get("name")) or "unnamed"
		invoice_company = _text(invoice.get("company"))
		if invoice_company != company:
			owner = invoice_company or "a blank company"
			messages.append(f"Sales Invoice {label} belongs to {owner}, not {company}.")
			continue
		invoice_currency = _text(invoice.get("currency"))
		if currency and invoice_currency and invoice_currency != currency:
			messages.append(f"Sales Invoice {label} is in {invoice_currency}, not {currency}.")
			continue
		bill_type = _text(invoice.get("custom_repair_bill_type"))
		customer = _text(invoice.get("customer"))
		if bill_type not in _BILL_TYPES or not customer:
			messages.append(f"Sales Invoice {label} does not store a payer.")
			continue
		amount, missing = _charge_item_amount(invoice, collectible)
		if missing:
			messages.append(f"Sales Invoice {label} has a line with no amount.")
			continue
		payer = (bill_type, customer)
		totals[payer] = totals.get(payer, Decimal("0.00")) + amount
	return totals, messages


def _charge_item_amount(invoice, collectible):
	total = Decimal("0.00")
	for line in invoice.get("items") or []:
		item_code = _text(line.get("item_code") or line.get("item"))
		if item_code and item_code in collectible:
			continue
		value = line.get("amount")
		if value is None or (isinstance(value, str) and not value.strip()):
			return Decimal("0.00"), True
		total += _money(value)
	return total, False


def _open_invoice(invoice):
	status = invoice.get("docstatus")
	if status is None or status == "":
		return False
	return int(status) in (0, 1)


def _is_return(invoice):
	return invoice.get("is_return") in (1, True, "1")


def _charge_item(charge):
	return _text(charge.get("item") or charge.get("item_code"))


def _payer_sort(payer):
	return (_BILL_TYPES.index(payer[0]), payer[1])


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
