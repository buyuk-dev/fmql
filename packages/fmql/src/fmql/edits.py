from __future__ import annotations

import os
from copy import deepcopy
from dataclasses import dataclass, field
from difflib import unified_diff
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Iterable, Literal, Optional

from ruamel.yaml.comments import CommentedMap, CommentedSeq

from fmql.errors import EditError
from fmql.types import PacketId

if TYPE_CHECKING:
    from fmql.workspace import Workspace

OpKind = Literal["set", "remove", "rename", "append", "toggle", "error"]


@dataclass(frozen=True)
class EditOp:
    packet_id: PacketId
    kind: OpKind
    args: dict[str, Any]


@dataclass
class FileChange:
    packet_id: PacketId
    abspath: Path
    before: str
    after: str
    error: Optional[str] = None


@dataclass
class ApplyReport:
    written: list[PacketId] = field(default_factory=list)
    skipped: list[PacketId] = field(default_factory=list)
    errors: list[tuple[PacketId, str]] = field(default_factory=list)
    aborted: bool = False


def _type_name(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "str"
    if isinstance(value, (list, CommentedSeq)):
        return "list"
    if isinstance(value, (dict, CommentedMap)):
        return "map"
    return type(value).__name__


def _apply_op(fm: dict[str, Any], op: EditOp) -> Optional[str]:
    kind = op.kind
    if kind == "error":
        return op.args["message"]
    # An op's values are copied in: a later op changes a list in place, and that
    # must change neither the op (applied again by every compile) nor another file.
    if kind == "set":
        assignments: dict[str, Any] = op.args["assignments"]
        for field_name, value in assignments.items():
            fm[field_name] = deepcopy(value)
        return None

    if kind == "remove":
        fields: list[str] = op.args["fields"]
        for field_name in fields:
            if field_name in fm:
                del fm[field_name]
        return None

    if kind == "rename":
        mapping: dict[str, str] = op.args["mapping"]
        for old, new in mapping.items():
            if old == new:
                continue
            if old not in fm:
                continue
            if new in fm:
                return f"rename target already exists: {new}"
            _rename_key(fm, old, new)
        return None

    if kind == "append":
        assignments = op.args["assignments"]
        for field_name, value in assignments.items():
            if field_name not in fm:
                fm[field_name] = [deepcopy(value)]
                continue
            current = fm[field_name]
            if isinstance(current, (list, CommentedSeq)):
                current.append(deepcopy(value))
            else:
                return (
                    f"cannot append to non-list field {field_name!r} "
                    f"(type: {_type_name(current)})"
                )
        return None

    if kind == "toggle":
        fields = op.args["fields"]
        for field_name in fields:
            if field_name not in fm:
                return f"cannot toggle absent field: {field_name!r}"
            current = fm[field_name]
            if not isinstance(current, bool):
                return (
                    f"cannot toggle non-bool field {field_name!r} " f"(type: {_type_name(current)})"
                )
            fm[field_name] = not current
        return None

    raise ValueError(f"unknown op kind: {kind}")


def _rename_key(fm: dict[str, Any], old: str, new: str) -> None:
    """Rename in place, keeping the key's position (and, in a round-trip map,
    its comment)."""
    if isinstance(fm, CommentedMap):
        index = list(fm).index(old)
        value = fm[old]
        ca_entry = fm.ca.items.pop(old, None)
        fm.insert(index, new, value)
        if ca_entry is not None:
            fm.ca.items[new] = ca_entry
        del fm[old]
        return
    items = [(new if key == old else key, value) for key, value in fm.items()]
    fm.clear()
    fm.update(items)


def _apply_ops_to_map(fm: dict[str, Any], ops: list[EditOp]) -> Optional[str]:
    """Apply ops in order. Returns the first error message, or None on success.

    On error, does NOT continue — caller decides per-file all-or-nothing.
    """
    for op in ops:
        err = _apply_op(fm, op)
        if err is not None:
            return err
    return None


@dataclass
class EditPlan:
    """Edits to apply to workspace files.

    Every method that renders or writes the edited files takes ``fast``.
    ``fast=False`` (default) writes with the round-trip writer: a file read
    without ``fast`` keeps its comments, quoting, flow-style lists and key
    order, and one read with ``fast=True`` is written as plain YAML.
    ``fast=True`` writes the frontmatter on the fast path instead: much
    quicker, same values, no formatting kept, and files whose values do not
    change are left untouched.
    """

    workspace: "Workspace"
    ops: list[EditOp] = field(default_factory=list)
    _compiled: dict[bool, list[FileChange]] = field(default_factory=dict, init=False, repr=False)

    def compile(self, *, fast: bool = False) -> list[FileChange]:
        if fast in self._compiled:
            return self._compiled[fast]

        from fmql.packet import same_value
        from fmql.parser import serialize_packet

        by_pid = self._ops_by_pid()
        order = list(by_pid)

        changes: list[FileChange] = []
        for pid in order:
            packet = self.workspace.packets.get(pid)
            if packet is None:
                raise EditError(f"packet not in workspace: {pid}")
            with open(packet.abspath, "r", encoding="utf-8", newline="") as f:
                before = f.read()
            pkt_ops = by_pid[pid]
            fm_copy = deepcopy(packet.frontmatter)
            err = _apply_ops_to_map(fm_copy, pkt_ops)
            if err is not None:
                changes.append(
                    FileChange(
                        packet_id=pid,
                        abspath=packet.abspath,
                        before=before,
                        after=before,
                        error=err,
                    )
                )
                continue
            if fast and same_value(fm_copy, packet.frontmatter):
                after = before
            else:
                after = serialize_packet(packet, frontmatter=fm_copy, fast=fast)
            changes.append(
                FileChange(
                    packet_id=pid,
                    abspath=packet.abspath,
                    before=before,
                    after=after,
                )
            )

        self._compiled[fast] = changes
        return changes

    def _ops_by_pid(self) -> dict[PacketId, list[EditOp]]:
        by_pid: dict[PacketId, list[EditOp]] = {}
        for op in self.ops:
            by_pid.setdefault(op.packet_id, []).append(op)
        return by_pid

    def edited_frontmatter(self) -> dict[PacketId, dict[str, Any]]:
        """Frontmatter, as plain values, each edited packet will have after the write.

        Nothing is written. A packet whose edits error is left out: it is not written.
        """
        from fmql.packet import _to_plain

        edited: dict[PacketId, dict[str, Any]] = {}
        for pid, ops in self._ops_by_pid().items():
            packet = self.workspace.packets.get(pid)
            if packet is None:
                raise EditError(f"packet not in workspace: {pid}")
            frontmatter = deepcopy(packet.frontmatter)
            if _apply_ops_to_map(frontmatter, ops) is None:
                edited[pid] = _to_plain(frontmatter)
        return edited

    def preview(self, *, fast: bool = False) -> str:
        return self.preview_errors(fast=fast) + self.preview_diff(fast=fast)

    def preview_diff(self, *, fast: bool = False) -> str:
        parts: list[str] = []
        for c in self.compile(fast=fast):
            if c.error is not None:
                continue
            if c.before == c.after:
                continue
            diff = unified_diff(
                c.before.splitlines(keepends=True),
                c.after.splitlines(keepends=True),
                fromfile=f"a/{c.packet_id}",
                tofile=f"b/{c.packet_id}",
                n=3,
            )
            parts.extend(diff)
        return "".join(parts)

    def preview_errors(self, *, fast: bool = False) -> str:
        parts: list[str] = []
        for c in self.compile(fast=fast):
            if c.error is not None:
                parts.append(f"!! {c.packet_id}: {c.error}\n")
        return "".join(parts)

    def dry_run(self, *, fast: bool = False) -> str:
        return self.preview(fast=fast)

    def summary(self, *, fast: bool = False) -> str:
        changes = self.compile(fast=fast)
        changed = sum(1 for c in changes if c.error is None and c.before != c.after)
        noop = sum(1 for c in changes if c.error is None and c.before == c.after)
        errored = sum(1 for c in changes if c.error is not None)
        return f"{changed} changed, {errored} skipped (error), {noop} no-op"

    def has_changes(self, *, fast: bool = False) -> bool:
        return any(c.error is None and c.before != c.after for c in self.compile(fast=fast))

    def apply(
        self,
        *,
        confirm: bool = True,
        confirm_fn: Optional[Callable[[str], bool]] = None,
        preview_out: Optional[Callable[[str], None]] = None,
        fast: bool = False,
    ) -> ApplyReport:
        from fmql.parser import parse_file

        changes = self.compile(fast=fast)
        report = ApplyReport()

        if confirm and self.has_changes(fast=fast):
            if preview_out is not None:
                preview_out(self.preview(fast=fast))
            if confirm_fn is None:
                from fmql.cli._run import confirm_prompt

                ok = confirm_prompt()
            else:
                ok = confirm_fn("Apply these changes? [y/N] ")
            if not ok:
                report.aborted = True
                return report

        for c in changes:
            if c.error is not None:
                report.errors.append((c.packet_id, c.error))
                continue
            if c.before == c.after:
                report.skipped.append(c.packet_id)
                continue
            tmp = c.abspath.with_suffix(c.abspath.suffix + ".tmp")
            tmp.write_text(c.after, encoding="utf-8", newline="")
            os.replace(tmp, c.abspath)
            self.workspace.packets[c.packet_id] = parse_file(
                c.abspath, pid=c.packet_id, fast=self.workspace.fast, strict=self.workspace.strict
            )
            report.written.append(c.packet_id)

        return report


def _coerce_targets(ws: "Workspace", targets: Iterable[PacketId | str]) -> list[PacketId]:
    result: list[PacketId] = []
    for t in targets:
        if t not in ws.packets:
            raise EditError(f"packet not in workspace: {t}")
        result.append(t)
    return result


def plan_set(ws: "Workspace", targets: Iterable[PacketId], /, **assignments: Any) -> EditPlan:
    if not assignments:
        raise EditError("set requires at least one field=value assignment")
    pids = _coerce_targets(ws, targets)
    ops = [
        EditOp(packet_id=pid, kind="set", args={"assignments": dict(assignments)}) for pid in pids
    ]
    return EditPlan(workspace=ws, ops=ops)


def plan_remove(ws: "Workspace", targets: Iterable[PacketId], *fields: str) -> EditPlan:
    if not fields:
        raise EditError("remove requires at least one field name")
    pids = _coerce_targets(ws, targets)
    ops = [EditOp(packet_id=pid, kind="remove", args={"fields": list(fields)}) for pid in pids]
    return EditPlan(workspace=ws, ops=ops)


def plan_rename(ws: "Workspace", targets: Iterable[PacketId], /, **mapping: str) -> EditPlan:
    if not mapping:
        raise EditError("rename requires at least one old=new mapping")
    pids = _coerce_targets(ws, targets)
    ops = [EditOp(packet_id=pid, kind="rename", args={"mapping": dict(mapping)}) for pid in pids]
    return EditPlan(workspace=ws, ops=ops)


def plan_append(ws: "Workspace", targets: Iterable[PacketId], /, **assignments: Any) -> EditPlan:
    if not assignments:
        raise EditError("append requires at least one field=value assignment")
    pids = _coerce_targets(ws, targets)
    ops = [
        EditOp(packet_id=pid, kind="append", args={"assignments": dict(assignments)})
        for pid in pids
    ]
    return EditPlan(workspace=ws, ops=ops)


def plan_toggle(ws: "Workspace", targets: Iterable[PacketId], *fields: str) -> EditPlan:
    if not fields:
        raise EditError("toggle requires at least one field name")
    pids = _coerce_targets(ws, targets)
    ops = [EditOp(packet_id=pid, kind="toggle", args={"fields": list(fields)}) for pid in pids]
    return EditPlan(workspace=ws, ops=ops)
