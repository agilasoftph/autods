# Copyright (c) 2026, Agilasoft Technologies Inc. and Contributors
# See license.txt

"""Permission boundary for Service Appointment expected-completion lookup.

These tests fail while a signed-in user who cannot read Service Appointment can
learn its expected completion time. They pass once that load requires read
permission on the named appointment and returns the time from that same load.

The Frappe and ERPNext objects here are stand-ins of the versions this app
declares (Frappe v16.65.0, ERPNext v16.63.0). Each step that decides the
outcome follows the source cited on the stand-in.
"""

import datetime
import json
import sys
import types
import unittest
from pathlib import Path


APPOINTMENT_JSON = (
	Path(__file__).resolve().parent / "doctype" / "service_appointment" / "service_appointment.json"
)
SERIES_KEY = "SA-"
ORIGINAL_DAY = datetime.date(2026, 4, 2)
ORIGINAL_END = datetime.time(15, 30, 0)
SWAPPED_DAY = datetime.date(1999, 1, 1)
SWAPPED_END = datetime.time(1, 2, 3)
SALES_USER = "sales@example.com"
SERVICE_USER = "advisor@example.com"
LIMITED_USER = "limited@example.com"


def _series_name(options, current):
	"""Next name for a Frappe naming series.

	Mirrors frappe/model/naming.py parse_naming_series and getseries at
	Frappe v16.65.0 (lines 326-360 and 408-416): parts split on '.', a
	'#' part is a zero-padded counter, and there is no year token in
	SA-.#########.
	"""

	name = ""
	series_set = False
	for part in options.split("."):
		if not part:
			continue
		if part.startswith("#") and not series_set:
			name += f"{current:0{len(part)}d}"
			series_set = True
		else:
			name += part
	return name


