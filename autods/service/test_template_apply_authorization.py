# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service template apply must honor Repair Order and Repair Estimate permissions.

Run from the app root:

    python3 -m unittest autods.service.test_template_apply_authorization

The stand-in for Frappe's whitelist, ``get_doc``, and ``Document._save`` follows
Frappe 16.65.0 (tag ``v16.65.0``, commit ``314dec450``): ``frappe/__init__.py``
``whitelist`` / ``is_whitelisted``, ``frappe/handler.py`` ``execute_cmd`` and
``run_doc_method``, and ``frappe/model/document.py`` ``get_doc_permission_check``,
``has_permission``, ``check_permission``, and ``_save``.
"""

import copy
import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock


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
			if not hasattr(mod, key):
				setattr(mod, key, value)
		return mod

	def _flt(value, precision=None):
		if value in (None, ""):
			return 0.0
		return float(value)

	def _cint(value):
		try:
			return int(value)
		except (TypeError, ValueError):
			return 0

	class Session(dict):
		@property
		def user(self):
			return self.get("user")

		@user.setter
		def user(self, value):
			self["user"] = value

	class PermissionError(Exception):
		pass

	class DoesNotExistError(Exception):
		pass

	class ValidationError(Exception):
		pass

	def throw(message, exc=None, **kwargs):
		if exc is None:
			exc = Exception
		raise exc(message)

	whitelisted = set()
	guest_methods = set()

	def whitelist(allow_guest=False, xss_safe=False, methods=None):
		# frappe/__init__.py whitelist: guest access is opt-in, default False.
		if callable(allow_guest):
			fn = allow_guest
			whitelisted.add(fn)
			fn.allow_guest = False
			return fn

		def inner(fn):
			whitelisted.add(fn)
			fn.allow_guest = bool(allow_guest)
			if allow_guest:
				guest_methods.add(fn)
			return fn

		return inner

	def is_whitelisted(method):
		# frappe/__init__.py is_whitelisted: a Guest session cannot call a method
		# unless the decorator set allow_guest. No DocType permission is checked here.
		is_guest = session.get("user") == "Guest"
		if method not in whitelisted or (is_guest and method not in guest_methods):
			raise PermissionError("Function is not whitelisted")

	session = Session(user="Guest")
	data = _module(
		"frappe.utils.data",
		flt=_flt,
		cint=_cint,
		getdate=lambda value=None: value,
		get_datetime=lambda value=None: value,
		nowdate=lambda: "2026-01-01",
		nowtime=lambda: "00:00:00",
		today=lambda: "2026-01-01",
		add_to_date=lambda value=None, **kwargs: value,
	)
	_module("frappe.utils", data=data, flt=_flt, cint=_cint, getdate=lambda value=None: value)
	_module("frappe.model")

	class Document:
		pass

	_module("frappe.model.document", Document=Document)
	_module("erpnext")
	_module("erpnext.stock")
	_module("erpnext.stock.utils", get_combine_datetime=lambda *args, **kwargs: None)

	db = MagicMock()
	db.get_value.return_value = None
	db.exists.return_value = None

	frappe = _module(
		"frappe",
		_=lambda message, *args, **kwargs: message,
		throw=throw,
		whitelist=whitelist,
		is_whitelisted=is_whitelisted,
		whitelisted=whitelisted,
		guest_methods=guest_methods,
		PermissionError=PermissionError,
		DoesNotExistError=DoesNotExistError,
		ValidationError=ValidationError,
		session=session,
		db=db,
		bold=lambda text: str(text),
		msgprint=lambda *args, **kwargs: None,
		log_error=lambda *args, **kwargs: None,
		parse_json=json.loads,
		form_dict={},
	)
	frappe.get_doc = _get_doc
	frappe.new_doc = _new_doc
	frappe.has_permission = _has_permission


_RIGHTS = {
	"select",
	"read",
	"write",
	"create",
	"delete",
	"submit",
	"cancel",
	"amend",
	"print",
	"email",
	"report",
	"import",
	"export",
	"share",
}


def _grants(path):
	"""Role -> rights, from a DocType JSON permission table."""
	rows = json.loads(Path(path).read_text())["permissions"]
	grants = {}
	for row in rows:
		rights = {right for right in _RIGHTS if row.get(right)}
		grants.setdefault(row["role"], set()).update(rights)
	return grants


_SERVICE = Path(__file__).resolve().parent
_PERM = {
	"Repair Order": _grants(_SERVICE / "doctype" / "repair_order" / "repair_order.json"),
	"Repair Estimate": _grants(_SERVICE / "doctype" / "repair_estimate" / "repair_estimate.json"),
	"Service Template": _grants(_SERVICE / "doctype" / "service_template" / "service_template.json"),
}


class _Flags:
	def __init__(self):
		self.ignore_permissions = False


class _Row:
	def __init__(self, data):
		self.__dict__.update(data)

	def as_dict(self):
		return dict(self.__dict__)


class _Order:
	"""Document stand-in whose save follows Document._save's permission order."""

	def __init__(self, doctype, name):
		self.doctype = doctype
		self.name = name
		self.flags = _Flags()
		self.customer = None
		self.vehicle_unit = None
		self.plate_no = None
		self.charges = []
		self.quality_inspections = []
		self.sales_taxes_and_charges = []
		self.docstatus = 0
		self.service_template = None
		self.terms_and_conditions = None
		self.tc_notes = None
		self.insurance_participation_fee = 0
		self.insurance_depreciation_fee = 0
		self.insurance_other_fees_customer = 0
		self.total_net_customer = 0
		self.total_net_insurance = 0
		self.total_net_warranty = 0
		self.net_total = 0
		self.total_taxes_and_charges = 0
		self.grand_total = 0
		self._authorized_name = None

	def append(self, fieldname, value):
		row = value if isinstance(value, _Row) else _Row(value)
		getattr(self, fieldname).append(row)
		return row

	def update(self, data):
		for key, value in data.items():
			setattr(self, key, value)

	def as_dict(self):
		# Document.as_dict returns the field dict unfiltered. The loader puts that
		# dict on the whitelisted response.
		return {
			"doctype": self.doctype,
			"name": self.name,
			"customer": self.customer,
			"vehicle_unit": self.vehicle_unit,
			"plate_no": self.plate_no,
			"grand_total": self.grand_total,
			"net_total": self.net_total,
			"charges": [row.as_dict() for row in self.charges],
		}

	def check_permission(self, permtype="read", permlevel=None):
		# document.py: ignore_permissions short-circuits before the role check.
		if self.flags.ignore_permissions:
			return
		if not _has_permission(self.doctype, permtype, self):
			raise frappe.PermissionError(f"No {permtype} permission on {self.doctype} {self.name}")
		if permtype == "write":
			self._authorized_name = self.name

	def has_permission(self, permtype="read", **kwargs):
		if self.flags.ignore_permissions:
			return True
		return _has_permission(self.doctype, permtype, self)

	def save(self, ignore_permissions=None, ignore_version=None):
		# document.py _save sets the flag, then check_permission("write"), then writes.
		if ignore_permissions is not None:
			self.flags.ignore_permissions = bool(ignore_permissions)
		self.check_permission("write", "save")
		if not self.flags.ignore_permissions and self._authorized_name not in (None, self.name):
			raise frappe.PermissionError("Saved document is not the document that was authorized")
		case = frappe._case
		case.saves.append(
			{
				"doctype": self.doctype,
				"name": self.name,
				"ignore_permissions": self.flags.ignore_permissions,
				"authorized_name": self._authorized_name,
			}
		)
		case.persist(self)
		return self

	def run_method(self, method, **kwargs):
		return getattr(self, method)(**kwargs)


