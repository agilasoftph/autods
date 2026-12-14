// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

function apply_vehicle_unit_ownership(frm) {
	const ownership = (frm.doc.ownership || "").trim();
	const dealership = ownership === "Dealership";
	frm.set_df_property(
		"ownership",
		"description",
		ownership ? "" : "Choose Dealership or Customer."
	);
	frm.toggle_display("company", dealership);
	frm.toggle_reqd("company", dealership);
	if (!dealership && frm.doc.company) {
		frm.set_value("company", "");
	}
	frm.toggle_reqd("customer", ownership === "Customer");
}

frappe.ui.form.on("Vehicle Unit", {
	refresh(frm) {
		apply_vehicle_unit_ownership(frm);
		if (!frm.is_new() && frm.doc.name) {
			frm.add_custom_button(__("Compatible Parts"), () => {
				frappe.set_route("query-report", "Compatible Parts by Vehicle Unit", {
					vehicle_unit: frm.doc.name,
				});
			});
		}

		if (frm.doc.code && frm.doc.item && frm.doc.warehouse && !frm.is_new()) {
			frm.add_custom_button(
				__("Add cost to inventory"),
				() => {
					const d = new frappe.ui.Dialog({
						title: __("Add cost to vehicle serial"),
						fields: [
							{
								fieldname: "amount_to_add",
								fieldtype: "Currency",
								label: __("Amount to add"),
								reqd: 1,
							},
							{
								fieldname: "reason",
								fieldtype: "Small Text",
								label: __("Reason (optional)"),
							},
						],
						primary_action_label: __("Add cost"),
						primary_action(values) {
							frappe.call({
								method: "autods.vehicle_sales.add_cost_to_vehicle_serial.add_cost_to_vehicle_serial",
								args: {
									vehicle_unit: frm.doc.name,
									amount_to_add: values.amount_to_add,
									reason: values.reason || undefined,
								},
								callback(r) {
									if (r.message && r.message.message) {
										frappe.show_alert({
											message: r.message.message,
											indicator: "green",
										});
									}
									if (r.message && r.message.stock_reconciliation) {
										frappe.set_route(
											"Form",
											"Stock Reconciliation",
											r.message.stock_reconciliation
										);
									}
									frm.reload_doc();
								},
							});
							d.hide();
						},
					});
					d.show();
				},
				__("Actions")
			);
		}
	},
	ownership(frm) {
		apply_vehicle_unit_ownership(frm);
	},
});
