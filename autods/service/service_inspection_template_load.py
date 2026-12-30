# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Rules for loading a Service Inspection Template onto a draft inspection.

This module does not import Frappe.
"""

FINAL_STATUSES = ("Completed", "Rejected")


class ServiceInspectionTemplateLoadError(Exception):
	"""Raised when a template cannot be loaded onto the inspection."""


def check_template_load(is_new, status, existing_item_count, template_name):
	"""Reject a load that would drop unsaved work or overwrite existing rows."""
	name = (template_name or "").strip()
	if not name:
		raise ServiceInspectionTemplateLoadError("Template name is required")
	if is_new:
		raise ServiceInspectionTemplateLoadError("Save the inspection before loading a template.")
	if (status or "") in FINAL_STATUSES:
		raise ServiceInspectionTemplateLoadError(
			"A Completed or Rejected inspection cannot load a template."
		)
	if existing_item_count:
		raise ServiceInspectionTemplateLoadError(
			"This inspection already has items. Existing results are kept."
		)
	return name
