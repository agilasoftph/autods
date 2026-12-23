// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

frappe.listview_settings["Principal Catalog Row"] = {
	onload(listview) {
		if (autods_list_has_field(listview, "kind")) {
			return;
		}
		const desk = autods_principal_desk();
		if (desk === "Spareparts") {
			listview.filter_area.add([["Principal Catalog Row", "kind", "=", "Item"]]);
		} else if (desk === "Vehicle Sales") {
			listview.filter_area.add([
				["Principal Catalog Row", "kind", "in", ["Make", "Model", "Variant"]],
			]);
		}
	},
};

function autods_principal_desk() {
	const path = (window.location.pathname || "").toLowerCase();
	if (path.indexOf("/spareparts/") !== -1 || path.endsWith("/spareparts")) {
		return "Spareparts";
	}
	if (path.indexOf("/vehicle-sales/") !== -1 || path.endsWith("/vehicle-sales")) {
		return "Vehicle Sales";
	}
	if (path.indexOf("/principal-management/") !== -1 || path.endsWith("/principal-management")) {
		return "Principal Management";
	}
	const sidebar = frappe.app && frappe.app.sidebar;
	if (sidebar && sidebar.current_module) {
		return sidebar.current_module;
	}
	const history = frappe.route_history || [];
	for (let i = history.length - 2; i >= 0; i--) {
		const text = (history[i] || []).join(" ").toLowerCase();
		if (text.indexOf("spareparts") !== -1) {
			return "Spareparts";
		}
		if (text.indexOf("vehicle sales") !== -1 || text.indexOf("vehicle-sales") !== -1) {
			return "Vehicle Sales";
		}
		if (
			text.indexOf("principal management") !== -1 ||
			text.indexOf("principal-management") !== -1
		) {
			return "Principal Management";
		}
	}
	return "";
}

function autods_list_has_field(listview, fieldname) {
	const current =
		(listview.filter_area && listview.filter_area.get && listview.filter_area.get()) || [];
	return current.some((row) => row[1] === fieldname);
}
