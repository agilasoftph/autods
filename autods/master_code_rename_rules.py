# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Choose which master rows can be renamed to a code they already store.

This module does not import Frappe. It does not invent a code. A blank value
stays out of the plan. A repeated code stays out of the plan. The name length
matches Frappe's default varchar name.
"""

NAME_LENGTH = 140


def stored_code(value):
	"""Return the code as stored, or None when it is blank."""
	if value is None:
		return None
	text = str(value)
	if text.strip() == "":
		return None
	return text


def _identity(value):
	return value.strip().casefold()


def rename_plan(rows):
	"""Return ``(current_name, code)`` pairs that are safe to rename, in order.

	``rows`` is a sequence of mappings with ``name`` and ``code``. A row is
	included only when its code is filled, that code is unique among the rows
	(ignoring case and surrounding space), the code fits in a document name,
	and the current name is different. When one row's code is another row's
	current name, the row that is moving off that name goes first. A cycle, or
	a code already used as the name of a row that is staying, is left as it is.
	"""
	parsed = []
	for row in rows:
		name = row.get("name")
		if name is None:
			continue
		name = str(name)
		parsed.append((name, stored_code(row.get("code"))))

	counts = {}
	for _name, code in parsed:
		if code is None:
			continue
		key = _identity(code)
		counts[key] = counts.get(key, 0) + 1

	remaining = {}
	for name, code in parsed:
		if code is None or name == code:
			continue
		if len(code) > NAME_LENGTH:
			continue
		if counts[_identity(code)] != 1:
			continue
		remaining[name] = code

	occupied = {_identity(name) for name, _code in parsed}
	planned = []
	while remaining:
		ready = sorted(
			old
			for old, new in remaining.items()
			if _identity(new) == _identity(old) or _identity(new) not in occupied
		)
		if not ready:
			break
		for old in ready:
			new = remaining.pop(old)
			planned.append((old, new))
			occupied.discard(_identity(old))
			occupied.add(_identity(new))
	return planned