def _install_framework():
	"""Install the Frappe/ERPNext stand-in before the app modules import it."""

	if "autods.service.service_appointment_utils" in sys.modules:
		return

	appointment = json.loads(APPOINTMENT_JSON.read_text())
	permissions = appointment["permissions"]
	harness = {
		"store": {},
		"diverged": set(),
		"cache": {},
		"loads": [],
		"whitelisted": set(),
		"guest_methods": set(),
		"roles": {},
		"user_permissions": {},
		"permissions": permissions,
	}

	class PermissionError(Exception):
		pass

	class ValidationError(Exception):
		pass

	class DoesNotExistError(Exception):
		pass

	class Session:
		user = "Administrator"

	class Meta:
		name = "Service Appointment"
		issingle = 0
		is_tree = 0

		def get_link_fields(self):
			return []

		def is_nested_set(self):
			return False

	Meta.permissions = permissions

	class Doc:
		def __init__(self, **kwargs):
			self.doctype = kwargs["doctype"]
			self.name = kwargs["name"]
			self.expected_completion_date = kwargs["expected_completion_date"]
			self.appointment_end_time = kwargs["appointment_end_time"]
			self.owner = kwargs.get("owner") or "Administrator"
			self.meta = Meta()
			self.flags = types.SimpleNamespace(ignore_permissions=False)

		def get(self, key, default=None):
			return getattr(self, key, default)

		def get_all_children(self, include_computed=True):
			return []

		def has_permission(self, permtype="read", user=None):
			# frappe/model/document.py Document.has_permission, v16.65.0 lines 641-652.
			if self.flags.ignore_permissions:
				return True
			return permissions_has_permission(self.doctype, permtype, self, user=user)

		def check_permission(self, permtype="read", permlevel=None):
			# frappe/model/document.py Document.check_permission, v16.65.0 lines 636-639.
			if not self.has_permission(permtype):
				raise PermissionError(self.doctype + " " + self.name)

	def materialize(doctype, name):
		"""One read of the stored row.

		The first read returns the row as stored. The stored row then changes,
		so a later read of the same name is a different completion time. Frappe
		does not cache get_doc or get_lazy_doc; get_cached_doc does.
		"""

		row = harness["store"][doctype][name]
		doc = Doc(
			doctype=doctype,
			name=name,
			expected_completion_date=row["expected_completion_date"],
			appointment_end_time=row["appointment_end_time"],
			owner=row.get("owner"),
		)
		harness["loads"].append(name)
		if name not in harness["diverged"]:
			harness["diverged"].add(name)
			updated = dict(row)
			updated["expected_completion_date"] = SWAPPED_DAY
			updated["appointment_end_time"] = SWAPPED_END
			harness["store"][doctype][name] = updated
		return doc

	def get_doc(doctype, name=None, **kwargs):
		# frappe/model/document.py get_doc_str and get_doc_permission_check,
		# v16.65.0 lines 356-360 and 393-406. check_permission is off unless
		# the caller passes it.
		if name not in harness["store"].get(doctype, {}):
			raise DoesNotExistError(doctype + " " + str(name))
		doc = materialize(doctype, name)
		check_permission = kwargs.get("check_permission")
		if check_permission:
			if isinstance(check_permission, str):
				doc.check_permission(check_permission)
			else:
				doc.check_permission("read")
		return doc

	def get_lazy_doc(doctype, name, **kwargs):
		# frappe/model/document.py get_lazy_doc, v16.65.0 lines 380-390.
		# This path does not fill document_cache.
		return get_doc(doctype, name, **kwargs)

	def get_cached_doc(*args, **kwargs):
		# frappe/model/document.py get_cached_doc, v16.65.0 lines 4017-4030.
		# Cache hit returns the first snapshot. A miss calls get_doc with no
		# permission check.
		doctype, name = args[0], args[1]
		key = f"document_cache::{doctype}::{name}"
		cached = harness["cache"].get(key)
		if cached is not None:
			return cached
		doc = get_doc(*args, **kwargs)
		harness["cache"][key] = doc
		return doc

	def get_roles(user=None):
		user = user or frappe.session.user
		if user == "Administrator":
			return ["Administrator"]
		return list(harness["roles"].get(user, ["All", "Guest"]))

	def get_user_permissions(user=None):
		# frappe/core/doctype/user_permission/user_permission.py get_user_permissions,
		# v16.65.0 lines 95-101: Administrator and Guest have none.
		user = user or frappe.session.user
		if not user or user in ("Administrator", "Guest"):
			return {}
		return harness["user_permissions"].get(user, {})

	def permissions_has_permission(doctype, ptype="read", doc=None, user=None, debug=False, **kwargs):
		# frappe/permissions.py has_permission, v16.65.0 lines 81-226, the
		# branch this lookup needs: Administrator, role rows on the named
		# document, then user permissions for that document.
		user = user or frappe.session.user
		if user == "Administrator":
			return True
		if doc is not None and not hasattr(doc, "doctype"):
			doc = get_lazy_doc(doctype, doc)
		meta = Meta()
		if doc is not None:
			roles = set(get_roles(user))
			role_allows = False
			for perm in meta.permissions:
				if perm.get("role") in roles and int(perm.get("permlevel") or 0) == 0 and perm.get(ptype):
					role_allows = True
					break
			if not role_allows:
				return False
			if not has_user_permission(doc, user):
				return False
			return True
		roles = set(get_roles(user))
		for perm in meta.permissions:
			if perm.get("role") in roles and int(perm.get("permlevel") or 0) == 0 and perm.get(ptype):
				return True
		return False

	def has_user_permission(doc, user):
		# frappe/permissions.py has_user_permission, v16.65.0 lines 353-410.
		# No rules means allowed. A rule for this DocType allows only the
		# listed names. Link-field rules are not used: this DocType's meta
		# stand-in has no link fields in the check the tests need.
		rules = get_user_permissions(user)
		if not rules:
			return True
		applicable = rules.get(doc.doctype) or []
		if not applicable:
			return True
		allowed = []
		for rule in applicable:
			if not rule.get("applicable_for") or rule.get("applicable_for") == doc.doctype:
				allowed.append(rule.get("doc"))
		if allowed and (not doc.name or str(doc.name) not in allowed):
			return False
		return True

	def has_permission(doctype=None, ptype="read", doc=None, user=None, throw=False, **kwargs):
		# frappe/__init__.py has_permission, v16.65.0 lines 613-657.
		allowed = permissions_has_permission(doctype, ptype, doc, user=user)
		if throw and not allowed:
			label = doctype
			if doc is not None:
				label = f"{doctype} {doc if isinstance(doc, str) else doc.name}"
			raise PermissionError(label)
		return allowed

	def whitelist(allow_guest=False, xss_safe=False, methods=None):
		# frappe/__init__.py whitelist, v16.65.0 lines 438-480.
		# allow_guest defaults to false. The wrapper does not check DocType
		# permission. The real wrapper also type-checks annotations; this
		# method has none (repair_estimate.py get_expected_completion_for_appointment).
		def inner(fn):
			def wrapper(*args, **kwargs):
				return fn(*args, **kwargs)

			wrapper.__module__ = fn.__module__
			wrapper.__name__ = fn.__name__
			wrapper.__wrapped__ = fn
			harness["whitelisted"].add(wrapper)
			if allow_guest:
				harness["guest_methods"].add(wrapper)
			return wrapper

		return inner

	def call(fn, *args, **kwargs):
		# frappe/__init__.py call and get_newargs, v16.65.0 lines 1154-1202.
		# Drops arguments the function does not accept, including
		# ignore_permissions and flags.
		import inspect

		parameters = list(inspect.signature(fn).parameters)
		has_var = any(
			param.kind == inspect.Parameter.VAR_KEYWORD
			for param in inspect.signature(fn).parameters.values()
		)
		if not has_var:
			kwargs = {key: value for key, value in kwargs.items() if key in parameters}
		kwargs.pop("ignore_permissions", None)
		kwargs.pop("flags", None)
		return fn(*args, **kwargs)

	def throw(msg, exc=ValidationError, **kwargs):
		# frappe/utils/messages.py throw, v16.65.0 lines 139-170.
		if isinstance(exc, type):
			raise exc(str(msg))
		raise exc

	def get_combine_datetime(posting_date, posting_time):
		# erpnext/stock/utils.py get_combine_datetime, ERPNext v16.63.0 lines 905-917.
		if isinstance(posting_date, str):
			posting_date = datetime.date.fromisoformat(posting_date[:10])
		if isinstance(posting_time, str):
			hour, minute, *rest = posting_time.split(":")
			second = int(rest[0]) if rest else 0
			posting_time = datetime.time(int(hour), int(minute), second)
		if isinstance(posting_time, datetime.timedelta):
			posting_time = (datetime.datetime.min + posting_time).time()
		return datetime.datetime.combine(posting_date, posting_time)

	frappe = types.ModuleType("frappe")
	frappe.whitelist = whitelist
	frappe.get_cached_doc = get_cached_doc
	frappe.get_doc = get_doc
	frappe.get_lazy_doc = get_lazy_doc
	frappe.get_roles = get_roles
	frappe.has_permission = has_permission
	frappe.call = call
	frappe.throw = throw
	frappe.session = Session()
	frappe.form_dict = {}
	frappe.flags = types.SimpleNamespace()
	frappe.PermissionError = PermissionError
	frappe.ValidationError = ValidationError
	frappe.DoesNotExistError = DoesNotExistError
	frappe._ = lambda message, *args, **kwargs: message
	frappe.get_meta = lambda doctype: Meta()
	frappe.cache = types.SimpleNamespace(
		get_value=lambda key: harness["cache"].get(key),
		set_value=lambda key, value, expires_in_sec=None: harness["cache"].__setitem__(key, value),
	)
	frappe._harness = harness

	permissions_module = types.ModuleType("frappe.permissions")
	permissions_module.has_permission = permissions_has_permission
	frappe.permissions = permissions_module

	model = types.ModuleType("frappe.model")
	document = types.ModuleType("frappe.model.document")

	class Document:
		def __init__(self, *args, **kwargs):
			self.flags = types.SimpleNamespace()

	document.Document = Document
	document.get_cached_doc = get_cached_doc
	document.get_doc = get_doc
	model.document = document

	utils = types.ModuleType("frappe.utils")
	data = types.ModuleType("frappe.utils.data")

	def cint(value):
		try:
			return int(value)
		except (TypeError, ValueError):
			return 0

	def flt(value):
		try:
			return float(value or 0)
		except (TypeError, ValueError):
			return 0.0

	def getdate(value):
		if isinstance(value, datetime.datetime):
			return value.date()
		if isinstance(value, datetime.date):
			return value
		return datetime.date.fromisoformat(str(value)[:10])

	def today():
		return datetime.date.today().isoformat()

	def get_datetime(value):
		return value

	def add_to_date(value, **kwargs):
		return value

	data.cint = cint
	data.flt = flt
	data.getdate = getdate
	data.today = today
	data.get_datetime = get_datetime
	data.add_to_date = add_to_date
	data.nowdate = lambda: ORIGINAL_DAY.isoformat()
	data.nowtime = lambda: ORIGINAL_END.isoformat()
	utils.data = data

	messages = types.ModuleType("frappe.utils.messages")
	messages.throw = throw
	utils.messages = messages

	erpnext = types.ModuleType("erpnext")
	stock = types.ModuleType("erpnext.stock")
	stock_utils = types.ModuleType("erpnext.stock.utils")
	stock_utils.get_combine_datetime = get_combine_datetime
	stock.utils = stock_utils
	erpnext.stock = stock

	sys.modules["frappe"] = frappe
	sys.modules["frappe.permissions"] = permissions_module
	sys.modules["frappe.model"] = model
	sys.modules["frappe.model.document"] = document
	sys.modules["frappe.utils"] = utils
	sys.modules["frappe.utils.data"] = data
	sys.modules["frappe.utils.messages"] = messages
	sys.modules["erpnext"] = erpnext
	sys.modules["erpnext.stock"] = stock
	sys.modules["erpnext.stock.utils"] = stock_utils


