# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read-only vehicle cost comparison for ADR-077.

This module does not import Frappe. It does not post a ledger or a journal,
and it does not change a stored cost. A blank ownership is not Dealership.
A Customer unit is not a source.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

from autods.vehicle_sales.vehicle_unit_ownership_rules import DEALERSHIP

_CENT = Decimal("0.01")


class CostComparison(NamedTuple):
	compared: bool
	mismatch: bool
	stored_cost: object
	ledger_cost: object
	gl_cost: object
	mismatches: tuple

	def as_dict(self):
		return {
			"compared": self.compared,
			"mismatch": self.mismatch,
			"stored_cost": _plain(self.stored_cost),
			"ledger_cost": _plain(self.ledger_cost),
			"gl_cost": _plain(self.gl_cost),
			"mismatches": list(self.mismatches),
		}


def reconcile_vehicle_unit_cost(unit, ledger_rows, gl_entries):
	"""Compare one unit's stored cost with its cost ledger and related GL lines.

	Only a Dealership unit that already stores a company is compared. The
	result describes a mismatch. It does not rewrite any record.
	"""
	unit = unit or {}
	ownership = (unit.get("ownership") or "").strip()
	company = (unit.get("company") or "").strip()
	if ownership != DEALERSHIP or not company:
		return CostComparison(False, False, None, None, None, ())

	unit_name = (unit.get("name") or "").strip()
	submitted = [
		row
		for row in ledger_rows or []
		if (row.get("vehicle_unit") or "").strip() == unit_name and int(row.get("docstatus") or 0) == 1
	]
	messages = []
	ledger_total = Decimal("0.00")
	for row in submitted:
		ledger_total += _signed_cost(row.get("cost_type"), row.get("amount"))
		row_company = (row.get("company") or "").strip()
		if row_company != company:
			label = (row.get("name") or "").strip() or "unnamed"
			owner = row_company or "a blank company"
			messages.append(f"Vehicle Cost Ledger {label} belongs to {owner}, not {company}.")

	gl_total = Decimal("0.00")
	groups = {}
	for row in submitted:
		if (row.get("company") or "").strip() != company:
			continue
		label = (row.get("name") or "").strip() or "unnamed"
		journal = (row.get("journal_entry") or "").strip()
		account = (row.get("account") or "").strip()
		if not journal:
			messages.append(f"Vehicle Cost Ledger {label} has no Journal Entry.")
			continue
		if not account:
			messages.append(f"Vehicle Cost Ledger {label} has no GL account.")
			continue
		groups.setdefault((journal, account), []).append(row)

	for journal, account in groups:
		rows = groups[(journal, account)]
		lines = []
		foreign = set()
		for entry in gl_entries or []:
			if not _same_journal_account(entry, journal, account):
				continue
			entry_company = (entry.get("company") or "").strip()
			if entry_company != company:
				foreign.add(entry_company or "a blank company")
				continue
			if not _submitted_gl(entry):
				continue
			lines.append(entry)
		for other in sorted(foreign):
			messages.append(f"Journal Entry {journal} GL on {account} belongs to {other}, not {company}.")
		raw = sum(
			(_money(entry.get("debit")) - _money(entry.get("credit")) for entry in lines), Decimal("0.00")
		)
		cost_types = {(row.get("cost_type") or "").strip() for row in rows}
		if cost_types == {"COGS"}:
			gl_signed = -raw
		elif "COGS" in cost_types:
			messages.append(f"Journal Entry {journal} on {account} mixes COGS with another cost type.")
			continue
		else:
			gl_signed = raw
		gl_signed = _money(gl_signed)
		ledger_signed = _money(
			sum((_signed_cost(row.get("cost_type"), row.get("amount")) for row in rows), Decimal("0.00"))
		)
		if not lines:
			messages.append(f"Journal Entry {journal} has no submitted GL on {account} for {company}.")
		elif gl_signed != ledger_signed:
			messages.append(f"Journal Entry {journal} on {account} does not match the Vehicle Cost Ledger.")
			gl_total += gl_signed
		else:
			gl_total += gl_signed

	stored = _money(unit.get("current_cost"))
	ledger_total = _money(ledger_total)
	gl_total = _money(gl_total)
	if stored != ledger_total:
		messages.append("Stored cost does not match the Vehicle Cost Ledger.")
	if stored != gl_total:
		messages.append("Stored cost does not match the related GL entries.")
	if ledger_total != gl_total:
		messages.append("Vehicle Cost Ledger does not match the related GL entries.")
	mismatches = tuple(sorted(set(messages)))
	return CostComparison(True, bool(mismatches), stored, ledger_total, gl_total, mismatches)


def _signed_cost(cost_type, amount):
	value = _money(amount)
	if (cost_type or "").strip() == "COGS":
		return -value
	return value


def _same_journal_account(entry, journal, account):
	if (entry.get("voucher_type") or "").strip() != "Journal Entry":
		return False
	if (entry.get("voucher_no") or "").strip() != journal:
		return False
	return (entry.get("account") or "").strip() == account


def _submitted_gl(entry):
	if entry.get("is_cancelled") in (1, True, "1"):
		return False
	status = entry.get("docstatus") if "docstatus" in entry else None
	if status is None or str(status).strip() == "":
		return True
	return int(status) == 1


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
