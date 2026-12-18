"""The fmql agent skill shows only commands that fmql accepts and Cypher that parses.

Every `fmql` line in a fenced shell block of SKILL.md and its references is parsed
by the CLI's own Click parser, without running it, so the semantic backend and the
network are never needed. Its Cypher is parsed and compiled against an empty
workspace. A command named inline in the prose must name a real command and real
options; a placeholder such as `<command>` or `...` stands for any value.
"""

from __future__ import annotations

import ast
import re
import shlex
from pathlib import Path

import click
import pytest
from typer.main import get_command

from fmql import Workspace
from fmql.cli.main import app
from fmql.cypher.compile import parse_cypher
from fmql.cypher.executor import compile_cypher_ast
from fmql.errors import CypherError
from fmql.filters import _OPS
from fmql.parser import parse_file

SKILL_DIR = Path(__file__).resolve().parents[1] / "skills" / "fmql"
DOCS = [SKILL_DIR / "SKILL.md", SKILL_DIR / "references" / "semantic.md"]

FENCE = re.compile(r"^```(\w*)\n(.*?)^```", re.M | re.S)
INLINE_COMMAND = re.compile(r"`(fmql\b[^`\n]*)`")
WHERE_OPS = re.compile(r"`where` takes `field__op=value`, with the ops (.*?)\.", re.S)
RESULT_COMMENT = re.compile(r"^# (\{.*\})$", re.M)
INLINE_FLAG = re.compile(r"`(--[a-z][a-z-]*)")
PLACEHOLDER = re.compile(r"<[^>]*>|\.\.\.|…")

# The parameter of each command that holds a Cypher query.
CYPHER_PARAM = {"query": "query", "update": "query", "subgraph": "query", "index": "filter_query"}
STDIN_MARKER = "-"

CLI = get_command(app)


def _shell_lines(body: str) -> list[list[str]]:
    """Split a shell block into the tokens of each command line, as a shell reads it."""
    lines, pending = [], ""
    for line in body.replace("\\\n", " ").splitlines():
        pending += line
        try:
            lines.append(shlex.split(pending, comments=True))
        except ValueError:  # a quote left open: the command goes on
            pending += "\n"
            continue
        pending = ""
    assert not pending, f"unclosed quote in {pending!r}"
    return lines


def _segments(tokens: list[str]) -> list[list[str]]:
    """Split a command line at its pipes into the argument lists of its `fmql` commands."""
    segments: list[list[str]] = [[]]
    for token in tokens:
        if token == "|":
            segments.append([])
        else:
            segments[-1].append(token)
    return [seg[1:] for seg in segments if seg and seg[0] == "fmql"]


def _block_commands(doc: Path) -> list[list[str]]:
    commands = []
    for lang, body in FENCE.findall(doc.read_text(encoding="utf-8")):
        if lang in ("bash", "sh", "shell"):
            for tokens in _shell_lines(body):
                commands.extend(_segments(tokens))
    return commands


def _prose(doc: Path) -> str:
    return FENCE.sub("", doc.read_text(encoding="utf-8"))


def _inline_commands(doc: Path) -> list[list[str]]:
    commands = []
    for span in INLINE_COMMAND.findall(_prose(doc)):
        for segment in span.split("|"):
            words = PLACEHOLDER.sub(" ", segment).split()
            if len(words) > 1 and words[0] == "fmql":
                commands.append(words[1:])
    return commands


def _command(name: str) -> click.Command:
    command = CLI.get_command(click.Context(CLI), name)
    if command is None:
        raise click.UsageError(f"fmql has no command {name!r}")
    return command


def _options(command: click.Command) -> set[str]:
    names = {"--help"}
    for param in command.params:
        if isinstance(param, click.Option):
            names.update(param.opts + param.secondary_opts)
    return names


def _parse(args: list[str]) -> tuple[str, dict]:
    """Parse `fmql ARGS` as the CLI does, without running it."""
    if args[0].startswith("-"):
        command, name, rest = CLI, "fmql", args
    else:
        command, name, rest = _command(args[0]), args[0], args[1:]
    try:
        with command.make_context(name, list(rest)) as ctx:
            return name, dict(ctx.params)
    except click.exceptions.Exit:  # --help prints and exits
        return name, {}


