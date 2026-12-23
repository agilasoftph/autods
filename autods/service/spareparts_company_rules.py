# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Job Card Material Request company comes from the Repair Order or the Job Card."""


class SparepartsCompanyError(Exception):
	pass


def service_company(repair_order_company, job_card_company, user_default=None):
	"""Return the Job Card company, or the Repair Order company when the card has none.

	A user default is not a company source. Two different companies stop the request.
	"""
	order = _text(repair_order_company)
	card = _text(job_card_company)
	if order and card and order != card:
		raise SparepartsCompanyError(f"Repair Order company {order} and Job Card company {card} differ.")
	del user_default
	return card or order or None


def check_warehouses(company, warehouses):
	"""Accept warehouses of the service company. Reject a warehouse of another company."""
	service = _text(company)
	if not service:
		raise SparepartsCompanyError(
			"Set the company from the Repair Order or the Job Card before creating the Material Request."
		)
	for warehouse, warehouse_company in warehouses:
		name = _text(warehouse)
		if not name:
			continue
		owner = _text(warehouse_company)
		if owner != service:
			shown = owner or "none"
			raise SparepartsCompanyError(f"Warehouse {name} belongs to company {shown}, not {service}.")
	return service


def _text(value):
	if not isinstance(value, str):
		return ""
	return value.strip()
