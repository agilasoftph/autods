// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Discount Approval", {
	vehicle_sales_quote(frm) {
		autods_discount_approval_party(
			frm,
			"vehicle_sales_quote",
			"vehicle_sales_order",
			"Vehicle Sales Quote"
		);
	},
	vehicle_sales_order(frm) {
		autods_discount_approval_party(
			frm,
			"vehicle_sales_order",
			"vehicle_sales_quote",
			"Vehicle Sales Order"
		);
	},
});

function autods_discount_approval_party(frm, chosen, other, doctype) {
	const name = (frm.doc[chosen] || "").trim();
	if (!name) {
		if (!(frm.doc[other] || "").trim()) {
			frm.set_value("customer_name", "");
			frm.set_value("vehicle_unit", "");
		}
		return;
	}
	if (frm.doc[other]) {
		frm.set_value(other, "");
	}
	const request_key = chosen + "\n" + name;
	frm._autods_discount_party = request_key;
	frappe.db.get_value(doctype, name, ["customer_name", "vehicle_unit"], (row) => {
		if (frm._autods_discount_party !== request_key) {
			return;
		}
		if ((frm.doc[chosen] || "") !== name) {
			return;
		}
		const values = row || {};
		frm.set_value("customer_name", values.customer_name || "");
		frm.set_value("vehicle_unit", values.vehicle_unit || "");
	});
}
