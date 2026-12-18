// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Parts Supersession", {
	validate(frm) {
		const original = (frm.doc.original_part || "").trim();
		const replacement = (frm.doc.superseded_part || "").trim();
		if (!original || !replacement) {
			frappe.throw(__("Original Part and Superseded Part are both required."));
		}
		if (original === replacement) {
			frappe.throw(
				__(
					"Original Part and Superseded Part must be different items. A part cannot replace itself."
				)
			);
		}
	},
});
