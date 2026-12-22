// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Principal Catalog Row", {
	refresh(frm) {
		if (frm.doc.status !== "Pending") {
			return;
		}
		frm.add_custom_button(__("Accept"), () => {
			frappe.call({
				method: "autods.principal_management.doctype.principal_catalog_row.principal_catalog_row.accept",
				args: { name: frm.doc.name },
				callback() {
					frm.reload_doc();
				},
			});
		});
		frm.add_custom_button(__("Reject"), () => {
			frappe.call({
				method: "autods.principal_management.doctype.principal_catalog_row.principal_catalog_row.reject",
				args: { name: frm.doc.name },
				callback() {
					frm.reload_doc();
				},
			});
		});
	},
});
