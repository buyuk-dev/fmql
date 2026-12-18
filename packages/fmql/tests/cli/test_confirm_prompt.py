from __future__ import annotations

import pytest

from fmql.cli import _run
from fmql.cli._run import confirm_prompt


def test_prompt_reads_the_real_terminal_outside_tests(monkeypatch):
    # The autouse `_no_real_terminal` fixture replaced it; undo shows the default.
    monkeypatch.undo()
    assert _run.TTY_PATH == "/dev/tty"


@pytest.mark.parametrize("answer", ["y\n", "Y\n", "yes\n", "  YES  \n", "y"])
def test_prompt_accepts_yes(tty_answer, capsys, answer):
    tty_answer(answer)
    assert confirm_prompt() is True
    assert capsys.readouterr().err == "Apply these changes? [y/N] "


@pytest.mark.parametrize("answer", ["n\n", "no\n", "\n", "", "yep\n", "y es\n"])
def test_prompt_refuses_anything_else(tty_answer, capsys, answer):
    tty_answer(answer)
    assert confirm_prompt() is False
    assert capsys.readouterr().err == "Apply these changes? [y/N] "


def test_prompt_writes_the_message_it_is_given(tty_answer, capsys):
    tty_answer("y\n")
    assert confirm_prompt("Go? ") is True
    assert capsys.readouterr().err == "Go? "


def test_prompt_without_a_terminal_says_to_use_yes(capsys):
    # The autouse `_no_real_terminal` fixture points the terminal at a missing path.
    assert confirm_prompt() is False
    assert capsys.readouterr().err == "error: no terminal for confirmation; use --yes\n"
