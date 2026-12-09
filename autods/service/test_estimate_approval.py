# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Approved is set only by RepairEstimate.approve. The status Select cannot set it."""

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
	for key, value in values.items():
		setattr(doc, key, value)
	return doc


class TestEstimateApproval(unittest.TestCase):
	def test_status_options_are_unchanged(self):
		meta = json.loads(_ESTIMATE_JSON.read_text())
		status = next(field for field in meta["fields"] if field["fieldname"] == "status")
		self.assertEqual(status["options"], "Draft\nSubmitted\nApproved\nRejected\nConverted to RO")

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

	def test_other_statuses_are_not_blocked(self):
		RepairEstimate._reject_manual_approval(_estimate(status="Rejected"))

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
			self.assertTrue(doc.flags.get("via_approve_method"))
			doc.save.assert_called_once_with()

	def test_service_manager_can_approve(self):
		import frappe

		with (
			_session_user("lead@example.com"),
			patch.object(frappe, "get_roles", lambda user=None: ["Service Manager"]),
		):
			self.assertTrue(user_can_approve_estimate())

	def test_approve_method_is_not_rejected_as_a_select_edit(self):
		doc = _estimate(status="Approved", flags=_Flags(via_approve_method=True))
		RepairEstimate._reject_manual_approval(doc)
