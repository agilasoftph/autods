// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Principal Advisory", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1 || frm.doc.advisory_type !== "Recall") {
			return;
		}
		(frm.doc.units || []).forEach((row) => {
			if (!row.vehicle_unit && !row.vin) {
				return;
			}
			frm.add_custom_button(__("Open Repair Order"), () => {
				frappe.call({
					method: "autods.principal_management.doctype.principal_advisory.principal_advisory.open_repair_order",
					args: {
						advisory: frm.doc.name,
						vehicle_unit: row.vehicle_unit,
						vin: row.vin,
					},
					callback(response) {
						if (response.message) {
							frappe.set_route("Form", "Repair Order", response.message);
						}
					},
				});
			});
		});
	},
});
