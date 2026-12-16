# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read-only purchase date comparison for ADR-085.

This module does not import Frappe. It does not post a ledger or a journal,
and it does not change a submitted document. A blank ownership is not
Dealership. A Customer unit is not a source. Submit writes the receiving
posting date onto the unit purchase date. That is the pair this check reads.
"""

from typing import NamedTuple

from autods.vehicle_sales.vehicle_unit_ownership_rules import DEALERSHIP


class ReceivingPurchaseDateComparison(NamedTuple):
	compared: bool
	mismatch: bool
	purchase_date: object
	posting_date: object
	mismatches: tuple

	def as_dict(self):
		return {
			"compared": self.compared,
			"mismatch": self.mismatch,
			"purchase_date": self.purchase_date,
			"posting_date": self.posting_date,
			"mismatches": list(self.mismatches),
		}


def reconcile_receiving_purchase_date(receiving, unit):
	"""Compare one submitted receiving's posting date with the unit purchase date.

	Only a submitted receiving for a Dealership unit that already stores a
	company, and that already stores this receiving, is compared. The result
	describes a mismatch. It does not rewrite any record.
	"""
	receiving = receiving or {}
	unit = unit or {}
	ownership = (unit.get("ownership") or "").strip()
	company = (unit.get("company") or "").strip()
	unit_name = (unit.get("name") or "").strip()
	receiving_name = (receiving.get("name") or "").strip()
	receiving_unit = (receiving.get("vehicle_unit") or "").strip()
	linked = (unit.get("vehicle_receiving") or "").strip()
	if (
		ownership != DEALERSHIP
		or not company
		or not unit_name
		or unit_name != receiving_unit
		or not receiving_name
		or linked != receiving_name
	):
		return _skipped()
	if int(receiving.get("docstatus") or 0) != 1:
		return _skipped()

	messages = []
	receiving_company = (receiving.get("company") or "").strip()
	if receiving_company != company:
		owner = receiving_company or "a blank company"
		messages.append(f"Vehicle Receiving {receiving_name} belongs to {owner}, not {company}.")

	purchase = _date(unit.get("purchase_date"))
	posted = _date(receiving.get("posting_date"))
	if purchase != posted:
		messages.append("Purchase date does not match the receiving posting date.")
	mismatches = tuple(sorted(set(messages)))
	return ReceivingPurchaseDateComparison(
		True,
		bool(mismatches),
		purchase or None,
		posted or None,
		mismatches,
	)


def _skipped():
	return ReceivingPurchaseDateComparison(False, False, None, None, ())


def _date(value):
	text = str(value or "").strip()
	if not text:
		return ""
	return text[:10]
