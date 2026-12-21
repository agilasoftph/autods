# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal Settings holds the brand shown as the desk icon name."""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.principal_management.desk_icon import ICON, apply_desk_icon_name
from autods.principal_management.principal_settings_rules import (
	PrincipalSettingsError,
	evaluate_brand,
)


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

	def on_update(self):
		apply_desk_icon_name()
