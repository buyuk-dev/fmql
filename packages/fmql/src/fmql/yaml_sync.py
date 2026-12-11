"""Put new values into a round-trip YAML tree without losing its formatting.

A write that keeps formatting loads the source with the round-trip loader and
syncs the new values into that tree. Whatever did not change keeps its node,
so its comments, quoting and layout. List items are matched by value, so an
item that moved, or whose neighbours were inserted or removed, keeps its own
comment.
"""

from __future__ import annotations

from copy import copy, deepcopy
from typing import Any, Optional

from ruamel.yaml.comments import CommentedMap, CommentedSeq
from ruamel.yaml.error import CommentMark
from ruamel.yaml.scalarstring import ScalarString
from ruamel.yaml.tokens import CommentToken

from fmql.packet import same_value


def sync(node: Any, value: Any) -> Any:
    """Make round-trip ``node`` hold ``value``, keeping ``node`` (and its
    formatting) wherever the two already agree. Returns the node to keep."""
    if isinstance(node, CommentedMap) and isinstance(value, dict):
        return _sync_map(node, value)
    if isinstance(node, CommentedSeq) and isinstance(value, list):
        return _sync_seq(node, value)
    if same_value(node, value):
        return node
    if isinstance(node, ScalarString) and type(value) is str:
        return type(node)(value)  # a changed string keeps its quoting style
    return deepcopy(value)


def _sync_map(node: CommentedMap, values: dict) -> CommentedMap:
    for key in [k for k in node if k not in values]:
        del node[key]
    for key, value in values.items():
        if key not in node:
            node[key] = deepcopy(value)
        elif (synced := sync(node[key], value)) is not node[key]:
            node[key] = synced
    return node


def _sync_seq(node: CommentedSeq, values: list) -> CommentedSeq:
    old = list(node)
    sources = _match_items(old, values)
    items = [deepcopy(v) if i is None else sync(old[i], v) for i, v in zip(sources, values)]
    if sources == list(range(len(old))):  # same items in the same places
        for i, item in enumerate(items):
            if item is not old[i]:
                node[i] = item
        return node
    comments = _item_comments(node)
    node.ca.items.clear()
    del node[:]
    node.extend(items)
    _place_comments(node, sources, comments)
    return node


def _match_items(old: list, new: list) -> list[Optional[int]]:
    """For each new item, the index of the old item it continues, or None.

    An equal old item is taken first, so a moved item stays itself. A changed
    item continues the unmatched old item it replaces: one that sat after the
    same matched item.
    """
    sources: list[Optional[int]] = [None] * len(new)
    free = list(range(len(old)))
    for j, value in enumerate(new):
        for pos, i in enumerate(free):
            if same_value(old[i], value):
                sources[j] = free.pop(pos)
                break

    unmatched = set(free)
    replaceable: dict[int, list[int]] = {}  # matched old index -> unmatched old items after it
    prev = -1
    for i in range(len(old)):
        if i in unmatched:
            replaceable.setdefault(prev, []).append(i)
        else:
            prev = i
    prev = -1
    for j, i in enumerate(sources):
        if i is not None:
            prev = i
        elif replaceable.get(prev):
            sources[j] = replaceable[prev].pop(0)
    return sources


def _item_comments(node: CommentedSeq) -> list[tuple[Optional[list], str]]:
    """Each item's comment entry split in two: the comment on the item's own
    line, and the lines after it (blank lines, whole-line comments)."""
    comments = []
    for i in range(len(node)):
        entry = node.ca.items.get(i)
        token = entry[0] if entry else None
        if token is None:
            comments.append((entry, ""))
            continue
        line, newline, after = token.value.partition("\n")
        own = copy(token)
        own.value = line + newline
        comments.append(([own, *entry[1:]], after))
    return comments


def _place_comments(
    node: CommentedSeq, sources: list[Optional[int]], comments: list[tuple[Optional[list], str]]
) -> None:
    """Give each item its own comment back. Lines between two items go with
    the item below them; lines after the last item stay after the list."""
    above = {i + 1: after for i, (_, after) in enumerate(comments[:-1])}
    tail = comments[-1][1] if comments else ""
    for j, i in enumerate(sources):
        entry = comments[i][0] if i is not None else None
        if j + 1 < len(sources):
            after = above.get(sources[j + 1], "")
        else:
            after = tail
        if j == 0:  # lines above an item moved to the front cannot go above the list
            after = above.get(i, "") + after
        entry = _with_lines_after(entry, after)
        if entry is not None:
            node.ca.items[j] = entry


def _with_lines_after(entry: Optional[list], after: str) -> Optional[list]:
    token = entry[0] if entry else None
    own = token.value if token is not None else "\n"
    if after and not own.endswith("\n"):
        own += "\n"
    value = own + after
    if value == "\n":
        token = None
    elif token is None:
        token = CommentToken(value, CommentMark(0))
    else:
        token.value = value
    rest = entry[1:] if entry else [None, None, None]
    if token is None and not any(rest):
        return None
    return [token, *rest]
