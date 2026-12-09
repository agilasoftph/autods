// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

/* global erpnext */

// ERPNext adds Create > Quotation from LeadController.refresh, which runs
// after frappe.ui.form.on handlers. Patch the controller so the button that
// remains is Vehicle Sales Quote and it calls make_from_lead.
(function () {
	const Controller = erpnext && erpnext.LeadController;
	if (!Controller || Controller.prototype._autods_vehicle_sales_quote) {
		return;
	}
	Controller.prototype._autods_vehicle_sales_quote = true;

	const original_refresh = Controller.prototype.refresh;
	Controller.prototype.refresh = function () {
		const result = original_refresh.apply(this, arguments);
		const show = () => show_vehicle_sales_quote_button(this.frm);
		if (result && typeof result.then === "function") {
			return result.then(show);
		}
		show();
		return result;
	};

	Controller.prototype.make_quotation = function () {
		open_vehicle_sales_quote_from_lead(this.frm);
	};
})();

function show_vehicle_sales_quote_button(frm) {
	if (!frm || frm.is_new()) {
		return;
	}
	const onload = frm.doc.__onload;
	if (!onload || onload.is_customer) {
		return;
	}

	frm.remove_custom_button(__("Quotation"), __("Create"));
	frm.add_custom_button(
		__("Vehicle Sales Quote"),
		() => open_vehicle_sales_quote_from_lead(frm),
		__("Create")
	);
}

function open_vehicle_sales_quote_from_lead(frm) {
	frappe.show_alert({
		message: __(
			"Please set a Customer on the Vehicle Sales Quote (or create a Customer from this Lead first)."
		),
		indicator: "orange",
	});

	frappe.model.open_mapped_doc({
		method: "autods.vehicle_sales.doctype.vehicle_sales_quote.vehicle_sales_quote.make_from_lead",
		frm: frm,
	});
}
