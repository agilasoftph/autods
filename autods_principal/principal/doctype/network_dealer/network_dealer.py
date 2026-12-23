# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Network Dealer represents a dealer site connected to the principal."""

import frappe
from frappe.model.document import Document


class NetworkDealer(Document):
	def validate(self):
		self._normalize_identifiers()

	def _normalize_identifiers(self):
		if self.site_identifier:
			self.site_identifier = " ".join(str(self.site_identifier).split())
		if self.dealer_code:
			self.dealer_code = " ".join(str(self.dealer_code).split())
