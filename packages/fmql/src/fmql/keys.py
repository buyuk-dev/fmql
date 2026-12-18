"""Folder keys: a frontmatter field that names the documents of one folder.

``fmql.keys`` in WORKSPACE.md maps a folder to a field, such as ``spec: id``.
That field is the key of each document directly in the folder (not in its
subfolders), so a link can name a document by its key, like a primary key in
SQL. Keys that read as the same whole number match: ``42``, ``'42'`` and
``'0042'`` name one document. The digits are compared as text, never read
into an ``int``, so digit text of any length works. An int Python will not
write out in decimal (over 4300 digits, as a long ``0x`` literal can give) is
no key.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import Any, Mapping, Optional

from fmql.packet import Packet
from fmql.types import PacketId

KeyIndex = dict[tuple[str, str], list[PacketId]]

_WHOLE_NUMBER_RE = re.compile(r"[0-9]+")


def normalize_folder(folder: str) -> str:
    """A workspace-relative folder in the form :func:`folder_of` gives (``"."`` for the root)."""
    return PurePosixPath(folder.strip("/")).as_posix()


def folder_of(pid: PacketId) -> str:
    """The folder that holds a packet, as ``fmql.keys`` names it."""
    return PurePosixPath(pid).parent.as_posix()


def normalize_key(value: Any) -> Optional[str]:
    """The text a key is matched in: a whole number's digits without leading zeros.

    An int and text of ASCII digits give the digits of the whole number they
    read as (``42``, ``'42'`` and ``'0042'`` all give ``'42'``); other text
    gives itself, stripped. Returns ``None`` for a value that cannot be a key:
    ``None``, a bool, a list, a mapping, a float, a date, empty text, or an int
    of more digits than Python writes out in decimal. It never raises.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        try:
            value = str(value)
        except ValueError:  # over sys.get_int_max_str_digits()
            return None
    if not isinstance(value, str):
        return None
    text = value.strip()
    if _WHOLE_NUMBER_RE.fullmatch(text):
        return text.lstrip("0") or "0"
    return text or None


def build_key_index(packets: Mapping[PacketId, Packet], keys: Mapping[str, str]) -> KeyIndex:
    """Map each ``(folder, key)`` to the packets that hold it, ordered by path."""
    index: KeyIndex = {}
    for pid in sorted(packets):
        folder = folder_of(pid)
        field = keys.get(folder)
        if field is None:
            continue
        key = normalize_key(packets[pid].as_plain().get(field))
        if key is not None:
            index.setdefault((folder, key), []).append(pid)
    return index
