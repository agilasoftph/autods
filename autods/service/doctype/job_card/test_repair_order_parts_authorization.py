# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair order parts returned by a job card must be parts the caller may read.

These tests fail while a job card method loads a repair order by the id on the
request and returns its spare-part lines without a read check. They pass once
that id is ignored unless it is the repair order stored on a job card the
caller can read, and the caller can read that repair order.

The Frappe gate in this file follows frappe 16.65.0 (commit 314dec450f578db4f4cd1987b152563648b32010):
``handler.run_doc_method``, ``get_doc`` / ``get_doc_permission_check``, and
``permissions.has_permission``. ``load_from_db`` does not check permission.
``get_doc_permission_check`` checks only when ``check_permission`` is set.
"""

from __future__ import annotations

import copy
import json
import sys
import types
import unittest
from pathlib import Path


SECRET_ORDER = "RO-SECRET"
SECRET_PART = "PART-SECRET"
SECRET_WAREHOUSE = "WH-SECRET"
ALLOWED_ORDER = "RO-ALLOWED"
ALLOWED_PART = "PART-ALLOWED"
ALLOWED_WAREHOUSE = "WH-ALLOWED"
JOB_CARD = "JC-1"
MODIFIED = "2026-12-11 00:00:00.000000"

SERVICE_USER = "service-user@example.com"
RESTRICTED_MANAGER = "restricted-manager@example.com"
SYSTEM_MANAGER = "system-manager@example.com"
UNRELATED_USER = "unrelated@example.com"

INSERTED = []
SAVED = []
REPAIR_ORDER_LOOKUP = None


def _module(name, **attrs):
	mod = sys.modules.get(name)
	if mod is None:
		mod = types.ModuleType(name)
		sys.modules[name] = mod
	for key, value in attrs.items():
		setattr(mod, key, value)
	return mod


class PermissionError(Exception):
	pass


class LinkValidationError(Exception):
	pass


class TimestampMismatchError(Exception):
	pass


class DoesNotExistError(Exception):
	pass


class _dict(dict):
	def __getattr__(self, key):
		try:
			return self[key]
		except KeyError as exc:
			raise AttributeError(key) from exc


def _throw(message, exc=None, **kwargs):
	if exc is None:
		exc = Exception
	raise exc(str(message))


def _flt(value, precision=None):
	if value in (None, ""):
		return 0.0
	return float(value)


WHITELISTED = set()


def _whitelist(*args, **kwargs):
	if args and callable(args[0]):
		WHITELISTED.add(args[0])
		return args[0]

	def decorator(fn):
		WHITELISTED.add(fn)
		return fn

	return decorator


def _is_whitelisted(method):
	# frappe/__init__.py is_whitelisted: guest methods are a separate set.
	# @frappe.whitelist() does not pass allow_guest, so Guest is rejected.
	user = frappe.session.user
	if method not in WHITELISTED or user == "Guest":
		_throw("You are not permitted to access this resource.", PermissionError)


class Document:
	def __init__(self, *args, **kwargs):
		self.flags = types.SimpleNamespace(ignore_permissions=False, notifications_executed=[])
		data = {}
		if args and isinstance(args[0], dict):
			data = args[0]
		elif kwargs:
			data = kwargs
		for key, value in data.items():
			setattr(self, key, value)
		if not getattr(self, "doctype", None) and args and isinstance(args[0], str):
			self.doctype = args[0]

	def update(self, data):
		for key, value in data.items():
			setattr(self, key, value)

	def get(self, key, default=None):
		return getattr(self, key, default)

	def append(self, fieldname, value):
		rows = list(getattr(self, fieldname, None) or [])
		if isinstance(value, dict):
			value = types.SimpleNamespace(**value)
		rows.append(value)
		setattr(self, fieldname, rows)
		return value

	def is_new(self):
		return bool(self.get("__islocal"))

	def check_permission(self, permtype="read", permlevel=None):
		if not self.has_permission(permtype):
			_throw(f"No permission for {self.doctype} {getattr(self, 'name', '')}", PermissionError)

	def has_permission(self, permtype="read", *, debug=False, user=None):
		if self.flags.ignore_permissions:
			return True
		return has_permission(self.doctype, permtype, self, user=user)

	def run_method(self, method, *args, **kwargs):
		# hooks.py doc_events has no Job Card handlers, so the controller method
		# is the whole run_method outcome for these calls.
		return getattr(self, method)(*args, **kwargs)

	def save(self, *args, **kwargs):
		SAVED.append(self)
		return self

	def insert(self, *args, **kwargs):
		INSERTED.append(self)
		if not getattr(self, "name", None):
			self.name = f"MR-{len(INSERTED)}"
		return self

	def submit(self):
		self.docstatus = 1
		return self


class Meta:
	def __init__(self, doctype):
		self.name = doctype
		self.issingle = False
		self.istable = False
		self.is_virtual = False
		self.is_submittable = doctype in {"Job Card", "Repair Order"}
		self.allow_import = False
		self.permissions = PERMISSIONS.get(doctype, [])
		self.link_fields = LINK_FIELDS.get(doctype, [])

	def get_link_fields(self):
		return self.link_fields


def _load_doctype_meta():
	permissions = {}
	link_fields = {}
	for doctype, filename in (
		("Job Card", "job_card.json"),
		("Repair Order", "repair_order.json"),
	):
		path = Path(__file__).resolve().parent / filename if doctype == "Job Card" else (
			Path(__file__).resolve().parents[1] / "repair_order" / filename
		)
		payload = json.loads(path.read_text())
		permissions[doctype] = payload.get("permissions") or []
		link_fields[doctype] = [
			types.SimpleNamespace(
				fieldname=field["fieldname"],
				options=field.get("options"),
				ignore_user_permissions=field.get("ignore_user_permissions"),
			)
			for field in payload.get("fields") or []
			if field.get("fieldtype") == "Link"
		]
	return permissions, link_fields


PERMISSIONS, LINK_FIELDS = _load_doctype_meta()

USERS = {
	SERVICE_USER: {"roles": ["All", "Service User"], "user_permissions": {}},
	SYSTEM_MANAGER: {"roles": ["All", "System Manager"], "user_permissions": {}},
	# System Manager may read every repair order. A user permission then limits
	# that read to one document, which is Frappe's user-permission step.
	RESTRICTED_MANAGER: {
		"roles": ["All", "System Manager"],
		"user_permissions": {"Repair Order": [ALLOWED_ORDER]},
	},
	UNRELATED_USER: {"roles": ["All"], "user_permissions": {}},
}


def _roles(user):
	if user == "Administrator":
		return ["Administrator"]
	return list(USERS.get(user, {}).get("roles") or [])


def _role_permits(doctype, ptype, user):
	roles = set(_roles(user))
	for perm in PERMISSIONS.get(doctype, []):
		if perm.get("role") in roles and int(perm.get("permlevel") or 0) == 0 and perm.get(ptype):
			return True
	return False


def _user_permissions(user):
	return USERS.get(user, {}).get("user_permissions") or {}


def has_permission(doctype, ptype="read", doc=None, user=None, throw=False, **kwargs):
	"""Subset of frappe.has_permission / permissions.has_permission for these DocTypes.

	A string ``doc`` is loaded from the store before the check, matching
	``get_lazy_doc`` without ``check_permission``. The loaded fields are the
	stored fields, not a client document that happens to carry the same name.
	"""

	if user is None:
		user = frappe.session.user
	if user == "Administrator":
		return True
	if not doc and hasattr(doctype, "doctype"):
		doc = doctype
		doctype = doc.doctype

	meta = frappe.get_meta(doctype)
	if isinstance(doc, (str, int)):
		doc = get_doc(doctype, doc)

	if doc is not None:
		permitted = _role_permits(doctype, ptype, user) and _user_permission_allows(doc, user, ptype)
	else:
		permitted = _role_permits(doctype, ptype, user)

	if throw and not permitted:
		label = doctype if doc is None else f"{doctype} {getattr(doc, 'name', doc)}"
		_throw(f"No permission for {label}", PermissionError)
	return bool(permitted)


def _user_permission_allows(doc, user, ptype):
	rules = _user_permissions(user)
	if not rules:
		return True
	doctype = doc.doctype
	if doctype in rules:
		allowed = {str(name) for name in rules[doctype]}
		docname = getattr(doc, "name", None)
		if allowed and (not docname or str(docname) not in allowed):
			return False
	meta = frappe.get_meta(doctype)
	for field in meta.get_link_fields():
		if field.ignore_user_permissions:
			continue
		if field.options not in rules:
			continue
		value = doc.get(field.fieldname)
		if not value:
			continue
		allowed = {str(name) for name in rules[field.options]}
		if allowed and str(value) not in allowed:
			return False
	return True


def get_meta(doctype):
	return Meta(doctype)


def _copy_record(record):
	return copy.deepcopy(record)


def _objectify_children(doc):
	for key, value in list(doc.__dict__.items()):
		if not isinstance(value, list):
			continue
		converted = []
		for item in value:
			if isinstance(item, dict):
				converted.append(types.SimpleNamespace(**item))
			else:
				converted.append(item)
		setattr(doc, key, converted)


def _materialize(doctype, data, flip=None):
	payload = _copy_record(data)
	payload["doctype"] = doctype
	if doctype == "Material Request":
		doc = MaterialRequest(payload)
	elif doctype == "Job Card":
		doc = JobCard(payload)
	else:
		doc = Document(payload)
	_objectify_children(doc)
	if flip is not None and doctype == "Job Card":
		doc._flip = {"n": 0, "values": list(flip)}
		doc.__class__ = FlipJobCard
	return doc


def get_doc(*args, **kwargs):
	"""``get_doc_permission_check`` applies only when ``check_permission`` is set."""

	check_permission = kwargs.get("check_permission")
	if len(args) == 1 and isinstance(args[0], dict):
		data = args[0]
		doctype = data.get("doctype")
		doc = _materialize(doctype, data, flip=ACTIVE_FLIP if doctype == "Job Card" else None)
	elif args and isinstance(args[0], str):
		doctype = args[0]
		name = args[1] if len(args) > 1 else None
		stored = STORE.get(doctype, {}).get(name)
		if stored is None:
			_throw(f"{doctype} {name} not found", DoesNotExistError)
		doc = _materialize(doctype, stored)
	else:
		_throw("Unsupported get_doc arguments")
	if check_permission:
		permtype = check_permission if isinstance(check_permission, str) else "read"
		doc.check_permission(permtype)
	return doc


def get_value(doctype, name, fieldname, *args, **kwargs):
	if (
		REPAIR_ORDER_LOOKUP is not None
		and doctype == "Job Card"
		and fieldname == "repair_order"
	):
		queue = REPAIR_ORDER_LOOKUP
		if len(queue) > 1:
			return queue.pop(0)
		return queue[0]
	row = STORE.get(doctype, {}).get(name) or {}
	if fieldname == "*":
		return _copy_record(row)
	if isinstance(row, dict):
		return row.get(fieldname)
	return getattr(row, fieldname, None)


def get_single_value(doctype, fieldname):
	return None


def exists(doctype, name, *args, **kwargs):
	return name in STORE.get(doctype, {})


def new_doc(doctype):
	return _materialize(doctype, {"doctype": doctype, "docstatus": 0, "items": []})


class Database:
	get_value = staticmethod(get_value)
	get_single_value = staticmethod(get_single_value)
	exists = staticmethod(exists)

	@staticmethod
	def sql(*args, **kwargs):
		return [(0,)]


frappe = _module(
	"frappe",
	_=lambda message, *args, **kwargs: message,
	throw=_throw,
	whitelist=_whitelist,
	bold=lambda value: str(value),
	has_permission=has_permission,
	get_doc=get_doc,
	get_meta=get_meta,
	new_doc=new_doc,
	_dict=_dict,
	msgprint=lambda *args, **kwargs: None,
	parse_json=lambda value: json.loads(value) if isinstance(value, str) else value,
	PermissionError=PermissionError,
	LinkValidationError=LinkValidationError,
	TimestampMismatchError=TimestampMismatchError,
	DoesNotExistError=DoesNotExistError,
	db=Database(),
	session=types.SimpleNamespace(user="Guest"),
	flags=types.SimpleNamespace(),
	local=types.SimpleNamespace(),
)
_module("frappe.model")
_module("frappe.model.document", Document=Document)
_module(
	"frappe.utils.data",
	flt=_flt,
	get_datetime=lambda value=None, *args, **kwargs: value,
	getdate=lambda value=None, *args, **kwargs: value,
	now=lambda: MODIFIED,
	nowdate=lambda: "2026-12-11",
	time_diff_in_hours=lambda start, end: 0,
	add_to_date=lambda *args, **kwargs: None,
)
_module("frappe.utils", data=sys.modules["frappe.utils.data"])
frappe.utils = sys.modules["frappe.utils"]

from autods.service.doctype.job_card.job_card import JobCard  # noqa: E402


class MaterialRequest(Document):
	pass


class FlipJobCard(JobCard):
	"""Each read of ``repair_order`` advances, so a second lookup sees a new id."""

	def __getattribute__(self, name):
		if name == "repair_order":
			state = object.__getattribute__(self, "_flip")
			state["n"] += 1
			values = state["values"]
			return values[0] if state["n"] == 1 else values[-1]
		return super().__getattribute__(name)


STORE = {}
ACTIVE_FLIP = None


def _charge(name, item_code, warehouse, qty):
	return {
		"name": name,
		"service_item_type": "Spareparts",
		"item": item_code,
		"item_name": item_code,
		"qty": qty,
		"uom": "Nos",
		"warehouse": warehouse,
		"service_row": "",
		"parent_service_charge": "",
	}


def _reset_store():
	global REPAIR_ORDER_LOOKUP, ACTIVE_FLIP
	INSERTED.clear()
	SAVED.clear()
	REPAIR_ORDER_LOOKUP = None
	ACTIVE_FLIP = None
	STORE.clear()
	STORE.update(
		{
			"Repair Order": {
				SECRET_ORDER: {
					"name": SECRET_ORDER,
					"doctype": "Repair Order",
					"modified": MODIFIED,
					"docstatus": 0,
					"charges": [
						_charge("charge-secret", SECRET_PART, SECRET_WAREHOUSE, 9),
					],
				},
				ALLOWED_ORDER: {
					"name": ALLOWED_ORDER,
					"doctype": "Repair Order",
					"modified": MODIFIED,
					"docstatus": 0,
					"charges": [
						_charge("charge-allowed", ALLOWED_PART, ALLOWED_WAREHOUSE, 2),
					],
				},
			},
			"Job Card": {
				JOB_CARD: {
					"name": JOB_CARD,
					"doctype": "Job Card",
					"repair_order": ALLOWED_ORDER,
					"modified": MODIFIED,
					"docstatus": 0,
					"service_charge_row": None,
					"spareparts_requests": [],
					"customer": None,
					"vehicle_unit": None,
				}
			},
			"Warehouse": {
				SECRET_WAREHOUSE: {"name": SECRET_WAREHOUSE, "company": "Dealer Co"},
				ALLOWED_WAREHOUSE: {"name": ALLOWED_WAREHOUSE, "company": "Dealer Co"},
			},
		}
	)


def _charges_as_objects(doc):
	charges = []
	for row in doc.get("charges") or []:
		if isinstance(row, dict):
			charges.append(types.SimpleNamespace(**row))
		else:
			charges.append(row)
	doc.charges = charges


def _run_doc_method(method, docs, args=None):
	"""Desk ``frm.call`` path. Mirrors ``frappe.handler.run_doc_method`` for a posted document.

	The client document is built from ``docs`` and is not reloaded before the
	method runs. Read permission is checked on the job card name when that
	name already exists. ``check_if_latest`` compares ``modified`` and does
	not copy stored fields onto the client document.
	"""

	doc = get_doc(frappe.parse_json(docs))
	if not doc.is_new() or frappe.db.exists(doc.doctype, getattr(doc, "name", None)):
		frappe.has_permission(doc.doctype, "read", doc.name, throw=True)
		stored = get_doc(doc.doctype, doc.name)
		if str(getattr(stored, "modified", None)) != str(getattr(doc, "modified", None)):
			_throw(
				f"{doc.name} has been modified after you have opened it",
				TimestampMismatchError,
			)
	else:
		doc.check_permission("read")

	method_obj = getattr(doc, method)
	fn = getattr(method_obj, "__func__", method_obj)
	_is_whitelisted(fn)
	if args:
		return doc.run_method(method, **args)
	return doc.run_method(method)


def _blob(value):
	return json.dumps(value, default=str)


def _assert_secret_absent(testcase, value):
	text = value if isinstance(value, str) else _blob(value)
	testcase.assertNotIn(SECRET_PART, text)
	testcase.assertNotIn(SECRET_WAREHOUSE, text)
	testcase.assertNotIn(SECRET_ORDER, text)


def _saved_job_card(repair_order):
	return {
		"doctype": "Job Card",
		"name": JOB_CARD,
		"repair_order": repair_order,
		"modified": MODIFIED,
		"docstatus": 0,
		"service_charge_row": None,
		"spareparts_requests": [],
		"__islocal": 0,
	}


def _new_job_card(repair_order):
	return {
		"doctype": "Job Card",
		"repair_order": repair_order,
		"docstatus": 0,
		"service_charge_row": None,
		"spareparts_requests": [],
		"technician": None,
		"__islocal": 1,
	}


class TestRepairOrderPartsAuthorization(unittest.TestCase):
	def setUp(self):
		_reset_store()
		frappe.session.user = SERVICE_USER

	def _invoke(self, method, docs, args=None):
		try:
			return _run_doc_method(method, docs, args=args)
		except (PermissionError, LinkValidationError, TimestampMismatchError, DoesNotExistError) as exc:
			_assert_secret_absent(self, str(exc))
			self.assertEqual(INSERTED, [])
			self.assertEqual(SAVED, [])
			return None

	def test_service_user_new_job_card_does_not_return_repair_order_parts(self):
		frappe.session.user = SERVICE_USER
		result = self._invoke("get_material_request_candidates", _new_job_card(SECRET_ORDER))
		if result is not None:
			_assert_secret_absent(self, result)

	def test_service_user_saved_job_card_does_not_return_its_repair_order_parts(self):
		frappe.session.user = SERVICE_USER
		result = self._invoke("get_material_request_candidates", _saved_job_card(ALLOWED_ORDER))
		if result is not None:
			_assert_secret_absent(self, result)
			self.assertNotIn(ALLOWED_PART, _blob(result))
			self.assertNotIn(ALLOWED_WAREHOUSE, _blob(result))

	def test_service_user_cannot_substitute_another_repair_order(self):
		frappe.session.user = SERVICE_USER
		result = self._invoke("get_material_request_candidates", _saved_job_card(SECRET_ORDER))
		if result is not None:
			_assert_secret_absent(self, result)

	def test_restricted_reader_cannot_substitute_an_unread_repair_order(self):
		frappe.session.user = RESTRICTED_MANAGER
		result = self._invoke("get_material_request_candidates", _saved_job_card(SECRET_ORDER))
		if result is not None:
			_assert_secret_absent(self, result)

	def test_changed_repair_order_between_reads_is_not_returned(self):
		global ACTIVE_FLIP
		frappe.session.user = RESTRICTED_MANAGER
		ACTIVE_FLIP = [ALLOWED_ORDER, SECRET_ORDER]
		result = self._invoke("get_material_request_candidates", _saved_job_card(ALLOWED_ORDER))
		if result is not None:
			_assert_secret_absent(self, result)

	def test_second_database_lookup_cannot_switch_repair_order(self):
		global REPAIR_ORDER_LOOKUP
		frappe.session.user = RESTRICTED_MANAGER
		REPAIR_ORDER_LOOKUP = [ALLOWED_ORDER, SECRET_ORDER]
		result = self._invoke("get_material_request_candidates", _saved_job_card(ALLOWED_ORDER))
		if result is not None:
			_assert_secret_absent(self, result)

	def test_service_user_create_material_request_does_not_insert(self):
		frappe.session.user = SERVICE_USER
		result = self._invoke("create_material_request", _saved_job_card(ALLOWED_ORDER))
		if result is not None:
			_assert_secret_absent(self, result)
			self.assertNotIn(ALLOWED_PART, _blob(result))
		self.assertEqual(
			INSERTED,
			[],
			_blob([material_request.__dict__ for material_request in INSERTED]),
		)
		self.assertEqual(SAVED, [])

	def test_substituted_repair_order_does_not_insert_material_request(self):
		frappe.session.user = RESTRICTED_MANAGER
		result = self._invoke(
			"create_material_request",
			_saved_job_card(SECRET_ORDER),
			args={"charge_row_names": ["charge-secret"]},
		)
		if result is not None:
			_assert_secret_absent(self, result)
		for material_request in INSERTED:
			_assert_secret_absent(self, material_request.__dict__)
		for saved in SAVED:
			_assert_secret_absent(self, saved.__dict__)

	def test_create_material_request_second_read_does_not_insert_secret_order(self):
		global ACTIVE_FLIP
		frappe.session.user = RESTRICTED_MANAGER
		ACTIVE_FLIP = [ALLOWED_ORDER, SECRET_ORDER]
		result = self._invoke("create_material_request", _saved_job_card(ALLOWED_ORDER))
		if result is not None:
			_assert_secret_absent(self, result)
		for material_request in INSERTED:
			_assert_secret_absent(self, material_request.__dict__)

	def test_system_manager_still_receives_parts_for_the_stored_repair_order(self):
		frappe.session.user = SYSTEM_MANAGER
		result = _run_doc_method("get_material_request_candidates", _saved_job_card(ALLOWED_ORDER))
		text = _blob(result)
		self.assertIn(ALLOWED_PART, text)
		self.assertIn(ALLOWED_WAREHOUSE, text)
		self.assertNotIn(SECRET_PART, text)

	def test_restricted_reader_still_receives_parts_for_the_allowed_repair_order(self):
		frappe.session.user = RESTRICTED_MANAGER
		result = _run_doc_method("get_material_request_candidates", _saved_job_card(ALLOWED_ORDER))
		text = _blob(result)
		self.assertIn(ALLOWED_PART, text)
		self.assertNotIn(SECRET_PART, text)

	def test_guest_cannot_call_the_method(self):
		frappe.session.user = "Guest"
		with self.assertRaises(PermissionError):
			_run_doc_method("get_material_request_candidates", _new_job_card(SECRET_ORDER))
		self.assertEqual(INSERTED, [])

	def test_user_without_job_card_read_cannot_call_the_method(self):
		frappe.session.user = UNRELATED_USER
		with self.assertRaises(PermissionError):
			_run_doc_method("get_material_request_candidates", _new_job_card(SECRET_ORDER))
		self.assertEqual(INSERTED, [])

	def test_service_user_insert_does_not_copy_repair_order_parts(self):
		frappe.session.user = SERVICE_USER
		doc = get_doc(_new_job_card(SECRET_ORDER))
		doc.check_permission("create")
		if doc.repair_order not in STORE["Repair Order"]:
			raise LinkValidationError(doc.repair_order)
		doc.before_insert()
		_assert_secret_absent(self, [getattr(row, "__dict__", row) for row in (doc.spareparts_requests or [])])


if __name__ == "__main__":
	unittest.main()
