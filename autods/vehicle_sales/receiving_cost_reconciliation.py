# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read-only receiving cost comparison for ADR-082.

This module does not import Frappe. It does not post a ledger or a journal,
and it does not change a submitted document. A blank ownership is not
Dealership. A Customer unit is not a source.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

from autods.vehicle_sales.vehicle_unit_ownership_rules import DEALERSHIP

_CENT = Decimal("0.01")
_RECEIVING = "Vehicle Receiving"


class ReceivingCostComparison(NamedTuple):
	compared: bool
	mismatch: bool
	received_cost: object
	ledger_cost: object
	journal_inventory: object
	mismatches: tuple

	def as_dict(self):
		return {
			"compared": self.compared,
			"mismatch": self.mismatch,
			"received_cost": _plain(self.received_cost),
			"ledger_cost": _plain(self.ledger_cost),
			"journal_inventory": _plain(self.journal_inventory),
			"mismatches": list(self.mismatches),
		}


def reconcile_receiving_cost(receiving, unit, ledger_rows, journal_lines):
	"""Compare one submitted receiving's cost, ledger rows, and inventory lines.

	Only a submitted receiving for a Dealership unit that already stores a
	company is compared. The result describes a mismatch. It does not rewrite
	any record.
	"""
	receiving = receiving or {}
	unit = unit or {}
	ownership = (unit.get("ownership") or "").strip()
	company = (unit.get("company") or "").strip()
	unit_name = (unit.get("name") or "").strip()
	receiving_unit = (receiving.get("vehicle_unit") or "").strip()
	if ownership != DEALERSHIP or not company or not unit_name or unit_name != receiving_unit:
		return _skipped()
	if int(receiving.get("docstatus") or 0) != 1:
		return _skipped()

	receiving_name = (receiving.get("name") or "").strip()
	messages = []
	receiving_company = (receiving.get("company") or "").strip()
	if receiving_company != company:
		owner = receiving_company or "a blank company"
		messages.append(f"Vehicle Receiving {receiving_name or 'unnamed'} belongs to {owner}, not {company}.")

	ledger_total = Decimal("0.00")
	for row in ledger_rows or []:
		if not _receiving_row(row, receiving_name, unit_name):
			continue
		row_company = (row.get("company") or "").strip()
		if row_company != company:
			label = (row.get("name") or "").strip() or "unnamed"
			owner = row_company or "a blank company"
			messages.append(f"Vehicle Cost Ledger {label} belongs to {owner}, not {company}.")
			continue
		ledger_total += _money(row.get("amount"))

	_check_linked_ledger(receiving, ledger_rows, receiving_name, unit_name, company, messages)

	inventory = (receiving.get("vehicle_inventory_account") or "").strip()
	journal = (receiving.get("journal_entry") or "").strip()
	journal_total = Decimal("0.00")
	if not inventory:
		messages.append(f"Vehicle Receiving {receiving_name or 'unnamed'} has no Vehicle Inventory Account.")
	if not journal:
		messages.append(f"Vehicle Receiving {receiving_name or 'unnamed'} has no Journal Entry.")
	elif inventory:
		journal_total = _inventory_debit(journal_lines, journal, inventory, company, messages)

	received = _money(receiving.get("total_cost"))
	ledger_total = _money(ledger_total)
	journal_total = _money(journal_total)
	if received != ledger_total:
		messages.append("Received cost does not match the Vehicle Cost Ledger.")
	if received != journal_total:
		messages.append("Received cost does not match the Journal Entry inventory lines.")
	if ledger_total != journal_total:
		messages.append("Vehicle Cost Ledger does not match the Journal Entry inventory lines.")
	mismatches = tuple(sorted(set(messages)))
	return ReceivingCostComparison(True, bool(mismatches), received, ledger_total, journal_total, mismatches)


def _skipped():
	return ReceivingCostComparison(False, False, None, None, None, ())


def _receiving_row(row, receiving_name, unit_name):
	if int(row.get("docstatus") or 0) != 1:
		return False
	if (row.get("voucher_type") or "").strip() != _RECEIVING:
		return False
	if (row.get("voucher_no") or "").strip() != receiving_name:
		return False
	return (row.get("vehicle_unit") or "").strip() == unit_name


def _same_receiving_row(row, receiving_name, unit_name, company):
	return _receiving_row(row, receiving_name, unit_name) and (row.get("company") or "").strip() == company


def _check_linked_ledger(receiving, ledger_rows, receiving_name, unit_name, company, messages):
	linked = (receiving.get("vehicle_cost_ledger") or "").strip()
	label = receiving_name or "unnamed"
	if not linked:
		messages.append(f"Vehicle Receiving {label} has no Vehicle Cost Ledger link.")
		return
	row = next(((item for item in ledger_rows or [] if (item.get("name") or "").strip() == linked)), None)
	if row is None:
		messages.append(f"Vehicle Cost Ledger {linked} was not found for this receiving.")
		return
	if _same_receiving_row(row, receiving_name, unit_name, company):
		return
	row_company = (row.get("company") or "").strip()
	if row_company != company:
		owner = row_company or "a blank company"
		messages.append(f"Vehicle Cost Ledger {linked} belongs to {owner}, not {company}.")
		return
	messages.append(f"Vehicle Cost Ledger {linked} is not the submitted row for this receiving.")


def _inventory_debit(journal_lines, journal, inventory, company, messages):
	total = Decimal("0.00")
	saw_submitted = False
	saw_unsubmitted = False
	saw_inventory = False
	foreign = set()
	for line in journal_lines or []:
		if (line.get("journal_entry") or "").strip() != journal:
			continue
		if (line.get("account") or "").strip() != inventory:
			continue
		line_company = (line.get("company") or "").strip()
		if line_company != company:
			foreign.add(line_company or "a blank company")
			continue
		if int(line.get("docstatus") or 0) != 1:
			saw_unsubmitted = True
			continue
		saw_submitted = True
		saw_inventory = True
		total += _money(line.get("debit")) - _money(line.get("credit"))
	for other in sorted(foreign):
		messages.append(f"Journal Entry {journal} belongs to {other}, not {company}.")
	if not saw_submitted and saw_unsubmitted:
		messages.append(f"Journal Entry {journal} is not submitted.")
	elif inventory and not saw_inventory:
		messages.append(f"Journal Entry {journal} has no submitted line on {inventory} for {company}.")
	return total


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
