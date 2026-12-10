# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Job Card submits its Material Request when the caller may submit it."""

import sys
import types
import unittest
from unittest.mock import MagicMock, patch


def _install_import_stubs():
	frappe_mod = sys.modules.get("frappe")
	# A bench install lives under apps/frappe, not site-packages. Leave that module alone.
	if frappe_mod is not None and getattr(frappe_mod, "__file__", None):
		return
	if frappe_mod is not None:
		# Another test already installed a stub. Do not replace it.
		data = sys.modules.get("frappe.utils.data")
		if data is not None:
			if not hasattr(data, "now"):
				data.now = lambda: "2026-12-09 00:00:00"
			if not hasattr(data, "time_diff_in_hours"):
				data.time_diff_in_hours = lambda start, end: 0
			if not hasattr(data, "get_datetime"):
				data.get_datetime = lambda value=None, *args, **kwargs: value
			if not hasattr(data, "add_to_date"):
				data.add_to_date = lambda *args, **kwargs: None
		if not hasattr(frappe_mod, "has_permission"):
			frappe_mod.has_permission = lambda *args, **kwargs: False
		return

	def _module(name, **attrs):
		mod = sys.modules.get(name)
		if mod is None:
			mod = types.ModuleType(name)
			sys.modules[name] = mod
		for key, value in attrs.items():
			setattr(mod, key, value)
		return mod

	def whitelist(*args, **kwargs):
		if args and callable(args[0]):
			return args[0]

		def decorator(fn):
			return fn

		return decorator

	def _flt(value, precision=None):
		if value in (None, ""):
			return 0.0
		return float(value)

	_module(
		"frappe",
		_=lambda message, *args, **kwargs: message,
		throw=lambda message, *args, **kwargs: (_ for _ in ()).throw(Exception(message)),
		whitelist=whitelist,
		bold=lambda value: value,
		has_permission=lambda *args, **kwargs: False,
	)

	class Document:
		pass

	_module("frappe.model", Document=Document)
	_module("frappe.model.document", Document=Document)
	_module(
		"frappe.utils.data",
		flt=_flt,
		get_datetime=lambda value=None, *args, **kwargs: value,
		getdate=lambda value=None, *args, **kwargs: value,
		now=lambda: "2026-12-09 00:00:00",
		time_diff_in_hours=lambda start, end: 0,
		add_to_date=lambda *args, **kwargs: None,
	)
	_module("frappe.utils", data=sys.modules["frappe.utils.data"])


_install_import_stubs()

from autods.service.doctype.job_card.job_card import (
	JobCard,
	_link_material_request_to_spareparts_rows,
	_submit_material_request_for_issue,
)


class TestMaterialRequestSubmitPermission(unittest.TestCase):
	def test_submits_draft_when_caller_may_submit(self):
		material_request = MagicMock()
		material_request.docstatus = 0

		def _submit():
			material_request.docstatus = 1

		material_request.submit.side_effect = _submit
		with patch(
			"autods.service.doctype.job_card.job_card.frappe.has_permission",
			return_value=True,
		) as has_permission:
			result = _submit_material_request_for_issue(material_request)

		has_permission.assert_called_once_with("Material Request", "submit", material_request)
		material_request.submit.assert_called_once_with()
		self.assertEqual(result.docstatus, 1)

	def test_keeps_draft_without_submit_permission(self):
		material_request = MagicMock()
		material_request.docstatus = 0
		with patch(
			"autods.service.doctype.job_card.job_card.frappe.has_permission",
			return_value=False,
		):
			result = _submit_material_request_for_issue(material_request)

		material_request.submit.assert_not_called()
		self.assertEqual(result.docstatus, 0)

	def test_does_not_submit_twice(self):
		material_request = MagicMock()
		material_request.docstatus = 1
		with patch(
			"autods.service.doctype.job_card.job_card.frappe.has_permission",
		) as has_permission:
			_submit_material_request_for_issue(material_request)

		has_permission.assert_not_called()
		material_request.submit.assert_not_called()


class TestServiceJobCardMaterialRequestHooks(unittest.TestCase):
	def test_hooks_return_without_posting(self):
		jc = JobCard.__new__(JobCard)
		self.assertIsNone(jc.validate_incoming_material_demand(object()))
		self.assertIsNone(jc.set_requested_qty())


class TestSubmittedJobCardSparepartsLink(unittest.TestCase):
	def test_submitted_job_card_keeps_the_spareparts_link(self):
		row = MagicMock()
		row.item_code = "PART-A"
		row.material_request = None
		job_doc = MagicMock()
		job_doc.docstatus = 1
		job_doc.spareparts_requests = [row]

		with patch(
			"autods.service.doctype.job_card.job_card.frappe.get_doc",
			return_value=job_doc,
			create=True,
		):
			_link_material_request_to_spareparts_rows("JC-001", "MAT-MR-NEW", {"PART-A"})

		self.assertEqual(row.material_request, "MAT-MR-NEW")
		self.assertTrue(job_doc.flags.ignore_validate_update_after_submit)
		job_doc.save.assert_called_once_with(ignore_permissions=True)
