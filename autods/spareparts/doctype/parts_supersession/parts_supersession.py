# Copyright (c) 2025, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Parts Supersession (ADR-094).

Original Part and Superseded Part are two different items. An active one-way
direct replacement must not close a cycle. Desk and the API both use this check.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.spareparts.parts_supersession_rules import (
	PartsSupersessionError,
	directed_replacement_filters,
	evaluate_parts_supersession,
)


class PartsSupersession(Document):
	def validate(self):
		try:
			evaluate_parts_supersession(
				original_part=self.original_part,
				superseded_part=self.superseded_part,
				supersession_type=self.supersession_type,
				is_two_way=self.is_two_way,
				status=self.status,
				name=self.name,
				directed_edges=self._directed_replacement_edges(),
			)
		except PartsSupersessionError as error:
			frappe.throw(_(str(error)))

	def _directed_replacement_edges(self):
		return frappe.get_all(
			"Parts Supersession",
			filters=directed_replacement_filters(self.name),
			fields=["name", "original_part", "superseded_part"],
			limit_page_length=0,
		)
