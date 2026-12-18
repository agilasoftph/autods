# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Sales Order cancel rule for ADR-091.

This module does not import Frappe. It does not write a status. The submitted
orders that name a unit are the reservation source. This function only says
whether cancel may change Reserved to Available.
"""

RESERVED = "Reserved"
AVAILABLE = "Available"


def status_after_order_cancel(current_status, other_submitted_order):
	"""Return Available, or None when the unit must stay as it is.

	Reserved becomes Available only when no other submitted Vehicle Sales
	Order still names the unit. Sold, In Service, Available, and a missing
	status are not rewritten. A surviving submitted order keeps Reserved.
	"""
	if current_status != RESERVED:
		return None
	if other_submitted_order:
		return None
	return AVAILABLE
