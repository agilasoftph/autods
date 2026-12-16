# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read-only purchase price comparison for ADR-084.

This module does not import Frappe. It does not post a ledger or a journal,
and it does not change a submitted document. A blank ownership is not
Dealership. A Customer unit is not a source. Submit writes the received base
cost onto the unit purchase price. That is the pair this check reads.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

from autods.vehicle_sales.vehicle_unit_ownership_rules import DEALERSHIP

_CENT = Decimal("0.01")


class ReceivingPurchasePriceComparison(NamedTuple):
	compared: bool
	mismatch: bool
	purchase_price: object
	base_cost: object
	mismatches: tuple

	def as_dict(self):
		return {
			"compared": self.compared,
			"mismatch": self.mismatch,
			"purchase_price": _plain(self.purchase_price),
			"base_cost": _plain(self.base_cost),
			"mismatches": list(self.mismatches),
		}


def reconcile_receiving_purchase_price(receiving, unit):
	"""Compare one submitted receiving's base cost with the unit purchase price.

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

	purchase = _money(unit.get("purchase_price"))
	base = _money(receiving.get("base_cost"))
	if purchase != base:
		messages.append("Purchase price does not match the received base cost.")
	mismatches = tuple(sorted(set(messages)))
	return ReceivingPurchasePriceComparison(True, bool(mismatches), purchase, base, mismatches)


def _skipped():
	return ReceivingPurchasePriceComparison(False, False, None, None, ())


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
