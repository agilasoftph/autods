# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Compare a Material Receipt with the Stock Ledger Entry rows it posted.

The movement quantity is the transfer quantity stored on the Stock Entry
lines. The ledger quantity is the stored actual quantity at the target
warehouse. A Material Receipt stores a positive stock ledger quantity. A
blank company is not filled from a ledger row. A blank warehouse is not
filled from another warehouse. This module does not insert a Stock Ledger
Entry and does not rewrite a stock entry.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple


class StockReceiptLedgerComparison(NamedTuple):
	compared: bool
	mismatch: bool
	movement_qty: object
	ledger_qty: object
	mismatches: tuple

	def as_dict(self):
		return {
			"compared": self.compared,
			"mismatch": self.mismatch,
			"movement_qty": _text_qty(self.movement_qty),
			"ledger_qty": _text_qty(self.ledger_qty),
			"mismatches": list(self.mismatches),
		}


def reconcile_stock_receipt_ledger(stock_entry, lines, ledger_rows):
	"""Return the read-only Material Receipt comparison for one Stock Entry."""
	stock_entry = stock_entry or {}
	if int(stock_entry.get("docstatus") or 0) != 1:
		return _skipped()
	company = _text(stock_entry.get("company"))
	if not company:
		return _skipped()
	if _text(stock_entry.get("purpose")) != "Material Receipt":
		return _skipped()

	name = _text(stock_entry.get("name")) or "Stock Entry"
	movement, targets, messages = _movement(name, lines or [])
	ledger, included = _ledger(name, company, targets, ledger_rows or [], messages)
	items = set(movement) | set(ledger)
	for item in sorted(items):
		if movement.get(item, _ZERO) != ledger.get(item, _ZERO):
			messages.append(f"Item {item} quantity does not match the Stock Ledger.")
	if movement and not included:
		messages.append(f"Stock Entry {name} has no Stock Ledger Entry.")
	return StockReceiptLedgerComparison(
		compared=True,
		mismatch=bool(messages),
		movement_qty=sum(movement.values(), _ZERO),
		ledger_qty=sum(ledger.values(), _ZERO),
		mismatches=tuple(messages),
	)


def _movement(name, lines):
	movement = {}
	targets = {}
	messages = []
	for line in lines:
		line = line or {}
		item = _text(line.get("item_code"))
		if not item:
			messages.append(f"Stock Entry {name} has a line with no item.")
			continue
		target = _text(line.get("t_warehouse"))
		if not target:
			messages.append(f"Stock Entry {name} has a line for {item} with no target warehouse.")
			continue
		movement[item] = movement.get(item, _ZERO) + _qty(line.get("transfer_qty"))
		targets.setdefault(item, set()).add(target)
	return movement, targets, messages


def _ledger(name, company, targets, rows, messages):
	ledger = {}
	included = False
	for row in rows:
		row = row or {}
		if _text(row.get("voucher_type")) != "Stock Entry":
			continue
		if _text(row.get("voucher_no")) != name:
			continue
		if row.get("is_cancelled") in (1, True, "1"):
			continue
		owner = _text(row.get("company"))
		if owner != company:
			label = owner or "a blank company"
			messages.append(f"Stock Ledger item belongs to {label}, not {company}.")
			continue
		item = _text(row.get("item_code"))
		if not item:
			messages.append(f"Stock Entry {name} has a Stock Ledger row with no item.")
			continue
		warehouse = _text(row.get("warehouse"))
		if not warehouse:
			messages.append(f"Stock Entry {name} has a Stock Ledger row for {item} with no warehouse.")
			continue
		if warehouse not in targets.get(item, set()):
			messages.append(f"Stock Ledger warehouse {warehouse} is not on Stock Entry {name} for {item}.")
			continue
		included = True
		ledger[item] = ledger.get(item, _ZERO) + _qty(row.get("actual_qty"))
	return ledger, included


def _skipped():
	return StockReceiptLedgerComparison(False, False, None, None, ())


def _text(value):
	return str(value or "").strip()


def _qty(value):
	if value is None or value == "":
		return _ZERO
	return Decimal(str(value)).quantize(_QUANTUM, rounding=ROUND_HALF_UP)


def _text_qty(value):
	if value is None:
		return None
	return format(value, "f")


_ZERO = Decimal("0.000")
_QUANTUM = Decimal("0.001")
