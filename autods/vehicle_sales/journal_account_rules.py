# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Journal account check for ADR-065.

This module does not import Frappe. It does not choose a company, and it does
not return a journal or a ledger row to insert.
"""

RECEIVING_POSTING = (
	("Vehicle Inventory Account", "vehicle_inventory_account", "Account"),
	("Stock Received But Not Billed", "stock_received_but_not_billed", "Account"),
	("Cost Center", "cost_center", "Cost Center"),
)

DELIVERY_POSTING = (
	("Vehicle Inventory Account", "vehicle_inventory_account", "Account"),
	("Cost of Goods Sold Account", "cogs_account", "Account"),
	("Cost Center", "cost_center", "Cost Center"),
)


class JournalAccountError(Exception):
	"""These accounts cannot be used on the journal."""


def check_posting_accounts(company, rows):
	"""Raise JournalAccountError when a required account or cost center cannot be posted.

	Return None when every row may be used. A blank company is not replaced.
	"""
	document_company = (company or "").strip()
	if not document_company:
		raise JournalAccountError("Company is required to post the Journal Entry.")
	for row in rows:
		label = row["label"]
		name = (row.get("name") or "").strip()
		if not name:
			raise JournalAccountError(f"{label} is not configured.")
		if not row.get("found"):
			raise JournalAccountError(f"{label} {name} was not found.")
		if row.get("disabled"):
			raise JournalAccountError(f"{label} {name} is disabled.")
		if row.get("is_group"):
			raise JournalAccountError(f"{label} {name} is a group account.")
		account_company = (row.get("company") or "").strip()
		if not account_company:
			raise JournalAccountError(f"{label} {name} has no Company.")
		if account_company != document_company:
			raise JournalAccountError(
				f"{label} {name} belongs to {account_company} and cannot be used for {document_company}."
			)
	return None