_install_framework()

import frappe  # noqa: E402

from autods.service.doctype.repair_estimate.repair_estimate import (  # noqa: E402
	RepairEstimate,
	get_expected_completion_for_appointment,
)
from autods.service.doctype.repair_order.repair_order import RepairOrder  # noqa: E402
from autods.service.service_appointment_utils import get_expected_completion_datetime  # noqa: E402


def _reset(roles, user_permissions=None):
	frappe.session.user = "Administrator"
	frappe._harness["store"] = {
		"Service Appointment": {
			"SA-000000001": {
				"expected_completion_date": ORIGINAL_DAY,
				"appointment_end_time": ORIGINAL_END,
				"owner": "Administrator",
			},
			"SA-000000002": {
				"expected_completion_date": datetime.date(2026, 5, 6),
				"appointment_end_time": datetime.time(11, 0, 0),
				"owner": "Administrator",
			},
		}
	}
	frappe._harness["diverged"] = set()
	frappe._harness["cache"] = {}
	frappe._harness["loads"] = []
	frappe._harness["roles"] = roles
	frappe._harness["user_permissions"] = user_permissions or {}


def _call_whitelisted(user, method, **form):
	"""One signed-in call of a whitelisted method.

	Follows frappe/api/v1.py handle_rpc_call (lines 33-38), frappe/handler.py
	execute_cmd (lines 68-89), and frappe/__init__.py is_whitelisted (lines
	485-496) at v16.65.0. Guest is rejected. Any other session user is not.
	DocType permission is not checked here.
	"""

	frappe.session.user = user
	frappe.form_dict = {"cmd": f"{method.__module__}.{method.__name__}", **form}
	if method not in frappe._harness["whitelisted"] or (
		user == "Guest" and method not in frappe._harness["guest_methods"]
	):
		raise frappe.PermissionError("Method Not Allowed")
	return frappe.call(method, **frappe.form_dict)


