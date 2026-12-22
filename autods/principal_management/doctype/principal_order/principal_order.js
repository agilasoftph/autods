// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Principal Order", {
	refresh(frm) {
		if (frm.doc.connection) {
			frm.set_intro(frm.doc.connection);
		}
		if (frm.doc.docstatus === 1 && !frm.doc.purchase_order) {
			frm.add_custom_button(__("Purchase Order"), () => {
				frappe.call({
					method: "autods.principal_management.doctype.principal_order.principal_order.make_purchase_order",
					args: { source_name: frm.doc.name },
					callback(response) {
						if (response.message) {
							frappe.set_route("Form", "Purchase Order", response.message);
						}
					},
				});
			}, __("Create"));
		}
		if (frm.doc.purchase_order) {
			frm.add_custom_button(__("Purchase Order"), () => {
				frappe.set_route("Form", "Purchase Order", frm.doc.purchase_order);
			});
		}
	},
});
