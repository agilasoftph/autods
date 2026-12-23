// Copyright (c) 2025, Agilasoft Technologies Inc. and contributors
// For license information, please see license.txt

function autods_set_repair_type_query(frm) {
	frm.set_query('repair_type', function() {
		if (!frm.doc.service_type) {
			return {};
		}
		return {
			query: 'autods.service.queries.repair_type_link_query',
			filters: { service_type: frm.doc.service_type },
		};
	});
}

function autods_offer_repair_order(frm) {
	var pending = 0;
	var found = '';
	function consider(name) {
		if (name && !found) {
			found = name;
		}
		pending -= 1;
		if (pending > 0) {
			return;
		}
		if (found) {
			frm.add_custom_button(__('Open Repair Order'), function() {
				frappe.set_route('Form', 'Repair Order', found);
			}, __('View'));
			return;
		}
		frm.add_custom_button(__('Create Repair Order'), function() {
			frappe.confirm(
				__('Create a new Repair Order from this appointment?'),
				function() {
					frm.call({
						doc: frm.doc,
						method: 'create_repair_order',
						callback: function(r) {
							if (r.message) {
								frappe.set_route('Form', 'Repair Order', r.message);
							}
						}
					});
				}
			);
		}, __('Create'));
	}
	if (frm.doc.repair_estimate) {
		pending += 1;
		frappe.db.get_value('Repair Estimate', frm.doc.repair_estimate, 'repair_order', function(r) {
			consider(r && r.repair_order);
		});
	}
	pending += 1;
	frappe.db.get_value(
		'Repair Order',
		{ service_appointment: frm.doc.name, docstatus: ['<', 2] },
		'name',
		function(r) {
			consider(r && r.name);
		}
	);
}

function autods_show_cancellation_reason(frm) {
	frm.toggle_display('cancellation_reason', frm.doc.docstatus === 2);
	frm.set_df_property('cancellation_reason', 'read_only', 1);
}

function autods_collect_cancellation_reason(frm) {
	if (frm.doc.docstatus !== 1) {
		return;
	}
	if ((frm.doc.cancellation_reason || '').trim()) {
		return;
	}
	frappe.dom.unfreeze();
	return new Promise(function(resolve, reject) {
		var submitted = false;
		var dialog = frappe.prompt(
			[
				{
					fieldname: 'cancellation_reason',
					fieldtype: 'Small Text',
					label: __('Cancellation Reason'),
					reqd: 1,
				},
			],
			function(values) {
				submitted = true;
				frm.call({
					doc: frm.doc,
					method: 'set_cancellation_reason',
					args: { reason: values.cancellation_reason },
					callback: function(r) {
						if (r.exc) {
							frappe.validated = false;
							reject();
							return;
						}
						frm.doc.cancellation_reason = r.message || values.cancellation_reason;
						resolve();
					},
					error: function() {
						frappe.validated = false;
						reject();
					},
				});
			},
			__('Cancel Service Appointment'),
			__('Cancel Appointment')
		);
		dialog.onhide = function() {
			if (!submitted) {
				frappe.validated = false;
				reject();
			}
		};
	});
}

frappe.ui.form.on('Service Appointment', {
	setup: function(frm) {
		autods_set_repair_type_query(frm);
	},
	refresh: function(frm) {
		autods_set_repair_type_query(frm);
		autods_show_cancellation_reason(frm);

		if (frm.doc.__islocal) return;

		var submitted = frm.doc.docstatus === 1;
		var allowed = submitted && ['Confirmed', 'In Progress'].indexOf(frm.doc.status) >= 0;

		if (allowed && !frm.doc.repair_estimate) {
			frm.add_custom_button(__('Create Repair Estimate'), function() {
				frappe.confirm(
					__('Create a new Repair Estimate from this appointment?'),
					function() {
						frm.call({
							doc: frm.doc,
							method: 'create_repair_estimate',
							callback: function(r) {
								if (r.message) {
									frappe.set_route('Form', 'Repair Estimate', r.message);
								}
							}
						});
					}
				);
			}, __('Create'));
		}

		if (allowed && !frm.doc.repair_order) {
			autods_offer_repair_order(frm);
		}

		if (frm.doc.repair_estimate) {
			frm.add_custom_button(__('Open Repair Estimate'), function() {
				frappe.set_route('Form', 'Repair Estimate', frm.doc.repair_estimate);
			}, __('View'));
		}
		if (frm.doc.repair_order) {
			frm.add_custom_button(__('Open Repair Order'), function() {
				frappe.set_route('Form', 'Repair Order', frm.doc.repair_order);
			}, __('View'));
		}
	},
	service_type: function(frm) {
		autods_set_repair_type_query(frm);
		if (frm.doc.repair_type) {
			frm.set_value('repair_type', '');
		}
	},
	appointment_date: function(frm) {
		// Optional: set default start/end time for new appointments
	},
	before_cancel: function(frm) {
		return autods_collect_cancellation_reason(frm);
	}
});
