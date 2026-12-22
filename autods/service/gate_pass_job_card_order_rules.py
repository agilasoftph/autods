# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Gate Pass Job Card Repair Order check for ADR-133.

This module does not import Frappe. It does not return a Repair Order to write
on the Gate Pass or the Job Card. A Gate Pass with no Job Card is left alone.
A Gate Pass with no Repair Order is left alone. A blank Repair Order is not
filled from the other document.
"""


class GatePassJobCardOrderError(Exception):
	"""This Job Card cannot be used on this Gate Pass."""


def check_gate_pass_job_card_order(
	job_card_name, job_card_repair_order, gate_pass_repair_order, job_card_found
):
	"""Raise GatePassJobCardOrderError when the named Job Card must not be used.

	Return None when the Gate Pass may continue. A blank Job Card name returns None.
	A blank Repair Order name returns None. A blank Repair Order is not filled
	from the other document.
	"""
	name = (job_card_name or "").strip()
	if not name:
		return None
	gate_pass_repair_order = (gate_pass_repair_order or "").strip()
	if not gate_pass_repair_order:
		return None
	if not job_card_found:
		raise GatePassJobCardOrderError(f"Job Card {name} was not found.")
	job_card_repair_order = (job_card_repair_order or "").strip()
	if job_card_repair_order and gate_pass_repair_order and job_card_repair_order != gate_pass_repair_order:
		raise GatePassJobCardOrderError(
			f"Job Card {name} names Repair Order {job_card_repair_order} and cannot be used on a Gate Pass for Repair Order {gate_pass_repair_order}."
		)
	return None
