from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from fmql.cli.main import app


def _write_id_refs(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "WORKSPACE.md").write_text(
        "---\nfmql:\n  resolvers:\n    depends_on: id\n---\n", encoding="utf-8"
    )
    (root / "a.md").write_text("---\nid: 1\nslug: alpha\n---\n", encoding="utf-8")
    (root / "b.md").write_text("---\nid: 8\nslug: bravo\n---\n", encoding="utf-8")
    (root / "c.md").write_text(
        "---\nid: 17\nslug: charlie\ndepends_on:\n  - 1\n  - 8\n---\n", encoding="utf-8"
    )


def test_update_migrates_ids_to_slugs(tmp_path: Path):
    _write_id_refs(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "update",
            'MATCH (t) SET t.depends_on = field(resolve(t.depends_on, "id"), "slug")',
            "-w",
            str(tmp_path),
            "--yes",
        ],
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    contents = (tmp_path / "c.md").read_text(encoding="utf-8")
    assert "alpha" in contents
    assert "bravo" in contents
    assert "- 1\n" not in contents
    assert "- 8\n" not in contents


def test_update_dry_run_does_not_write(tmp_path: Path):
    _write_id_refs(tmp_path)
    before = (tmp_path / "c.md").read_text(encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "update",
            'MATCH (t) WHERE t.id = 17 SET t.label = "C"',
            "-w",
            str(tmp_path),
            "--dry-run",
        ],
    )
    assert result.exit_code == 0
    assert (tmp_path / "c.md").read_text(encoding="utf-8") == before


def test_update_without_set_or_remove_errors(tmp_path: Path):
    _write_id_refs(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["update", "MATCH (t) RETURN t", "-w", str(tmp_path)],
    )
    assert result.exit_code == 2
    assert result.stderr == (
        "error: update requires a SET or REMOVE clause; " "use 'fmql query' for read-only queries\n"
    )


@pytest.mark.parametrize(
    "query",
    ["MATCH (t) SET t.x = 1 RETURN t", "MATCH (t) SET t.x = 1 RETURN t ORDER BY t.id"],
)
def test_update_with_return_errors(tmp_path: Path, query: str):
    _write_id_refs(tmp_path)
    runner = CliRunner()
    result = runner.invoke(app, ["update", query, "-w", str(tmp_path)])
    assert result.exit_code == 2
    assert result.stderr == (
        "error: update does not support RETURN or ORDER BY; " "use 'fmql query' for projections\n"
    )


