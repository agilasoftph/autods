# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Sales Quote history follows ADR-151.

This file reads the controller source and imports
``vehicle_sales_quote_history_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.vehicle_sales_quote_history_rules import (
	CANCELLED,
	DRAFT,
	SUBMITTED,
	QuoteHistoryError,
	check_quote_delete,
	is_orphan_timeline_row,
	quote_series_to_keep,
	series_current_after_delete,
)

REPO = Path(__file__).resolve().parents[2]
QUOTE_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_sales_quote" / "vehicle_sales_quote.py"
QUOTE_JS = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_sales_quote" / "vehicle_sales_quote.js"
QUOTE_JSON = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_sales_quote" / "vehicle_sales_quote.json"
RULES_PY = REPO / "autods" / "vehicle_sales" / "vehicle_sales_quote_history_rules.py"
PATCH_PY = REPO / "autods" / "patches" / "post_model_sync" / "clear_orphaned_vehicle_sales_quote_history.py"
PATCHES_TXT = REPO / "autods" / "patches.txt"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = rest.find("\n\n@")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestVehicleSalesQuoteHistoryRules(unittest.TestCase):
	def test_draft_may_be_deleted(self):
		self.assertIsNone(check_quote_delete("VSQ-2026-00012", DRAFT))
		self.assertIsNone(check_quote_delete("VSQ-2026-00012", 0))

	def test_submitted_quote_stays(self):
		with self.assertRaises(QuoteHistoryError) as raised:
			check_quote_delete("VSQ-2026-00012", SUBMITTED)
		self.assertEqual(
			str(raised.exception),
			"Vehicle Sales Quote VSQ-2026-00012 is submitted and cannot be deleted. Cancel it and keep the record.",
		)

	def test_cancelled_quote_stays(self):
		with self.assertRaises(QuoteHistoryError) as raised:
			check_quote_delete("VSQ-2026-00012", CANCELLED)
		self.assertEqual(
			str(raised.exception),
			"Vehicle Sales Quote VSQ-2026-00012 is cancelled and cannot be deleted. Keep the record.",
		)

	def test_plain_series_number_is_kept(self):
		self.assertEqual(quote_series_to_keep("VSQ-2026-00012"), ("VSQ-2026-", 12))
		self.assertIsNone(quote_series_to_keep("VSQ-2026-00012-1"))
		self.assertIsNone(quote_series_to_keep("Chad Autocars"))

	def test_deleted_last_number_is_not_reused(self):
		self.assertEqual(series_current_after_delete(11, 12), 12)
		self.assertEqual(series_current_after_delete(12, 12), 12)
		self.assertEqual(series_current_after_delete(15, 12), 15)

	def test_orphan_row_is_only_a_missing_quote(self):
		self.assertTrue(is_orphan_timeline_row("VSQ-2026-00005", ["VSQ-2026-00006"]))
		self.assertFalse(is_orphan_timeline_row("VSQ-2026-00006", ["VSQ-2026-00006"]))
		self.assertFalse(is_orphan_timeline_row("", ["VSQ-2026-00006"]))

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


class TestVehicleSalesQuoteHistoryController(unittest.TestCase):
	def test_trash_clears_history_and_keeps_the_number(self):
		source = QUOTE_PY.read_text(encoding="utf-8")
		trash = _method(source, "on_trash")
		self.assertIn("check_quote_delete", trash)
		self.assertNotIn("_clear_quote_history", trash)
		after = _method(source, "after_delete")
		self.assertIn("_clear_quote_history", after)
		self.assertIn("quote_series_to_keep", after)
		self.assertIn("series_current_after_delete", after)
		clear = _method(source, "_clear_quote_history")
		self.assertIn("TIMELINE_LINKS", clear)
		self.assertIn("frappe.db.delete", clear)
		self.assertNotIn("vehicle_sales_quote_history_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_quote_still_tracks_changes_on_the_vsq_series(self):
		data = QUOTE_JSON.read_text(encoding="utf-8")
		self.assertIn('"track_changes": 1', data)
		self.assertIn("VSQ-.YYYY.-", data)
		js = QUOTE_JS.read_text(encoding="utf-8")
		self.assertIn("This cancelled quote stays. It is not deleted.", js)

	def test_patch_only_drops_history_for_missing_quotes(self):
		self.assertIn(
			"autods.patches.post_model_sync.clear_orphaned_vehicle_sales_quote_history",
			PATCHES_TXT.read_text(encoding="utf-8"),
		)
		source = PATCH_PY.read_text(encoding="utf-8")
		self.assertIn("NOT IN (SELECT `name` FROM `tabVehicle Sales Quote`)", source)
		self.assertIn("TIMELINE_LINKS", source)
		self.assertNotIn("DELETE FROM `tabVehicle Sales Quote`", source)

	def test_adr_151_follows_the_appointment_repair_order_unit_record(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-150"), text.index("## ADR-151"))
			self.assertIn("## ADR-151 — Vehicle Sales Quote leftover history", text)
			self.assertIn("cancelled Vehicle Sales Quote now stays", text)
			self.assertIn("does not reuse", text)


if __name__ == "__main__":
	unittest.main()
