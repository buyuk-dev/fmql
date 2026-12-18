from __future__ import annotations

import io
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

import pytest
import typer.rich_utils
from hypothesis import settings
from ruamel.yaml import YAML

from fmql.cli import _run
from fmql.search import BackendInfo, IndexStats, registry
from fmql.search import clear_cache as _clear_search_cache
from fmql.workspace import Workspace

# Property tests try the same inputs on every run: derandomized, with no example
# database to replay earlier failures from, no deadline (they test results, not
# speed) and a set number of examples per test. "fmql-wide" searches further,
# on new inputs each run: pytest --hypothesis-profile=fmql-wide
settings.register_profile("fmql", derandomize=True, database=None, deadline=None, max_examples=100)
settings.register_profile(
    "fmql-wide", settings.get_profile("fmql"), derandomize=False, max_examples=2000
)
settings.load_profile("fmql")


@pytest.fixture(autouse=True)
def _search_registry_cache_reset():
    _clear_search_cache()
    yield
    _clear_search_cache()


@pytest.fixture(autouse=True)
def _plain_help(monkeypatch):
    """Keep help and error messages plain, whatever the environment.

    Typer styles them when GITHUB_ACTIONS, FORCE_COLOR or PY_COLORS is set, as on CI,
    and its escape codes split option names such as `--fast`. It reads those variables
    once, when it first formats help, so setting them here would come too late: this
    sets what it decided instead.
    """
    monkeypatch.setattr(typer.rich_utils, "FORCE_TERMINAL", False)


@pytest.fixture(autouse=True)
def _no_real_terminal(tmp_path_factory, monkeypatch):
    """Keep the confirm prompt off the real terminal: by default it finds none.

    A test that answers the prompt uses the `tty_answer` fixture (tests/cli/conftest.py).
    """
    missing = tmp_path_factory.getbasetemp() / "no-terminal"
    monkeypatch.setattr(_run, "TTY_PATH", str(missing))


@pytest.fixture
def fake_index(monkeypatch) -> SimpleNamespace:
    """Register "fake-index", an indexed backend that records what fmql asks of it.

    `record.calls` lists its calls in order, each as (method, location), where
    the location of `default_location` is the workspace root it was given.
    `record.builds` keeps the packet ids and options of each build, and
    `record.queries` the text, location, `k` and options of each query.

    Set `record.has_default = False` for a backend with no default location,
    `record.hits` for what a query returns, and `record.errors[method]` to an
    exception for that method to raise. A build reports fixed stats, with
    0.25 seconds taken, so the output does not depend on the clock.
    """
    record = SimpleNamespace(calls=[], builds=[], queries=[], hits=[], errors={}, has_default=True)

    class _FakeIndex:
        name = "fake-index"

        def _call(self, method: str, location: str) -> None:
            record.calls.append((method, location))
            if method in record.errors:
                raise record.errors[method]

        def parse_location(self, location):
            self._call("parse_location", location)
            return location

        def default_location(self, workspace):
            self._call("default_location", str(workspace.root))
            return str(workspace.root / ".fake-index") if record.has_default else None

        def build(self, packets, location, *, options=None):
            self._call("build", location)
            ids = [p.id for p in packets]
            record.builds.append({"ids": ids, "options": options})
            return IndexStats(
                packets_indexed=len(ids),
                packets_skipped=1,
                packets_removed=2,
                elapsed_seconds=0.25,
            )

        def query(self, text, location, *, k=10, options=None):
            self._call("query", location)
            record.queries.append({"text": text, "location": location, "k": k, "options": options})
            return list(record.hits)

        def info(self, location=None):
            return BackendInfo(name=self.name, version="0", kind="indexed")

    monkeypatch.setattr(registry, "_cache", {"fake-index": _FakeIndex})
    return record


_YAML = YAML(typ="rt", pure=True)
_YAML.default_flow_style = False
_YAML.indent(mapping=2, sequence=4, offset=2)


def _dump_yaml(data: dict[str, Any]) -> str:
    buf = io.StringIO()
    _YAML.dump(data, buf)
    return buf.getvalue()


