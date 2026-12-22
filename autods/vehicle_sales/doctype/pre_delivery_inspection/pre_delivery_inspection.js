// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Pre-Delivery Inspection", {
	refresh(frm) {
		if (frm.doc.docstatus !== 0) {
			return;
		}
		frm.remove_custom_button(__("Load Checklist"));
		frm.add_custom_button(__("Load Checklist"), () => {
			autods_load_pre_delivery_checklist(frm, true);
		});
		if (!(frm.doc.inspection_checklist || []).length) {
			autods_load_pre_delivery_checklist(frm, false);
		}
	},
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

function autods_load_pre_delivery_checklist(frm, append_missing) {
	const request_key = (frm.doc.name || "") + ":" + String(append_missing);
	frm._autods_pdi_checklist = request_key;
	frappe.db
		.get_list("Delivery Checklist Item", {
			fields: ["name", "description"],
			order_by: "code asc",
			limit: 0,
		})
		.then((items) => {
			if (frm._autods_pdi_checklist !== request_key) {
				return;
			}
			if (frm.doc.docstatus !== 0) {
				return;
			}
			const existing = new Set(
				(frm.doc.inspection_checklist || [])
					.map((row) => (row.checklist_item || "").trim())
					.filter(Boolean)
			);
			if (!append_missing && existing.size) {
				return;
			}
			let added = false;
			(items || []).forEach((item) => {
				const name = (item.name || "").trim();
				if (!name || existing.has(name)) {
					return;
				}
				const row = frm.add_child("inspection_checklist");
				row.checklist_item = name;
				row.description = item.description || "";
				row.checked = 0;
				existing.add(name);
				added = true;
			});
			if (added) {
				frm.refresh_field("inspection_checklist");
			}
		});
}
