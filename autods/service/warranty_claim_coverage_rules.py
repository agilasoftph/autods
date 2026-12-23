# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Warranty Claim coverage check for ADR-158.

This module does not import Frappe. It does not return a coverage value to
write on the Repair Order. A blank coverage value stays blank. A blank
company is not filled. The check does not guess a company.
"""

from datetime import date, datetime


class WarrantyClaimCoverageError(Exception):
	"""This Warranty Claim is outside the matching Principal Coverage Rule."""


def select_coverage_rule(vehicle_make, vehicle_model, repair_coverage, rules):
	"""Return the one matching submitted rule, or None when none should be used.

	A model rule wins over a make-only rule. When Repair Order coverage text is
	set, only a rule with that same coverage text is used. An ambiguous match
	returns None. A blank coverage value is not filled from a rule.
	"""
	make = _text(vehicle_make)
	if not make:
		return None
	submitted = [
		row
		for row in (rules or ())
		if int(row.get("docstatus") or 0) == 1 and _text(row.get("vehicle_make")) == make
	]
	model = _text(vehicle_model)
	model_matches = [row for row in submitted if model and _text(row.get("vehicle_model")) == model]
	make_matches = [row for row in submitted if not _text(row.get("vehicle_model"))]
	candidates = model_matches or make_matches
	coverage = _text(repair_coverage)
	if coverage:
		named = [row for row in candidates if _text(row.get("coverage")) == coverage]
		candidates = named
	if len(candidates) == 1:
		return candidates[0]
	return None


def check_warranty_claim_coverage(
	*,
	claim_name,
	rule,
	start_date,
	failure_date,
	odometer,
):
	"""Raise WarrantyClaimCoverageError when months or distance are outside the rule.

	Return None when the claim may continue. A missing rule is left alone.
	A blank months, distance, failure date, start date, or odometer is not filled.
	"""
	if not rule:
		return None
	label = _text(claim_name) or "Warranty Claim"
	rule_name = _text(rule.get("name")) or "Principal Coverage Rule"
	months = _positive_int(rule.get("months"))
	distance = _positive_int(rule.get("distance"))
	start = _as_date(start_date)
	failure = _as_date(failure_date)
	if months is not None and start is not None and failure is not None:
		elapsed = _months_elapsed(start, failure)
		if elapsed > months:
			raise WarrantyClaimCoverageError(
				f"{label} is outside the {months} coverage months on Principal Coverage Rule {rule_name}."
			)
	reading = _odometer_int(odometer)
	if distance is not None and reading is not None and reading > distance:
		raise WarrantyClaimCoverageError(
			f"{label} is outside the {distance} coverage distance on Principal Coverage Rule {rule_name}."
		)
	return None


def _text(value):
	return str(value or "").strip()


def _positive_int(value):
	if value in (None, ""):
		return None
	try:
		number = int(value)
	except (TypeError, ValueError):
		return None
	if number <= 0:
		return None
	return number


def _odometer_int(value):
	text = _text(value).replace(",", "")
	if not text:
		return None
	digits = []
	for char in text:
		if char.isdigit():
			digits.append(char)
		elif digits:
			break
	if not digits:
		return None
	return int("".join(digits))


def _as_date(value):
	if value in (None, ""):
		return None
	if isinstance(value, datetime):
		return value.date()
	if isinstance(value, date):
		return value
	text = str(value).strip()
	if not text:
		return None
	try:
		return date.fromisoformat(text[:10])
	except ValueError:
		return None


def _months_elapsed(start, end):
	months = (end.year - start.year) * 12 + (end.month - start.month)
	if end.day < start.day:
		months -= 1
	return months
