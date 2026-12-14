# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Company-row link check for ADR-066.

This module does not import Frappe. It does not choose a company. A DocType
that does not store one company plus an account, warehouse, or cost center
is not given a company.
"""

LINK_OPTIONS = ("Account", "Warehouse", "Cost Center")

VEHICLE_SALES_COMPANY_FIELD = "company"
VEHICLE_SALES_COMPANY_REQUIRED = True
VEHICLE_SALES_COMPANY_LINKS = (
	("Default Vehicle Warehouse (Display Only)", "default_vehicle_warehouse", "Warehouse", False),
	("Default Cost Center", "default_cost_center", "Cost Center", False),
	("Vehicle Inventory Account", "default_vehicle_inventory_account", "Account", False),
	("Cost of Goods Sold Account", "default_cogs_account", "Account", False),
	("Stock Received But Not Billed", "default_stock_received_but_not_billed", "Account", False),
	("Default Supplier (Creditors) Account", "default_supplier_account", "Account", False),
)


class CompanyLinkError(Exception):
	"""This settings row cannot be saved."""


def company_link_specs(fields):
	"""Return the company field and the account, warehouse, and cost center links.

	Return ``(None, ())`` when the DocType does not store exactly one company
	plus at least one of those links. No company is chosen.
	"""
	company_fields = [
		field for field in fields if field.get("fieldtype") == "Link" and field.get("options") == "Company"
	]
	links = [
		field for field in fields if field.get("fieldtype") == "Link" and field.get("options") in LINK_OPTIONS
	]
	if len(company_fields) != 1 or not links:
		return None, ()
	specs = tuple(
		(
			field.get("label") or field["fieldname"],
			field["fieldname"],
			field["options"],
			bool(field.get("reqd")),
		)
		for field in links
	)
	return company_fields[0]["fieldname"], specs


def check_company_rows(rows):
	"""Raise CompanyLinkError when a company row or one of its links cannot be saved.

	Return None when every row may be saved. A blank company is not replaced.
	"""
	seen = []
	for row in rows:
		company = (row.get("company") or "").strip()
		if not company:
			if row.get("company_required"):
				raise CompanyLinkError("Company is required.")
			continue
		if company in seen:
			raise CompanyLinkError(f"Company {company} appears more than once in Per-Company Settings.")
		seen.append(company)
		if not row.get("company_found"):
			raise CompanyLinkError(f"Company {company} was not found.")
		for link in row.get("links") or []:
			_check_link(company, link)
	return None


def _check_link(company, link):
	label = link["label"]
	name = (link.get("name") or "").strip()
	if not name:
		if link.get("required"):
			raise CompanyLinkError(f"{label} is required.")
		return
	if not link.get("found"):
		raise CompanyLinkError(f"{label} {name} was not found.")
	if link.get("disabled"):
		raise CompanyLinkError(f"{label} {name} is disabled.")
	if link.get("is_group"):
		if link.get("kind") == "Account":
			raise CompanyLinkError(f"{label} {name} is a group account.")
		raise CompanyLinkError(f"{label} {name} is a group and cannot be used.")
	link_company = (link.get("company") or "").strip()
	if not link_company:
		raise CompanyLinkError(f"{label} {name} has no Company.")
	if link_company != company:
		raise CompanyLinkError(f"{label} {name} belongs to {link_company} and cannot be used for {company}.")
