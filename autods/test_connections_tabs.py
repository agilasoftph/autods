# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Transaction forms carry the Frappe Connections tab and stored links.

This file reads DocType JSON. It does not import Frappe.
"""

import json
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parent

TRANSACTIONS = {
	"Vehicle Sales Quote": APP / "vehicle_sales/doctype/vehicle_sales_quote/vehicle_sales_quote.json",
	"Vehicle Sales Order": APP / "vehicle_sales/doctype/vehicle_sales_order/vehicle_sales_order.json",
	"Vehicle Receiving": APP / "vehicle_sales/doctype/vehicle_receiving/vehicle_receiving.json",
	"Vehicle Delivery Note": APP / "vehicle_sales/doctype/vehicle_delivery_note/vehicle_delivery_note.json",
	"Vehicle Cost Ledger": APP / "vehicle_sales/doctype/vehicle_cost_ledger/vehicle_cost_ledger.json",
	"Financing": APP / "vehicle_sales/doctype/financing/financing.json",
	"Registration": APP / "vehicle_sales/doctype/registration/registration.json",
	"Trade In": APP / "vehicle_sales/doctype/trade_in/trade_in.json",
	"Discount Approval": APP / "vehicle_sales/doctype/discount_approval/discount_approval.json",
	"Pre-Delivery Inspection": APP / "vehicle_sales/doctype/pre_delivery_inspection/pre_delivery_inspection.json",
	"Release Authorization": APP / "vehicle_sales/doctype/release_authorization/release_authorization.json",
	"Assignment": APP / "vehicle_sales/doctype/assignment/assignment.json",
	"Test Drive": APP / "vehicle_sales/doctype/test_drive/test_drive.json",
	"VIN Decode": APP / "vehicle_sales/doctype/vin_decode/vin_decode.json",
	"Principal Target": APP / "vehicle_sales/doctype/principal_target/principal_target.json",
	"Service Appointment": APP / "service/doctype/service_appointment/service_appointment.json",
	"Repair Estimate": APP / "service/doctype/repair_estimate/repair_estimate.json",
	"Repair Order": APP / "service/doctype/repair_order/repair_order.json",
	"Job Card": APP / "service/doctype/job_card/job_card.json",
	"ShopFloor Schedule": APP / "service/doctype/shopfloor_schedule/shopfloor_schedule.json",
	"Gate Pass": APP / "service/doctype/gate_pass/gate_pass.json",
	"Spareparts Request": APP / "service/doctype/spareparts_request/spareparts_request.json",
	"Service Inspection": APP / "service/doctype/service_inspection/service_inspection.json",
	"Warranty Claim": APP / "service/doctype/warranty_claim/warranty_claim.json",
	"Customer Notice": APP / "service/doctype/customer_notice/customer_notice.json",
	"Workshop Load Suggestion": APP / "service/doctype/workshop_load_suggestion/workshop_load_suggestion.json",
	"Parts Demand Suggestion": APP / "spareparts/doctype/parts_demand_suggestion/parts_demand_suggestion.json",
}

EXPECTED_LINKS = {
	"Vehicle Sales Quote": {("Vehicle Sales Order", "vehicle_sales_quote"), ("Discount Approval", "vehicle_sales_quote")},
	"Vehicle Sales Order": {
		("Vehicle Delivery Note", "vehicle_sales_order"),
		("Sales Invoice", "vehicle_sales_order"),
		("Assignment", "vehicle_sales_order"),
		("Discount Approval", "vehicle_sales_order"),
		("Financing", "vehicle_sales_order"),
		("Pre-Delivery Inspection", "vehicle_sales_order"),
		("Release Authorization", "vehicle_sales_order"),
		("Trade In", "vehicle_sales_order"),
	},
	"Vehicle Receiving": {("Vehicle Unit", "vehicle_receiving"), ("Vehicle Cost Ledger", "voucher_no")},
	"Vehicle Delivery Note": {
		("Sales Invoice", "vehicle_delivery_note"),
		("Vehicle Cost Ledger", "voucher_no"),
		("Vehicle Unit", "vehicle_delivery_note"),
		("Registration", "vehicle_delivery_note"),
	},
	"Vehicle Cost Ledger": {
		("Vehicle Receiving", "vehicle_cost_ledger"),
		("Vehicle Delivery Note", "vehicle_cost_ledger"),
	},
	"Financing": {("Registration", "financing"), ("Registration", "security_interest")},
	"Service Appointment": {
		("Repair Estimate", "service_appointment"),
		("Repair Order", "service_appointment"),
		("Customer Notice", "service_appointment"),
	},
	"Repair Estimate": {
		("Service Appointment", "repair_estimate"),
		("Repair Order", "repair_estimate"),
		("Repair Estimate Service Inspection", "quality_inspection"),
	},
	"Repair Order": {
		("Job Card", "repair_order"),
		("Gate Pass", "repair_order"),
		("ShopFloor Schedule", "repair_order"),
		("Spareparts Request", "repair_order"),
		("Service Inspection", "repair_order"),
		("Repair Estimate", "repair_order"),
		("Service Appointment", "repair_order"),
		("Warranty Claim", "repair_order"),
		("Sales Invoice", "repair_order"),
		("Repair Order Service Inspection", "quality_inspection"),
	},
	"Service Inspection": {
		("Repair Estimate Service Inspection", "quality_inspection"),
		("Repair Order Service Inspection", "quality_inspection"),
	},
	"Job Card": {
		("Gate Pass", "job_card"),
		("ShopFloor Schedule", "job_card"),
		("Spareparts Request", "job_card"),
		("Vehicle Cost Ledger", "voucher_no"),
		("Job Card Spareparts Request", "material_request"),
		("Job Card Spareparts Request", "stock_entry"),
	},
}


def _meta(path):
	return json.loads(path.read_text(encoding="utf-8"))


class TestConnectionsTabs(unittest.TestCase):
	def test_each_transaction_has_the_standard_connections_tab(self):
		for name, path in TRANSACTIONS.items():
			meta = _meta(path)
			self.assertEqual(meta["name"], name)
			self.assertIn("connections_tab", meta["field_order"], name)
			self.assertEqual(meta["field_order"][-1], "connections_tab", name)
			tab = next(field for field in meta["fields"] if field["fieldname"] == "connections_tab")
			self.assertEqual(tab["fieldtype"], "Tab Break", name)
			self.assertEqual(tab["label"], "Connections", name)
			self.assertEqual(tab["show_dashboard"], 1, name)

	def test_connected_doctypes_use_stored_link_fields(self):
		for name, expected in EXPECTED_LINKS.items():
			meta = _meta(TRANSACTIONS[name])
			got = {(row["link_doctype"], row["link_fieldname"]) for row in meta.get("links") or []}
			self.assertEqual(got, expected, name)

	def test_tabs_list_documents_that_store_a_link_back(self):
		"""Each tab lists AutoDS documents whose stored Link or child Link points here."""
		metas = {}
		for path in APP.rglob("doctype/*/*.json"):
			try:
				data = json.loads(path.read_text(encoding="utf-8"))
			except (OSError, json.JSONDecodeError):
				continue
			if data.get("doctype") == "DocType" and data.get("name"):
				metas[data["name"]] = data

		parents_of = {}
		for name, data in metas.items():
			if data.get("istable"):
				continue
			for field in data.get("fields") or []:
				if field.get("fieldtype") == "Table" and field.get("options"):
					parents_of[field["options"]] = (name, field["fieldname"])

		for target, path in TRANSACTIONS.items():
			listed = {
				(row["link_doctype"], row["link_fieldname"])
				for row in (_meta(path).get("links") or [])
			}
			listed_parents = {
				row.get("parent_doctype")
				for row in (_meta(path).get("links") or [])
				if row.get("is_child_table")
			}
			for source, data in metas.items():
				for field in data.get("fields") or []:
					if field.get("fieldtype") != "Link" or field.get("options") != target:
						continue
					if field.get("fieldname") == "amended_from":
						continue
					if data.get("istable"):
						parent = parents_of.get(source)
						if not parent:
							continue
						parent_name, table_fieldname = parent
						self.assertTrue(
							(source, field["fieldname"]) in listed or parent_name in listed_parents,
							f"{target} is missing {parent_name}.{table_fieldname} -> {source}.{field['fieldname']}",
						)
					elif source in TRANSACTIONS or source == "Vehicle Unit":
						self.assertIn(
							(source, field["fieldname"]),
							listed,
							f"{target} is missing {source}.{field['fieldname']}",
						)

	def test_hooks_stay_unedited(self):
		hooks = (APP / "hooks.py").read_text(encoding="utf-8")
		self.assertNotIn("connections_tab", hooks)


if __name__ == "__main__":
	unittest.main()
