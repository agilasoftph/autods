# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate and Repair Order template apply must authorize the document it changes.

``fetch_template_items`` is whitelisted. A logged-in user who is not allowed to
write the estimate (or the order) must not receive its customer, vehicle, or
insurance claim fields, and must not replace its charges. Write on a different
document, or read on a different service template, does not cover the one that
is saved. These tests fail while that loader skips the permission checks.
"""

import json
import sys
import types
import unittest
from copy import deepcopy
from pathlib import Path


def _frappe_is_installed():
	mod = sys.modules.get("frappe")
	return bool(mod is not None and getattr(mod, "__file__", None))


_REAL_FRAPPE = _frappe_is_installed()
_ROOT = Path(__file__).resolve().parents[2]


def _load_role_perms(doctype_folder):
	path = _ROOT / "doctype" / doctype_folder / f"{doctype_folder}.json"
	meta = json.loads(path.read_text())
	perms = {}
	for row in meta.get("permissions") or []:
		role = row.get("role")
		if not role:
			continue
		perms[role] = {
			"read": int(row.get("read") or 0),
			"write": int(row.get("write") or 0),
			"create": int(row.get("create") or 0),
		}
	return perms


_ROLE_PERMS = {
	"Repair Estimate": _load_role_perms("repair_estimate"),
	"Repair Order": _load_role_perms("repair_order"),
	"Service Template": _load_role_perms("service_template"),
}


def _install_import_stubs():
	"""In-memory Frappe, used only when this tree has no bench install.

	Permission behavior follows Frappe ``version-16`` at ``314dec450``:
	``get_doc`` does not check permission unless asked, ``Document.save``
	checks write unless ``ignore_permissions`` is set, and ``has_permission``
	allows Administrator, then role permissions, then a DocShare.
	"""
	if _REAL_FRAPPE:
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

	class DoesNotExistError(Exception):
		pass

	class UpdateAfterSubmitError(ValidationError):
		pass

	def throw(message, exc=ValidationError, **kwargs):
		if isinstance(exc, type):
			raise exc(message)
		raise exc

	def whitelist(allow_guest=False, xss_safe=False, methods=None):
		def inner(fn):
			whitelisted.add(fn)
			if allow_guest:
				guest_methods.add(fn)
			return fn

		if allow_guest is not False or xss_safe or methods:
			pass
		return inner

	def _flt(value, precision=None):
		if value in (None, ""):
			return 0.0
		return float(value)

	whitelisted = set()
	guest_methods = set()

	frappe = _module(
		"frappe",
		_=lambda message, *args, **kwargs: message,
		throw=throw,
		whitelist=whitelist,
		ValidationError=ValidationError,
		PermissionError=PermissionError,
		DoesNotExistError=DoesNotExistError,
		UpdateAfterSubmitError=UpdateAfterSubmitError,
		bold=lambda value: str(value),
		msgprint=lambda *args, **kwargs: None,
		log_error=lambda *args, **kwargs: None,
		parse_json=json.loads,
		form_dict={},
		session=types.SimpleNamespace(user="Administrator"),
		flags=types.SimpleNamespace(mute_messages=False),
	)
	frappe.whitelisted = whitelisted
	frappe.guest_methods = guest_methods

	def get_roles(user=None):
		user = user or frappe.session.user
		if user == "Administrator":
			return ["Administrator", "System Manager", "All"]
		return list(frappe._user_roles.get(user, ["All"]))

	frappe.get_roles = get_roles
	frappe._user_roles = {}
	frappe._shares = {}
	frappe._store = {}
	frappe._load_counts = {}
	frappe._second_load = {}

	class Flags:
		def __init__(self):
			self.ignore_permissions = False

		def get(self, key, default=None):
			return getattr(self, key, default)

	class Child:
		def __init__(self, data):
			self.__dict__.update(data)

		def as_dict(self):
			return dict(self.__dict__)

		def get(self, key, default=None):
			return getattr(self, key, default)

	_NUMERIC = (
		"insurance_participation_fee",
		"insurance_depreciation_fee",
		"insurance_other_fees_customer",
		"total_net_customer",
		"total_net_insurance",
		"total_net_warranty",
		"net_total",
		"total_taxes_and_charges",
		"grand_total",
		"conversion_rate",
		"docstatus",
	)

	class Document:
		def __init__(self, doctype=None, name=None, **kwargs):
			self.doctype = doctype
			self.name = name
			self.flags = Flags()
			self.charges = []
			self.quality_inspections = []
			self.sales_taxes_and_charges = []
			self.service_inspections = []
			self.docstatus = 0
			self.status = "Draft"
			for field in _NUMERIC:
				setattr(self, field, 0)
			for key, value in kwargs.items():
				setattr(self, key, value)

		def update(self, data):
			for key, value in (data or {}).items():
				if key == "charges":
					self.charges = [Child(row) if isinstance(row, dict) else row for row in value]
				else:
					setattr(self, key, value)
			return self

		def append(self, fieldname, value):
			row = Child(value if isinstance(value, dict) else {})
			getattr(self, fieldname).append(row)
			return row

		def get(self, key, default=None):
			return getattr(self, key, default)

		def has_permission(self, permtype="read", *, debug=False, user=None):
			# version-16 Document.has_permission: ignore_permissions short-circuits
			# before role and share checks.
			if self.flags.ignore_permissions:
				return True
			user = user or frappe.session.user
			if user == "Administrator":
				return True
			for role in get_roles(user):
				if _ROLE_PERMS.get(self.doctype, {}).get(role, {}).get(permtype):
					return True
			share = frappe._shares.get((self.doctype, self.name, user), {})
			if share.get(permtype):
				return True
			if permtype == "read" and share.get("write"):
				return True
			return False

		def check_permission(self, permtype="read", permlevel=None):
			if not self.has_permission(permtype):
				raise PermissionError(
					f"No {permtype} permission for {self.doctype} {self.name or ''}".strip()
				)

		def as_dict(self):
			data = {"doctype": self.doctype, "name": self.name}
			for key, value in self.__dict__.items():
				if key in ("flags",) or key.startswith("_"):
					continue
				if isinstance(value, list):
					data[key] = [row.as_dict() if isinstance(row, Child) else row for row in value]
				else:
					data[key] = value
			return data

		def save(self, *args, **kwargs):
			# version-16 Document._save sets the flag, then check_permission,
			# and only then writes. Submitted rows that change are rejected
			# before the write.
			ignore = kwargs.get("ignore_permissions", None)
			if ignore is not None:
				self.flags.ignore_permissions = ignore
			if not self.name:
				return self
			self.check_permission("write")
			if int(self.docstatus or 0) == 1:
				raise UpdateAfterSubmitError("Cannot Update After Submit")
			frappe._store[(self.doctype, self.name)] = _dump(self)
			return self

	def _dump(doc):
		data = doc.as_dict()
		data["charges"] = [row.as_dict() if isinstance(row, Child) else dict(row) for row in doc.charges]
		return data

	def _hydrate(cls, doctype, name, data):
		doc = cls(doctype, name)
		for key, value in data.items():
			if key == "charges":
				doc.charges = [Child(row) for row in value]
			elif key == "quality_inspections":
				doc.quality_inspections = [Child(row) if isinstance(row, dict) else row for row in value]
			elif key == "doctype":
				continue
			else:
				setattr(doc, key, value)
		doc.doctype = doctype
		doc.name = name
		return doc

	def get_doc(doctype, name=None, **kwargs):
		if isinstance(doctype, dict):
			cls = _controllers[doctype.get("doctype")]
			doc = cls(doctype.get("doctype"), doctype.get("name"))
			doc.update(doctype)
			return doc
		check_permission = kwargs.get("check_permission")
		key = (doctype, name)
		count = frappe._load_counts.get(key, 0) + 1
		frappe._load_counts[key] = count
		actual_name = name
		if count >= 2 and key in frappe._second_load:
			actual_name = frappe._second_load[key]
		stored = frappe._store.get((doctype, actual_name))
		if stored is None:
			raise DoesNotExistError(f"{doctype} {name} not found")
		cls = frappe._controllers[doctype]
		doc = _hydrate(cls, doctype, actual_name, deepcopy(stored))
		if check_permission:
			doc.check_permission("read" if check_permission is True else check_permission)
		return doc

	def new_doc(doctype):
		return frappe._controllers[doctype](doctype, None)

	def get_cached_value(*args, **kwargs):
		return None

	frappe.get_doc = get_doc
	frappe.new_doc = new_doc
	frappe.get_cached_value = get_cached_value
	frappe.get_lazy_doc = get_doc
	frappe.Document = Document
	frappe.db = types.SimpleNamespace(
		get_value=lambda *args, **kwargs: None,
		set_value=lambda *args, **kwargs: None,
		exists=lambda *args, **kwargs: False,
	)

	def has_permission(doctype, ptype="read", doc=None, user=None, throw=False, **kwargs):
		user = user or frappe.session.user
		if user == "Administrator":
			allowed = True
		elif doc is not None and not isinstance(doc, str):
			allowed = doc.has_permission(ptype, user=user)
		else:
			name = doc if isinstance(doc, str) else None
			probe = Document(doctype, name)
			if name and (doctype, name) in frappe._store:
				probe = get_doc(doctype, name)
			allowed = probe.has_permission(ptype, user=user)
		if throw and not allowed:
			raise PermissionError(f"No {ptype} permission for {doctype} {doc or ''}".strip())
		return allowed

	frappe.has_permission = has_permission
	_module("frappe.model", Document=Document)
	_module("frappe.model.document", Document=Document)
	_module("frappe.permissions", has_permission=has_permission, get_role_permissions=lambda *a, **k: {})
	_module(
		"frappe.utils.data",
		cint=lambda value: int(value or 0),
		flt=_flt,
		getdate=lambda value=None: value,
		today=lambda: "2026-12-10",
		nowdate=lambda: "2026-12-10",
		nowtime=lambda: "00:00:00",
		add_to_date=lambda value, **kwargs: value,
		get_datetime=lambda value=None: value,
	)
	_module("frappe.utils", data=sys.modules["frappe.utils.data"], flt=_flt)
	_module("frappe.share", get_shared=lambda *args, **kwargs: [])
	_module("erpnext")
	_module("erpnext.stock")
	_module("erpnext.stock.utils", get_combine_datetime=lambda *args, **kwargs: None)
	frappe._controllers_ready = False
	return frappe


_install_import_stubs()

from autods.service.doctype.repair_estimate.repair_estimate import (  # noqa: E402
	RepairEstimate,
	fetch_template_items as fetch_estimate_template,
)
from autods.service.doctype.repair_order.repair_order import (  # noqa: E402
	RepairOrder,
	fetch_template_items as fetch_order_template,
)
from autods.service.doctype.service_template.service_template import ServiceTemplate  # noqa: E402

if not _REAL_FRAPPE:
	import frappe as _frappe_stub

	_frappe_stub._controllers = {
		"Repair Estimate": RepairEstimate,
		"Repair Order": RepairOrder,
		"Service Template": ServiceTemplate,
	}


_SENSITIVE = ("customer", "vehicle_unit", "plate_no", "insurance_claim_no", "insurance_company")


class _MemoryBackend:
	"""Documents and shares for the offline permission stand-in."""

	def __init__(self):
		import frappe

		self.frappe = frappe
		frappe.session.user = "Administrator"
		frappe._user_roles = {}
		frappe._shares = {}
		frappe._store = {}
		frappe._load_counts = {}
		frappe._second_load = {}
		frappe.form_dict = {}

	def set_user(self, user, roles=None):
		self.frappe.session.user = user
		if roles is not None:
			self.frappe._user_roles[user] = list(roles)

	def share(self, doctype, name, user, read=0, write=0):
		self.frappe._shares[(doctype, name, user)] = {"read": int(read), "write": int(write)}

	def second_load_returns(self, doctype, requested_name, actual_name):
		self.frappe._second_load[(doctype, requested_name)] = actual_name

	def add_estimate(self, name, **fields):
		return self._add("Repair Estimate", name, fields)

	def add_order(self, name, **fields):
		return self._add("Repair Order", name, fields)

	def add_template(self, name, item, rate):
		self.frappe._store[("Service Template", name)] = {
			"doctype": "Service Template",
			"name": name,
			"template_name": name,
			"is_active": 1,
			"terms_and_conditions": None,
			"tc_notes": None,
			"service_inspections": [],
			"charges": [
				{
					"service_item_type": "Service",
					"item": item,
					"qty": 1,
					"rate": rate,
					"amount": rate,
					"bill_type": "Customer",
				}
			],
		}
		return name

	def _add(self, doctype, name, fields):
		doc = {
			"doctype": doctype,
			"name": name,
			"docstatus": 0,
			"status": "Draft",
			"customer": fields["customer"],
			"vehicle_unit": fields["vehicle_unit"],
			"plate_no": fields["plate_no"],
			"insurance_claim_no": fields["insurance_claim_no"],
			"insurance_company": fields.get("insurance_company"),
			"charges": [
				{
					"service_item_type": "Service",
					"item": fields.get("item", "LABOR-ORIGINAL"),
					"qty": 1,
					"rate": fields.get("rate", 80),
					"amount": fields.get("rate", 80),
					"bill_type": "Customer",
				}
			],
		}
		doc.update({key: value for key, value in fields.items() if key not in doc})
		self.frappe._store[(doctype, name)] = doc
		return name

	def snapshot(self, doctype, name):
		doc = self.frappe._store[(doctype, name)]
		return {
			"customer": doc.get("customer"),
			"vehicle_unit": doc.get("vehicle_unit"),
			"plate_no": doc.get("plate_no"),
			"insurance_claim_no": doc.get("insurance_claim_no"),
			"insurance_company": doc.get("insurance_company"),
			"charges": [(row["item"], row["qty"], row["rate"]) for row in doc["charges"]],
			"docstatus": doc.get("docstatus"),
		}


def _quote(**overrides):
	data = {
		"customer": "CUST-SECRET-17",
		"vehicle_unit": "VU-SECRET-17",
		"plate_no": "PLATE-SECRET-17",
		"insurance_claim_no": "CLAIM-88421",
		"insurance_company": "INS-CO-17",
		"item": "LABOR-ORIGINAL",
		"rate": 80,
	}
	data.update(overrides)
	return data


class TestTemplateApplyAuthorization(unittest.TestCase):
	"""Offline stand-in. A bench run uses the site class below."""

	def setUp(self):
		if _REAL_FRAPPE:
			self.skipTest("Frappe is installed; the site class exercises the same rules.")
		self.backend = _MemoryBackend()
		self.estimate = self.backend.add_estimate("RE-000000001", **_quote())
		self.other = self.backend.add_estimate(
			"RE-000000002",
			**_quote(
				customer="CUST-OTHER",
				vehicle_unit="VU-OTHER",
				plate_no="PLATE-OTHER",
				insurance_claim_no="CLAIM-OTHER",
				insurance_company="INS-OTHER",
			),
		)
		self.order = self.backend.add_order("RO-000000001", **_quote(customer="CUST-ORDER"))
		self.template = self.backend.add_template("T-OIL", "LABOR-TEMPLATE", 15)
		self.secret_template = self.backend.add_template("T-SECRET", "LABOR-SECRET", 99991)
		self.before = {
			("Repair Estimate", self.estimate): self.backend.snapshot("Repair Estimate", self.estimate),
			("Repair Estimate", self.other): self.backend.snapshot("Repair Estimate", self.other),
			("Repair Order", self.order): self.backend.snapshot("Repair Order", self.order),
		}

	def _call(self, fn, **kwargs):
		try:
			return fn(**kwargs)
		except Exception as exc:
			return exc

	def _assert_denied(self, outcome, *targets):
		self.assertIsInstance(outcome, Exception)
		text = str(outcome)
		for doctype, name in targets:
			stored = self.backend.frappe._store[(doctype, name)]
			for field in _SENSITIVE:
				value = stored.get(field)
				if value:
					self.assertNotIn(str(value), text)
			self.assertEqual(
				self.backend.snapshot(doctype, name),
				self.before[(doctype, name)],
				f"{doctype} {name} changed",
			)

	def _assert_applied(self, outcome, doctype, name, item, rate):
		self.assertIsInstance(outcome, dict, outcome)
		self.assertEqual(outcome["doc"]["name"], name)
		self.assertEqual(outcome["doc"]["doctype"], doctype)
		stored = self.backend.snapshot(doctype, name)
		self.assertEqual(stored["charges"], [(item, 1, rate)])
		self.assertEqual(stored["customer"], self.before[(doctype, name)]["customer"])

	def test_logged_in_user_without_estimate_write_cannot_apply_template(self):
		self.backend.set_user("advisor@example.com", roles=["All", "Desk User", "Service User"])
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			service_template=self.template,
		)
		self._assert_denied(outcome, ("Repair Estimate", self.estimate))

	def test_form_dict_reaches_the_same_loader(self):
		self.backend.set_user("advisor@example.com", roles=["All", "Desk User"])
		self.backend.frappe.form_dict = {
			"doctype": "Repair Estimate",
			"name": self.estimate,
			"service_template": self.template,
		}
		outcome = self._call(fetch_estimate_template)
		self._assert_denied(outcome, ("Repair Estimate", self.estimate))

	def test_service_manager_can_read_templates_but_not_rewrite_estimates(self):
		self.backend.set_user("manager@example.com", roles=["All", "Desk User", "Service Manager"])
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			service_template=self.template,
		)
		self._assert_denied(outcome, ("Repair Estimate", self.estimate))

	def test_read_share_does_not_allow_template_apply(self):
		user = "reader@example.com"
		self.backend.set_user(user, roles=["All", "Desk User"])
		self.backend.share("Repair Estimate", self.estimate, user, read=1, write=0)
		self.backend.share("Service Template", self.template, user, read=1, write=0)
		doc = self.backend.frappe.get_doc("Repair Estimate", self.estimate)
		outcome = self._call(doc.fetch_template_items, service_template=self.template)
		self._assert_denied(outcome, ("Repair Estimate", self.estimate))

	def test_estimate_write_without_template_read_does_not_apply_or_return_the_quote(self):
		user = "writer@example.com"
		self.backend.set_user(user, roles=["All", "Desk User"])
		self.backend.share("Repair Estimate", self.estimate, user, read=1, write=1)
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			service_template=self.template,
		)
		self._assert_denied(outcome, ("Repair Estimate", self.estimate))
		text = str(outcome)
		self.assertNotIn("LABOR-TEMPLATE", text)
		self.assertNotIn("99991", text)

	def test_unsaved_payload_does_not_return_an_unreadable_template(self):
		self.backend.set_user("advisor@example.com", roles=["All", "Desk User"])
		outcome = self._call(
			fetch_estimate_template,
			doc={"doctype": "Repair Estimate", "customer": "CUST-SECRET-17"},
			service_template=self.secret_template,
		)
		self.assertIsInstance(outcome, Exception, outcome)
		self.assertNotIn("LABOR-SECRET", str(outcome))
		self.assertNotIn("99991", str(outcome))

	def test_write_on_another_estimate_does_not_change_the_one_loaded(self):
		user = "writer@example.com"
		self.backend.set_user(user, roles=["All", "Desk User"])
		self.backend.share("Repair Estimate", self.estimate, user, read=1, write=1)
		self.backend.share("Service Template", self.template, user, read=1)
		outcome = self._call(
			fetch_estimate_template,
			doctype="Repair Estimate",
			name=self.estimate,
			doc={"name": self.other, "doctype": "Repair Estimate"},
			service_template=self.template,
		)
		self.assertEqual(
			self.backend.snapshot("Repair Estimate", self.other),
			self.before[("Repair Estimate", self.other)],
			"unauthorized estimate changed",
		)
		if isinstance(outcome, Exception):
			self.assertNotIn("CUST-OTHER", str(outcome))
			self.assertNotIn("CLAIM-OTHER", str(outcome))
			return
		self.assertEqual(outcome["doc"]["name"], self.estimate)
		self.assertNotIn("CUST-OTHER", json.dumps(outcome))
		self._assert_applied(outcome, "Repair Estimate", self.estimate, "LABOR-TEMPLATE", 15)

	def test_second_load_of_the_estimate_is_not_covered_by_the_first_check(self):
		user = "writer@example.com"
		self.backend.set_user(user, roles=["All", "Desk User"])
		self.backend.share("Repair Estimate", self.estimate, user, read=1, write=1)
		self.backend.share("Service Template", self.template, user, read=1)
		self.backend.second_load_returns("Repair Estimate", self.estimate, self.other)
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			service_template=self.template,
		)
		self.assertEqual(
			self.backend.snapshot("Repair Estimate", self.other),
			self.before[("Repair Estimate", self.other)],
		)
		if isinstance(outcome, Exception):
			self.assertNotIn("CUST-OTHER", str(outcome))
			self.assertNotIn("CLAIM-OTHER", str(outcome))
			return
		self.assertEqual(outcome["doc"]["name"], self.estimate)
		self.assertNotEqual(outcome["doc"]["name"], self.other)
		self._assert_applied(outcome, "Repair Estimate", self.estimate, "LABOR-TEMPLATE", 15)

	def test_second_load_of_the_template_is_the_one_that_must_be_readable(self):
		user = "writer@example.com"
		self.backend.set_user(user, roles=["All", "Desk User"])
		self.backend.share("Repair Estimate", self.estimate, user, read=1, write=1)
		self.backend.share("Service Template", self.template, user, read=1)
		self.backend.second_load_returns("Service Template", self.template, self.secret_template)
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			service_template=self.template,
		)
		stored = self.backend.snapshot("Repair Estimate", self.estimate)
		self.assertNotIn(("LABOR-SECRET", 1, 99991), stored["charges"])
		if isinstance(outcome, dict):
			rendered = json.dumps(outcome)
			self.assertNotIn("LABOR-SECRET", rendered)
			self.assertNotIn("99991", rendered)

	def test_estimate_loader_does_not_rewrite_an_order_the_user_cannot_write(self):
		user = "writer@example.com"
		self.backend.set_user(user, roles=["All", "Desk User"])
		self.backend.share("Repair Estimate", self.estimate, user, read=1, write=1)
		self.backend.share("Service Template", self.template, user, read=1)
		outcome = self._call(
			fetch_estimate_template,
			doctype="Repair Order",
			name=self.order,
			service_template=self.template,
		)
		self._assert_denied(outcome, ("Repair Order", self.order))

	def test_order_loader_denies_a_user_who_cannot_write_the_order(self):
		self.backend.set_user("advisor@example.com", roles=["All", "Desk User", "Service User"])
		outcome = self._call(
			fetch_order_template,
			name=self.order,
			service_template=self.template,
		)
		self._assert_denied(outcome, ("Repair Order", self.order))

	def test_order_document_method_denies_read_only_share(self):
		user = "reader@example.com"
		self.backend.set_user(user, roles=["All", "Desk User"])
		self.backend.share("Repair Order", self.order, user, read=1, write=0)
		self.backend.share("Service Template", self.template, user, read=1)
		doc = self.backend.frappe.get_doc("Repair Order", self.order)
		outcome = self._call(doc.fetch_template_items, service_template=self.template)
		self._assert_denied(outcome, ("Repair Order", self.order))

	def test_system_manager_can_apply_a_readable_template(self):
		self.backend.set_user("sys@example.com", roles=["All", "Desk User", "System Manager"])
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			service_template=self.template,
		)
		self._assert_applied(outcome, "Repair Estimate", self.estimate, "LABOR-TEMPLATE", 15)
		self.assertEqual(outcome["doc"]["insurance_claim_no"], "CLAIM-88421")

	def test_shared_write_and_template_read_can_apply(self):
		user = "writer@example.com"
		self.backend.set_user(user, roles=["All", "Desk User"])
		self.backend.share("Repair Estimate", self.estimate, user, read=1, write=1)
		self.backend.share("Service Template", self.template, user, read=1)
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			service_template=self.template,
		)
		self._assert_applied(outcome, "Repair Estimate", self.estimate, "LABOR-TEMPLATE", 15)
		self.assertEqual(
			self.backend.snapshot("Repair Estimate", self.other),
			self.before[("Repair Estimate", self.other)],
		)

	def test_submitted_estimate_is_not_rewritten_or_returned(self):
		self.backend.frappe._store[("Repair Estimate", self.estimate)]["docstatus"] = 1
		self.before[("Repair Estimate", self.estimate)] = self.backend.snapshot(
			"Repair Estimate", self.estimate
		)
		self.backend.set_user("sys@example.com", roles=["All", "Desk User", "System Manager"])
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			service_template=self.template,
		)
		self._assert_denied(outcome, ("Repair Estimate", self.estimate))


if _REAL_FRAPPE:
	from frappe.tests import UnitTestCase as _SiteBase
else:
	_SiteBase = unittest.TestCase


@unittest.skipUnless(_REAL_FRAPPE, "requires a Frappe site")
class TestTemplateApplyAuthorizationOnSite(_SiteBase):
	"""Same rules against the Frappe the site actually runs."""

	def setUp(self):
		super().setUp()
		import frappe
		from frappe.utils.data import flt, today

		from autods.install import ensure_erpnext_test_masters, erpnext_leaf_item_group

		self.frappe = frappe
		self.flt = flt
		frappe.set_user("Administrator")
		ensure_erpnext_test_masters()
		self.customer = self._ensure_customer()
		self.vehicle = self._ensure_vehicle(self.customer)
		self.item = self._ensure_item(erpnext_leaf_item_group())
		self.template = self._make_template("T-OIL", self.item, 15)
		self.secret_template = self._make_template("T-SECRET", self.item, 99991)
		self.user = self._make_user()
		self.estimate = self._make_quote("Repair Estimate", "CLAIM-88421")
		self.other = self._make_quote("Repair Estimate", "CLAIM-OTHER")
		self.order = self._make_quote("Repair Order", "CLAIM-ORDER")
		self._original_get_doc = frappe.get_doc
		self._original_get_lazy = frappe.get_lazy_doc

	def tearDown(self):
		self.frappe.get_doc = self._original_get_doc
		self.frappe.get_lazy_doc = self._original_get_lazy
		self.frappe.set_user("Administrator")
		super().tearDown()

	def _ensure_customer(self):
		name = self.frappe.db.get_value("Customer", {}, "name")
		if name:
			return name
		doc = self.frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": "Template Auth Customer",
				"customer_type": "Individual",
				"customer_group": "Individual",
				"territory": "All Territories",
			}
		)
		doc.insert(ignore_permissions=True)
		return doc.name

	def _ensure_vehicle(self, customer):
		code = f"TPL-AUTH-{self.frappe.generate_hash(length=8)}"
		doc = self.frappe.get_doc({"doctype": "Vehicle Unit", "customer": customer, "code": code})
		doc.insert(ignore_permissions=True)
		return doc.name

	def _ensure_item(self, item_group):
		item_code = "TPL-AUTH-SERVICE-ITEM"
		if self.frappe.db.exists("Item", item_code):
			return item_code
		doc = self.frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": item_code,
				"item_name": item_code,
				"item_group": item_group,
				"stock_uom": "Nos",
				"is_stock_item": 0,
				"custom_service_item_type": "Service",
			}
		)
		doc.insert(ignore_permissions=True)
		return doc.name

	def _make_template(self, prefix, item_code, rate):
		name = f"{prefix}-{self.frappe.generate_hash(length=6)}"
		doc = self.frappe.get_doc(
			{
				"doctype": "Service Template",
				"template_name": name,
				"is_active": 1,
				"charges": [
					{
						"service_item_type": "Service",
						"item": item_code,
						"qty": 1,
						"rate": rate,
						"amount": rate,
						"bill_type": "Customer",
					}
				],
			}
		)
		doc.insert(ignore_permissions=True)
		return doc.name

	def _make_user(self):
		email = f"tpl-auth-{self.frappe.generate_hash(length=8)}@example.com"
		doc = self.frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "Template",
				"last_name": "Authz",
				"send_welcome_email": 0,
				"user_type": "System User",
			}
		)
		doc.insert(ignore_permissions=True)
		return doc.name

	def _make_quote(self, doctype, claim):
		from frappe.utils.data import today

		fields = {
			"doctype": doctype,
			"customer": self.customer,
			"vehicle_unit": self.vehicle,
			"insurance_claim_no": claim,
			"plate_no": f"PLATE-{claim}",
			"charges": [
				{
					"service_item_type": "Service",
					"item": self.item,
					"qty": 1,
					"rate": 80,
					"bill_type": "Customer",
				}
			],
		}
		if doctype == "Repair Order":
			fields["repair_date"] = today()
			fields["status"] = "Draft"
		else:
			fields["estimate_date"] = today()
		doc = self.frappe.get_doc(fields)
		doc.flags.ignore_mandatory = True
		doc.insert(ignore_permissions=True)
		return doc.name

	def _share(self, doctype, name, user, read=1, write=0):
		from frappe.share import add_docshare

		add_docshare(
			doctype,
			name,
			user=user,
			read=read,
			write=write,
			flags={"ignore_share_permission": True},
		)

	def _rates(self, doctype, name):
		self.frappe.set_user("Administrator")
		doc = self.frappe.get_doc(doctype, name)
		return [(row.item, self.flt(row.qty), self.flt(row.rate)) for row in doc.charges]

	def _claim(self, doctype, name):
		self.frappe.set_user("Administrator")
		return self.frappe.db.get_value(doctype, name, "insurance_claim_no")

	def _call(self, fn, **kwargs):
		try:
			return fn(**kwargs)
		except Exception as exc:
			return exc

	def test_user_without_estimate_permission_cannot_apply_template(self):
		self.frappe.set_user(self.user)
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			service_template=self.template,
		)
		self.assertIsInstance(outcome, Exception, outcome)
		self.assertNotIn("CLAIM-88421", str(outcome))
		self.assertEqual(self._claim("Repair Estimate", self.estimate), "CLAIM-88421")
		self.assertEqual(self._rates("Repair Estimate", self.estimate), [(self.item, 1.0, 80.0)])

	def test_read_share_does_not_let_the_document_method_replace_charges(self):
		self._share("Repair Estimate", self.estimate, self.user, read=1, write=0)
		self._share("Service Template", self.template, self.user, read=1, write=0)
		self.frappe.set_user(self.user)
		doc = self.frappe.get_doc("Repair Estimate", self.estimate)
		outcome = self._call(doc.fetch_template_items, service_template=self.template)
		self.assertIsInstance(outcome, Exception, outcome)
		self.assertNotIn("CLAIM-88421", str(outcome))
		self.assertEqual(self._rates("Repair Estimate", self.estimate), [(self.item, 1.0, 80.0)])

	def test_write_share_without_template_read_does_not_apply(self):
		self._share("Repair Estimate", self.estimate, self.user, read=1, write=1)
		self.frappe.set_user(self.user)
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			service_template=self.template,
		)
		self.assertIsInstance(outcome, Exception, outcome)
		self.assertEqual(self._rates("Repair Estimate", self.estimate), [(self.item, 1.0, 80.0)])

	def test_mismatched_name_does_not_change_the_unauthorized_estimate(self):
		self._share("Repair Estimate", self.estimate, self.user, read=1, write=1)
		self._share("Service Template", self.template, self.user, read=1, write=0)
		self.frappe.set_user(self.user)
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			doc={"name": self.other, "doctype": "Repair Estimate"},
			service_template=self.template,
		)
		self.assertEqual(self._claim("Repair Estimate", self.other), "CLAIM-OTHER")
		self.assertEqual(self._rates("Repair Estimate", self.other), [(self.item, 1.0, 80.0)])
		if not isinstance(outcome, Exception):
			self.assertEqual(outcome["doc"]["name"], self.estimate)

	def test_second_resolution_is_not_authorized_by_the_first(self):
		self._share("Repair Estimate", self.estimate, self.user, read=1, write=1)
		self._share("Service Template", self.template, self.user, read=1, write=0)
		loads = {"n": 0}
		original = self.frappe.get_doc
		lazy = self.frappe.get_lazy_doc

		def _swap(fn):
			def wrapped(*args, **kwargs):
				if args and args[0] == "Repair Estimate" and len(args) > 1 and args[1] == self.estimate:
					loads["n"] += 1
					if loads["n"] >= 2:
						args = ("Repair Estimate", self.other) + args[2:]
				return fn(*args, **kwargs)

			return wrapped

		self.frappe.get_doc = _swap(original)
		self.frappe.get_lazy_doc = _swap(lazy)
		self.frappe.set_user(self.user)
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			service_template=self.template,
		)
		self.frappe.set_user("Administrator")
		self.assertEqual(self._rates("Repair Estimate", self.other), [(self.item, 1.0, 80.0)])
		self.assertEqual(self._claim("Repair Estimate", self.other), "CLAIM-OTHER")
		if isinstance(outcome, dict):
			self.assertEqual(outcome["doc"]["name"], self.estimate)

	def test_order_loader_denies_the_same_user(self):
		self.frappe.set_user(self.user)
		outcome = self._call(
			fetch_order_template,
			name=self.order,
			service_template=self.template,
		)
		self.assertIsInstance(outcome, Exception, outcome)
		self.assertNotIn("CLAIM-ORDER", str(outcome))
		self.assertEqual(self._rates("Repair Order", self.order), [(self.item, 1.0, 80.0)])

	def test_system_manager_can_apply_the_template(self):
		self.frappe.set_user("Administrator")
		user = self.frappe.get_doc("User", self.user)
		user.add_roles("System Manager")
		self.frappe.set_user(self.user)
		outcome = self._call(
			fetch_estimate_template,
			name=self.estimate,
			service_template=self.template,
		)
		self.assertIsInstance(outcome, dict, outcome)
		self.frappe.set_user("Administrator")
		self.assertEqual(self._rates("Repair Estimate", self.estimate), [(self.item, 1.0, 15.0)])
