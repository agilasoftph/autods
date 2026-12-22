# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Gate Pass Job Card unit check for ADR-131.

This module does not import Frappe. It does not return a unit to write on
the Gate Pass or the Job Card. A Gate Pass with no Job Card is left alone.
A blank unit is not filled from the other document.
"""


class GatePassJobCardUnitError(Exception):
	"""This Job Card cannot be used on this Gate Pass."""


def check_gate_pass_job_card_unit(job_card_name, job_card_unit, gate_pass_unit, job_card_found):
	"""Raise GatePassJobCardUnitError when the named Job Card must not be used.

	Return None when the Gate Pass may continue. A blank Job Card name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (job_card_name or "").strip()
	if not name:
		return None
	if not job_card_found:
		raise GatePassJobCardUnitError(f"Job Card {name} was not found.")
	job_card_unit = (job_card_unit or "").strip()
	gate_pass_unit = (gate_pass_unit or "").strip()
	if job_card_unit and gate_pass_unit and job_card_unit != gate_pass_unit:
		raise GatePassJobCardUnitError(
			f"Job Card {name} names Vehicle Unit {job_card_unit} and cannot be used on a Gate Pass for Vehicle Unit {gate_pass_unit}."
		)
	return None
