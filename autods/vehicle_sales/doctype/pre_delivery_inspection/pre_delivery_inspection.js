// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Pre-Delivery Inspection", {
	vehicle_sales_order(frm) {
		const name = (frm.doc.vehicle_sales_order || "").trim();
		if (!name) {
			frm.set_value("customer_name", "");
			frm.set_value("vehicle_unit", "");
			return;
		}
		const request_key = name;
		frm._autods_pdi_party = request_key;
		frappe.db.get_value(
			"Vehicle Sales Order",
			name,
			["customer_name", "vehicle_unit"],
			(row) => {
				if (frm._autods_pdi_party !== request_key) {
					return;
				}
				if ((frm.doc.vehicle_sales_order || "") !== name) {
					return;
				}
				const values = row || {};
				frm.set_value("customer_name", values.customer_name || "");
				frm.set_value("vehicle_unit", values.vehicle_unit || "");
			}
		);
	},
});
