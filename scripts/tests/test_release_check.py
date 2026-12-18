import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
import release_check as rc
from release_check import CORE, SEMANTIC, CheckFailed

VERSIONS = {CORE: "0.4.0", SEMANTIC: "0.2.0"}


def write_wheel(path: Path, package: rc.Package, module=True, entry_point=True) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    group = f"[{rc.BACKEND_GROUP}]\n"
    if entry_point:
        group += f"{package.backend} = {package.module}:Backend\n"
    with zipfile.ZipFile(path, "w") as zf:
        if module:
            zf.writestr(f"{package.module}/__init__.py", "")
        zf.writestr(f"{package.module}-1.0.dist-info/entry_points.txt", group)
    return path


def listing(package: rc.Package, version: str, loaded: bool = True) -> str:
    entry = {"name": package.backend, "loaded": loaded, "version": version}
    if not loaded:
        entry = {"name": package.backend, "loaded": False, "error": "ImportError: boom"}
    return json.dumps([{"name": "other", "loaded": True, "version": "9.9"}, entry])


def make_repo(root: Path) -> Path:
    for package, version in VERSIONS.items():
        package_dir = root / "packages" / package.name
        package_dir.mkdir(parents=True)
        (package_dir / "pyproject.toml").write_text(f'[project]\nversion = "{version}"\n')
        (package_dir / "CHANGELOG.md").write_text(f"# Changelog\n\n## [{version}] - 2026-12-18\n")
    return root


class FakeRun:
    """Stands in for `rc.run`: records each command, fails the one named `fail`."""

    def __init__(self, package: rc.Package, fail: str | None = None):
        self.package, self.fail, self.calls = package, fail, []

    def __call__(self, what, cmd, cwd, capture=False):
        self.calls.append(cmd)
        if self.fail and what.startswith(self.fail):
            raise CheckFailed(f"{what} failed (exit code 1)")
        if cmd[:2] == ["uv", "build"]:
            built = rc.PACKAGES[Path(cmd[-1]).name]
            out_dir = Path(cmd[cmd.index("--out-dir") + 1])
            write_wheel(out_dir / f"{built.module}-1.0-py3-none-any.whl", built)
            (out_dir / f"{built.module}-1.0.tar.gz").write_text("")
        if "list-backends" in cmd:
            return listing(self.package, VERSIONS[self.package])
        return ""


def test_changelog_with_an_entry_for_the_version_passes(tmp_path):
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text("# Changelog\n\n## [0.1.3] - 2026-05-18\n\n- Fixed.\n")
    rc.check_changelog(changelog, "0.1.3")


@pytest.mark.parametrize("entry", ["## [0.1.2] - 2026-04-21", "## [0.1.30] - 2026-05-18", ""])
def test_changelog_without_an_entry_for_the_version_fails(tmp_path, entry):
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(f"# Changelog\n\n{entry}\n")
    with pytest.raises(CheckFailed, match=r"no entry for 0\.1\.3"):
        rc.check_changelog(changelog, "0.1.3")


def test_tag_check_fails_only_when_the_clone_has_the_tag(tmp_path):
    def git(*args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=tmp_path)

    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "init")
    rc.check_no_tag(tmp_path, "semantic-v0.2.0")
    git("tag", "semantic-v0.2.0")
    with pytest.raises(CheckFailed, match="already has tag semantic-v0.2.0"):
        rc.check_no_tag(tmp_path, "semantic-v0.2.0")


def test_failed_command_fails_naming_what_failed(tmp_path):
    with pytest.raises(CheckFailed, match=r"^lint failed \(exit code 3\)$"):
        rc.run("lint", [sys.executable, "-c", "raise SystemExit(3)"], tmp_path)


def test_missing_command_fails_naming_what_failed(tmp_path):
    with pytest.raises(CheckFailed, match="^install of x.whl failed: "):
        rc.run("install of x.whl", ["no-such-command-for-release-check"], tmp_path)


@pytest.mark.parametrize("package", [CORE, SEMANTIC])
def test_wheel_with_the_package_and_its_entry_point_passes(tmp_path, package):
    rc.check_wheel(write_wheel(tmp_path / "x.whl", package), package)