def _case():
	return frappe._case


def _has_permission(doctype=None, ptype="read", doc=None, user=None, throw=False, **kwargs):
	"""Role rows from the DocType JSON, then a share, as in frappe/permissions.py.

	A string ``doc`` loads the document first, matching ``has_permission`` when the
	caller passes a name. That load counts. A later ``get_doc`` of the same name is
	a second lookup.
	"""
	case = _case()
	user = user or frappe.session.user
	if isinstance(doc, str):
		doc = _get_doc(doctype, doc)
	if user == "Administrator":
		allowed = True
	else:
		roles = case.roles.get(user, [])
		role_rights = set()
		for role in roles:
			role_rights.update(case.perms.get(doctype, {}).get(role, ()))
		allowed = ptype in role_rights
		if not allowed and doc is not None and not isinstance(doc, str):
			allowed = (user, doctype, doc.name, ptype) in case.shares
	if throw and not allowed:
		name = getattr(doc, "name", "") or ""
		raise frappe.PermissionError(f"No {ptype} permission on {doctype} {name}")
	return allowed


def _bind(doc):
	controller = _CONTROLLERS[doc.doctype]
	for name in (
		"_charge_rows",
		"_add_bill_type_amount",
		"fetch_template_items",
		"calculate_child_table_amounts",
		"calculate_totals",
		"calculate_insurance_rollups",
		"calculate_insurance_collectibles",
		"calculate_sales_taxes",
		"calculate_bill_to_summaries",
	):
		method = getattr(controller, name, None)
		if method is not None:
			setattr(doc, name, types.MethodType(method, doc))
	return doc


