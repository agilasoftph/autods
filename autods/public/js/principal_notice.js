// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Repair Order", {
	refresh(frm) {
		autods_principal_notice(frm);
	},
});

frappe.ui.form.on("Job Card", {
	refresh(frm) {
		autods_principal_notice(frm);
	},
});

function autods_principal_notice(frm) {
	const unit = frm.doc.vehicle_unit;
	if (!unit) {
		return;
	}
	frappe.call({
		method: "autods.principal_management.doctype.principal_advisory.principal_advisory.notices_for_unit",
		args: { vehicle_unit: unit },
		callback(response) {
			const rows = (response && response.message) || [];
			const parts = [];
			if (frm.doctype === "Repair Order" && frm.doc.principal_decision) {
				parts.push(`${__("Principal Decision")}: ${frm.doc.principal_decision}`);
			}
			rows.forEach((row) => {
				const line = `${row.notice_code || ""} ${row.message || ""}`.trim();
				if (line) {
					parts.push(line);
				}
			});
			autods_principal_notice_paint(frm, parts);
		},
	});
}

function autods_principal_notice_paint(frm, parts) {
	const header =
		frm.doctype === "Job Card"
			? frm.fields_dict.dashboard_html && frm.fields_dict.dashboard_html.$wrapper.find(".autods-jc-dash .autods-sa-head")
			: frm.fields_dict.dashboard_html && frm.fields_dict.dashboard_html.$wrapper.find(".autods-sa .autods-sa-head");
	if (header && header.length) {
		header.find(".autods-principal-notice").remove();
		if (parts.length) {
			header.append(
				`<div class="autods-principal-notice">${parts.map((part) => frappe.utils.escape_html(part)).join("<br>")}</div>`
			);
		}
		return;
	}
	if (parts.length) {
		frm.set_intro(parts.join(" · "));
	}
}
