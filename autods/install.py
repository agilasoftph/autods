# Copyright (c) 2026, Agilasoft Technologies Inc. and Contributors
# See license.txt

"""Site helpers.

`bench install-app erpnext` does not run the setup wizard. Customer Group
"All Customer Groups", Territory "All Territories", Item Group "All Item Groups",
and UOM "Nos" are ERPNext fixture records. AutoDS tests use those records and
do not insert a second copy.
"""

import frappe

_ERPNEXT_TEST_MASTERS = (
	("Customer Group", "All Customer Groups"),
	("Territory", "All Territories"),
	("Item Group", "All Item Groups"),
	("UOM", "Nos"),
)


def before_tests():
	ensure_erpnext_test_masters()


def ensure_erpnext_test_masters():
	"""Load ERPNext's setup-wizard masters when this site does not have them yet."""
	if _erpnext_test_masters_present():
		return

	from erpnext.setup.setup_wizard.operations.install_fixtures import install

	install(_fixture_country())
	if not _erpnext_test_masters_present():
		frappe.throw(
			"ERPNext setup fixtures did not create Customer Group 'All Customer Groups', "
			"Territory 'All Territories', Item Group 'All Item Groups', and UOM 'Nos'."
		)
	frappe.db.commit()


def erpnext_leaf_item_group():
	"""Return an ERPNext leaf Item Group. Items cannot use the root group."""
	ensure_erpnext_test_masters()
	name = frappe.db.get_value("Item Group", {"is_group": 0}, "name")
	if not name:
		frappe.throw(
			"ERPNext has no leaf Item Group. Setup fixtures should create one under All Item Groups."
		)
	return name


def _erpnext_test_masters_present():
	return all(frappe.db.exists(doctype, name) for doctype, name in _ERPNEXT_TEST_MASTERS)


def _fixture_country():
	country = frappe.db.get_default("country") or frappe.db.get_single_value("Global Defaults", "country")
	if country and frappe.db.exists("Country", country):
		return country
	country = frappe.db.get_value("Country", {}, "name")
	if not country:
		frappe.throw("ERPNext setup fixtures need a Country. None is installed on this site.")
	return country
