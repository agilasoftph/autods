// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Customer Notice", {
	refresh(frm) {
		autods_customer_notice_intro(frm);
	},
	service_appointment(frm) {
		autods_customer_notice_intro(frm);
	},
	sales_invoice(frm) {
		autods_customer_notice_intro(frm);
	},
});

function autods_customer_notice_intro(frm) {
	const appointment = frm.doc.service_appointment || "";
	const invoice = frm.doc.sales_invoice || "";
	const request_key = appointment + "\n" + invoice;
	frm._autods_notice_preview = request_key;
	frappe.call({
		method: "autods.service.doctype.customer_notice.customer_notice.preview_notice",
		args: {
			service_appointment: appointment,
			sales_invoice: invoice,
			notice_name: frm.is_new() ? "" : frm.doc.name,
			cancelled: frm.doc.docstatus === 2 ? 1 : 0,
		},
		callback(response) {
			if (frm._autods_notice_preview !== request_key) {
				return;
			}
			const text = autods_escape_notice_intro((response && response.message) || "");
			frm.set_intro(text);
		},
	});
}

function autods_escape_notice_intro(value) {
	return String(value)
		.split("&")
		.join("&amp;")
		.split("<")
		.join("&lt;")
		.split(">")
		.join("&gt;")
		.split("\n")
		.join("<br>");
}
