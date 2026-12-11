// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

function year_text(value) {
	if (value === null || value === undefined || value === false) {
		return "";
	}
	if (typeof value === "number") {
		if (!Number.isFinite(value) || value <= 0 || Math.trunc(value) !== value) {
			return "";
		}
		return String(value);
	}
	const text = String(value).trim();
	if (!/^[0-9]+$/.test(text)) {
		return "";
	}
	const number = Number(text);
	return number > 0 ? String(number) : "";
}

frappe.ui.form.on("VIN Decode", {
	vehicle_unit(frm) {
		const name = (frm.doc.vehicle_unit || "").trim();
		if (!name) {
			frm.set_value("decoded_make", "");
			frm.set_value("decoded_model", "");
			frm.set_value("decoded_year", "");
			return;
		}
		const request_key = name;
		frm._autods_vin_decode = request_key;
		frappe.db.get_value("Vehicle Unit", name, ["make", "model", "year_model"], (row) => {
			if (frm._autods_vin_decode !== request_key) {
				return;
			}
			if ((frm.doc.vehicle_unit || "").trim() !== name) {
				return;
			}
			const values = row || {};
			frm.set_value("decoded_make", String(values.make || "").trim());
			frm.set_value("decoded_model", String(values.model || "").trim());
			frm.set_value("decoded_year", year_text(values.year_model));
		});
	},
});
