# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""AutoDS must leave the autods_principal import name to the Principal app.

Bench adds each app directory to sys.path from a .pth file. Python reads those
files in name order, so apps/autods is searched before apps/autods_principal.
A package named autods_principal in this repository is imported instead of the
Principal app, and install fails with No module named autods_principal.hooks.
This file does not import Frappe.
"""

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


class TestPrincipalPackage(unittest.TestCase):
	def test_repository_does_not_ship_the_principal_package(self):
		self.assertFalse(
			(REPO / "autods_principal").exists(),
			"Remove the autods_principal folder. It hides the AutoDS Principal app on a shared bench.",
		)
