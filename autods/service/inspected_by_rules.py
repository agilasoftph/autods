# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Inspected By stores an Employee.

This module does not import Frappe. A login user is accepted only when the
caller already resolved that user to an Employee. An unresolved login is not
written back as Inspected By.
"""


def resolve_inspected_by(value, employee_exists, employee_for_user, default_employee=None):
	"""Return the Employee name to store, or None.

	``employee_exists`` is true when ``value`` is already an Employee.
	``employee_for_user`` is the Employee linked to ``value`` when ``value`` is a User.
	``default_employee`` is used only when ``value`` is blank.
	"""
	current = (value or "").strip()
	if current:
		if employee_exists:
			return current
		mapped = (employee_for_user or "").strip()
		return mapped or None
	default = (default_employee or "").strip()
	return default or None
