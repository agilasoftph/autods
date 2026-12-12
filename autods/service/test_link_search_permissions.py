# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Permission boundaries for service link searches.

These tests fail while a signed-in user who cannot read Parts Compatibility can
still list the parts that match a vehicle. Repair Type and Item searches are
included so a fix cannot authorize the caller-supplied DocType, or Item, and
then read Parts Compatibility.
"""

import frappe
from frappe.tests import IntegrationTestCase

from autods.install import erpnext_leaf_item_group
from autods.service.queries import (
	charges_item_link_query,
	repair_type_link_query,
	spareparts_item_link_query,
)
from autods.service.setup import ensure_service_roles
from autods.spareparts.compatibility import get_compatible_parts, is_part_compatible


def _values(rows):
	found = set()
	for row in rows or []:
		if isinstance(row, dict):
			found.update(str(value) for value in row.values() if value not in (None, ""))
		elif isinstance(row, (list, tuple)):
			found.update(str(value) for value in row if value not in (None, ""))
		else:
			found.add(str(row))
	return found


class TestServiceLinkSearchPermissions(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		ensure_service_roles()
		suffix = frappe.generate_hash(length=8)
		cls.make = cls._insert(
			"Vehicle Make",
			{"code": f"LS-PERM-MAKE-{suffix}", "description": "Link search permission make"},
		)
		cls.model = cls._insert(
			"Vehicle Model",
			{
				"code": f"LS-PERM-MODEL-{suffix}",
				"description": "Link search permission model",
				"make": cls.make,
			},
		)
		cls.part = cls._insert(
			"Item",
			{
				"item_code": f"LS-PERM-PART-{suffix}",
				"item_name": f"LS-PERM-PART-{suffix}",
				"item_group": erpnext_leaf_item_group(),
				"stock_uom": "Nos",
				"is_stock_item": 1,
				"custom_service_item_type": "Spareparts",
			},
		)
		cls.repair_type = cls._insert(
			"Repair Type",
			{"code": f"LS-PERM-RT-{suffix}", "description": "Restricted repair type"},
		)
		cls.rule = cls._insert(
			"Parts Compatibility",
			{
				"part": cls.part,
				"naming_series": "PC.#########",
				"is_active": 1,
				"vehicle_model": cls.model,
				"year_from": 2018,
				"year_to": 2024,
			},
		)
		cls.vehicle_unit = cls._insert(
			"Vehicle Unit",
			{
				"code": f"LS-PERM-VU-{suffix}",
				"make": cls.make,
				"model": cls.model,
				"year_model": 2020,
			},
		)
		cls.service_user = cls._user("Service User")
		cls.item_reader = cls._user("Service User", "Stock User")
		cls.website_user = cls._user()
		cls.specs = {
			"vehicle_make": cls.make,
			"vehicle_model": cls.model,
			"vehicle_year_model": 2020,
		}

	@classmethod
	def _insert(cls, doctype, data):
		doc = frappe.get_doc({"doctype": doctype, **data})
		doc.insert(ignore_permissions=True)
		return doc.name

	@classmethod
	def _user(cls, *roles):
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": f"ls-perm-{frappe.generate_hash(length=10)}@example.com",
				"first_name": "Link Search",
				"send_welcome_email": 0,
				"roles": [{"role": role} for role in roles],
			}
		)
		user.insert(ignore_permissions=True)
		return user.name

	def _assert_hidden(self, user, callback, secret):
		with self.set_user(user):
			try:
				rows = callback()
			except frappe.PermissionError:
				return
		self.assertNotIn(secret, _values(rows))

	def _spareparts(self, doctype, txt, **extra):
		filters = dict(self.specs)
		filters.update(extra)
		return spareparts_item_link_query(doctype, txt, "name", 0, 1000, filters)

	def test_system_manager_can_list_matching_spare_parts(self):
		rows = self._spareparts("Item", self.part)
		self.assertIn(self.part, _values(rows))
		parts = {row["part"] for row in get_compatible_parts(**self.specs)}
		self.assertIn(self.part, parts)

	def test_job_card_reader_cannot_list_repair_types(self):
		"""Job Card read must not authorize Repair Type. The supplied doctype is ignored."""
		with self.set_user(self.service_user):
			with self.assertRaises(frappe.PermissionError):
				repair_type_link_query("Job Card", "", "name", 0, 1000, {})
			with self.assertRaises(frappe.PermissionError):
				repair_type_link_query("Job Card", self.repair_type, "name", 0, 1000, {})

	def test_website_user_cannot_list_items(self):
		with self.set_user(self.website_user):
			with self.assertRaises(frappe.PermissionError):
				charges_item_link_query("Job Card", self.part, "name", 0, 1000, {})
			with self.assertRaises(frappe.PermissionError):
				self._spareparts("Job Card", "")

	def test_desk_user_item_select_can_search_charge_items(self):
		"""Desk User has Item select. Charge search may return that item."""
		with self.set_user(self.service_user):
			rows = charges_item_link_query("Job Card", self.part, "name", 0, 20, {})
		self.assertIn(self.part, _values(rows))

	def test_item_reader_cannot_list_parts_compatible_with_a_vehicle(self):
		"""Item read and Job Card read do not authorize Parts Compatibility."""
		for user in (self.service_user, self.item_reader):
			for doctype in ("Job Card", "Item", "Repair Type"):
				self._assert_hidden(user, lambda doctype=doctype: self._spareparts(doctype, ""), self.part)
				self._assert_hidden(
					user, lambda doctype=doctype: self._spareparts(doctype, self.part), self.part
				)
			self._assert_hidden(
				user,
				lambda: spareparts_item_link_query(
					"Job Card",
					"",
					"name",
					0,
					1000,
					{"vehicle_unit": self.vehicle_unit},
				),
				self.part,
			)

	def test_signed_in_user_cannot_export_compatible_parts(self):
		for user in (self.website_user, self.service_user, self.item_reader):
			self._assert_hidden(
				user,
				lambda: get_compatible_parts(**self.specs),
				self.part,
			)
			self._assert_hidden(
				user,
				lambda: get_compatible_parts(vehicle_unit=self.vehicle_unit),
				self.part,
			)
			with self.set_user(user):
				try:
					visible = is_part_compatible(self.part, **self.specs)
				except frappe.PermissionError:
					continue
			self.assertFalse(visible)
			with self.set_user(user):
				try:
					visible = is_part_compatible(self.part, vehicle_unit=self.vehicle_unit)
				except frappe.PermissionError:
					continue
			self.assertFalse(visible)
