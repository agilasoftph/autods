# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""A Service Template warehouse is copied only for the transaction company."""

from autods.service.spareparts_company_rules import SparepartsCompanyError, check_warehouses


class TemplateWarehouseError(Exception):
	pass


def resolve_template_warehouse(company, warehouse, warehouse_company, disabled=False, is_group=False):
	"""Return the template warehouse when it is an enabled leaf of the destination company.

	A blank warehouse stays blank and is not replaced. A warehouse of another
	company, a disabled warehouse, a group warehouse, or a warehouse named
	while the document has no company is omitted. The message tells the user
	which warehouse to set.
	"""
	name = _text(warehouse)
	if not name:
		return None, None
	destination = _text(company)
	if not destination:
		return None, (
			f"Warehouse {name} was not copied. "
			"Set the company before loading a Service Template warehouse."
		)
	try:
		check_warehouses(destination, [(name, warehouse_company)])
	except SparepartsCompanyError as exc:
		return None, f"{exc} Set a warehouse of {destination}."
	if _flag(disabled):
		return None, f"Warehouse {name} is disabled. Set an enabled warehouse of {destination}."
	if _flag(is_group):
		return None, f"Warehouse {name} is a group warehouse. Set a leaf warehouse of {destination}."
	return name, None


def check_charge_warehouses(company, rows):
	"""Reject a charge warehouse that is not an enabled leaf of the document company.

	Each row is (warehouse, warehouse_company, disabled, is_group). A blank
	warehouse is allowed. Company mismatch uses check_warehouses.
	"""
	destination = _text(company)
	pairs = []
	for warehouse, warehouse_company, disabled, is_group in rows or []:
		name = _text(warehouse)
		if not name:
			continue
		if not destination:
			raise TemplateWarehouseError(f"Set the company before saving warehouse {name}.")
		owner = _text(warehouse_company)
		if owner == destination and _flag(disabled):
			raise TemplateWarehouseError(
				f"Warehouse {name} is disabled. Set an enabled warehouse of {destination}."
			)
		if owner == destination and _flag(is_group):
			raise TemplateWarehouseError(
				f"Warehouse {name} is a group warehouse. Set a leaf warehouse of {destination}."
			)
		pairs.append((name, warehouse_company))
	if not pairs:
		return destination or None
	try:
		return check_warehouses(destination, pairs)
	except SparepartsCompanyError as exc:
		raise TemplateWarehouseError(f"{exc} Set a warehouse of {destination}.") from exc


def _text(value):
	if not isinstance(value, str):
		return ""
	return value.strip()


def _flag(value):
	if isinstance(value, bool):
		return value
	if isinstance(value, (int, float)):
		return value != 0
	if isinstance(value, str):
		return value.strip().lower() in {"1", "true", "yes"}
	return False