def _check_cypher(command: str, text: str, root: Path) -> None:
    ast = parse_cypher(text)
    if command == "update" and not (ast.set_items or ast.remove_items):
        raise CypherError(f"update needs SET or REMOVE: {text}")
    if command == "update" and (ast.returns or ast.order_by):
        raise CypherError(f"update takes no RETURN or ORDER BY: {text}")
    compile_cypher_ast(ast, Workspace(root))


def _cases(extract) -> list:
    return [
        pytest.param(args, id=f"{doc.name}:{' '.join(args)}")
        for doc in DOCS
        for args in extract(doc)
    ]


def test_skill_frontmatter_names_its_folder_and_semantic_search():
    meta = parse_file(DOCS[0], pid=DOCS[0].name).as_plain()
    assert meta["name"] == SKILL_DIR.name
    assert "semantic search" in meta["description"]
    assert len(meta["description"]) < 1024


@pytest.mark.parametrize("doc", DOCS, ids=lambda d: d.name)
def test_doc_has_commands(doc: Path):
    assert _block_commands(doc), f"no fmql command found in {doc}"


@pytest.mark.parametrize("args", _cases(_block_commands))
def test_block_command_is_accepted_and_its_cypher_parses(args: list[str], tmp_path: Path):
    name, params = _parse(args)
    text = params.get(CYPHER_PARAM.get(name, ""))
    if text is not None and text != STDIN_MARKER:
        _check_cypher(name, text, tmp_path)


@pytest.mark.parametrize("args", _cases(_inline_commands))
def test_inline_command_names_real_options(args: list[str]):
    if args[0].startswith("-"):
        command = CLI
    else:
        command, args = _command(args[0]), args[1:]
    flags = {a.split("=")[0] for a in args if a.startswith("-") and a != STDIN_MARKER}
    unknown = flags - _options(command)
    assert not unknown, f"fmql {command.name} has no options {sorted(unknown)}"


@pytest.mark.parametrize("doc", DOCS, ids=lambda d: d.name)
def test_inline_flags_exist(doc: Path):
    names = CLI.list_commands(click.Context(CLI))
    known = set().union(*(_options(_command(name)) for name in names))
    unknown = set(INLINE_FLAG.findall(_prose(doc))) - known
    assert not unknown, f"no fmql command has the options {sorted(unknown)}"


def _python_blocks() -> list[str]:
    body = DOCS[0].read_text(encoding="utf-8")
    return [code for lang, code in FENCE.findall(body) if lang == "python"]


def test_python_blocks_run_and_show_their_results(tmp_path: Path):
    """The Python section runs against a small workspace, and its result comment is true."""
    (tmp_path / "note.md").write_text("---\ntype: note\nstatus: active\npriority: 3\n---\n")
    (tmp_path / "b.md").write_text("---\ntype: task\nstatus: todo\npoints: 3\n---\n")
    (tmp_path / "c.md").write_text("---\ntype: task\nstatus: done\npoints: 2\n---\n")
    blocks = _python_blocks()
    assert blocks, "SKILL.md has no python block"
    scope: dict = {}
    for code in blocks:
        tree = ast.parse(code.replace("./proj", str(tmp_path)))
        last = tree.body[-1]
        if isinstance(last, ast.Expr):  # the block ends in a value its comment shows
            exec(compile(ast.Module(tree.body[:-1], []), "SKILL.md", "exec"), scope)
            result = eval(compile(ast.Expression(last.value), "SKILL.md", "eval"), scope)
            (comment,) = RESULT_COMMENT.findall(code)
            expected = ast.literal_eval(comment)
            assert result == expected
        else:
            exec(compile(tree, "SKILL.md", "exec"), scope)


def test_where_op_list_is_the_ops_the_filters_module_accepts():
    (listing,) = WHERE_OPS.findall(DOCS[0].read_text(encoding="utf-8"))
    named = set(re.findall(r"`(\w+)`", listing))
    assert named == set(_OPS)
