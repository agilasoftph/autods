# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

from autods.service.service_inspection_sync import repair_stored_inspected_by


def execute():
	"""Store Employee on Inspected By where a login user was saved."""
	repair_stored_inspected_by()
