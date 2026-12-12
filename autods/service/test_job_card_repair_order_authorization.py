# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order read is required before a Job Card can issue its spare parts.

These tests fail while a caller who can read a Job Card and create a Material
Request can post a different repair order and have its spare-part lines copied
into a Material Issue. They pass when the repair order that was read-checked is
the document whose lines are issued, and when the job card link is saved with
the caller's write permission.

Frappe is not installed in this run. The stand-in follows frappe 16.65.0
(commit 314dec450f578db4f4cd1987b152563648b32010), which is the version-16 line
allowed by pyproject.toml (frappe >=16.0.0-dev,<17, no lockfile).
"""

import json
import sys
import types
import unittest


def _install_frappe_stub():
	existing = sys.modules.get("frappe")
	if existing is not None and getattr(existing, "__file__", None):
		return

	def _module(name):
		mod = sys.modules.get(name)
		if mod is None:
			mod = types.ModuleType(name)
			sys.modules[name] = mod
		return mod

	frappe_mod = _module("frappe")

	class PermissionError(Exception):
		pass

	class ValidationError(Exception):
		pass

	class LinkValidationError(ValidationError):
		pass

	class DoesNotExistError(Exception):
		pass

	whitelisted = set()

	def whitelist(*args, **kwargs):
		def decorator(fn):
			whitelisted.add(fn)
			return fn

		if args and callable(args[0]) and not kwargs:
			return decorator(args[0])
		return decorator

	def throw(message, exc=None, **kwargs):
		if exc is None or isinstance(exc, (str, int)):
			exc = ValidationError
		raise exc(message)

	class _dict(dict):
		def __getattr__(self, key):
			try:
				return self[key]
			except KeyError as exc:
				raise AttributeError(key) from exc

	frappe_mod.PermissionError = PermissionError
	frappe_mod.ValidationError = ValidationError
	frappe_mod.LinkValidationError = LinkValidationError
	frappe_mod.DoesNotExistError = DoesNotExistError
	frappe_mod.whitelist = whitelist
	frappe_mod.whitelisted = whitelisted
	frappe_mod.throw = throw
	frappe_mod._ = lambda message, *args, **kwargs: message
	frappe_mod.bold = lambda value: value
	frappe_mod.msgprint = lambda *args, **kwargs: None
	frappe_mod._dict = _dict
	frappe_mod.parse_json = lambda value: json.loads(value) if isinstance(value, str) else value
	frappe_mod.flags = _dict()

	def flt(value, precision=None):
		if value in (None, ""):
			return 0.0
		return float(value)

	data = _module("frappe.utils.data")
	data.flt = flt
	data.getdate = lambda value=None, *args, **kwargs: value or "2026-12-12"
	data.nowdate = lambda: "2026-12-12"
	data.now = lambda: "2026-12-12 00:00:00"
	data.get_datetime = lambda value=None, *args, **kwargs: value
	data.time_diff_in_hours = lambda start, end: 0
	data.add_to_date = lambda value=None, *args, **kwargs: value
	utils = _module("frappe.utils")
	utils.data = data

	model = _module("frappe.model")

	class Document:
		pass

	model.Document = Document
	model_document = _module("frappe.model.document")
	model_document.Document = Document

	class _Db:
		def get_value(self, doctype, name, field, **kwargs):
			if doctype == "Warehouse" and field == "company":
				return "Dealer Co" if name else None
			if doctype == "Item":
				return "Nos"
			return None

		def get_single_value(self, doctype, field):
			return None

		def exists(self, doctype, name):
			return doctype == "Job Card" and name == "JC-MINE"

		def sql(self, *args, **kwargs):
			return [(0,)]

	frappe_mod.db = _Db()
	# Filled by the test case so the product calls the same functions the stand-in gates.
	frappe_mod.get_doc = None
	frappe_mod.has_permission = None
	frappe_mod.new_doc = None


_install_frappe_stub()

import frappe  # noqa: E402

from autods.service.doctype.job_card.job_card import JobCard  # noqa: E402


VICTIM = "RO-VICTIM"
MINE = "RO-MINE"
JOB = "JC-MINE"


def _charge(name, item, qty, service_item_type="Spareparts"):
	return {
		"name": name,
		"item": item,
		"qty": qty,
		"service_item_type": service_item_type,
		"warehouse": "Stores - D",
		"uom": "Nos",
	}


CATALOG = {
	VICTIM: [
		_charge("CHG-SECRET", "PART-SECRET", 2),
		_charge("CHG-OTHER", "PART-OTHER", 4),
		_charge("CHG-LABOR", "LABOR-1", 1, "Service"),
	],
	MINE: [
		_charge("CHG-OPEN", "PART-OPEN", 1),
	],
}


class _Flags:
	def __init__(self):
		self.ignore_permissions = False
		self.ignore_validate_update_after_submit = False


class _ChargeRow:
	def __init__(self, spec, item_code):
		self.name = spec["name"]
		self.item = item_code
		self.item_name = spec["item"]
		self.qty = spec["qty"]
		self.service_item_type = spec["service_item_type"]
		self.warehouse = spec["warehouse"]
		self.uom = spec["uom"]
		self.service_row = ""
		self.parent_service_charge = ""


class _RepairOrder:
	def __init__(self, name, charges):
		self.doctype = "Repair Order"
		self.name = name
		self.charges = charges
		self.flags = _Flags()
		self.issued_items = [row.item for row in charges if row.service_item_type == "Spareparts"]

	def get(self, key, default=None):
		return getattr(self, key, default)

	def check_permission(self, permtype="read", permlevel=None):
		allowed = permtype == "read" and self.name in frappe.local.readable_repair_orders
		if not allowed:
			raise frappe.PermissionError(self.name)
		frappe.local.authorized_items.update(self.issued_items)
		_swap_posted_repair_order()


class _ChildRow:
	def __init__(self, item_code):
		self.name = f"SPR-{item_code}"
		self.item_code = item_code
		self.material_request = None
		self.qty = 1
		self.uom = "Nos"


class _PersistedJobCard:
	def __init__(self, item_code):
		self.doctype = "Job Card"
		self.name = JOB
		self.docstatus = 0
		self.flags = _Flags()
		self.spareparts_requests = [_ChildRow(item_code)] if item_code else []

	def save(self, ignore_permissions=None, **kwargs):
		# Document._save sets the flag before check_permission("write").
		if ignore_permissions is not None:
			self.flags.ignore_permissions = ignore_permissions
		if self.flags.ignore_permissions:
			checked = False
		else:
			frappe.has_permission("Job Card", "write", self.name, throw=True)
			checked = True
		frappe.local.saves.append(
			{
				"name": self.name,
				"ignore_permissions": bool(self.flags.ignore_permissions),
				"checked_write": checked,
				"items": [row.item_code for row in self.spareparts_requests],
			}
		)


class _MaterialRequest:
	def __init__(self):
		self.doctype = "Material Request"
		self.name = None
		self.docstatus = 0
		self.items = []
		self.material_request_type = None
		self.job_card = None
		self.repair_order = None
		self.company = None
		self.schedule_date = None
		self.flags = _Flags()

	def append(self, field, row):
		if field != "items":
			raise AssertionError(field)
		self.items.append(types.SimpleNamespace(**row))

	def insert(self, ignore_permissions=None, ignore_links=None, **kwargs):
		# Document.insert checks create, then link existence, then writes.
		if ignore_permissions is not None:
			self.flags.ignore_permissions = ignore_permissions
		if not self.flags.ignore_permissions:
			frappe.has_permission("Material Request", "create", self, throw=True)
		if self.repair_order and self.repair_order not in CATALOG:
			raise frappe.LinkValidationError(self.repair_order)
		self.name = f"MAT-MR-{len(frappe.local.inserted) + 1}"
		frappe.local.inserted.append(self)
		return self

	def submit(self):
		self.docstatus = 1
		frappe.local.submitted.append(self)
		return self


def _swap_posted_repair_order():
	active = frappe.local.active_job
	if not frappe.local.toctou or active is None:
		return
	active.repair_order = VICTIM if active.repair_order != VICTIM else MINE


def _has_permission(doctype=None, ptype="read", doc=None, user=None, throw=False, **kwargs):
	if doctype == "Repair Order" and ptype == "read":
		if doc is not None and not isinstance(doc, str):
			try:
				doc.check_permission("read")
			except frappe.PermissionError:
				if throw:
					raise
				return False
			return True
		ok = isinstance(doc, str) and doc in frappe.local.readable_repair_orders
		if ok:
			# A name check does not bind the document that will be loaded next.
			_swap_posted_repair_order()
		elif throw:
			raise frappe.PermissionError(doc)
		return ok

	if doctype == "Material Request" and ptype == "create":
		return True
	if doctype == "Material Request" and ptype == "submit":
		if frappe.local.can_submit:
			return True
		if throw:
			raise frappe.PermissionError(doctype)
		return False
	if doctype == "Job Card" and ptype in ("read", "write"):
		name = doc if isinstance(doc, str) else getattr(doc, "name", None)
		ok = name == JOB
		if not ok and throw:
			raise frappe.PermissionError(name)
		return ok
	if throw:
		raise frappe.PermissionError(doctype)
	return False


def _materialize_repair_order(name):
	if name not in CATALOG:
		raise frappe.DoesNotExistError(name)
	frappe.local.seq += 1
	seq = frappe.local.seq
	charges = []
	for spec in CATALOG[name]:
		item = spec["item"]
		if frappe.local.unique_items and spec["service_item_type"] == "Spareparts":
			item = f"{spec['item']}#{seq}"
		charges.append(_ChargeRow(spec, item))
	doc = _RepairOrder(name, charges)
	frappe.local.loads.append(
		{"name": name, "items": list(doc.issued_items)}
	)
	return doc


def _get_doc(*args, **kwargs):
	check_permission = kwargs.get("check_permission")
	if args and isinstance(args[0], dict):
		# Posted documents keep the caller's field values. init_from_dict does not reload.
		raise AssertionError("job card methods load the repair order by name")
	doctype = args[0]
	name = args[1] if len(args) > 1 else None
	if doctype == "Repair Order":
		doc = _materialize_repair_order(name)
		if check_permission:
			permtype = check_permission if isinstance(check_permission, str) else "read"
			doc.check_permission(permtype)
		return doc
	if doctype == "Job Card":
		return frappe.local.persisted
	raise AssertionError(doctype)


def _new_doc(doctype):
	if doctype != "Material Request":
		raise AssertionError(doctype)
	return _MaterialRequest()


def _child_from_payload(row):
	if isinstance(row, _ChildRow):
		return row
	child = _ChildRow(row.get("item_code"))
	child.name = row.get("name") or child.name
	child.material_request = row.get("material_request")
	child.qty = row.get("qty") or 1
	child.uom = row.get("uom") or "Nos"
	return child


def _posted_job_card(payload):
	# Same result as Document.init_from_dict: the posted repair_order is kept.
	doc = JobCard.__new__(JobCard)
	doc.doctype = "Job Card"
	doc.name = payload.get("name")
	doc.repair_order = payload.get("repair_order")
	doc.service_charge_row = payload.get("service_charge_row")
	doc.docstatus = payload.get("docstatus", 0)
	doc.spareparts_requests = [_child_from_payload(row) for row in payload.get("spareparts_requests") or []]
	doc.technician = payload.get("technician")
	doc.flags = _Flags()

	def append(key, value=None, position=-1):
		table = getattr(doc, key)
		if isinstance(value, dict):
			value = types.SimpleNamespace(**value)
		if position == -1:
			table.append(value)
		else:
			table.insert(position, value)
		return value

	doc.append = append
	return doc


def _run_doc_method(method, docs, args=None):
	"""Mirror frappe.handler.run_doc_method for a saved Job Card.

	The posted JSON is the document the method runs on. Read is checked on the
	Job Card name. Field values are not replaced from the database.
	"""
	if frappe.local.user == "Guest":
		raise frappe.PermissionError("Guest")
	payload = frappe.parse_json(docs)
	doc = _posted_job_card(payload)
	fn = getattr(doc, method).__func__
	if fn not in frappe.whitelisted:
		raise frappe.PermissionError(method)
	frappe.local.active_job = doc
	if frappe.db.exists(doc.doctype, doc.name):
		frappe.has_permission(doc.doctype, "read", doc.name, throw=True)
	else:
		raise frappe.PermissionError(doc.name)
	if args is None:
		return getattr(doc, method)()
	parsed = frappe.parse_json(args) if isinstance(args, str) else args
	return getattr(doc, method)(**parsed)


def _request_rows():
	rows = []
	for mr in frappe.local.inserted:
		rows.append(
			{
				"name": mr.name,
				"type": mr.material_request_type,
				"repair_order": mr.repair_order,
				"job_card": mr.job_card,
				"docstatus": mr.docstatus,
				"items": [(row.item_code, row.qty, row.warehouse) for row in mr.items],
			}
		)
	return rows


class RepairOrderMaterialIssueAuthorizationTest(unittest.TestCase):
	def setUp(self):
		frappe.get_doc = _get_doc
		frappe.has_permission = _has_permission
		frappe.new_doc = _new_doc
		frappe.local = types.SimpleNamespace(
			user="service.user@example.com",
			readable_repair_orders=set(),
			can_submit=True,
			toctou=False,
			unique_items=False,
			seq=0,
			authorized_items=set(),
			inserted=[],
			submitted=[],
			saves=[],
			loads=[],
			active_job=None,
			persisted=_PersistedJobCard("PART-SECRET"),
		)

	def _post(self, repair_order, spareparts_item=None):
		rows = []
		if spareparts_item:
			rows.append(
				{
					"name": f"SPR-{spareparts_item}",
					"item_code": spareparts_item,
					"material_request": None,
					"qty": 1,
					"uom": "Nos",
				}
			)
		return json.dumps(
			{
				"doctype": "Job Card",
				"name": JOB,
				"repair_order": repair_order,
				"service_charge_row": None,
				"docstatus": 0,
				"spareparts_requests": rows,
			}
		)

	def test_omitted_charge_rows_do_not_issue_an_unreadable_repair_order(self):
		# Stored card points at a repair order this caller can read. The posted
		# document substitutes one they cannot open, and omits charge row names.
		frappe.local.readable_repair_orders = {MINE}
		frappe.local.persisted = _PersistedJobCard("PART-SECRET")
		docs = self._post(VICTIM, spareparts_item="PART-SECRET")
		try:
			_run_doc_method("create_material_request", docs)
		except Exception:
			self.assertEqual(_request_rows(), [])
			self.assertEqual(frappe.local.submitted, [])
			self.assertEqual(frappe.local.saves, [])
			return
		self.fail(
			"material issue created from an unreadable repair order: "
			f"requests={_request_rows()} saves={frappe.local.saves}"
		)

	def test_explicit_charge_rows_do_not_issue_an_unreadable_repair_order(self):
		frappe.local.readable_repair_orders = {MINE}
		docs = self._post(VICTIM, spareparts_item="PART-SECRET")
		try:
			_run_doc_method(
				"create_material_request",
				docs,
				args=json.dumps({"charge_row_names": ["CHG-SECRET", "CHG-OTHER"]}),
			)
		except Exception:
			self.assertEqual(_request_rows(), [])
			self.assertEqual(frappe.local.submitted, [])
			self.assertEqual(frappe.local.saves, [])
			return
		self.fail(
			"explicit spare-part rows were issued from an unreadable repair order: "
			f"requests={_request_rows()} saves={frappe.local.saves}"
		)

	def test_candidates_do_not_return_an_unreadable_repair_order(self):
		frappe.local.readable_repair_orders = {MINE}
		docs = self._post(VICTIM)
		try:
			result = _run_doc_method("get_material_request_candidates", docs)
		except Exception:
			return
		items = [line.get("item_code") for line in (result or {}).get("lines") or []]
		fallback = [line.get("item_code") for line in (result or {}).get("fallback_lines") or []]
		self.fail(f"candidates returned unreadable repair order lines: {items} fallback={fallback}")

	def test_material_issue_uses_the_repair_order_that_was_read_checked(self):
		frappe.local.readable_repair_orders = {MINE}
		frappe.local.toctou = True
		frappe.local.unique_items = True
		frappe.local.persisted = _PersistedJobCard(None)
		docs = self._post(MINE)
		result = _run_doc_method("create_material_request", docs)
		self.assertTrue(result)
		issued = []
		for mr in frappe.local.inserted:
			self.assertEqual(mr.repair_order, MINE)
			self.assertEqual(mr.material_request_type, "Material Issue")
			issued.extend(row.item_code for row in mr.items)
		self.assertTrue(issued)
		self.assertTrue(set(issued) <= frappe.local.authorized_items)
		self.assertFalse(
			any(code.startswith("PART-SECRET") or code.startswith("PART-OTHER") for code in issued)
		)

	def test_candidates_use_the_repair_order_that_was_read_checked(self):
		frappe.local.readable_repair_orders = {MINE}
		frappe.local.toctou = True
		frappe.local.unique_items = True
		docs = self._post(MINE)
		result = _run_doc_method("get_material_request_candidates", docs)
		items = [line.get("item_code") for line in (result or {}).get("lines") or []]
		fallback = [line.get("item_code") for line in (result or {}).get("fallback_lines") or []]
		shown = [code for code in items + fallback if code]
		self.assertTrue(shown)
		self.assertTrue(set(shown) <= frappe.local.authorized_items)
		self.assertFalse(
			any(str(code).startswith("PART-SECRET") or str(code).startswith("PART-OTHER") for code in shown)
		)

	def test_job_card_link_is_saved_with_the_caller_write_permission(self):
		frappe.local.readable_repair_orders = {MINE}
		frappe.local.persisted = _PersistedJobCard("PART-OPEN")
		docs = self._post(MINE, spareparts_item="PART-OPEN")
		_run_doc_method("create_material_request", docs)
		self.assertTrue(frappe.local.inserted)
		self.assertTrue(frappe.local.saves)
		for save in frappe.local.saves:
			self.assertEqual(save["name"], JOB)
			self.assertFalse(save["ignore_permissions"])
			self.assertTrue(save["checked_write"])

	def test_new_job_card_does_not_copy_spareparts_from_an_unreadable_repair_order(self):
		frappe.local.readable_repair_orders = {MINE}
		doc = _posted_job_card(
			{
				"doctype": "Job Card",
				"name": None,
				"repair_order": VICTIM,
				"service_charge_row": None,
				"spareparts_requests": [],
			}
		)
		frappe.local.active_job = doc
		try:
			doc.populate_spareparts_from_charges()
		except (frappe.PermissionError, frappe.ValidationError):
			pass
		copied = [getattr(row, "item_code", None) for row in doc.spareparts_requests or []]
		self.assertEqual(copied, [])


if __name__ == "__main__":
	unittest.main()
