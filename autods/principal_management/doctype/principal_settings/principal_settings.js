// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Principal Settings", {
	refresh(frm) {
		(frm.doc.connections || []).forEach((row) => {
			if (!row.name) {
				return;
			}
			const label = [row.company, row.vehicle_make, row.supplier].filter(Boolean).join(" / ") || __("Connect");
			frm.add_custom_button(label, () => {
				frappe.call({
					method: "autods.principal_management.principal_sync.connect",
					args: { connection_name: row.name },
					callback() {
						frm.reload_doc();
					},
				});
			}, __("Connect"));
		});
	},
});
