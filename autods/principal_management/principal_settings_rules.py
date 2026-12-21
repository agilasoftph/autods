# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal Settings brand rules.

This module does not import Frappe. The desk icon name is the brand. A blank
brand keeps the shipped name Principal Management.
"""

DEFAULT_DESK_ICON_NAME = "Principal Management"


class PrincipalSettingsError(Exception):
	"""Principal Settings cannot be saved as given."""


def desk_icon_name(brand):
	"""Return the desk icon name for ``brand``. Blank keeps Principal Management."""
	text = " ".join(str(brand or "").split())
	return text or DEFAULT_DESK_ICON_NAME


def evaluate_brand(brand, taken_labels=()):
	"""Return the desk icon name. Raise when that name is already another icon."""
	name = desk_icon_name(brand)
	taken = {" ".join(str(label or "").split()) for label in taken_labels}
	taken.discard("")
	taken.discard(DEFAULT_DESK_ICON_NAME)
	if name in taken:
		raise PrincipalSettingsError("Brand is already the name of another desk icon.")
	return name
