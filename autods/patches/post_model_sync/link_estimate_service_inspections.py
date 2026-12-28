# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

from autods.service.service_inspection_sync import repair_estimate_inspection_links


def execute():
	"""Link Service Inspections created on a Repair Estimate to the Repair Order."""
	repair_estimate_inspection_links()