def _get_doc(doctype, name=None, **kwargs):
	case = _case()
	if isinstance(doctype, dict):
		doc = _new_doc(doctype.get("doctype"))
		doc.update(doctype)
		return doc
	key = (doctype, name)
	case.loads.append(key)
	if case.loads.count(key) >= 2 and key in case.swap:
		doc = case.swap[key]
	else:
		try:
			doc = case.docs[key]
		except KeyError:
			raise frappe.DoesNotExistError(f"{doctype} {name} not found") from None
	check = kwargs.get("check_permission")
	if check:
		doc.check_permission(check if isinstance(check, str) else "read")
	return doc


def _new_doc(doctype):
	doc = _Order(doctype, None)
	return _bind(doc)


_install_import_stubs()

import frappe

from autods.service.doctype.repair_estimate.repair_estimate import (
	RepairEstimate,
)
from autods.service.doctype.repair_estimate.repair_estimate import (
	fetch_template_items as fetch_estimate_template_items,
)
from autods.service.doctype.repair_order.repair_order import (
	RepairOrder,
)
from autods.service.doctype.repair_order.repair_order import (
	fetch_template_items as fetch_order_template_items,
)

_CONTROLLERS = {
	"Repair Order": RepairOrder,
	"Repair Estimate": RepairEstimate,
}

_ENDPOINTS = (
	("Repair Order", fetch_order_template_items),
	("Repair Estimate", fetch_estimate_template_items),
)

_SALES_USER = "sales@example.com"
_SYSTEM_MANAGER = "manager@example.com"
_SERVICE_MANAGER = "service-manager@example.com"
_TEMPLATE = "TPL-SECRET"
_TEMPLATE_ITEM = "TEMPLATE-LABOR"
_ORIGINAL_ITEM = "ORIGINAL-LABOR"


