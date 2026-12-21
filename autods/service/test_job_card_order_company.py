# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Job Card follows ADR-112.

This file reads the Job Card controller source and imports
``job_card_order_company_rules``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.job_card_order_company_rules import (
	JobCardOrderCompanyError,
	check_job_card_order_company,
)

REPO = Path(__file__).resolve().parents[2]
JOB_CARD_PY = REPO / "autods" / "service" / "doctype" / "job_card" / "job_card.py"
RULES_PY = REPO / "autods" / "service" / "job_card_order_company_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _check(**overrides):
	values = {
		"order_name": "RO-1",
		"order_company": "Acme",
		"job_card_company": "Acme",
		"order_found": True,
	}
	values.update(overrides)
	return check_job_card_order_company(
		values["order_name"],
		values["order_company"],
		values["job_card_company"],
		values["order_found"],
	)


def _method(source, name):
	marker = f"def {name}("
	start = source.index(marker)
	rest = source[start + len(marker) :]
	nxt = rest.find("\n\tdef ")
	if nxt == -1:
		nxt = len(rest)
	return rest[:nxt]


class TestJobCardOrderCompanyRules(unittest.TestCase):
	def test_same_company_job_card_stays(self):
		self.assertIsNone(_check())
		self.assertIsNone(_check(order_company="  Acme  ", job_card_company=" Acme"))

	def test_job_card_without_an_order_stays(self):
		self.assertIsNone(_check(order_name="", order_found=False))
		self.assertIsNone(_check(order_name=None, order_company="Beta", order_found=False))

	def test_other_company_is_rejected(self):
		with self.assertRaises(JobCardOrderCompanyError) as raised:
			_check(order_company="Acme", job_card_company="Beta")
		self.assertEqual(
			str(raised.exception),
			"Repair Order RO-1 belongs to Acme and cannot be used on a Job Card for Beta.",
		)

	def test_blank_company_is_not_filled(self):
		self.assertIsNone(_check(order_company="", job_card_company="Acme"))
		self.assertIsNone(_check(order_company="Acme", job_card_company=""))
		self.assertIsNone(_check(order_company=None, job_card_company=None))

	def test_missing_order_is_reported(self):
		with self.assertRaises(JobCardOrderCompanyError) as raised:
			_check(order_found=False)
		self.assertEqual(str(raised.exception), "Repair Order RO-1 was not found.")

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
		for banned in ("set_value", "get_user_default", "current_cost", "insert("):
			self.assertNotIn(banned, source)


class TestJobCardOrderCompanyController(unittest.TestCase):
	def test_check_runs_before_submit_completes(self):
		source = JOB_CARD_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertIn("_check_job_card_order_company", validate)
		submit = _method(source, "before_submit")
		self.assertIn("_check_job_card_order_company", submit)
		guard = submit.index("_check_job_card_order_company")
		self.assertLess(guard, submit.index("mark_completed_for_close"))
		check = _method(source, "_check_job_card_order_company")
		for banned in ("set_value", "get_user_default", "self.company =", "self.repair_order ="):
			self.assertNotIn(banned, check)
		self.assertNotIn("job_card_order_company_rules", HOOKS_PY.read_text(encoding="utf-8"))

	def test_adr_112_follows_the_invoice_delivery_order_check(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-111"), text.index("## ADR-112"))
			self.assertIn("## ADR-112 — Job Card Repair Order company", text)
			self.assertIn("cannot be used on a Job Card for", text)
			self.assertIn("blank company is not filled", text)
			self.assertNotIn("## ADR-110 — Job Card Repair Order company", text)


if __name__ == "__main__":
	unittest.main()
