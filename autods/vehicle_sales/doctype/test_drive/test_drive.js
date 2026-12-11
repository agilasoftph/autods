// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Test Drive", {
	customer(frm) {
		const name = (frm.doc.customer || "").trim();
		if (name && (frm.doc.prospect_name || "").trim()) {
			frm.set_value("prospect_name", "");
		}
	},
	prospect_name(frm) {
		const name = (frm.doc.prospect_name || "").trim();
		if (name && (frm.doc.customer || "").trim()) {
			frm.set_value("customer", "");
		}
	},
});