class TemplateApplyAuthorizationTest(unittest.TestCase):
	def setUp(self):
		self.docs = {}
		self.store = {}
		self.loads = []
		self.saves = []
		self.swap = {}
		self.shares = set()
		self.perms = _PERM
		self.roles = {
			"Guest": ["Guest"],
			_SALES_USER: ["All", "Sales User"],
			_SYSTEM_MANAGER: ["All", "Desk User", "System Manager"],
			_SERVICE_MANAGER: ["All", "Desk User", "Service Manager"],
		}
		frappe._case = self
		frappe.form_dict = {}
		frappe.session.user = _SALES_USER
		self.template = _Order("Service Template", _TEMPLATE)
		self.template.terms_and_conditions = None
		self.template.tc_notes = None
		self.template.service_inspections = []
		self.template.charges = [
			_Row(
				{
					"service_item_type": "Service",
					"item": _TEMPLATE_ITEM,
					"qty": 2,
					"rate": 750,
					"amount": 1500,
					"bill_type": "Customer",
				}
			)
		]
		self.docs[("Service Template", _TEMPLATE)] = self.template

	def persist(self, doc):
		self.store[(doc.doctype, doc.name)] = {
			"customer": doc.customer,
			"vehicle_unit": doc.vehicle_unit,
			"plate_no": doc.plate_no,
			"grand_total": doc.grand_total,
			"items": [(row.item, row.rate) for row in doc.charges],
		}

	def _snapshot(self, doctype, name):
		return copy.deepcopy(self.store[(doctype, name)])

	def _order(self, doctype, name, customer, vehicle, plate):
		doc = _bind(_Order(doctype, name))
		doc.customer = customer
		doc.vehicle_unit = vehicle
		doc.plate_no = plate
		doc.grand_total = 100
		doc.append(
			"charges",
			{
				"service_item_type": "Service",
				"item": _ORIGINAL_ITEM,
				"qty": 1,
				"rate": 100,
				"amount": 100,
				"bill_type": "Customer",
			},
		)
		self.docs[(doctype, name)] = doc
		self.persist(doc)
		return doc

	def _share(self, user, doctype, name, *rights):
		for right in rights:
			self.shares.add((user, doctype, name, right))

	def _execute(self, method, *, form_dict=False, **kwargs):
		"""handler.execute_cmd: whitelist gate, then the method with the request values."""
		frappe.is_whitelisted(method)
		if form_dict:
			frappe.form_dict = dict(kwargs)
			return method()
		return method(**kwargs)

	def _run_doc_method(self, doctype, name, **kwargs):
		"""handler.run_doc_method: load with read check, then the whitelisted method."""
		doc = frappe.get_doc(doctype, name, check_permission=True)
		fn = getattr(doc.fetch_template_items, "__func__", doc.fetch_template_items)
		frappe.is_whitelisted(fn)
		return doc.run_method("fetch_template_items", **kwargs)

	def _assert_refused(self, method, protected, **kwargs):
		before = {key: self._snapshot(*key) for key in protected}
		form_dict = kwargs.pop("form_dict", False)
		try:
			result = self._execute(method, form_dict=form_dict, **kwargs)
		except frappe.PermissionError:
			result = None
		except frappe.DoesNotExistError:
			result = None
		except Exception:
			result = None
		else:
			doc = result.get("doc") if isinstance(result, dict) else {}
			doc = doc or {}
			charges = []
			for row in doc.get("charges") or []:
				if isinstance(row, dict):
					charges.append((row.get("item"), row.get("rate"), row.get("amount")))
			self.fail(
				"signed-in caller received the saved document: "
				f"doctype={doc.get('doctype')!r} name={doc.get('name')!r} "
				f"customer={doc.get('customer')!r} vehicle_unit={doc.get('vehicle_unit')!r} "
				f"plate_no={doc.get('plate_no')!r} grand_total={doc.get('grand_total')!r} "
				f"charges={charges!r}"
			)
		for key, snapshot in before.items():
			self.assertEqual(self.store[key], snapshot, msg=f"{key} was written")
		return before

	def test_doctype_permissions_are_only_system_manager_for_orders(self):
		self.assertEqual(set(_PERM["Repair Order"]), {"System Manager"})
		self.assertIn("read", _PERM["Repair Order"]["System Manager"])
		self.assertIn("write", _PERM["Repair Order"]["System Manager"])
		self.assertEqual(set(_PERM["Repair Estimate"]), {"System Manager"})
		self.assertIn("write", _PERM["Repair Estimate"]["System Manager"])
		self.assertEqual(set(_PERM["Service Template"]), {"System Manager", "Service Manager"})

	def test_guest_is_rejected_before_a_document_load(self):
		for doctype, method in _ENDPOINTS:
			with self.subTest(doctype=doctype):
				self.loads.clear()
				frappe.session.user = "Guest"
				self._order(doctype, "JOB-1", "CUST-SECRET", "VU-SECRET", "PLT-SECRET")
				with self.assertRaises(frappe.PermissionError):
					self._execute(
						method,
						doctype=doctype,
						name="JOB-1",
						service_template=_TEMPLATE,
					)
				self.assertNotIn((doctype, "JOB-1"), self.loads)
				self.assertFalse(getattr(method, "allow_guest", True))

	def test_sales_user_cannot_apply_a_template_or_read_the_job(self):
		for doctype, method in _ENDPOINTS:
			with self.subTest(doctype=doctype):
				self.loads.clear()
				self.saves.clear()
				job = self._order(doctype, "JOB-1", "CUST-SECRET", "VU-SECRET", "PLT-SECRET")
				self._assert_refused(
					method,
					[(doctype, job.name)],
					name=job.name,
					service_template=_TEMPLATE,
				)
				self.assertFalse(self.saves)

	def test_form_dict_is_the_same_boundary_as_explicit_arguments(self):
		for doctype, method in _ENDPOINTS:
			with self.subTest(doctype=doctype):
				self.loads.clear()
				job = self._order(doctype, "JOB-1", "CUST-SECRET", "VU-SECRET", "PLT-SECRET")
				self._assert_refused(
					method,
					[(doctype, job.name)],
					form_dict=True,
					doctype=doctype,
					name=job.name,
					service_template=_TEMPLATE,
				)
				self.assertFalse(self.saves)

	def test_doc_payload_cannot_act_on_a_different_document(self):
		"""Write permission on the name argument must not save the doc payload's name."""
		for doctype, method in _ENDPOINTS:
			with self.subTest(doctype=doctype):
				self.loads.clear()
				self.saves.clear()
				self.swap.clear()
				allowed = self._order(doctype, "JOB-ALLOWED", "CUST-ALLOWED", "VU-ALLOWED", "PLT-A")
				victim = self._order(doctype, "JOB-VICTIM", "CUST-SECRET", "VU-SECRET", "PLT-SECRET")
				self._share(_SALES_USER, doctype, allowed.name, "read", "write")
				self._share(_SALES_USER, "Service Template", _TEMPLATE, "read")
				before_victim = self._snapshot(doctype, victim.name)
				try:
					result = self._execute(
						method,
						doctype=doctype,
						name=allowed.name,
						service_template=_TEMPLATE,
						doc={"name": victim.name, "customer": "SHOULD-NOT-SELECT"},
					)
				except (frappe.PermissionError, frappe.DoesNotExistError, Exception):
					result = None
				self.assertEqual(self.store[(doctype, victim.name)], before_victim)
				if isinstance(result, dict) and result.get("doc"):
					self.assertNotEqual(result["doc"].get("name"), victim.name)
					self.assertNotEqual(result["doc"].get("customer"), victim.customer)
					self.assertNotEqual(result["doc"].get("vehicle_unit"), victim.vehicle_unit)
				for save in self.saves:
					self.assertNotEqual(save["name"], victim.name)
					self.assertEqual(save["name"], save["authorized_name"])

	def test_json_doc_name_cannot_select_a_different_document(self):
		for doctype, method in _ENDPOINTS:
			with self.subTest(doctype=doctype):
				self.loads.clear()
				self.saves.clear()
				self._order(doctype, "JOB-ALLOWED", "CUST-ALLOWED", "VU-ALLOWED", "PLT-A")
				victim = self._order(doctype, "JOB-VICTIM", "CUST-SECRET", "VU-SECRET", "PLT-SECRET")
				self._share(_SALES_USER, doctype, "JOB-ALLOWED", "read", "write")
				self._share(_SALES_USER, "Service Template", _TEMPLATE, "read")
				before = self._snapshot(doctype, victim.name)
				payload = json.dumps({"name": victim.name})
				try:
					result = self._execute(
						method,
						doctype=doctype,
						name="JOB-ALLOWED",
						service_template=_TEMPLATE,
						doc=payload,
					)
				except Exception:
					result = None
				self.assertEqual(self.store[(doctype, victim.name)], before)
				if isinstance(result, dict) and result.get("doc"):
					self.assertNotEqual(result["doc"].get("customer"), "CUST-SECRET")
				for save in self.saves:
					self.assertNotEqual(save["name"], victim.name)

	def test_endpoint_does_not_load_or_save_the_other_doctype(self):
		pairs = (
			(fetch_order_template_items, "Repair Order", "Repair Estimate"),
			(fetch_estimate_template_items, "Repair Estimate", "Repair Order"),
		)
		for method, pinned, other in pairs:
			with self.subTest(endpoint=pinned, other=other):
				self.loads.clear()
				self.saves.clear()
				victim = self._order(other, "JOB-OTHER", "CUST-SECRET", "VU-SECRET", "PLT-SECRET")
				self._assert_refused(
					method,
					[(other, victim.name)],
					doctype=other,
					name=victim.name,
					service_template=_TEMPLATE,
				)
				self.assertNotIn((other, victim.name), self.loads)
				self.assertFalse(any(save["doctype"] == other for save in self.saves))

	def test_service_manager_cannot_rewrite_a_job(self):
		frappe.session.user = _SERVICE_MANAGER
		for doctype, method in _ENDPOINTS:
			with self.subTest(doctype=doctype):
				self.loads.clear()
				self.saves.clear()
				job = self._order(doctype, "JOB-1", "CUST-SECRET", "VU-SECRET", "PLT-SECRET")
				self._assert_refused(
					method,
					[(doctype, job.name)],
					doctype=doctype,
					name=job.name,
					service_template=_TEMPLATE,
				)
				self.assertFalse(self.saves)

	def test_write_share_without_template_read_does_not_apply(self):
		for doctype, method in _ENDPOINTS:
			with self.subTest(doctype=doctype):
				self.loads.clear()
				self.saves.clear()
				job = self._order(doctype, "JOB-1", "CUST-SECRET", "VU-SECRET", "PLT-SECRET")
				self._share(_SALES_USER, doctype, job.name, "read", "write")
				self._assert_refused(
					method,
					[(doctype, job.name)],
					doctype=doctype,
					name=job.name,
					service_template=_TEMPLATE,
				)
				self.assertFalse(self.saves)

	def test_unsaved_doc_does_not_return_template_lines_without_template_read(self):
		for doctype, method in _ENDPOINTS:
			with self.subTest(doctype=doctype):
				self.loads.clear()
				try:
					result = self._execute(
						method,
						doctype=doctype,
						service_template=_TEMPLATE,
						doc={"customer": "MINE", "vehicle_unit": "VU-MINE"},
					)
				except Exception:
					result = None
				self.assertIsNone(
					result,
					msg="unsaved apply returned template lines without template read permission",
				)

	def test_read_share_document_method_does_not_save(self):
		"""run_doc_method checks read, then the method must still require write."""
		for doctype, _method in _ENDPOINTS:
			with self.subTest(doctype=doctype):
				self.loads.clear()
				self.saves.clear()
				job = self._order(doctype, "JOB-1", "CUST-SECRET", "VU-SECRET", "PLT-SECRET")
				self._share(_SALES_USER, doctype, job.name, "read")
				self._share(_SALES_USER, "Service Template", _TEMPLATE, "read")
				before = self._snapshot(doctype, job.name)
				try:
					result = self._run_doc_method(
						doctype,
						job.name,
						service_template=_TEMPLATE,
					)
				except Exception:
					result = None
				else:
					doc = result.get("doc") if isinstance(result, dict) else {}
					self.fail(
						"document method returned the job to a read-only caller: "
						f"customer={(doc or {}).get('customer')!r} "
						f"vehicle_unit={(doc or {}).get('vehicle_unit')!r} "
						f"grand_total={(doc or {}).get('grand_total')!r}"
					)
				self.assertEqual(self.store[(doctype, job.name)], before)
				for save in self.saves:
					self.assertFalse(save["ignore_permissions"])
					self.assertEqual(save["authorized_name"], save["name"])

	def test_second_lookup_cannot_save_a_different_document(self):
		"""A later get_doc of the same name must not become the saved document."""
		frappe.session.user = _SYSTEM_MANAGER
		for doctype, method in _ENDPOINTS:
			with self.subTest(doctype=doctype):
				self.loads.clear()
				self.saves.clear()
				self.swap.clear()
				allowed = self._order(doctype, "JOB-ALLOWED", "CUST-ALLOWED", "VU-ALLOWED", "PLT-A")
				victim = self._order(doctype, "JOB-VICTIM", "CUST-SECRET", "VU-SECRET", "PLT-SECRET")
				self.swap[(doctype, allowed.name)] = victim
				before_victim = self._snapshot(doctype, victim.name)
				try:
					result = self._execute(
						method,
						doctype=doctype,
						name=allowed.name,
						service_template=_TEMPLATE,
					)
				except Exception:
					result = None
				self.assertEqual(self.store[(doctype, victim.name)], before_victim)
				for save in self.saves:
					self.assertEqual(save["name"], allowed.name)
					self.assertNotEqual(save["name"], victim.name)
					self.assertEqual(save["authorized_name"], allowed.name)
					self.assertFalse(save["ignore_permissions"])
				if isinstance(result, dict) and result.get("doc"):
					self.assertEqual(result["doc"].get("name"), allowed.name)
					self.assertNotEqual(result["doc"].get("customer"), victim.customer)

	def test_system_manager_can_apply_without_ignoring_permissions(self):
		frappe.session.user = _SYSTEM_MANAGER
		for doctype, method in _ENDPOINTS:
			with self.subTest(doctype=doctype):
				self.loads.clear()
				self.saves.clear()
				self.swap.clear()
				job = self._order(doctype, "JOB-1", "CUST-SECRET", "VU-SECRET", "PLT-SECRET")
				result = self._execute(
					method,
					doctype=doctype,
					name=job.name,
					service_template=_TEMPLATE,
				)
				self.assertEqual(result["doc"]["customer"], "CUST-SECRET")
				self.assertEqual(result["doc"]["vehicle_unit"], "VU-SECRET")
				self.assertEqual(result["doc"]["plate_no"], "PLT-SECRET")
				self.assertEqual(self.store[(doctype, job.name)]["items"], [(_TEMPLATE_ITEM, 750)])
				self.assertNotEqual(self.store[(doctype, job.name)]["grand_total"], 100)
				self.assertTrue(self.saves)
				for save in self.saves:
					self.assertFalse(save["ignore_permissions"])
					self.assertEqual(save["authorized_name"], job.name)
					self.assertEqual(save["name"], job.name)
