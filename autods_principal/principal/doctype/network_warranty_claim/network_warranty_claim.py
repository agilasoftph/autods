# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Network Warranty Claim stores warranty claims received from dealer sites."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from autods_principal.principal.integration_rules import (
	PrincipalIntegrationError,
	clean,
	validate_decision,
)


class NetworkWarrantyClaim(Document):
	def set_decision(self, decision, remarks=None):
		"""Set the warranty claim decision and prepare for sync back to dealer."""
		try:
			validated_decision = validate_decision(decision)
		except PrincipalIntegrationError as exc:
			frappe.throw(_(str(exc)))
		self.decision = validated_decision
		self.decision_remarks = clean(remarks) if remarks else ""
		self.decision_by = frappe.session.user
		self.decision_on = now_datetime()
		self.status = "Decision Sent"
		self.save()
		return self.decision


@frappe.whitelist()
def send_decision(name, decision, remarks=None):
	"""Set the decision on a Network Warranty Claim and sync to dealer.

	This triggers the outbound sync to the dealer site.
	"""
	if frappe.session.user == "Guest":
		frappe.throw(_("Sign in to send warranty decisions."))
	doc = frappe.get_doc("Network Warranty Claim", name)
	doc.set_decision(decision, remarks)
	return {"status": "ok", "decision": doc.decision}
