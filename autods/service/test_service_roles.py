# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service User and Service Manager exist as Role records, and only those."""

import ast
import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock


APP_ROOT = Path(__file__).resolve().parents[1]
REPO_HOOKS = APP_ROOT / "hooks.py"

# Roles Frappe or ERPNext already install. This app names them and does not recreate them.
FRAMEWORK_ROLES = frozenset(
	{
		"All",
		"Accounts Manager",
		"Accounts User",
		"Sales Manager",
		"Sales User",
		"Stock Manager",
		"Stock User",
		"System Manager",
	}
)

# Leftover allow-role on the Service module onboarding file. It is not a
# permission row and not a role the service controllers check.
ONBOARDING_ONLY_ROLE = "General Repair Manager"
ONBOARDING_FILE = (
	APP_ROOT / "service" / "module_onboarding" / "service" / "service.json"
)


def _install_import_stubs():
	mod = sys.modules.get("frappe")
	if mod is not None and getattr(mod, "__file__", None):
		return
	if mod is None:
		mod = types.ModuleType("frappe")
		sys.modules["frappe"] = mod
	if not hasattr(mod, "db"):
		mod.db = types.SimpleNamespace(exists=lambda *args, **kwargs: False)
	if not hasattr(mod, "get_doc"):
		mod.get_doc = lambda data: None


_install_import_stubs()

from autods.service.setup import SERVICE_ROLE_NAMES, ensure_service_roles


def _named_roles():
	"""Map each `"role": "..."` value under the app to the files that name it."""
	found = {}
	for path in APP_ROOT.rglob("*.json"):
		text = path.read_text(encoding="utf-8")
		try:
			payload = json.loads(text)
		except json.JSONDecodeError:
			continue
		for role in _roles_in(payload):
			found.setdefault(role, set()).add(path)
	return found


def _roles_in(node):
	if isinstance(node, dict):
		role = node.get("role")
		if isinstance(role, str):
			yield role
		for value in node.values():
			yield from _roles_in(value)
	elif isinstance(node, list):
		for item in node:
			yield from _roles_in(item)


def _hook_list(name):
	tree = ast.parse(REPO_HOOKS.read_text(encoding="utf-8"))
	for node in tree.body:
		if isinstance(node, ast.Assign) and any(
			isinstance(target, ast.Name) and target.id == name for target in node.targets
		):
			return ast.literal_eval(node.value)
	raise AssertionError(f"{name} is missing from hooks.py")


class TestServiceRoleRecords(unittest.TestCase):
	def test_named_roles_outside_frappe_and_erpnext_are_the_service_pair(self):
		named = _named_roles()
		self.assertEqual(set(SERVICE_ROLE_NAMES), {"Service Manager", "Service User"})
		for role_name in SERVICE_ROLE_NAMES:
			self.assertIn(role_name, named)

		uncovered = {}
		for role, paths in named.items():
			if role in FRAMEWORK_ROLES or role in SERVICE_ROLE_NAMES:
				continue
			uncovered[role] = paths

		self.assertEqual(set(uncovered), {ONBOARDING_ONLY_ROLE})
		self.assertEqual(uncovered[ONBOARDING_ONLY_ROLE], {ONBOARDING_FILE})
		self.assertNotIn(ONBOARDING_ONLY_ROLE, SERVICE_ROLE_NAMES)

	def test_install_and_migrate_create_the_roles(self):
		self.assertIn("autods.service.setup.ensure_service_roles", _hook_list("after_install"))
		self.assertIn("autods.service.setup.ensure_service_roles", _hook_list("after_migrate"))
		self.assertNotIn("fixtures", _assigned_names())

	def test_missing_roles_are_inserted_as_role_records_only(self):
		inserted = []

		def exists(doctype, name):
			self.assertEqual(doctype, "Role")
			return False

		def get_doc(data):
			self.assertEqual(set(data), {"doctype", "role_name"})
			self.assertEqual(data["doctype"], "Role")
			self.assertIn(data["role_name"], SERVICE_ROLE_NAMES)
			doc = MagicMock()

			def insert(*args, **kwargs):
				self.assertEqual(args, ())
				self.assertEqual(kwargs, {})
				inserted.append(data["role_name"])

			doc.insert = insert
			return doc

		self._run(exists, get_doc)
		self.assertEqual(inserted, list(SERVICE_ROLE_NAMES))

	def test_existing_roles_are_left_unchanged(self):
		inserted = []

		def exists(doctype, name):
			return name == "Service Manager"

		def get_doc(data):
			self.assertEqual(data["role_name"], "Service User")
			doc = MagicMock()

			def insert(*args, **kwargs):
				inserted.append(data["role_name"])

			doc.insert = insert
			return doc

		self._run(exists, get_doc)
		self.assertEqual(inserted, ["Service User"])

	def _run(self, exists, get_doc):
		import frappe

		previous_exists = frappe.db.exists
		previous_get_doc = frappe.get_doc
		frappe.db.exists = exists
		frappe.get_doc = get_doc
		try:
			ensure_service_roles()
		finally:
			frappe.db.exists = previous_exists
			frappe.get_doc = previous_get_doc


def _assigned_names():
	tree = ast.parse(REPO_HOOKS.read_text(encoding="utf-8"))
	names = set()
	for node in tree.body:
		if isinstance(node, ast.Assign):
			for target in node.targets:
				if isinstance(target, ast.Name):
					names.add(target.id)
	return names
