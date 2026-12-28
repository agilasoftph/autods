// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Principal Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Export Diagnostics"), () => {
			frappe.call({
				method: "autods.principal_management.principal_export.get_export_diagnostics",
				callback(r) {
					const data = r.message || {};
					const lines = [
						__("Exported deliveries: {0}", [data.exported_delivery_count || 0]),
						__("Exported claims: {0}", [data.exported_claim_count || 0]),
						__("Skipped deliveries: {0}", [data.skipped_delivery_count || 0]),
						__("Skipped claims: {0}", [data.skipped_claim_count || 0]),
					];
					(data.claims || []).concat(data.deliveries || []).forEach((row) => {
						if (row.eligible) {
							return;
						}
						lines.push(
							`${row.document_type} ${row.name}: ${row.reason || row.category}`
						);
					});
					frappe.msgprint({
						title: __("Export Diagnostics"),
						message: lines.join("<br>"),
						indicator: data.skipped_count ? "orange" : "green",
					});
				},
			});
		});
		(frm.doc.connections || []).forEach((row) => {
			if (!row.name) {
				return;
			}
			const label =
				[row.company, row.vehicle_make, row.supplier].filter(Boolean).join(" / ") ||
				__("Connect");
			frm.add_custom_button(
				label,
				() => {
					frappe.call({
						method: "autods.principal_management.principal_sync.connect",
						args: { connection_name: row.name },
						callback() {
							frm.reload_doc();
						},
					});
				},
				__("Connect")
			);
		});
	},
});
