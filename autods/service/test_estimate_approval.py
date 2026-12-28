# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate status is read only. Workflow actions set it.

Approved is set only by RepairEstimate.approve. A submitted estimate may change
status only from Submitted to Approved, and only through that method. A draft
save cannot change status. Status is the only allow_on_submit field, so charge
edits stay under Frappe's submitted-document check. docstatus stays 1.
"""

import json
import sys
import types
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import MagicMock, patch


def _install_import_stubs():
	frappe_mod = sys.modules.get("frappe")
	# A bench install lives under apps/frappe, not site-packages. Leave that module alone.
	if frappe_mod is not None and getattr(frappe_mod, "__file__", None):
		return

	def _module(name, **attrs):
		mod = sys.modules.get(name)
		if mod is None:
			mod = types.ModuleType(name)
			sys.modules[name] = mod
		for key, value in attrs.items():
			setattr(mod, key, value)
		return mod

	class ValidationError(Exception):
		pass

	class PermissionError(Exception):
		pass

	def throw(message, exc=ValidationError, **kwargs):
		raise exc(message)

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
		throw=throw,
		whitelist=whitelist,
		ValidationError=ValidationError,
		PermissionError=PermissionError,
		db=MagicMock(),
		session=types.SimpleNamespace(user="advisor@example.com"),
		get_roles=lambda user=None: [],
	)

	class Document:
		def is_new(self):
			return False

	_module("frappe.model", Document=Document)
	_module("frappe.model.document", Document=Document)
	_module(
		"frappe.utils.data",
		cint=lambda value: int(value or 0),
		flt=_flt,
		getdate=lambda value=None: value,
		today=lambda: "2026-12-09",
	)
	_module("frappe.utils", data=sys.modules["frappe.utils.data"])
	_module("erpnext", stock=types.SimpleNamespace())
	_module("erpnext.stock", utils=types.SimpleNamespace())
	_module("erpnext.stock.utils", get_combine_datetime=lambda *args, **kwargs: None)


_install_import_stubs()

from autods.service.doctype.repair_estimate.repair_estimate import (
	RepairEstimate,
	user_can_approve_estimate,
)

_ESTIMATE_JSON = Path(__file__).parent / "doctype" / "repair_estimate" / "repair_estimate.json"


class _Flags(dict):
	def get(self, key, default=None):
		return super().get(key, default)

	def __getattr__(self, key):
		try:
			return self[key]
		except KeyError as exc:
			raise AttributeError(key) from exc

	def __setattr__(self, key, value):
		self[key] = value


@contextmanager
def _session_user(user):
	"""Point the session at one user, then put the previous user back.

	A bench session is a dict. patch.object reads session.__dict__, and that
	lookup is None, so it is not used here. A missing session is left alone.
	"""
	import frappe

	session = getattr(frappe, "session", None)
	if session is None:
		yield
		return
	if isinstance(session, dict):
		previous = session.get("user")
		session["user"] = user
		try:
			yield
		finally:
			if previous is None:
				session.pop("user", None)
			else:
				session["user"] = previous
		return
	previous = getattr(session, "user", None)
	session.user = user
	try:
		yield
	finally:
		session.user = previous


def _estimate(**values):
	doc = RepairEstimate.__new__(RepairEstimate)
	doc.name = "RE-1"
	doc.status = "Submitted"
	doc.docstatus = 1
	doc.flags = _Flags()
	doc.is_new = lambda: False
	doc.save = MagicMock()
	doc.reload = MagicMock()
	for key, value in values.items():
		setattr(doc, key, value)
	return doc


class TestEstimateApproval(unittest.TestCase):
	def test_status_options_are_unchanged(self):
		meta = json.loads(_ESTIMATE_JSON.read_text())
		status = next(field for field in meta["fields"] if field["fieldname"] == "status")
		self.assertEqual(status["options"], "Draft\nSubmitted\nApproved\nRejected\nConverted to RO")
		self.assertEqual(status.get("read_only"), 1)
		self.assertEqual(status.get("default"), "Draft")

	def test_editing_the_select_does_not_approve(self):
		import frappe

		doc = _estimate(status="Approved")
		with patch.object(frappe.db, "get_value", return_value="Submitted"):
			with self.assertRaises(frappe.PermissionError) as raised:
				RepairEstimate._reject_manual_approval(doc)
		self.assertIn("Approve Estimate", str(raised.exception))

	def test_saving_an_already_approved_estimate_is_allowed(self):
		import frappe

		with patch.object(frappe.db, "get_value", return_value="Approved"):
			RepairEstimate._reject_manual_approval(_estimate(status="Approved"))

	def test_a_draft_cannot_be_saved_as_rejected(self):
		import frappe

		doc = _estimate(status="Rejected", docstatus=0)
		with patch.object(frappe.db, "get_value", return_value="Draft"):
			with self.assertRaises(frappe.PermissionError) as raised:
				RepairEstimate._reject_manual_approval(doc)
		self.assertIn("workflow actions", str(raised.exception))

	def test_a_draft_cannot_be_saved_as_submitted(self):
		import frappe

		doc = _estimate(status="Submitted", docstatus=0)
		with patch.object(frappe.db, "get_value", return_value="Draft"):
			with self.assertRaises(frappe.PermissionError) as raised:
				RepairEstimate._reject_manual_approval(doc)
		self.assertIn("workflow actions", str(raised.exception))

	def test_a_draft_save_keeps_draft(self):
		import frappe

		doc = _estimate(status="Draft", docstatus=0)
		with patch.object(frappe.db, "get_value", return_value="Draft"):
			RepairEstimate._reject_manual_approval(doc)

	def test_a_new_draft_cannot_start_as_submitted(self):
		import frappe

		doc = _estimate(status="Submitted", docstatus=0)
		doc.is_new = lambda: True
		with self.assertRaises(frappe.PermissionError) as raised:
			RepairEstimate._reject_manual_approval(doc)
		self.assertIn("workflow actions", str(raised.exception))

	def test_a_stored_rejected_draft_can_still_be_saved(self):
		import frappe

		doc = _estimate(status="Rejected", docstatus=0)
		with patch.object(frappe.db, "get_value", return_value="Rejected"):
			RepairEstimate._reject_manual_approval(doc)

	def test_status_is_the_only_field_allowed_on_submit(self):
		meta = json.loads(_ESTIMATE_JSON.read_text())
		flagged = [field["fieldname"] for field in meta["fields"] if field.get("allow_on_submit")]
		self.assertEqual(flagged, ["status"])
		charges = next(field for field in meta["fields"] if field["fieldname"] == "charges")
		self.assertNotIn("allow_on_submit", charges)
		child_path = _ESTIMATE_JSON.parent.parent / "repair_estimate_charges" / "repair_estimate_charges.json"
		child = json.loads(child_path.read_text())
		child_flagged = [field["fieldname"] for field in child["fields"] if field.get("allow_on_submit")]
		self.assertEqual(child_flagged, [])

	def test_user_without_the_role_cannot_approve(self):
		import frappe

		doc = _estimate()
		with (
			_session_user("advisor@example.com"),
			patch.object(frappe, "get_roles", lambda user=None: ["Service User"]),
		):
			with self.assertRaises(frappe.PermissionError) as raised:
				RepairEstimate.approve(doc)
			self.assertIn("Not permitted", str(raised.exception))
			self.assertEqual(doc.status, "Submitted")
			doc.save.assert_not_called()
			self.assertFalse(user_can_approve_estimate())

	def test_system_manager_approve_sets_status_through_the_method(self):
		import frappe

		doc = _estimate()
		with (
			_session_user("manager@example.com"),
			patch.object(frappe, "get_roles", lambda user=None: ["System Manager"]),
		):
			self.assertEqual(RepairEstimate.approve(doc), "RE-1")
			self.assertEqual(doc.status, "Approved")
			self.assertEqual(doc.docstatus, 1)
			self.assertTrue(doc.flags.get("via_approve_method"))
			self.assertFalse(doc.flags.get("ignore_validate_update_after_submit"))
			doc.reload.assert_called_once_with()
			doc.save.assert_called_once_with()

	def test_service_manager_approve_sets_status_through_the_method(self):
		import frappe

		doc = _estimate()
		with (
			_session_user("lead@example.com"),
			patch.object(frappe, "get_roles", lambda user=None: ["Service Manager"]),
		):
			self.assertEqual(RepairEstimate.approve(doc), "RE-1")
			self.assertEqual(doc.status, "Approved")
			self.assertEqual(doc.docstatus, 1)
			doc.save.assert_called_once_with()

	def test_service_manager_can_approve(self):
		import frappe

		with (
			_session_user("lead@example.com"),
			patch.object(frappe, "get_roles", lambda user=None: ["Service Manager"]),
		):
			self.assertTrue(user_can_approve_estimate())

	def test_adr_164_records_the_read_only_status(self):
		from pathlib import Path

		root = Path(__file__).resolve().parents[2]
		for path in (
			root / "docs" / "autods" / "DECISION_LOG.md",
			root / "docs" / "project" / "DECISION_LOG.md",
		):
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-163"), text.index("## ADR-164"))
			self.assertIn("## ADR-164 — Repair Estimate status is read only", text)
			self.assertIn("GitHub issue 193", text)
			self.assertIn("Status is read only", text)

	def test_approve_method_is_not_rejected_as_a_select_edit(self):
		import frappe

		doc = _estimate(status="Approved", flags=_Flags(via_approve_method=True))
		with patch.object(frappe.db, "get_value", return_value="Submitted"):
			RepairEstimate._reject_manual_approval(doc)
			RepairEstimate.before_update_after_submit(doc)

	def test_draft_estimate_cannot_be_approved(self):
		import frappe

		doc = _estimate(docstatus=0, status="Draft")
		with (
			_session_user("manager@example.com"),
			patch.object(frappe, "get_roles", lambda user=None: ["System Manager"]),
		):
			with self.assertRaises(frappe.ValidationError) as raised:
				RepairEstimate.approve(doc)
			self.assertIn("Submit the Repair Estimate", str(raised.exception))
			self.assertEqual(doc.status, "Draft")
			self.assertEqual(doc.docstatus, 0)
			doc.save.assert_not_called()

	def test_cancelled_estimate_cannot_be_approved(self):
		import frappe

		doc = _estimate(docstatus=2, status="Submitted")
		with (
			_session_user("manager@example.com"),
			patch.object(frappe, "get_roles", lambda user=None: ["System Manager"]),
		):
			with self.assertRaises(frappe.ValidationError) as raised:
				RepairEstimate.approve(doc)
			self.assertIn("cancelled", str(raised.exception))
			self.assertEqual(doc.status, "Submitted")
			self.assertEqual(doc.docstatus, 2)
			doc.save.assert_not_called()

	def test_repeat_approval_does_not_save_again(self):
		import frappe

		doc = _estimate(status="Approved")
		with (
			_session_user("manager@example.com"),
			patch.object(frappe, "get_roles", lambda user=None: ["System Manager"]),
		):
			self.assertEqual(RepairEstimate.approve(doc), "RE-1")
			self.assertEqual(doc.status, "Approved")
			self.assertEqual(doc.docstatus, 1)
			doc.save.assert_not_called()

	def test_direct_submitted_status_edits_are_rejected(self):
		import frappe

		for new_status in ("Approved", "Rejected", "Draft", "Converted to RO"):
			doc = _estimate(status=new_status)
			with patch.object(frappe.db, "get_value", return_value="Submitted"):
				with self.assertRaises(frappe.PermissionError) as raised:
					RepairEstimate.before_update_after_submit(doc)
			self.assertIn("Approve Estimate", str(raised.exception))

	def test_submitted_status_that_did_not_change_can_be_saved(self):
		import frappe

		doc = _estimate(status="Submitted")
		with patch.object(frappe.db, "get_value", return_value="Submitted"):
			RepairEstimate.before_update_after_submit(doc)

	def test_approve_flag_does_not_allow_a_different_transition(self):
		import frappe

		doc = _estimate(status="Approved", flags=_Flags(via_approve_method=True))
		with patch.object(frappe.db, "get_value", return_value="Rejected"):
			with self.assertRaises(frappe.PermissionError):
				RepairEstimate.before_update_after_submit(doc)
