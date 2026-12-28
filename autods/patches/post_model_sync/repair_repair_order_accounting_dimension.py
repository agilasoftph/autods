# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt
#
# The Repair Order Accounting Dimension was previously registered (see
# autods/patches/add_repair_order_accounting_dimension.py) but on some sites
# the auto-injection of the `repair_order` column did not reach every relevant
# doctype - in particular Budget. This patch re-runs the dimension installer
# so the column is created everywhere ERPNext expects it. Without this,
# Purchase Order submit fails with "Unknown column 'repair_order' in 'SELECT'"
# inside the ERPNext Budget controller.

from autods.accounts.dimension_repair import repair_dimension_columns


def execute():
	repair_dimension_columns(("Repair Order",))
