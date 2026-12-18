# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Unit ownership follows ADR-062 and ADR-097.

This file reads the DocType JSON, the client script, the patch, and the
controller source. It imports ``vehicle_unit_ownership_rules``, which does
not import Frappe. The insert cases load the controller with a stub Document.
"""

import ast
import json
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_unit_ownership_rules import (
	AMBIGUOUS_OWNERSHIP_UPDATE,
	CUSTOMER,
	DEALERSHIP,
	OwnershipError,
	blank_ownership,
	company_after_insert_default,
	resolve_vehicle_unit_ownership,
)

REPO = Path(__file__).resolve().parents[2]
UNIT_JSON = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_unit" / "vehicle_unit.json"
LEGACY_JSON = REPO / "autods" / "autods" / "doctype" / "vehicle_unit" / "vehicle_unit.json"
UNIT_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_unit" / "vehicle_unit.py"
UNIT_JS = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_unit" / "vehicle_unit.js"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_unit_ownership_rules.py"
PATCH_PY = REPO / "autods" / "patches" / "post_model_sync" / "set_vehicle_unit_ownership_ambiguous.py"
PATCHES_TXT = REPO / "autods" / "patches.txt"
HOOKS_PY = REPO / "autods" / "hooks.py"
PAGE = REPO / "autods" / "www" / "autods-docs" / "vehicle-unit.md"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _meta(path):
	return json.loads(path.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start:]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


def _resolve(ownership="", company="", company_exists=False, customer="", customer_exists=False):
	return resolve_vehicle_unit_ownership(
		ownership,
		company,
		company_exists,
		customer,
		customer_exists,
	)


class TestVehicleUnitOwnershipDocument(unittest.TestCase):
	def test_fields_sit_after_plate_and_do_not_default_a_company(self):
		meta = _meta(UNIT_JSON)
		order = meta["field_order"]
		plate = order.index("plate_no")
		self.assertEqual(
			order[plate : plate + 4],
			["plate_no", "image", "ownership", "company"],
		)
		self.assertEqual(order[plate + 4], "ownership_ambiguous")
		self.assertLess(order.index("customer"), plate)
		ownership = _field(meta, "ownership")
		self.assertEqual(ownership["fieldtype"], "Select")
		self.assertEqual(ownership["options"], "\nDealership\nCustomer")
		self.assertNotIn("default", ownership)
		self.assertNotIn("reqd", ownership)
		company = _field(meta, "company")
		self.assertEqual(company["fieldtype"], "Link")
		self.assertEqual(company["options"], "Company")
		self.assertNotIn("reqd", company)
		self.assertNotIn("default", company)
		self.assertNotIn("fetch_from", company)
		flag = _field(meta, "ownership_ambiguous")
		self.assertEqual(flag["fieldtype"], "Check")
		self.assertEqual(flag["hidden"], 1)
		self.assertEqual(flag["read_only"], 1)
		self.assertEqual(flag["default"], "0")
		self.assertEqual(_field(meta, "status")["options"], "Available\nReserved\nSold\nIn Service")

	def test_legacy_stub_hooks_and_money_documents_stay_untouched(self):
		legacy_names = {field["fieldname"] for field in _meta(LEGACY_JSON)["fields"]}
		self.assertNotIn("ownership", legacy_names)
		self.assertNotIn("company", legacy_names)
		self.assertNotIn("ownership_ambiguous", legacy_names)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("ownership_ambiguous", hooks)
		self.assertNotIn("set_vehicle_unit_ownership_ambiguous", hooks)
		controller = UNIT_PY.read_text(encoding="utf-8")
		self.assertIn("resolve_vehicle_unit_ownership", controller)
		self.assertIn("frappe.db.exists", controller)
		self.assertNotIn("default_company", controller)
		self.assertNotIn("Global Defaults", controller)
		self.assertNotIn("get_single_value", controller)
		for banned in ("GL Entry", "Payment Entry", "Stock Entry", "insert("):
			self.assertNotIn(banned, RULES_PY.read_text(encoding="utf-8"))
			self.assertNotIn(banned, PATCH_PY.read_text(encoding="utf-8"))

	def test_form_shows_company_only_for_dealership_and_keeps_customer(self):
		script = UNIT_JS.read_text(encoding="utf-8")
		self.assertIn("function apply_vehicle_unit_ownership(frm)", script)
		self.assertIn("apply_vehicle_unit_ownership(frm);", script)
		self.assertIn("ownership(frm)", script)
		self.assertIn("Choose Dealership or Customer.", script)
		self.assertIn('frm.toggle_display("company", dealership);', script)
		self.assertIn('frm.toggle_reqd("company", dealership);', script)
		self.assertIn('frm.set_value("company", "");', script)
		self.assertIn('frm.toggle_reqd("customer", ownership === "Customer");', script)
		self.assertNotIn('frm.set_value("customer"', script)
		self.assertNotIn("default_company", script)
		self.assertNotIn("ownership_ambiguous", script)
		self.assertNotIn("frappe.db.get_value", script)

	def test_patch_only_sets_the_flag(self):
		sql = AMBIGUOUS_OWNERSHIP_UPDATE
		self.assertIn("SET `ownership_ambiguous` = 1", sql)
		self.assertIn("TRIM(COALESCE(`ownership`, '')) = ''", sql)
		self.assertIn("COALESCE(`ownership_ambiguous`, 0) = 0", sql)
		self.assertNotIn("company", sql.lower())
		self.assertNotIn("default_company", sql)
		update = sql.split("SET", 1)[1].split("WHERE", 1)[0]
		self.assertNotIn("ownership", update.replace("`ownership_ambiguous`", ""))
		entry = "autods.patches.post_model_sync.set_vehicle_unit_ownership_ambiguous"
		listed = [line.strip() for line in PATCHES_TXT.read_text(encoding="utf-8").splitlines()]
		self.assertEqual(listed.count(entry), 1)
		source = PATCH_PY.read_text(encoding="utf-8")
		self.assertIn("AMBIGUOUS_OWNERSHIP_UPDATE", source)
		self.assertNotIn("default_company", source)
		self.assertNotIn("set_value", source)
		self.assertIn('has_column("Vehicle Unit", fieldname)', source)

	def test_rules_module_does_not_import_frappe(self):
		tree = ast.parse(RULES_PY.read_text(encoding="utf-8"))
		for node in ast.walk(tree):
			if isinstance(node, ast.Import):
				names = [alias.name.split(".")[0] for alias in node.names]
			elif isinstance(node, ast.ImportFrom):
				names = [(node.module or "").split(".")[0]]
			else:
				continue
			self.assertNotIn("frappe", names)

	def test_page_names_the_fields_and_keeps_the_opening_sentence(self):
		page = PAGE.read_text(encoding="utf-8")
		self.assertIn("Vehicle Unit is the vehicle in stock.", page)
		self.assertIn("Ownership is Dealership and Customer.", page)
		self.assertIn("Company names Company.", page)
		self.assertIn("Ownership Ambiguous is read only. It is not shown on the form.", page)

	def test_adr_062_names_the_later_items(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-062 — Vehicle Unit ownership", text)
			self.assertIn("AUTODS-002 through AUTODS-011", text)

	def test_adr_097_records_the_customer_insert_rule(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-096 — Service Template warehouse follows the transaction company", text)
			self.assertIn("## ADR-097 — Customer Vehicle Unit company default", text)
			self.assertLess(text.index("## ADR-096"), text.index("## ADR-097"))
			self.assertIn("A null Company is the same as an omitted Company.", text)
			self.assertIn("Customer ownership still rejects it.", text)
			self.assertIn("the ownership check still rejects it.", text)

	def test_insert_defaults_run_before_ownership_validation(self):
		source = UNIT_PY.read_text(encoding="utf-8")
		defaults = _method(source, "_set_defaults")
		validate = _method(source, "validate")
		self.assertIn("company_after_insert_default", defaults)
		self.assertIn("super()._set_defaults()", defaults)
		self.assertLess(
			defaults.index("super()._set_defaults()"),
			defaults.index("company_after_insert_default"),
		)
		self.assertNotIn("company_after_insert_default", validate)
		self.assertNotIn("default_company", source)
		self.assertNotIn("Global Defaults", source)
		self.assertNotIn("get_single_value", source)


class TestVehicleUnitOwnershipRules(unittest.TestCase):
	def test_blank_ownership_saves_without_a_company_and_is_flagged(self):
		decision = _resolve(customer="  Ada  ")
		self.assertEqual(decision.ownership, "")
		self.assertEqual(decision.company, "")
		self.assertEqual(decision.customer, "Ada")
		self.assertEqual(decision.ownership_ambiguous, 1)
		self.assertTrue(blank_ownership(None))
		self.assertTrue(blank_ownership("   "))
		self.assertFalse(blank_ownership(DEALERSHIP))

	def test_blank_ownership_rejects_a_company(self):
		with self.assertRaises(OwnershipError) as raised:
			_resolve(company="  Acme  ", company_exists=True, customer="Ada", customer_exists=True)
		self.assertEqual(str(raised.exception), "A unit with no ownership cannot name a Company.")

	def test_dealership_requires_a_company_that_exists(self):
		decision = _resolve(
			ownership="  Dealership  ",
			company="  Acme  ",
			company_exists=True,
			customer="Ada",
			customer_exists=True,
		)
		self.assertEqual(decision.ownership, DEALERSHIP)
		self.assertEqual(decision.company, "Acme")
		self.assertEqual(decision.customer, "Ada")
		self.assertEqual(decision.ownership_ambiguous, 0)
		with self.assertRaises(OwnershipError) as missing:
			_resolve(ownership=DEALERSHIP, company="   ", customer="Ada", customer_exists=True)
		self.assertEqual(str(missing.exception), "Dealership ownership requires a Company.")
		with self.assertRaises(OwnershipError) as unknown:
			_resolve(ownership=DEALERSHIP, company="Acme", company_exists=False)
		self.assertEqual(str(unknown.exception), "Company Acme does not exist.")

	def test_dealership_leaves_customer_optional(self):
		decision = _resolve(ownership=DEALERSHIP, company="Acme", company_exists=True)
		self.assertEqual(decision.customer, "")
		self.assertEqual(decision.ownership_ambiguous, 0)

	def test_customer_ownership_requires_a_customer_and_stores_no_company(self):
		decision = _resolve(
			ownership=" Customer ",
			customer="  Ada  ",
			customer_exists=True,
		)
		self.assertEqual(decision.ownership, CUSTOMER)
		self.assertEqual(decision.company, "")
		self.assertEqual(decision.customer, "Ada")
		self.assertEqual(decision.ownership_ambiguous, 0)
		with self.assertRaises(OwnershipError) as missing:
			_resolve(ownership=CUSTOMER, customer="  ")
		self.assertEqual(str(missing.exception), "Customer ownership requires a Customer.")
		with self.assertRaises(OwnershipError) as unknown:
			_resolve(ownership=CUSTOMER, customer="Nope", customer_exists=False)
		self.assertEqual(str(unknown.exception), "Customer Nope does not exist.")
		with self.assertRaises(OwnershipError) as company:
			_resolve(
				ownership=CUSTOMER,
				company="Acme",
				company_exists=True,
				customer="Ada",
				customer_exists=True,
			)
		self.assertEqual(str(company.exception), "A customer-owned unit cannot name a Company.")

	def test_other_ownership_is_rejected(self):
		with self.assertRaises(OwnershipError) as raised:
			_resolve(ownership="Stock", customer="Ada", customer_exists=True)
		self.assertEqual(str(raised.exception), "Ownership must be Dealership or Customer.")

	def test_customer_insert_drops_only_an_omitted_company(self):
		self.assertEqual(company_after_insert_default(CUSTOMER, None, "Site Default Co"), "")
		self.assertEqual(company_after_insert_default(" Customer ", None, "Site Default Co"), "")
		self.assertEqual(company_after_insert_default(CUSTOMER, None, None), "")
		self.assertEqual(company_after_insert_default(CUSTOMER, "", ""), "")
		self.assertEqual(company_after_insert_default(CUSTOMER, "", "Site Default Co"), "")
		self.assertEqual(company_after_insert_default(CUSTOMER, "Acme", "Acme"), "Acme")
		self.assertEqual(company_after_insert_default(CUSTOMER, "Acme", "Site Default Co"), "Acme")
		self.assertEqual(
			company_after_insert_default(CUSTOMER, "Site Default Co", "Site Default Co"),
			"Site Default Co",
		)
		self.assertEqual(
			company_after_insert_default(DEALERSHIP, None, "Site Default Co"),
			"Site Default Co",
		)
		self.assertEqual(company_after_insert_default(DEALERSHIP, "", ""), "")
		self.assertEqual(company_after_insert_default(DEALERSHIP, "", "Site Default Co"), "")
		self.assertEqual(company_after_insert_default(DEALERSHIP, "Acme", "Acme"), "Acme")
		self.assertEqual(company_after_insert_default("", None, "Site Default Co"), "Site Default Co")
		self.assertEqual(company_after_insert_default(None, None, "Site Default Co"), "Site Default Co")


def _install_import_stubs():
	import sys
	import types
	from unittest.mock import MagicMock

	frappe_mod = sys.modules.get("frappe")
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

	def _flt(value, precision=None):
		if value in (None, ""):
			return 0.0
		return float(value)

	class ValidationError(Exception):
		pass

	def throw(message, exc=ValidationError, **kwargs):
		raise exc(message)

	_module(
		"frappe",
		_=lambda message, *args, **kwargs: message,
		throw=throw,
		bold=lambda value: value,
		ValidationError=ValidationError,
		db=MagicMock(),
	)

	class Document:
		def is_new(self):
			return True

		def get(self, key, default=None):
			return getattr(self, key, default)

	_module("frappe.model", Document=Document)
	_module("frappe.model.document", Document=Document)
	_module("frappe.utils", flt=_flt)
	_module("frappe.utils.data", flt=_flt)


class TestVehicleUnitInsertDefaults(unittest.TestCase):
	"""Insert fills a missing Company, then Customer ownership drops that fill.

	Omitted and null are None. Empty is the Desk value after the form script
	clears Company. A named Company is explicit, including when it matches the
	user default.
	"""

	SITE_COMPANY = "Site Default Co"

	@classmethod
	def setUpClass(cls):
		_install_import_stubs()
		from autods.vehicle_sales.doctype.vehicle_unit.vehicle_unit import VehicleUnit

		cls.VehicleUnit = VehicleUnit

	def _doc(self, **values):
		doc = self.VehicleUnit.__new__(self.VehicleUnit)
		doc.customer = "Ada"
		for key, value in values.items():
			setattr(doc, key, value)
		return doc

	def _insert_defaults(self, doc):
		base = type(doc).__mro__[1]
		site_company = self.SITE_COMPANY

		def fill_missing_company(document):
			if document.get("company") is None:
				document.company = site_company

		from unittest.mock import patch

		with patch.object(base, "_set_defaults", fill_missing_company, create=True):
			type(doc)._set_defaults(doc)

	def _apply(self, doc):
		import frappe
		from unittest.mock import patch

		def exists(doctype, name):
			return (doctype, name) in {
				("Customer", "Ada"),
				("Company", "Site Default Co"),
				("Company", "Acme"),
			}

		with patch.object(frappe.db, "exists", side_effect=exists):
			type(doc)._apply_ownership(doc)

	def _save(self, doc):
		self._insert_defaults(doc)
		self._apply(doc)
		return doc

	def test_api_omitted_company_saves_a_customer_unit(self):
		doc = self._save(self._doc(ownership="Customer"))
		self.assertEqual(doc.ownership, CUSTOMER)
		self.assertEqual(doc.company, "")
		self.assertEqual(doc.customer, "Ada")

	def test_api_null_company_saves_a_customer_unit(self):
		doc = self._save(self._doc(ownership="Customer", company=None))
		self.assertEqual(doc.company, "")
		self.assertEqual(doc.ownership, CUSTOMER)

	def test_desk_empty_company_is_not_replaced(self):
		doc = self._save(self._doc(ownership="Customer", company=""))
		self.assertEqual(doc.company, "")
		self.assertEqual(doc.ownership, CUSTOMER)

	def test_explicit_company_is_rejected(self):
		import frappe

		doc = self._doc(ownership="Customer", company="Acme")
		self._insert_defaults(doc)
		self.assertEqual(doc.company, "Acme")
		with self.assertRaises(frappe.ValidationError) as raised:
			self._apply(doc)
		self.assertEqual(str(raised.exception), "A customer-owned unit cannot name a Company.")

	def test_explicit_company_matching_the_user_default_is_rejected(self):
		import frappe

		doc = self._doc(ownership=" Customer ", company=self.SITE_COMPANY)
		self._insert_defaults(doc)
		self.assertEqual(doc.company, self.SITE_COMPANY)
		with self.assertRaises(frappe.ValidationError) as raised:
			self._apply(doc)
		self.assertEqual(str(raised.exception), "A customer-owned unit cannot name a Company.")

	def test_dealership_omitted_company_keeps_the_filled_company(self):
		doc = self._save(self._doc(ownership="Dealership"))
		self.assertEqual(doc.ownership, DEALERSHIP)
		self.assertEqual(doc.company, self.SITE_COMPANY)
		self.assertEqual(doc.customer, "Ada")

	def test_dealership_empty_company_is_not_filled(self):
		import frappe

		doc = self._doc(ownership=DEALERSHIP, company="")
		self._insert_defaults(doc)
		self.assertEqual(doc.company, "")
		with self.assertRaises(frappe.ValidationError) as raised:
			self._apply(doc)
		self.assertEqual(str(raised.exception), "Dealership ownership requires a Company.")

	def test_dealership_named_company_stays(self):
		doc = self._save(self._doc(ownership=DEALERSHIP, company="Acme"))
		self.assertEqual(doc.company, "Acme")
		self.assertEqual(doc.ownership, DEALERSHIP)

	def test_blank_ownership_still_rejects_a_filled_company(self):
		import frappe

		doc = self._doc(ownership="")
		self._insert_defaults(doc)
		self.assertEqual(doc.company, self.SITE_COMPANY)
		with self.assertRaises(frappe.ValidationError) as raised:
			self._apply(doc)
		self.assertEqual(str(raised.exception), "A unit with no ownership cannot name a Company.")


if __name__ == "__main__":
	unittest.main()
