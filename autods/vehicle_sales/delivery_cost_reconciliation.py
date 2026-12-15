# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read-only delivery cost comparison for ADR-079.

This module does not import Frappe. It does not post a ledger or a journal,
and it does not change a submitted document. A blank ownership is not
Dealership. A Customer unit is not a source.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

from autods.vehicle_sales.vehicle_unit_ownership_rules import DEALERSHIP

_CENT = Decimal("0.01")
_DELIVERY = "Vehicle Delivery Note"


class DeliveryCostComparison(NamedTuple):
	compared: bool
	mismatch: bool
	relieved_cost: object
	ledger_cogs: object
	journal_cogs: object
	mismatches: tuple

	def as_dict(self):
		return {
			"compared": self.compared,
			"mismatch": self.mismatch,
			"relieved_cost": _plain(self.relieved_cost),
			"ledger_cogs": _plain(self.ledger_cogs),
			"journal_cogs": _plain(self.journal_cogs),
			"mismatches": list(self.mismatches),
		}


def reconcile_delivery_cost(delivery, unit, ledger_rows, journal_lines):
	"""Compare one submitted delivery's relieved cost, COGS row, and journal lines.

	Only a submitted delivery for a Dealership unit that already stores a
	company is compared. The result describes a mismatch. It does not rewrite
	any record.
	"""
	delivery = delivery or {}
	unit = unit or {}
	ownership = (unit.get("ownership") or "").strip()
	company = (unit.get("company") or "").strip()
	unit_name = (unit.get("name") or "").strip()
	delivery_unit = (delivery.get("vehicle_unit") or "").strip()
	if ownership != DEALERSHIP or not company or not unit_name or unit_name != delivery_unit:
		return _skipped()
	if int(delivery.get("docstatus") or 0) != 1:
		return _skipped()

	delivery_name = (delivery.get("name") or "").strip()
	messages = []
	delivery_company = (delivery.get("company") or "").strip()
	if delivery_company != company:
		owner = delivery_company or "a blank company"
		messages.append(
			f"Vehicle Delivery Note {delivery_name or 'unnamed'} belongs to {owner}, not {company}."
		)

	ledger_total = Decimal("0.00")
	for row in ledger_rows or []:
		if not _delivery_cogs(row, delivery_name, unit_name):
			continue
		row_company = (row.get("company") or "").strip()
		if row_company != company:
			label = (row.get("name") or "").strip() or "unnamed"
			owner = row_company or "a blank company"
			messages.append(f"Vehicle Cost Ledger {label} belongs to {owner}, not {company}.")
			continue
		ledger_total += _money(row.get("amount"))

	_check_linked_ledger(delivery, ledger_rows, delivery_name, unit_name, company, messages)

	inventory = (delivery.get("vehicle_inventory_account") or "").strip()
	cogs_account = (delivery.get("cogs_account") or "").strip()
	journal = (delivery.get("journal_entry") or "").strip()
	relieved = Decimal("0.00")
	journal_total = Decimal("0.00")
	if not inventory:
		messages.append(
			f"Vehicle Delivery Note {delivery_name or 'unnamed'} has no Vehicle Inventory Account."
		)
	if not cogs_account:
		messages.append(
			f"Vehicle Delivery Note {delivery_name or 'unnamed'} has no Cost of Goods Sold Account."
		)
	if not journal:
		messages.append(f"Vehicle Delivery Note {delivery_name or 'unnamed'} has no Journal Entry.")
	else:
		relieved, journal_total = _journal_sides(
			journal_lines, journal, inventory, cogs_account, company, messages
		)

	relieved = _money(relieved)
	ledger_total = _money(ledger_total)
	journal_total = _money(journal_total)
	if relieved != ledger_total:
		messages.append("Unit cost relieved does not match the Vehicle Cost Ledger COGS.")
	if relieved != journal_total:
		messages.append("Unit cost relieved does not match the Journal Entry lines.")
	if ledger_total != journal_total:
		messages.append("Vehicle Cost Ledger COGS does not match the Journal Entry lines.")
	mismatches = tuple(sorted(set(messages)))
	return DeliveryCostComparison(True, bool(mismatches), relieved, ledger_total, journal_total, mismatches)


def _skipped():
	return DeliveryCostComparison(False, False, None, None, None, ())


def _delivery_cogs(row, delivery_name, unit_name):
	if int(row.get("docstatus") or 0) != 1:
		return False
	if (row.get("cost_type") or "").strip() != "COGS":
		return False
	if (row.get("voucher_type") or "").strip() != _DELIVERY:
		return False
	if (row.get("voucher_no") or "").strip() != delivery_name:
		return False
	return (row.get("vehicle_unit") or "").strip() == unit_name


def _same_delivery_cogs(row, delivery_name, unit_name, company):
	return _delivery_cogs(row, delivery_name, unit_name) and (row.get("company") or "").strip() == company


def _check_linked_ledger(delivery, ledger_rows, delivery_name, unit_name, company, messages):
	linked = (delivery.get("vehicle_cost_ledger") or "").strip()
	label = delivery_name or "unnamed"
	if not linked:
		messages.append(f"Vehicle Delivery Note {label} has no Vehicle Cost Ledger link.")
		return
	row = next(((item for item in ledger_rows or [] if (item.get("name") or "").strip() == linked)), None)
	if row is None:
		messages.append(f"Vehicle Cost Ledger {linked} was not found for this delivery.")
		return
	if _same_delivery_cogs(row, delivery_name, unit_name, company):
		return
	row_company = (row.get("company") or "").strip()
	if row_company != company:
		owner = row_company or "a blank company"
		messages.append(f"Vehicle Cost Ledger {linked} belongs to {owner}, not {company}.")
		return
	messages.append(f"Vehicle Cost Ledger {linked} is not the submitted COGS row for this delivery.")


def _journal_sides(journal_lines, journal, inventory, cogs_account, company, messages):
	relieved = Decimal("0.00")
	journal_total = Decimal("0.00")
	saw_submitted = False
	saw_unsubmitted = False
	saw_inventory = False
	saw_cogs = False
	foreign = set()
	for line in journal_lines or []:
		if (line.get("journal_entry") or "").strip() != journal:
			continue
		account = (line.get("account") or "").strip()
		if account not in {inventory, cogs_account} or not account:
			continue
		line_company = (line.get("company") or "").strip()
		if line_company != company:
			foreign.add(line_company or "a blank company")
			continue
		if int(line.get("docstatus") or 0) != 1:
			saw_unsubmitted = True
			continue
		saw_submitted = True
		if inventory and account == inventory:
			relieved += _money(line.get("credit")) - _money(line.get("debit"))
			saw_inventory = True
		if cogs_account and account == cogs_account:
			journal_total += _money(line.get("debit")) - _money(line.get("credit"))
			saw_cogs = True
	for other in sorted(foreign):
		messages.append(f"Journal Entry {journal} belongs to {other}, not {company}.")
	if not saw_submitted and saw_unsubmitted:
		messages.append(f"Journal Entry {journal} is not submitted.")
	else:
		if inventory and not saw_inventory:
			messages.append(f"Journal Entry {journal} has no submitted line on {inventory} for {company}.")
		if cogs_account and not saw_cogs:
			messages.append(f"Journal Entry {journal} has no submitted line on {cogs_account} for {company}.")
	return relieved, journal_total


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
