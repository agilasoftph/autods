# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Compare a Material Transfer with the Stock Ledger Entry rows it posted.

The movement quantity is the transfer quantity stored on the Stock Entry
lines. The outgoing quantity is the stored actual quantity at the source
warehouse, with its sign reversed. The incoming quantity is the stored actual
quantity at the target warehouse. A blank company is not filled from a ledger
row. A blank warehouse is not filled from another warehouse. This module does
not insert a Stock Ledger Entry and does not rewrite a stock entry.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple


class StockTransferLedgerComparison(NamedTuple):
	compared: bool
	mismatch: bool
	movement_qty: object
	outgoing_qty: object
	incoming_qty: object
	mismatches: tuple

	def as_dict(self):
		return {
			"compared": self.compared,
			"mismatch": self.mismatch,
			"movement_qty": _text_qty(self.movement_qty),
			"outgoing_qty": _text_qty(self.outgoing_qty),
			"incoming_qty": _text_qty(self.incoming_qty),
			"mismatches": list(self.mismatches),
		}


def reconcile_stock_transfer_ledger(stock_entry, lines, ledger_rows):
	"""Return the read-only Material Transfer comparison for one Stock Entry."""
	stock_entry = stock_entry or {}
	if int(stock_entry.get("docstatus") or 0) != 1:
		return _skipped()
	company = _text(stock_entry.get("company"))
	if not company:
		return _skipped()
	if _text(stock_entry.get("purpose")) != "Material Transfer":
		return _skipped()

	name = _text(stock_entry.get("name")) or "Stock Entry"
	movement, sources, targets, messages = _movement(name, lines or [])
	outgoing, incoming, included = _ledger(name, company, sources, targets, ledger_rows or [], messages)
	items = set(movement) | set(outgoing) | set(incoming)
	for item in sorted(items):
		moved = movement.get(item, _ZERO)
		if outgoing.get(item, _ZERO) != moved:
			messages.append(f"Item {item} outgoing quantity does not match the Stock Ledger.")
		if incoming.get(item, _ZERO) != moved:
			messages.append(f"Item {item} incoming quantity does not match the Stock Ledger.")
	if movement and not included:
		messages.append(f"Stock Entry {name} has no Stock Ledger Entry.")
	return StockTransferLedgerComparison(
		compared=True,
		mismatch=bool(messages),
		movement_qty=sum(movement.values(), _ZERO),
		outgoing_qty=sum(outgoing.values(), _ZERO),
		incoming_qty=sum(incoming.values(), _ZERO),
		mismatches=tuple(messages),
	)


def _movement(name, lines):
	movement = {}
	sources = {}
	targets = {}
	messages = []
	for line in lines:
		line = line or {}
		item = _text(line.get("item_code"))
		if not item:
			messages.append(f"Stock Entry {name} has a line with no item.")
			continue
		source = _text(line.get("s_warehouse"))
		target = _text(line.get("t_warehouse"))
		if not source:
			messages.append(f"Stock Entry {name} has a line for {item} with no source warehouse.")
		if not target:
			messages.append(f"Stock Entry {name} has a line for {item} with no target warehouse.")
		if source and target and source == target:
			messages.append(
				f"Stock Entry {name} line for {item} uses warehouse {source} as both source and target."
			)
			continue
		if not source or not target:
			continue
		movement[item] = movement.get(item, _ZERO) + _qty(line.get("transfer_qty"))
		sources.setdefault(item, set()).add(source)
		targets.setdefault(item, set()).add(target)
	return movement, sources, targets, messages


def _ledger(name, company, sources, targets, rows, messages):
	outgoing = {}
	incoming = {}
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
		source_warehouses = sources.get(item, set())
		target_warehouses = targets.get(item, set())
		at_source = warehouse in source_warehouses
		at_target = warehouse in target_warehouses
		if at_source and at_target:
			messages.append(f"Stock Ledger warehouse {warehouse} is both a source and a target for {item}.")
			continue
		if not at_source and not at_target:
			messages.append(f"Stock Ledger warehouse {warehouse} is not on Stock Entry {name} for {item}.")
			continue
		included = True
		if at_source:
			outgoing[item] = outgoing.get(item, _ZERO) + (-_qty(row.get("actual_qty")))
		else:
			incoming[item] = incoming.get(item, _ZERO) + _qty(row.get("actual_qty"))
	return outgoing, incoming, included


def _skipped():
	return StockTransferLedgerComparison(False, False, None, None, None, ())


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
