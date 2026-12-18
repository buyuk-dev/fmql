"""The semantic backend against a real embedding model, through the fmql CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fmql.cli.main import app
from fmql_semantic import SemanticBackend

# LiteLLM leaves an async logging coroutine unawaited after each embedding call.
# embeddings.py silences this benign warning for CLI runs, but pytest resets the
# warning filters for each test, so the live tests ignore that one message too.
pytestmark = pytest.mark.filterwarnings(
    r"ignore:coroutine 'Logging\.async_success_handler' was never awaited:RuntimeWarning"
)

runner = CliRunner()

NOTES = {
    "baking.md": (
        "Sourdough bread",
        "Mix flour, water and salt with a starter, let the dough rise overnight, "
        "then bake the loaf in a hot oven until the crust turns brown.",
    ),
    "black-holes.md": (
        "Black holes",
        "A black hole forms when a massive star collapses. Its gravity is so strong "
        "that nothing, not even light, escapes from inside the event horizon.",
    ),
    "tax.md": (
        "Filing a tax return",
        "Each spring, gather your income statements and receipts, work out what you "
        "owe the government, and send the return before the deadline.",
    ),
    "football.md": (
        "Football",
        "Two teams of eleven players try to kick the ball into the other side's goal; "
        "the team with more goals when the referee blows the final whistle wins.",
    ),
}

QUERY = "a dead star whose pull is so strong that light cannot get out"
EXPECTED = "black-holes.md"


@pytest.fixture
def ws(tmp_path: Path) -> Path:
    for name, (title, body) in NOTES.items():
        (tmp_path / name).write_text(f"---\ntitle: {title}\n---\n{body}\n", encoding="utf-8")
    return tmp_path


def _index(ws: Path):
    return runner.invoke(app, ["index", "--backend", "semantic", "-w", str(ws)])


def test_index_exits_with_code_0_and_stores_a_vector_size_above_0(ws):
    result = _index(ws)

    assert result.exit_code == 0, result.output
    info = SemanticBackend().info(str(ws / ".fmql" / "semantic.db"))
    assert int(info.metadata["embedding_dim"]) > 0


@pytest.mark.parametrize(
    "options", [[], ["--option", "dense_only=true"]], ids=["hybrid", "dense-only"]
)
def test_search_returns_the_closest_document_first(ws, options):
    indexed = _index(ws)
    assert indexed.exit_code == 0, indexed.output

    result = runner.invoke(
        app, ["search", QUERY, "--backend", "semantic", "-w", str(ws), "-f", "json", *options]
    )

    assert result.exit_code == 0, result.output
    first = json.loads(result.output.splitlines()[0])
    assert first["id"] == EXPECTED
