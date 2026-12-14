# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""One Repair Order charge is billed to one payer.

This module does not import Frappe. The invoice mapper calls it before a
Sales Invoice is built.
"""


class ChargePayerError(Exception):
	"""Raised when one charge would be billed to more than one payer."""


def mapper_payer_args(args, flags_args):
	"""Payer the mapper should use.

	``open_mapped_doc`` stores ``bill_type`` and ``bill_to`` on
	``frappe.flags.args`` and calls the mapper with the Repair Order name
	only. An explicit argument still wins.
	"""
	if isinstance(args, dict) and (args.get("bill_type") or args.get("bill_to")):
		return args
	if isinstance(flags_args, dict) and flags_args:
		return flags_args
	if isinstance(args, dict):
		return args
	return {}


def payers_by_charge(assignments):
	"""Return ``{charge name: payer}`` for billable charges.

	``assignments`` is a sequence of ``(charge name, payer)``. A blank name
	is not an identity. The same name with two payers raises
	``ChargePayerError``.
	"""
	seen = {}
	for identity, payer in assignments:
		key = (identity or "").strip()
		if not key:
			continue
		payer_key = tuple(payer)
		prior = seen.get(key)
		if prior is not None and prior != payer_key:
			raise ChargePayerError(f"Charge {key} cannot be billed to more than one payer.")
		seen[key] = payer_key
	return seen
