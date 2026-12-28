# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal Settings holds the brand shown as the desk icon name and the connections."""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.principal_management.desk_icon import ICON, apply_desk_icon_name
from autods.principal_management.principal_export_rules import require_dealer_identity
from autods.principal_management.principal_settings_rules import (
	PrincipalSettingsError,
	evaluate_brand,
)
from autods.principal_management.principal_sync_rules import PrincipalSyncError, require_https_url


class PrincipalSettings(Document):
	def validate(self):
		taken = frappe.get_all(
			"Desktop Icon",
			filters={"name": ["!=", ICON]},
			pluck="label",
		)
		try:
			self.brand = evaluate_brand(self.brand, taken)
		except PrincipalSettingsError as exc:
			frappe.throw(_(str(exc)))
		try:
			self.site_identifier, self.dealer_code = require_dealer_identity(
				site_identifier=self.site_identifier,
				dealer_code=self.dealer_code,
				integration_enabled=self.integration_enabled,
				connections=self.connections,
				auto_sync=self.auto_sync,
			)
		except PrincipalSyncError as exc:
			frappe.throw(_(str(exc)))
		seen = set()
		for row in self.connections or []:
			if not row.company or not row.vehicle_make or not row.supplier:
				frappe.throw(_("Each connection needs Company, Vehicle Make, and Supplier."))
			try:
				row.remote_url = require_https_url(row.remote_url)
			except PrincipalSyncError as exc:
				frappe.throw(_(str(exc)))
			if not row.remote_company:
				frappe.throw(_("Remote Company is required."))
			key = (row.company, row.vehicle_make, row.supplier)
			if key in seen:
				frappe.throw(_("Each company, make, and supplier may have only one connection."))
			seen.add(key)

	def on_update(self):
		apply_desk_icon_name()
