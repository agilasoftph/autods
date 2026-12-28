# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order link for a Service Inspection created on a Repair Estimate.

This module does not import Frappe. A Service Inspection already named on a
different Repair Order is left unchanged. A blank Repair Order takes the new
order. The same Repair Order stays.
"""


def repair_order_to_store(current_repair_order, target_repair_order):
	"""Return the Repair Order to write, or None when the inspection must stay.

	``None`` means do not write. A blank target writes nothing.
	"""
	target = (target_repair_order or "").strip()
	if not target:
		return None
	current = (current_repair_order or "").strip()
	if not current or current == target:
		return target
	return None


def sole_repair_order(repair_orders):
	"""Return the only Repair Order in ``repair_orders``, or None.

	Blank names are ignored. Two different Repair Orders return None so a
	migrate does not guess which order owns the inspection.
	"""
	names = []
	for name in repair_orders or []:
		clean = (name or "").strip()
		if clean and clean not in names:
			names.append(clean)
	if len(names) == 1:
		return names[0]
	return None


def inspection_row_key(quality_inspection, inspection_name):
	"""Return the key used to see whether a Repair Order already has this row."""
	linked = (quality_inspection or "").strip()
	if linked:
		return ("inspection", linked)
	name = (inspection_name or "").strip()
	if name:
		return ("name", name)
	return None


def missing_inspection_rows(estimate_rows, order_rows):
	"""Return estimate inspection rows the Repair Order does not already have.

	A row with neither a Service Inspection nor an Inspection Name is skipped.
	"""
	present = set()
	for row in order_rows or []:
		key = inspection_row_key(
			_value(row, "quality_inspection"),
			_value(row, "inspection_name"),
		)
		if key:
			present.add(key)
		name_key = inspection_row_key(None, _value(row, "inspection_name"))
		if name_key:
			present.add(name_key)

	missing = []
	for row in estimate_rows or []:
		linked = _value(row, "quality_inspection")
		name = _value(row, "inspection_name")
		key = inspection_row_key(linked, name)
		if not key:
			continue
		name_key = inspection_row_key(None, name)
		if key in present or (name_key and name_key in present):
			continue
		missing.append(row)
		present.add(key)
		if name_key:
			present.add(name_key)
	return missing


def _value(row, fieldname):
	if isinstance(row, dict):
		return row.get(fieldname)
	return getattr(row, fieldname, None)
