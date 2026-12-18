# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Parts Supersession follows ADR-094.

This file reads the DocType JSON, the controller, and the desk page. It
imports ``parts_supersession_rules``, which does not import Frappe.
"""

import json
import unittest
from pathlib import Path

from autods.spareparts.parts_supersession_rules import (
	ACTIVE,
	DIRECT_REPLACEMENT,
	ENDPOINTS_REQUIRED,
	INACTIVE,
	SELF_REFERENCE,
	PartsSupersessionError,
	directed_replacement_filters,
	evaluate_parts_supersession,
)

SPAREPARTS = Path(__file__).resolve().parent
APP = SPAREPARTS.parent
DOC_JSON = SPAREPARTS / "doctype" / "parts_supersession" / "parts_supersession.json"
DOC_PY = SPAREPARTS / "doctype" / "parts_supersession" / "parts_supersession.py"
DOC_JS = SPAREPARTS / "doctype" / "parts_supersession" / "parts_supersession.js"
RULES_PY = SPAREPARTS / "parts_supersession_rules.py"
PAGE = APP / "www" / "autods-docs" / "parts-supersession.md"
HOOKS_PY = APP / "hooks.py"
DECISION_LOGS = (
	APP.parent / "docs" / "autods" / "DECISION_LOG.md",
	APP.parent / "docs" / "project" / "DECISION_LOG.md",
)

CYCLE_HINT = (
	"Choose a Superseded Part that does not lead back to the Original Part, "
	"or mark Is Two-Way when the parts are alternatives."
)


def _meta():
	return json.loads(DOC_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _edge(name, original, superseded):
	return {"name": name, "original_part": original, "superseded_part": superseded}


def _save(**overrides):
	values = {
		"original_part": "FILTER-A",
		"superseded_part": "FILTER-B",
		"supersession_type": DIRECT_REPLACEMENT,
		"is_two_way": 0,
		"status": ACTIVE,
		"name": "PS-NEW",
		"directed_edges": (),
	}
	values.update(overrides)
	return evaluate_parts_supersession(**values)


class TestPartsSupersessionDocument(unittest.TestCase):
	def test_links_are_required_items(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Parts Supersession")
		self.assertEqual(meta["module"], "Spareparts")
		for fieldname in ("original_part", "superseded_part"):
			field = _field(meta, fieldname)
			self.assertEqual(field["fieldtype"], "Link")
			self.assertEqual(field["options"], "Item")
			self.assertEqual(field["reqd"], 1)
		self.assertEqual(
			_field(meta, "supersession_type")["options"],
			"Direct Replacement\nUpgrade\nDowngrade\nAlternative",
		)
		self.assertEqual(_field(meta, "status")["options"], "Active\nInactive")
		self.assertEqual(_field(meta, "is_two_way")["fieldtype"], "Check")

	def test_controller_uses_the_rules_and_reads_the_whole_chain(self):
		source = DOC_PY.read_text(encoding="utf-8")
		self.assertIn("def validate(self):", source)
		self.assertIn("evaluate_parts_supersession", source)
		self.assertIn("directed_replacement_filters(self.name)", source)
		self.assertIn("frappe.get_all(", source)
		self.assertIn('"Parts Supersession"', source)
		self.assertIn("limit_page_length=0", source)
		self.assertIn("frappe.throw(_(str(error)))", source)
		self.assertNotIn("frappe.get_list(", source)
		self.assertNotIn("import frappe", RULES_PY.read_text(encoding="utf-8"))
		for word in (
			"frappe.db.set_value",
			"GL Entry",
			"Stock Ledger Entry",
			"Journal Entry",
			".save(",
			"insert(",
		):
			self.assertNotIn(word, source)

	def test_desk_script_uses_the_same_messages(self):
		script = DOC_JS.read_text(encoding="utf-8")
		self.assertIn('frappe.ui.form.on("Parts Supersession"', script)
		self.assertIn(ENDPOINTS_REQUIRED, script)
		self.assertIn(SELF_REFERENCE, script)
		self.assertIn("frappe.throw(", script)

	def test_page_names_the_check(self):
		page = PAGE.read_text(encoding="utf-8")
		self.assertIn(ENDPOINTS_REQUIRED, page)
		self.assertIn(SELF_REFERENCE, page)
		self.assertIn("cannot close a cycle", page)
		self.assertIn("Two-Way", page)
		self.assertIn("Inactive", page)

	def test_adr_094_is_in_both_logs(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-093"), text.index("## ADR-094"))
			self.assertIn("## ADR-094 — Parts Supersession chain", text)

	def test_hooks_do_not_register_a_second_script(self):
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("Parts Supersession", hooks)
		self.assertNotIn("parts_supersession", hooks)


class TestPartsSupersessionRules(unittest.TestCase):
	def test_missing_endpoint_is_rejected(self):
		for original, replacement in (
			("", "FILTER-B"),
			("FILTER-A", ""),
			("  ", "FILTER-B"),
			("FILTER-A", None),
			(None, None),
		):
			with self.subTest(original=original, replacement=replacement):
				with self.assertRaises(PartsSupersessionError) as raised:
					_save(original_part=original, superseded_part=replacement)
				self.assertEqual(str(raised.exception), ENDPOINTS_REQUIRED)

	def test_same_item_is_rejected(self):
		for original, replacement, status, two_way, kind in (
			("FILTER-A", "FILTER-A", ACTIVE, 0, DIRECT_REPLACEMENT),
			(" FILTER-A ", "FILTER-A", ACTIVE, 0, DIRECT_REPLACEMENT),
			("FILTER-A", "FILTER-A", INACTIVE, 0, DIRECT_REPLACEMENT),
			("FILTER-A", "FILTER-A", ACTIVE, 1, DIRECT_REPLACEMENT),
			("FILTER-A", "FILTER-A", ACTIVE, 0, "Alternative"),
		):
			with self.subTest(status=status, two_way=two_way, kind=kind):
				with self.assertRaises(PartsSupersessionError) as raised:
					_save(
						original_part=original,
						superseded_part=replacement,
						status=status,
						is_two_way=two_way,
						supersession_type=kind,
					)
				self.assertEqual(str(raised.exception), SELF_REFERENCE)

	def test_distinct_parts_are_accepted(self):
		decision = _save()
		self.assertEqual(decision.original_part, "FILTER-A")
		self.assertEqual(decision.superseded_part, "FILTER-B")
		self.assertTrue(decision.directed_chain)

	def test_chain_that_ends_is_accepted(self):
		decision = _save(
			original_part="FILTER-B",
			superseded_part="FILTER-C",
			directed_edges=[_edge("PS-1", "FILTER-A", "FILTER-B")],
		)
		self.assertEqual(decision.superseded_part, "FILTER-C")
		self.assertTrue(decision.directed_chain)

	def test_stored_missing_endpoint_does_not_invent_a_cycle(self):
		decision = _save(
			directed_edges=[
				_edge("PS-1", "FILTER-B", ""),
				_edge("PS-2", "", "FILTER-A"),
				_edge("PS-3", "FILTER-A", "FILTER-A"),
			]
		)
		self.assertEqual(decision.original_part, "FILTER-A")

	def test_directed_cycle_is_rejected(self):
		with self.assertRaises(PartsSupersessionError) as raised:
			_save(
				original_part="FILTER-B",
				superseded_part="FILTER-A",
				directed_edges=[_edge("PS-1", "FILTER-A", "FILTER-B")],
			)
		self.assertEqual(
			str(raised.exception),
			"This direct replacement closes a cycle (FILTER-B → FILTER-A → FILTER-B). " + CYCLE_HINT,
		)

	def test_longer_directed_cycle_is_rejected(self):
		with self.assertRaises(PartsSupersessionError) as raised:
			_save(
				original_part="FILTER-C",
				superseded_part="FILTER-A",
				directed_edges=[
					_edge("PS-1", "FILTER-A", "FILTER-B"),
					_edge("PS-2", "FILTER-B", "FILTER-C"),
				],
			)
		self.assertEqual(
			str(raised.exception),
			"This direct replacement closes a cycle "
			"(FILTER-C → FILTER-A → FILTER-B → FILTER-C). " + CYCLE_HINT,
		)

	def test_tuple_edge_closes_the_same_cycle(self):
		with self.assertRaises(PartsSupersessionError) as raised:
			_save(directed_edges=[("PS-1", "FILTER-B", "FILTER-A")])
		self.assertIn("FILTER-A → FILTER-B → FILTER-A", str(raised.exception))

	def test_unrelated_cycle_does_not_reject_another_chain(self):
		decision = _save(
			original_part="FILTER-C",
			superseded_part="FILTER-D",
			directed_edges=[
				_edge("PS-1", "FILTER-A", "FILTER-B"),
				_edge("PS-2", "FILTER-B", "FILTER-A"),
			],
		)
		self.assertEqual(decision.superseded_part, "FILTER-D")

	def test_the_row_being_saved_is_not_its_own_reverse_edge(self):
		decision = _save(
			name="PS-1",
			directed_edges=[_edge("PS-1", "FILTER-B", "FILTER-A")],
		)
		self.assertTrue(decision.directed_chain)
		with self.assertRaises(PartsSupersessionError):
			_save(
				name="PS-1",
				directed_edges=[
					_edge("PS-1", "FILTER-B", "FILTER-A"),
					_edge("PS-2", "FILTER-B", "FILTER-A"),
				],
			)

	def test_two_way_alternative_is_accepted(self):
		for two_way in (1, "1", " 1 ", True):
			with self.subTest(two_way=two_way):
				decision = _save(
					is_two_way=two_way,
					directed_edges=[_edge("PS-1", "FILTER-B", "FILTER-A")],
				)
				self.assertFalse(decision.directed_chain)

	def test_alternative_upgrade_and_downgrade_are_accepted(self):
		for kind in ("Alternative", "Upgrade", "Downgrade"):
			with self.subTest(kind=kind):
				decision = _save(
					supersession_type=kind,
					is_two_way=0,
					directed_edges=[_edge("PS-1", "FILTER-B", "FILTER-A")],
				)
				self.assertFalse(decision.directed_chain)

	def test_inactive_reverse_is_not_a_cycle(self):
		decision = _save(
			status=INACTIVE,
			directed_edges=[_edge("PS-1", "FILTER-B", "FILTER-A")],
		)
		self.assertFalse(decision.directed_chain)
		decision = _save(status=" Inactive ")
		self.assertFalse(decision.directed_chain)

	def test_reactivating_a_cycle_is_rejected(self):
		with self.assertRaises(PartsSupersessionError) as raised:
			_save(
				status=ACTIVE,
				directed_edges=[_edge("PS-1", "FILTER-B", "FILTER-A")],
			)
		self.assertIn("FILTER-A → FILTER-B → FILTER-A", str(raised.exception))

	def test_one_way_values_stay_on_the_directed_chain(self):
		for two_way in (0, "0", None, False):
			with self.subTest(two_way=two_way):
				self.assertTrue(_save(is_two_way=two_way).directed_chain)
		for status in ("", None, "Active"):
			with self.subTest(status=status):
				self.assertTrue(_save(status=status).directed_chain)

	def test_filters_are_active_one_way_direct_replacements(self):
		self.assertEqual(
			directed_replacement_filters(None),
			[
				["status", "=", ACTIVE],
				["supersession_type", "=", DIRECT_REPLACEMENT],
				["is_two_way", "!=", 1],
			],
		)
		self.assertEqual(directed_replacement_filters("  "), directed_replacement_filters(None))
		self.assertIn(["name", "!=", "PS.00001"], directed_replacement_filters("PS.00001"))


if __name__ == "__main__":
	unittest.main()
