# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Unit desk layout files. These checks do not need a site."""

import ast
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
HOOKS = APP / "hooks.py"
FORM_JS = APP / "public" / "js" / "vehicle_unit_form.js"
FORM_CSS = APP / "public" / "css" / "vehicle_unit_form.css"
PLACEHOLDER = APP / "public" / "images" / "vehicle-photo-placeholder.jpg"
UNIT_JS = APP / "vehicle_sales" / "doctype" / "vehicle_unit" / "vehicle_unit.js"
UNIT_JSON = APP / "vehicle_sales" / "doctype" / "vehicle_unit" / "vehicle_unit.json"


class TestVehicleUnitForm(unittest.TestCase):
	def test_hooks_load_the_vehicle_unit_form_assets(self):
		hooks = HOOKS.read_text()
		self.assertIn('app_include_css = "/assets/autods/css/vehicle_unit_form.css"', hooks)
		self.assertIn('"Vehicle Unit": "public/js/vehicle_unit_form.js"', hooks)
		self.assertTrue(FORM_JS.is_file())
		self.assertTrue(FORM_CSS.is_file())

	def test_gallery_reads_attachments_and_keeps_existing_fields(self):
		script = FORM_JS.read_text()
		self.assertIn("get_docinfo", script)
		self.assertIn("attachments", script)
		self.assertIn("Add Photo", script)
		self.assertIn("FileUploader", script)
		self.assertIn("No vehicle photo uploaded", script)
		self.assertIn("/assets/autods/images/vehicle-photo-placeholder.jpg", script)
		self.assertNotIn("No photos yet", script)
		self.assertTrue(PLACEHOLDER.is_file())
		self.assertIn("Vehicle Information", script)
		self.assertIn("autods-vu-lightbox", script)
		self.assertIn("__details", script)

		unit_js = UNIT_JS.read_text()
		self.assertIn("apply_vehicle_unit_ownership", unit_js)
		self.assertIn("Compatible Parts", unit_js)

		meta = UNIT_JSON.read_text()
		for fieldname in (
			"plate_no",
			"status",
			"make",
			"model",
			"variant",
			"chassis_number",
			"engine_number",
			"ownership",
			"company",
		):
			self.assertIn(f'"fieldname": "{fieldname}"', meta)

	def test_css_scopes_the_layout_to_the_vehicle_unit_form(self):
		css = FORM_CSS.read_text()
		self.assertIn(".autods-vu-shell", css)
		self.assertIn(".autods-vu-gallery", css)
		self.assertIn(".autods-vu-placeholder", css)
		self.assertIn(".autods-vu-placeholder img", css)
		self.assertIn(".autods-vu-lightbox", css)
		self.assertIn(".autods-vu-form .autods-vu-footer", css)

	def test_hooks_file_still_parses(self):
		ast.parse(HOOKS.read_text())
