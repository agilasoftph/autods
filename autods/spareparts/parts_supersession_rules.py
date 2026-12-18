# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Parts Supersession chain rules for ADR-094.

This module does not import Frappe. The DocType controller loads the other
active one-way direct replacements and passes them in. The check does not
read stock, a price, or a ledger.
"""

from collections import deque
from typing import NamedTuple

DIRECT_REPLACEMENT = "Direct Replacement"
ACTIVE = "Active"
INACTIVE = "Inactive"

ENDPOINTS_REQUIRED = "Original Part and Superseded Part are both required."
SELF_REFERENCE = "Original Part and Superseded Part must be different items. A part cannot replace itself."


class PartsSupersessionError(Exception):
	"""A Parts Supersession cannot be saved as given."""


class PartsSupersessionDecision(NamedTuple):
	original_part: str
	superseded_part: str
	directed_chain: bool


def directed_replacement_filters(name=None):
	"""Rows that form the directed replacement chain."""
	filters = [
		["status", "=", ACTIVE],
		["supersession_type", "=", DIRECT_REPLACEMENT],
		["is_two_way", "!=", 1],
	]
	current = _text(name)
	if current:
		filters.append(["name", "!=", current])
	return filters


def evaluate_parts_supersession(
	*,
	original_part,
	superseded_part,
	supersession_type,
	is_two_way,
	status,
	name,
	directed_edges,
):
	"""Accept a supersession, or raise when the two parts cannot be saved."""
	original = _text(original_part)
	replacement = _text(superseded_part)
	if not original or not replacement:
		raise PartsSupersessionError(ENDPOINTS_REQUIRED)
	if original == replacement:
		raise PartsSupersessionError(SELF_REFERENCE)
	directed = _uses_directed_chain(supersession_type, is_two_way, status)
	if directed:
		path = _cycle_path(original, replacement, _adjacency(directed_edges, name))
		if path:
			raise PartsSupersessionError(_cycle_message(path))
	return PartsSupersessionDecision(original, replacement, directed)


def _uses_directed_chain(supersession_type, is_two_way, status):
	return (
		_text(status) != INACTIVE
		and not _is_two_way(is_two_way)
		and _text(supersession_type) == DIRECT_REPLACEMENT
	)


def _is_two_way(value):
	if isinstance(value, str):
		return value.strip() == "1"
	return value == 1 or value is True


def _adjacency(edges, name):
	current = _text(name)
	graph = {}
	for edge in edges or ():
		edge_name, original, superseded = _read_edge(edge)
		if current and _text(edge_name) == current:
			continue
		original = _text(original)
		superseded = _text(superseded)
		if not original or not superseded or original == superseded:
			continue
		graph.setdefault(original, []).append(superseded)
	return graph


def _read_edge(edge):
	if isinstance(edge, tuple | list):
		if len(edge) != 3:
			return "", "", ""
		return edge[0], edge[1], edge[2]
	return (
		_lookup(edge, "name"),
		_lookup(edge, "original_part", "original"),
		_lookup(edge, "superseded_part", "superseded"),
	)


def _lookup(edge, *keys):
	for key in keys:
		if isinstance(edge, dict):
			if key in edge:
				return edge[key]
		elif hasattr(edge, key):
			return getattr(edge, key)
	return ""


def _cycle_path(origin, replacement, graph):
	graph.setdefault(origin, []).append(replacement)
	came_from = {replacement: origin}
	seen = {replacement}
	queue = deque([replacement])
	while queue:
		node = queue.popleft()
		for nxt in graph.get(node, ()):
			if nxt == origin:
				came_from[origin] = node
				return _format_cycle(origin, came_from)
			if nxt in seen:
				continue
			seen.add(nxt)
			came_from[nxt] = node
			queue.append(nxt)
	return None


def _format_cycle(origin, came_from):
	path = [origin]
	node = origin
	seen = set()
	while node not in seen:
		seen.add(node)
		node = came_from[node]
		path.append(node)
		if node == origin:
			break
	else:
		return f"{origin} → {came_from.get(origin, origin)} → {origin}"
	path.reverse()
	return " → ".join(path)


def _cycle_message(path):
	return (
		f"This direct replacement closes a cycle ({path}). "
		"Choose a Superseded Part that does not lead back to the Original Part, "
		"or mark Is Two-Way when the parts are alternatives."
	)


def _text(value):
	if value is None or isinstance(value, bool):
		return ""
	return str(value).strip()
