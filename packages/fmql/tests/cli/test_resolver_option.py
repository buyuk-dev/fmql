"""The help of `--resolver`, the CLI's own reference for it, on each command that takes it."""

from __future__ import annotations

import click
import pytest
from typer.main import get_command

from fmql.cli.main import app
from fmql.resolvers import _BY_NAME

CLI = get_command(app)


def _resolver_help(name: str) -> str:
    command = CLI.get_command(click.Context(CLI), name)
    (option,) = [p for p in command.params if "--resolver" in getattr(p, "opts", ())]
    return option.help


@pytest.mark.parametrize("name", ["query", "update", "subgraph"])
def test_resolver_help_names_every_resolver(name):
    assert " | ".join(_BY_NAME) in _resolver_help(name)


# In a MATCH relation, `--resolver` on query and update is only the default
# (README, Resolver order).
@pytest.mark.parametrize("name", ["query", "update"])
def test_resolver_help_says_a_binding_wins_in_a_match_relation(name):
    assert "binding in WORKSPACE.md wins over" in _resolver_help(name)


def test_subgraph_resolver_help_says_it_resolves_only_the_walk():
    assert "MATCH relation in the query does not use it" in _resolver_help("subgraph")
