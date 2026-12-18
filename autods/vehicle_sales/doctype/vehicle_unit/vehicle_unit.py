# Copyright (c) 2025, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils.data import flt

from autods.vehicle_sales.vehicle_unit_ownership_rules import (
	OwnershipError,
	company_after_insert_default,
	resolve_vehicle_unit_ownership,
)


class VehicleUnit(Document):
	def validate(self):
		self._apply_ownership()
		self._strip_identifiers()
		self._validate_unique_identifiers()
		self._reject_vin_change_after_transaction()
		self.update_current_cost()
		self.update_cost_summary()

	def _set_defaults(self):
		"""Drop a Company filled only because a customer-owned insert omitted it.

		An empty string was sent on purpose. A named Company stays so validation
		can reject it. Dealership still keeps a Company filled for a missing value.
		"""
		company_before = self.get("company")
		ownership = self.get("ownership")
		super()._set_defaults()
		self.company = company_after_insert_default(
			ownership,
			company_before,
			self.get("company"),
		)

	def _apply_ownership(self):
		"""Store dealership or customer ownership."""
		company = (self.get("company") or "").strip()
		customer = (self.get("customer") or "").strip()
		try:
			decision = resolve_vehicle_unit_ownership(
				self.get("ownership"),
				company,
				self._link_exists("Company", company),
				customer,
				self._link_exists("Customer", customer),
			)
		except OwnershipError as exc:
			frappe.throw(_(str(exc)))
		self.ownership = decision.ownership
		self.company = decision.company
		self.customer = decision.customer
		self.ownership_ambiguous = decision.ownership_ambiguous

	def _link_exists(self, doctype, name):
		return bool(name) and bool(frappe.db.exists(doctype, name))

	def _strip_identifiers(self):
		for fieldname in ("plate_no", "engine_number", "chassis_number"):
			value = self.get(fieldname)
			if value is not None:
				self.set(fieldname, value.strip())

	def _validate_unique_identifiers(self):
		for fieldname, label in (
			("plate_no", _("Plate No")),
			("engine_number", _("Engine Number")),
			("chassis_number", _("Chassis Number")),
		):
			value = (self.get(fieldname) or "").strip()
			if not value:
				continue
			existing = frappe.db.sql(
				f"""
				SELECT name FROM `tabVehicle Unit`
				WHERE LOWER({fieldname}) = LOWER(%s) AND name != %s
				LIMIT 1
				""",
				(value, self.name or ""),
			)
			if existing:
				frappe.throw(
					_("{0} {1} already exists on Vehicle Unit {2}").format(
						label, frappe.bold(value), frappe.bold(existing[0][0])
					),
					title=_("Duplicate {0}").format(label),
				)

	def _reject_vin_change_after_transaction(self):
		"""Block a VIN change once a submitted dealership document holds this unit.

		Filling a blank chassis or code is still allowed. Plate and engine stay editable.
		"""
		if self.is_new() or not self.name:
			return
		previous = frappe.db.get_value("Vehicle Unit", self.name, ["code", "chassis_number"], as_dict=True)
		if not previous:
			return
		changed = [
			fieldname
			for fieldname in ("code", "chassis_number")
			if _identifier_changed(previous.get(fieldname), self.get(fieldname))
		]
		if not changed:
			return
		holder = _submitted_identity_transaction(self.name)
		if not holder:
			return
		doctype, docname = holder
		labels = {"code": _("Code"), "chassis_number": _("Chassis Number")}
		frappe.throw(
			_("{0} cannot be changed after submitted {1} {2}.").format(
				", ".join(str(labels[fieldname]) for fieldname in changed),
				doctype,
				docname,
			)
		)

	def update_current_cost(self):
		"""
		Compute current cost from the Vehicle Cost Ledger (sum of submitted entries:
		Base/Freight/Landed Cost/Accessory/Installation/Adjustment/Opening add to cost,
		COGS subtracts). Falls back to ``purchase_price`` if no ledger entries exist.
		"""
		if not self.name:
			# New (unsaved) doc; just keep current_cost as-is or fallback
			if not flt(self.current_cost) and flt(self.purchase_price):
				self.current_cost = flt(self.purchase_price, 2)
			return
		rows = frappe.get_all(
			"Vehicle Cost Ledger",
			filters={"vehicle_unit": self.name, "docstatus": 1},
			fields=["cost_type", "amount"],
		)
		if not rows:
			if flt(self.purchase_price):
				self.current_cost = flt(self.purchase_price, 2)
			return
		total = 0.0
		for r in rows:
			amt = flt(r.amount, 2)
			if r.cost_type == "COGS":
				total -= amt
			else:
				total += amt
		self.current_cost = flt(total, 2)

	def update_cost_summary(self):
		"""Set total accessory/config cost from Vehicle Cost Ledger and total unit cost."""
		accessory_total = 0.0
		if self.name:
			rows = frappe.get_all(
				"Vehicle Cost Ledger",
				filters={
					"vehicle_unit": self.name,
					"docstatus": 1,
					"cost_type": ["in", ["Accessory", "Installation"]],
				},
				fields=["amount"],
			)
			accessory_total = sum(flt(r.amount, 2) for r in rows)
		# Fall back to the configured accessories child rows if no ledger entries exist
		if not accessory_total:
			accessory_total = sum(flt(row.total_cost, 2) for row in (self.accessories or []))
		self.total_accessory_cost = flt(accessory_total, 2)
		# Total unit cost reflects the Vehicle Cost Ledger which already includes accessory entries.
		# When no ledger exists, fall back to base + accessory cost.
		ledger_based = self.name and frappe.db.exists(
			"Vehicle Cost Ledger", {"vehicle_unit": self.name, "docstatus": 1}
		)
		if ledger_based:
			self.total_unit_cost = flt(self.current_cost, 2)
		else:
			self.total_unit_cost = flt(self.current_cost, 2) + flt(accessory_total, 2)


def _identifier_changed(previous, current):
	old = (previous or "").strip()
	new = (current or "").strip()
	if not old:
		return False
	return old.lower() != new.lower()


def _submitted_identity_transaction(vehicle_unit):
	for doctype in ("Vehicle Receiving", "Vehicle Sales Order", "Vehicle Delivery Note"):
		name = frappe.db.exists(doctype, {"vehicle_unit": vehicle_unit, "docstatus": 1})
		if name:
			return doctype, name
	return None
