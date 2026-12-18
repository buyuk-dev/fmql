"""Help is plain in the tests even where Typer would style it: on GitHub Actions, or
with FORCE_COLOR or PY_COLORS set (the `_plain_help` fixture in tests/conftest.py)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fmql.cli.main import app

PACKAGE = Path(__file__).resolve().parents[1]


def test_help_is_plain() -> None:
    output = CliRunner().invoke(app, ["index", "--help"]).output
    assert "\x1b[" not in output
    assert "--backend" in output


@pytest.mark.parametrize("variable", ["GITHUB_ACTIONS", "FORCE_COLOR", "PY_COLORS"])
def test_help_is_plain_whichever_variable_would_style_it(variable: str) -> None:
    # Typer reads the variable once, before any test runs, so a new run must see it.
    test = f"{__file__}::test_help_is_plain"
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", test],
        cwd=PACKAGE,
        env={**os.environ, variable: "1"},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
