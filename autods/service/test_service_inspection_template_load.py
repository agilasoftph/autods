# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Inspection template load follows ADR-172.

This file reads the Service Inspection controller and form script, and it
imports ``service_inspection_template_load``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.service_inspection_template_load import (
	ServiceInspectionTemplateLoadError,
	check_template_load,
)

REPO = Path(__file__).resolve().parents[2]
RULES_PY = REPO / "autods" / "service" / "service_inspection_template_load.py"
SI_PY = REPO / "autods" / "service" / "doctype" / "service_inspection" / "service_inspection.py"
SI_JS = REPO / "autods" / "service" / "doctype" / "service_inspection" / "service_inspection.js"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"is_new": False,
		"status": "Draft",
		"existing_item_count": 0,
		"template_name": "10-Point Safety Check",
	}
	values.update(overrides)
	return check_template_load(
		values["is_new"],
		values["status"],
		values["existing_item_count"],
		values["template_name"],
	)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestServiceInspectionTemplateLoadRules(unittest.TestCase):
	def test_saved_empty_draft_can_load(self):
		self.assertEqual(_check(), "10-Point Safety Check")
		self.assertEqual(_check(template_name="  10-Point Safety Check  "), "10-Point Safety Check")
		self.assertEqual(_check(status="Pending"), "10-Point Safety Check")
		self.assertEqual(_check(status="In Progress"), "10-Point Safety Check")

	def test_blank_template_is_required(self):
		for template_name in ("", "   ", None):
			with self.assertRaises(ServiceInspectionTemplateLoadError) as raised:
				_check(template_name=template_name)
			self.assertEqual(str(raised.exception), "Template name is required")

	def test_unsaved_inspection_must_be_saved_first(self):
		with self.assertRaises(ServiceInspectionTemplateLoadError) as raised:
			_check(is_new=True)
		self.assertEqual(str(raised.exception), "Save the inspection before loading a template.")

	def test_final_inspection_is_protected(self):
		for status in ("Completed", "Rejected"):
			with self.assertRaises(ServiceInspectionTemplateLoadError) as raised:
				_check(status=status)
			self.assertEqual(
				str(raised.exception),
				"A Completed or Rejected inspection cannot load a template.",
			)

	def test_existing_items_are_kept(self):
		with self.assertRaises(ServiceInspectionTemplateLoadError) as raised:
			_check(existing_item_count=10)
		self.assertEqual(
			str(raised.exception),
			"This inspection already has items. Existing results are kept.",
		)

	def test_rules_module_does_not_import_frappe(self):
		source = RULES_PY.read_text(encoding="utf-8")
		tree = ast.parse(source)
		for node in ast.walk(tree):
			if isinstance(node, ast.Import):
				names = [alias.name.split(".")[0] for alias in node.names]
			elif isinstance(node, ast.ImportFrom):
				names = [(node.module or "").split(".")[0]]
			else:
				continue
			self.assertNotIn("frappe", names)


class TestServiceInspectionTemplateLoadController(unittest.TestCase):
	def test_controller_saves_loaded_rows_with_write_permission(self):
		source = SI_PY.read_text(encoding="utf-8")
		method = _method(source, "load_from_template")
		self.assertIn("check_permission(\"write\")", method)
		self.assertIn("check_template_load", method)
		self.assertIn("self.save()", method)
		self.assertIn('"result": "Pending"', method)
		self.assertIn('self.overall_result = "Pending"', method)
		self.assertIn("Service Inspection Template", method)

	def test_form_calls_the_document_method(self):
		source = SI_JS.read_text(encoding="utf-8")
		self.assertIn("doc: frm.doc", source)
		self.assertIn("method: 'load_from_template'", source)
		self.assertIn("frm.is_new()", source)
		self.assertIn("frm.reload_doc()", source)

	def test_decision_logs_record_adr_172(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("ADR-172", text)
			self.assertIn("Load from Template", text)