def test_update_defaults_workspace_to_cwd(tmp_path: Path, monkeypatch):
    _write_id_refs(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["update", 'MATCH (t) WHERE t.id = 1 SET t.label = "first"', "--yes"],
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    assert "first" in (tmp_path / "a.md").read_text(encoding="utf-8")


def test_update_append_operator(tmp_path: Path):
    (tmp_path / "x.md").write_text("---\ntags:\n  - a\n---\n", encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["update", 'MATCH (t) SET t.tags += "b"', "-w", str(tmp_path), "--yes"],
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    text = (tmp_path / "x.md").read_text(encoding="utf-8")
    assert "- a" in text
    assert "- b" in text


def test_update_remove_clause(tmp_path: Path):
    (tmp_path / "x.md").write_text("---\nstatus: todo\ntags:\n  - a\n---\n", encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["update", "MATCH (t) REMOVE t.status", "-w", str(tmp_path), "--yes"],
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    text = (tmp_path / "x.md").read_text(encoding="utf-8")
    assert "status:" not in text
    assert "tags:" in text


def test_update_not_operator_toggle(tmp_path: Path):
    (tmp_path / "x.md").write_text("---\ndone: false\n---\n", encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["update", "MATCH (t) SET t.done = NOT t.done", "-w", str(tmp_path), "--yes"],
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    assert "done: true" in (tmp_path / "x.md").read_text(encoding="utf-8")


def test_update_list_comprehension_filter(tmp_path: Path):
    (tmp_path / "x.md").write_text(
        "---\ntags:\n  - keep\n  - drop\n  - keep2\n---\n", encoding="utf-8"
    )
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "update",
            'MATCH (t) SET t.tags = [x IN t.tags WHERE x <> "drop"]',
            "-w",
            str(tmp_path),
            "--yes",
        ],
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    text = (tmp_path / "x.md").read_text(encoding="utf-8")
    assert "drop" not in text
    assert "keep" in text


def test_update_filter_by_virtual_path(tmp_path: Path):
    (tmp_path / "a.md").write_text("---\nstatus: todo\n---\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("---\nstatus: todo\n---\n", encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "update",
            'MATCH (t) WHERE t.path = "a.md" SET t.status = "done"',
            "-w",
            str(tmp_path),
            "--yes",
        ],
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    assert "status: done" in (tmp_path / "a.md").read_text(encoding="utf-8")
    assert "status: todo" in (tmp_path / "b.md").read_text(encoding="utf-8")


def test_update_filter_by_virtual_slug(tmp_path: Path):
    (tmp_path / "alpha.md").write_text("---\nstatus: todo\n---\n", encoding="utf-8")
    (tmp_path / "bravo.md").write_text("---\nstatus: todo\n---\n", encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "update",
            'MATCH (t) WHERE t.slug = "alpha" SET t.status = "done"',
            "-w",
            str(tmp_path),
            "--yes",
        ],
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    assert "status: done" in (tmp_path / "alpha.md").read_text(encoding="utf-8")
    assert "status: todo" in (tmp_path / "bravo.md").read_text(encoding="utf-8")


def _write_commented(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    path = root / "a.md"
    path.write_text("---\nstatus: 'todo'  # why\ntags: [x]\n---\nbody\n", encoding="utf-8")
    return path


def test_update_keeps_formatting_by_default(tmp_path: Path):
    path = _write_commented(tmp_path)
    result = CliRunner().invoke(
        app, ["update", 'MATCH (n) SET n.status = "done"', "-w", str(tmp_path), "--yes"]
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    assert path.read_text(encoding="utf-8") == "---\nstatus: 'done'  # why\ntags: [x]\n---\nbody\n"


def test_update_fast_writes_values_without_formatting(tmp_path: Path):
    path = _write_commented(tmp_path)
    result = CliRunner().invoke(
        app,
        ["update", 'MATCH (n) SET n.status = "done"', "-w", str(tmp_path), "--yes", "--fast"],
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    assert path.read_text(encoding="utf-8") == "---\nstatus: done\ntags:\n- x\n---\nbody\n"


def test_update_fast_dry_run_shows_fast_diff(tmp_path: Path):
    path = _write_commented(tmp_path)
    before = path.read_text(encoding="utf-8")
    result = CliRunner().invoke(
        app,
        ["update", 'MATCH (n) SET n.status = "done"', "-w", str(tmp_path), "--dry-run", "--fast"],
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    assert "+status: done\n" in result.stdout
    assert "+- x\n" in result.stdout
    assert path.read_text(encoding="utf-8") == before


def test_query_with_set_accepts_fast(tmp_path: Path):
    path = _write_commented(tmp_path)
    result = CliRunner().invoke(
        app,
        ["query", 'MATCH (n) SET n.status = "done"', "-w", str(tmp_path), "--yes", "--fast"],
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    assert path.read_text(encoding="utf-8") == "---\nstatus: done\ntags:\n- x\n---\nbody\n"


def _write_uuid_links(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "WORKSPACE.md").write_text("---\nfmql: {}\n---\n", encoding="utf-8")
    (root / "a.md").write_text("---\nuuid: aaa\n---\n", encoding="utf-8")
    (root / "b.md").write_text("---\nuuid: bbb\nparent: aaa\n---\n", encoding="utf-8")


_MARK_PARENT = "MATCH (b)-[:parent]->(a) SET a.seen = true"


def test_update_resolver_applies_when_workspace_sets_none(tmp_path: Path):
    _write_uuid_links(tmp_path)
    result = CliRunner().invoke(
        app, ["update", _MARK_PARENT, "-w", str(tmp_path), "--resolver", "uuid", "--dry-run"]
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    assert "+++ b/a.md" in result.stdout
    assert "+seen: true\n" in result.stdout
    assert "1 changed" in result.stderr


def test_update_without_resolver_does_not_follow_uuid_links(tmp_path: Path):
    _write_uuid_links(tmp_path)
    result = CliRunner().invoke(app, ["update", _MARK_PARENT, "-w", str(tmp_path), "--dry-run"])
    assert result.exit_code == 0, (result.output, result.stderr)
    assert "+seen" not in result.stdout
    assert "0 changed" in result.stderr


def test_update_relation_uses_workspace_md_binding_over_resolver_flag(
    tmp_path: Path, write_parent_bound_ws
):
    write_parent_bound_ws(tmp_path)
    names = ["WORKSPACE.md", "a.md", "b.md", "c.md"]
    before = _read_all(tmp_path, names)
    result = CliRunner().invoke(
        app, ["update", _MARK_PARENT, "-w", str(tmp_path), "--resolver", "slug", "--dry-run"]
    )
    assert result.exit_code == 0, (result.output, result.stderr)
    assert "+++ b/a.md" in result.stdout
    assert "+seen: true\n" in result.stdout
    assert "c.md" not in result.stdout
    assert "1 changed" in result.stderr
    assert _read_all(tmp_path, names) == before


# ---------- the confirm prompt and the exit codes ----------


def _write_todos(root: Path) -> dict[str, str]:
    """Write two packets with `status: todo`; return their text by name."""
    texts = {
        "a.md": "---\nstatus: todo\n---\nA\n",
        "b.md": "---\nstatus: todo\n---\nB\n",
    }
    for name, text in texts.items():
        (root / name).write_text(text, encoding="utf-8")
    return texts


def _read_all(root: Path, names) -> dict[str, str]:
    return {name: (root / name).read_text(encoding="utf-8") for name in names}


def _update_to_done(root: Path):
    return CliRunner().invoke(app, ["update", 'MATCH (t) SET t.status = "done"', "-w", str(root)])


def test_update_prints_the_diff_and_asks(tmp_path: Path, tty_answer):
    _write_todos(tmp_path)
    tty_answer("n\n")
    result = _update_to_done(tmp_path)
    assert "-status: todo" in result.stdout
    assert "+status: done" in result.stdout
    assert "a.md" in result.stdout and "b.md" in result.stdout
    assert result.stderr.startswith("Apply these changes? [y/N] ")


def test_update_answered_yes_writes_and_exits_0(tmp_path: Path, tty_answer):
    texts = _write_todos(tmp_path)
    tty_answer("y\n")
    result = _update_to_done(tmp_path)
    assert result.exit_code == 0, (result.output, result.stderr)
    assert _read_all(tmp_path, texts) == {
        name: text.replace("todo", "done") for name, text in texts.items()
    }
    assert result.stderr == "Apply these changes? [y/N] 2 changed, 0 skipped (error), 0 no-op\n"


def test_update_answered_no_aborts_and_exits_2(tmp_path: Path, tty_answer):
    texts = _write_todos(tmp_path)
    tty_answer("n\n")
    result = _update_to_done(tmp_path)
    assert result.exit_code == 2
    assert result.stderr == "Apply these changes? [y/N] aborted.\n"
    assert _read_all(tmp_path, texts) == texts


def test_update_without_a_terminal_says_to_use_yes_and_exits_2(tmp_path: Path):
    # The autouse `_no_real_terminal` fixture leaves the prompt no terminal.
    texts = _write_todos(tmp_path)
    result = _update_to_done(tmp_path)
    assert result.exit_code == 2
    assert result.stderr == "error: no terminal for confirmation; use --yes\naborted.\n"
    assert _read_all(tmp_path, texts) == texts


def test_update_yes_failing_on_every_file_exits_1(tmp_path: Path):
    texts = _write_todos(tmp_path)
    result = CliRunner().invoke(
        app, ["update", 'MATCH (t) SET t.status += "x"', "-w", str(tmp_path), "--yes"]
    )
    assert result.exit_code == 1
    assert result.stderr.splitlines() == [
        "!! a.md: cannot append to non-list field 'status' (type: str)",
        "!! b.md: cannot append to non-list field 'status' (type: str)",
        "0 changed, 2 skipped (error), 0 no-op",
    ]
    assert result.stdout == ""
    assert _read_all(tmp_path, texts) == texts


# ---------- --diagnose ----------


def _write_uuid_refs(root: Path) -> None:
    """`blocked_by` holds uuids, which the default path resolver resolves to nothing."""
    (root / "a.md").write_text("---\nuuid: a\nblocked_by: b\n---\n", encoding="utf-8")
    (root / "b.md").write_text("---\nuuid: b\n---\n", encoding="utf-8")


def _update_blocked(root: Path, *flags: str):
    return CliRunner().invoke(
        app,
        ["update", "MATCH (a)-[:blocked_by]->(b) SET a.x = 1", "-w", str(root), *flags],
    )


def test_update_diagnose_warns_of_unresolved_references(tmp_path: Path):
    _write_uuid_refs(tmp_path)
    result = _update_blocked(tmp_path, "--yes", "--diagnose")
    assert result.exit_code == 0, (result.output, result.stderr)
    warnings = [ln for ln in result.stderr.splitlines() if ln.startswith("warning:")]
    assert len(warnings) == 1
    assert "blocked_by" in warnings[0]


def test_update_without_diagnose_prints_no_warning(tmp_path: Path):
    _write_uuid_refs(tmp_path)
    result = _update_blocked(tmp_path, "--yes")
    assert result.exit_code == 0, (result.output, result.stderr)
    assert "warning:" not in result.stderr