def _write_packet(path: Path, frontmatter: dict[str, Any] | None, body: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    parts: list[str] = []
    if frontmatter is not None:
        parts.append("---\n")
        parts.append(_dump_yaml(frontmatter))
        parts.append("---\n")
    parts.append(body)
    path.write_text("".join(parts), encoding="utf-8")


@pytest.fixture
def make_workspace(tmp_path: Path) -> Callable[[dict[str, Any]], Workspace]:
    def _factory(spec: dict[str, Any]) -> Workspace:
        root = tmp_path / "ws"
        root.mkdir(exist_ok=True)
        for rel, entry in spec.items():
            p = root / rel
            if isinstance(entry, dict) and set(entry.keys()) <= {"frontmatter", "body"}:
                _write_packet(p, entry.get("frontmatter"), entry.get("body", ""))
            else:
                _write_packet(p, entry)
        return Workspace(root)

    return _factory


@pytest.fixture
def project_pm_ws(make_workspace) -> Workspace:
    from datetime import date

    spec: dict[str, Any] = {
        "tasks/task-1.md": {
            "frontmatter": {
                "uuid": "task-1",
                "type": "task",
                "status": "active",
                "priority": 3,
                "in_sprint": "sprint-3",
                "due_date": date(2026, 4, 10),
                "tags": ["backend"],
            },
            "body": "task 1 body\n",
        },
        "tasks/task-2.md": {
            "frontmatter": {
                "uuid": "task-2",
                "type": "task",
                "status": "done",
                "priority": 1,
                "in_sprint": "sprint-3",
                "due_date": date(2026, 4, 20),
                "tags": ["frontend"],
            },
            "body": "task 2 body\n",
        },
        "tasks/task-3.md": {
            "frontmatter": {
                "uuid": "task-3",
                "type": "task",
                "status": "active",
                "priority": 5,
                "in_sprint": "sprint-4",
                "due_date": date(2026, 5, 1),
                "blocked_by": "task-1",
                "tags": ["backend", "urgent"],
            },
            "body": "task 3 body\n",
        },
        "tasks/task-4.md": {
            "frontmatter": {
                "uuid": "task-4",
                "type": "task",
                "status": "active",
                "priority": 2,
                "in_sprint": "sprint-4",
                "due_date": date(2026, 5, 5),
                "blocked_by": ["task-1", "task-2"],
                "tags": ["backend"],
            },
            "body": "task 4 body\n",
        },
        "epics/epic-1.md": {
            "frontmatter": {
                "uuid": "epic-1",
                "type": "epic",
                "status": "active",
                "priority": "high",
            },
            "body": "epic 1 body\n",
        },
        "notes/readme.md": {
            "frontmatter": None,
            "body": "plain markdown with no frontmatter\n",
        },
    }
    return make_workspace(spec)


@pytest.fixture
def null_partition_ws(make_workspace) -> Workspace:
    return make_workspace(
        {
            "absent.md": {"frontmatter": {"uuid": "absent"}},
            "explicit.md": {"frontmatter": {"uuid": "explicit", "blocked_by": None}},
            "present.md": {"frontmatter": {"uuid": "present", "blocked_by": "x"}},
        }
    )


@pytest.fixture
def cycles_ws(make_workspace) -> Workspace:
    spec: dict[str, Any] = {
        "a.md": {
            "frontmatter": {"uuid": "a", "blocked_by": "b"},
            "body": "a\n",
        },
        "b.md": {
            "frontmatter": {"uuid": "b", "blocked_by": "c"},
            "body": "b\n",
        },
        "c.md": {
            "frontmatter": {"uuid": "c", "blocked_by": "a"},
            "body": "c\n",
        },
    }
    return make_workspace(spec)


@pytest.fixture
def paths_refs_ws(make_workspace) -> Workspace:
    spec: dict[str, Any] = {
        "tasks/a.md": {
            "frontmatter": {"uuid": "a", "depends_on": "b.md"},
            "body": "a\n",
        },
        "tasks/b.md": {
            "frontmatter": {"uuid": "b", "depends_on": "../shared/c.md"},
            "body": "b\n",
        },
        "shared/c.md": {
            "frontmatter": {"uuid": "c"},
            "body": "c\n",
        },
    }
    return make_workspace(spec)


@pytest.fixture
def write_parent_bound_ws() -> Callable[..., None]:
    """Return a writer for a workspace whose WORKSPACE.md binds `parent` to `uuid`.

    `parent: shared` in b.md finds a.md through `uuid` and c.md through `slug`,
    so the pair a `parent` relation returns tells which resolver it used.
    """

    def _write(root: Path, *, default_resolver: str | None = None) -> None:
        root.mkdir(parents=True, exist_ok=True)
        default = f"  default_resolver: {default_resolver}\n" if default_resolver else ""
        (root / "WORKSPACE.md").write_text(
            f"---\nfmql:\n{default}  resolvers:\n    parent: uuid\n---\n", encoding="utf-8"
        )
        (root / "a.md").write_text("---\nuuid: shared\n---\n", encoding="utf-8")
        (root / "b.md").write_text("---\nparent: shared\n---\n", encoding="utf-8")
        (root / "c.md").write_text("---\nslug: shared\n---\n", encoding="utf-8")

    return _write


@pytest.fixture
def obsidian_vault_ws(make_workspace) -> Workspace:
    """Obsidian-shaped fixture exercising wikilink, embed, and markdown-link edge sources.

    - Body wikilinks (single, multiple, alias, heading-fragment).
    - Body embeds (single, multiple, alias, heading-fragment, block-fragment,
      attachment-as-dangling, dangling note).
    - Body markdown inline links (simple, extensionless, percent-encoded,
      fragment, query, external-skipped, anchor-skipped, image-skipped,
      dangling). Targets chosen to avoid colliding with existing reverse-
      adjacency assertions (Strategy.md as path-form target; fresh
      ``Notebook.md`` for the wikilink/markdown-link dedup pin).
    - Frontmatter ``[[]]`` values in scalar and list form.
    - Frontmatter whole-value ``[label](path)`` in scalar (``MdScalarRef``,
      ``canonical`` field) and mixed-list (``MdListRef``, ``related`` field)
      form.
    - Mixed list (``[[]]`` and bare-string item under default resolver).
    - Ambiguous basename (two ``Strategy`` notes).
    - Dangling ``[[Ghost]]`` / ``![[Ghost]]`` / ``[…](DoesNotExist.md)`` links.
    - Path-form ``[[business/notes/Roadmap]]`` and ``![[business/notes/Roadmap]]``.
    - ``MixedRef.md`` exercises ``[[Strategy]]`` AND ``![[Strategy]]`` to pin the
      "two distinct edges, no fusion" semantics for wikilink-vs-embed.
    - ``MdMixedRef.md`` exercises ``[[Notebook]]`` AND ``[nb](Notebook.md)`` to
      pin the "two syntaxes, one mentions edge" union semantics for
      wikilink-vs-markdown-link (ADR 0014).
    """
    spec: dict[str, Any] = {
        "Strategy.md": {"frontmatter": None, "body": "top-level strategy\n"},
        "alt/Strategy.md": {"frontmatter": None, "body": "alternate strategy\n"},
        "business/notes/Roadmap.md": {"frontmatter": None, "body": "roadmap\n"},
        "Playbook.md": {"frontmatter": None, "body": "playbook\n"},
        "Notebook.md": {"frontmatter": None, "body": "notebook\n"},
        "extra.md": {"frontmatter": None, "body": "extra\n"},
        "My Note.md": {"frontmatter": None, "body": "note with a space\n"},
        "Index.md": {
            "frontmatter": None,
            "body": (
                "# Index\n\n"
                "see [[Strategy]] and [[Playbook|the playbook]]\n"
                "drilldown: [[business/notes/Roadmap]]\n"
                "fragment ref: [[Strategy#vision]]\n"
                "image: ![[Diagram.png]]\n"
                "ghost ref: [[Ghost]]\n"
            ),
        },
        "ScalarRef.md": {
            "frontmatter": {"primary": "[[Playbook]]"},
            "body": "scalar wikilink in frontmatter\n",
        },
        "ListRef.md": {
            "frontmatter": {"related": ["[[Playbook]]", "Strategy.md"]},
            "body": "mixed list — wikilink and bare path\n",
        },
        "Embedder.md": {
            "frontmatter": None,
            "body": (
                "# Embedder\n\n"
                "transclude: ![[Strategy]]\n"
                "aliased: ![[Playbook|the playbook]]\n"
                "drilldown: ![[business/notes/Roadmap]]\n"
                "heading: ![[Strategy#vision]]\n"
                "block: ![[Strategy^block-1]]\n"
                "attachment: ![[Diagram.png]]\n"
                "ghost: ![[Ghost]]\n"
            ),
        },
        "MixedRef.md": {
            "frontmatter": None,
            "body": "mentioned: [[Strategy]]; embedded: ![[Strategy]]\n",
        },
        "MdLinks.md": {
            "frontmatter": None,
            "body": (
                "# Markdown links\n\n"
                "simple: [strategy](Strategy.md)\n"
                "extensionless: [s](Strategy)\n"
                "percent: [note](My%20Note.md)\n"
                "fragment: [s](Strategy.md#vision)\n"
                "query: [s](Strategy.md?x=1)\n"
                "external: [anthropic](https://anthropic.com)\n"
                "anchor: [top](#heading)\n"
                "image: ![diagram](image.png)\n"
                "ghost: [missing](DoesNotExist.md)\n"
            ),
        },
        "MdMixedRef.md": {
            "frontmatter": None,
            "body": "wikilink: [[Notebook]]; md-link: [nb](Notebook.md)\n",
        },
        "MdScalarRef.md": {
            "frontmatter": {"canonical": "[strategy](Strategy.md)"},
            "body": "scalar markdown link in frontmatter\n",
        },
        "MdListRef.md": {
            "frontmatter": {"related": ["[[Playbook]]", "[strategy](Strategy.md)", "extra.md"]},
            "body": "mixed list — wikilink, markdown link, resolver bare string\n",
        },
    }
    return make_workspace(spec)
