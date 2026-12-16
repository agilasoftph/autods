# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read-only receiving clearing comparison for ADR-083.

This module does not import Frappe. It does not post a ledger or a journal,
and it does not change a submitted document. A blank ownership is not
Dealership. A Customer unit is not a source. The inventory account is not
the clearing amount.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

from autods.vehicle_sales.vehicle_unit_ownership_rules import DEALERSHIP

_CENT = Decimal("0.01")


class ReceivingClearingComparison(NamedTuple):
	compared: bool
	mismatch: bool
	received_cost: object
	clearing_credit: object
	mismatches: tuple

	def as_dict(self):
		return {
			"compared": self.compared,
			"mismatch": self.mismatch,
			"received_cost": _plain(self.received_cost),
			"clearing_credit": _plain(self.clearing_credit),
			"mismatches": list(self.mismatches),
		}


def reconcile_receiving_clearing(receiving, unit, journal_lines):
	"""Compare one submitted receiving's cost with its clearing credit.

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
	label = receiving_name or "unnamed"
	messages = []
	receiving_company = (receiving.get("company") or "").strip()
	if receiving_company != company:
		owner = receiving_company or "a blank company"
		messages.append(f"Vehicle Receiving {label} belongs to {owner}, not {company}.")

	clearing = (receiving.get("stock_received_but_not_billed") or "").strip()
	journal = (receiving.get("journal_entry") or "").strip()
	clearing_total = Decimal("0.00")
	if not clearing:
		messages.append(f"Vehicle Receiving {label} has no Stock Received But Not Billed account.")
	if not journal:
		messages.append(f"Vehicle Receiving {label} has no Journal Entry.")
	elif clearing:
		clearing_total = _clearing_credit(journal_lines, journal, clearing, company, messages)

	received = _money(receiving.get("total_cost"))
	clearing_total = _money(clearing_total)
	if received != clearing_total:
		messages.append("Received cost does not match the Stock Received But Not Billed credit.")
	mismatches = tuple(sorted(set(messages)))
	return ReceivingClearingComparison(True, bool(mismatches), received, clearing_total, mismatches)


def _skipped():
	return ReceivingClearingComparison(False, False, None, None, ())


def _clearing_credit(journal_lines, journal, clearing, company, messages):
	total = Decimal("0.00")
	saw_submitted = False
	saw_unsubmitted = False
	saw_clearing = False
	foreign = set()
	for line in journal_lines or []:
		if (line.get("journal_entry") or "").strip() != journal:
			continue
		if (line.get("account") or "").strip() != clearing:
			continue
		line_company = (line.get("company") or "").strip()
		if line_company != company:
			foreign.add(line_company or "a blank company")
			continue
		if int(line.get("docstatus") or 0) != 1:
			saw_unsubmitted = True
			continue
		saw_submitted = True
		saw_clearing = True
		total += _money(line.get("credit")) - _money(line.get("debit"))
	for other in sorted(foreign):
		messages.append(f"Journal Entry {journal} belongs to {other}, not {company}.")
	if not saw_submitted and saw_unsubmitted:
		messages.append(f"Journal Entry {journal} is not submitted.")
	elif clearing and not saw_clearing:
		messages.append(f"Journal Entry {journal} has no submitted line on {clearing} for {company}.")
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