def test_wheel_without_the_package_fails(tmp_path):
    wheel = write_wheel(tmp_path / "x.whl", SEMANTIC, module=False)
    with pytest.raises(CheckFailed, match="does not hold the fmql_semantic package"):
        rc.check_wheel(wheel, SEMANTIC)


def test_wheel_without_the_backend_entry_point_fails(tmp_path):
    wheel = write_wheel(tmp_path / "x.whl", SEMANTIC, entry_point=False)
    with pytest.raises(CheckFailed, match="no 'semantic' entry point in fmql.search_index"):
        rc.check_wheel(wheel, SEMANTIC)


def test_backend_loaded_at_the_version_passes():
    rc.check_backend(listing(SEMANTIC, "0.2.0"), SEMANTIC, "0.2.0")


@pytest.mark.parametrize(
    "shown, message",
    [
        (listing(SEMANTIC, "0.1.3"), "reports version 0.1.3, not 0.2.0"),
        (listing(SEMANTIC, "0.2.0", loaded=False), "does not load: ImportError: boom"),
        (listing(CORE, "0.2.0"), "has no 'semantic' backend"),
    ],
)
def test_backend_missing_unloaded_or_at_another_version_fails(shown, message):
    with pytest.raises(CheckFailed, match=message):
        rc.check_backend(shown, SEMANTIC, "0.2.0")


def test_unknown_package_is_refused():
    with pytest.raises(SystemExit) as exc:
        rc.main(["fmql-other"])
    assert exc.value.code == 2


@pytest.mark.parametrize(
    "fail, command",
    [
        ("lint", ["make", "lint"]),
        ("tests", ["make", "test"]),
        ("build of fmql-semantic", ["uv", "build"]),
        ("install of", ["uv", "pip", "install"]),
    ],
)
def test_check_stops_at_the_first_failure_and_says_what_failed(
    tmp_path, monkeypatch, fail, command
):
    fake = FakeRun(SEMANTIC, fail=fail)
    monkeypatch.setattr(rc, "run", fake)
    with pytest.raises(CheckFailed, match=f"^{fail}"):
        rc.release_check(SEMANTIC, make_repo(tmp_path / "repo"), tmp_path / "work")
    assert fake.calls[-1][: len(command)] == command


def test_semantic_check_builds_outside_the_repo_and_installs_this_clones_fmql(
    tmp_path, monkeypatch
):
    repo, work = make_repo(tmp_path / "repo"), tmp_path / "work"
    fake = FakeRun(SEMANTIC)
    monkeypatch.setattr(rc, "run", fake)

    assert rc.release_check(SEMANTIC, repo, work) == "0.2.0"

    builds = [cmd for cmd in fake.calls if cmd[:2] == ["uv", "build"]]
    assert [Path(cmd[-1]).name for cmd in builds] == ["fmql", "fmql-semantic"]
    assert all(Path(cmd[cmd.index("--out-dir") + 1]).is_relative_to(work) for cmd in builds)
    install = next(cmd for cmd in fake.calls if cmd[:3] == ["uv", "pip", "install"])
    assert [Path(arg).name for arg in install[5:]] == [
        "fmql-1.0-py3-none-any.whl",
        "fmql_semantic-1.0-py3-none-any.whl",
    ]


@pytest.mark.parametrize("package", [CORE, SEMANTIC])
def test_check_tags_pushes_and_uploads_nothing(tmp_path, monkeypatch, package):
    fake = FakeRun(package)
    monkeypatch.setattr(rc, "run", fake)
    rc.release_check(package, make_repo(tmp_path / "repo"), tmp_path / "work")
    git = [cmd for cmd in fake.calls if cmd[0] == "git"]
    assert git == [["git", "tag", "--list", f"{package.tag_prefix}{VERSIONS[package]}"]]
    assert not [cmd for cmd in fake.calls if {"push", "publish", "upload"} & set(cmd)]


def test_release_commands_tag_and_push_the_release():
    text = rc.release_commands(SEMANTIC, "0.2.0")
    assert 'git tag -a semantic-v0.2.0 -m "fmql-semantic 0.2.0"' in text
    assert "git push origin semantic-v0.2.0" in text
    assert "https://pypi.org/project/fmql-semantic/0.2.0/" in text