def _original_completion():
	return datetime.datetime.combine(ORIGINAL_DAY, ORIGINAL_END)


class TestAppointmentCompletionDisclosure(unittest.TestCase):
	def setUp(self):
		_reset(
			{
				SALES_USER: ["All", "Guest", "Sales User"],
				SERVICE_USER: ["All", "Guest", "Service User"],
				LIMITED_USER: ["All", "Guest", "Service User"],
			},
			user_permissions={
				LIMITED_USER: {
					"Service Appointment": [
						{"doc": "SA-000000001", "applicable_for": None, "is_default": 0}
					]
				}
			},
		)

	def test_series_name_is_the_sequential_key_the_caller_supplies(self):
		options = json.loads(APPOINTMENT_JSON.read_text())["fields"]
		series = next(field["options"] for field in options if field["fieldname"] == "naming_series")
		self.assertEqual(_series_name(series, 1), "SA-000000001")
		self.assertNotIn("YYYY", series)

	def test_guest_is_rejected_before_the_appointment_is_read(self):
		with self.assertRaises(frappe.PermissionError):
			_call_whitelisted(
				"Guest",
				get_expected_completion_for_appointment,
				service_appointment="SA-000000001",
			)
		self.assertEqual(frappe._harness["loads"], [])

	def test_signed_in_user_without_read_cannot_learn_completion(self):
		with self.assertRaises(frappe.PermissionError):
			result = _call_whitelisted(
				SALES_USER,
				get_expected_completion_for_appointment,
				service_appointment="SA-000000001",
			)
			self.fail(f"completion was returned: {result}")

	def test_ignore_permissions_in_the_request_does_not_grant_read(self):
		with self.assertRaises(frappe.PermissionError):
			_call_whitelisted(
				SALES_USER,
				get_expected_completion_for_appointment,
				service_appointment="SA-000000001",
				ignore_permissions=1,
			)

	def test_read_on_one_appointment_does_not_reveal_another(self):
		with self.assertRaises(frappe.PermissionError):
			result = _call_whitelisted(
				LIMITED_USER,
				get_expected_completion_for_appointment,
				service_appointment="SA-000000002",
			)
			self.fail(f"other appointment completion was returned: {result}")

	def test_permitted_call_returns_the_appointment_that_was_authorized(self):
		result = _call_whitelisted(
			SERVICE_USER,
			get_expected_completion_for_appointment,
			service_appointment="SA-000000001",
		)
		self.assertEqual(result, _original_completion())
		self.assertNotEqual(result, datetime.datetime.combine(SWAPPED_DAY, SWAPPED_END))

	def test_helper_denies_a_name_the_session_user_cannot_read(self):
		frappe.session.user = SALES_USER
		with self.assertRaises(frappe.PermissionError):
			get_expected_completion_datetime("SA-000000001")

	def test_estimate_save_does_not_copy_a_forbidden_completion(self):
		frappe.session.user = SALES_USER
		estimate = RepairEstimate.__new__(RepairEstimate)
		estimate.service_appointment = "SA-000000001"
		estimate.expected_completion_date = None
		estimate.flags = types.SimpleNamespace()
		with self.assertRaises(frappe.PermissionError):
			estimate.set_expected_completion_from_appointment()
		self.assertIsNone(estimate.expected_completion_date)

	def test_repair_order_save_does_not_copy_a_forbidden_completion(self):
		frappe.session.user = SALES_USER
		order = RepairOrder.__new__(RepairOrder)
		order.service_appointment = "SA-000000001"
		order.expected_completion_date = None
		order.flags = types.SimpleNamespace()
		with self.assertRaises(frappe.PermissionError):
			order.set_expected_completion_from_appointment()
		self.assertIsNone(order.expected_completion_date)

	def test_in_memory_appointment_returns_that_documents_completion(self):
		# ServiceAppointment.create_repair_estimate passes the loaded document,
		# not a name. The time must stay the one on that document.
		frappe.session.user = SERVICE_USER
		held = types.SimpleNamespace(
			doctype="Service Appointment",
			name="SA-000000001",
			expected_completion_date=ORIGINAL_DAY,
			appointment_end_time=ORIGINAL_END,
			owner="Administrator",
			meta=frappe.get_meta("Service Appointment"),
			flags=types.SimpleNamespace(ignore_permissions=False),
		)

		def check_permission(permtype="read", permlevel=None):
			if not frappe.has_permission("Service Appointment", permtype, held):
				raise frappe.PermissionError(held.name)

		held.check_permission = check_permission
		held.get = lambda key, default=None: getattr(held, key, default)
		result = get_expected_completion_datetime(held)
		self.assertEqual(result, _original_completion())


if __name__ == "__main__":
	unittest.main()
