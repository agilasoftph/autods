// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Warranty Claim", {
	refresh(frm) {
		if (frm.doc.connection) {
			frm.set_intro(frm.doc.connection);
		}
		if (frm.doc.docstatus === 1 && frm.doc.remote_name) {
			frm.set_intro(__("The remote claim still stands if this claim is cancelled."));
		}
	},
});
