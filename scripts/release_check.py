"""Check that a package is ready to release: ``make release-check PKG=<package>``.

The checks run in order and stop at the first failure, saying what failed. The package
is built in a temporary folder outside the repository, its sdist and wheel checked with the
twine of the upload action, and its wheel installed into a fresh virtual environment there,
the way a user installs it. Nothing is tagged, pushed
or uploaded: when every check passes, the commands a person runs to release are printed.
"""

from __future__ import annotations

import argparse
import configparser
import json
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BACKEND_GROUP = "fmql.search_index"
# Runs the command after it with the variables GitHub Actions sets in every job. The tests
# run with it: Typer, for one, styles help when GITHUB_ACTIONS is set, so a test can fail
# only on CI, and then it fails the check too (ADR 0037).
AS_ON_CI = ["env", "CI=true", "GITHUB_ACTIONS=true"]
# The twine the publish workflows' upload action runs: pypa/gh-action-pypi-publish v1.14.3
# (ADR 0041). Raise it together with the action's pin in .github/workflows/publish-*.yml.
TWINE_VERSION = "7.0.0"


class CheckFailed(Exception):
    """A release check failed; the message says what failed."""


@dataclass(frozen=True)
class Package:
    name: str  # distribution name, also its folder under packages/
    module: str  # import package the wheel must hold
    tag_prefix: str  # the tag that releases version X is f"{tag_prefix}{X}"
    backend: str  # search backend the package registers under BACKEND_GROUP


CORE = Package("fmql", "fmql", "core-v", "grep")
SEMANTIC = Package("fmql-semantic", "fmql_semantic", "semantic-v", "semantic")
PACKAGES = {package.name: package for package in (CORE, SEMANTIC)}


def run(what: str, cmd: list[str], cwd: Path, capture: bool = False) -> str:
    """Run `cmd` in `cwd` and return its stdout if captured; fail naming `what`."""
    print(f"$ {' '.join(cmd)}", flush=True)
    try:
        result = subprocess.run(
            cmd, cwd=cwd, text=True, stdout=subprocess.PIPE if capture else None
        )
    except OSError as e:
        raise CheckFailed(f"{what} failed: {e}") from e
    if result.returncode != 0:
        raise CheckFailed(f"{what} failed (exit code {result.returncode})")
    return result.stdout or ""


def step(title: str) -> None:
    print(f"\n==> {title}", flush=True)


def read_version(package_dir: Path) -> str:
    with open(package_dir / "pyproject.toml", "rb") as f:
        return tomllib.load(f)["project"]["version"]


def check_changelog(changelog: Path, version: str) -> None:
    heading = f"## [{version}]"
    if not changelog.is_file():
        raise CheckFailed(f"{changelog} does not exist: add it with a '{heading}' entry")
    if not any(line.startswith(heading) for line in changelog.read_text().splitlines()):
        raise CheckFailed(f"{changelog} has no entry for {version} (a '{heading}' heading)")


def check_no_tag(repo: Path, tag: str) -> None:
    if run(f"lookup of tag {tag}", ["git", "tag", "--list", tag], repo, capture=True).strip():
        raise CheckFailed(f"the clone already has tag {tag}: bump the version to release")


def build(package: Package, repo: Path, out_dir: Path) -> Path:
    """Build the package's sdist and wheel into `out_dir`; return the wheel."""
    package_dir = repo / "packages" / package.name
    cmd = ["uv", "build", "--no-sources", "--out-dir", str(out_dir), str(package_dir)]
    run(f"build of {package.name}", cmd, repo)
    wheels, sdists = list(out_dir.glob("*.whl")), list(out_dir.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        raise CheckFailed(f"build of {package.name} failed: no single sdist and wheel")
    return wheels[0]


def check_wheel(wheel: Path, package: Package) -> None:
    """Fail unless the wheel holds the package and the entry point of its backend."""
    entry_points = configparser.ConfigParser(delimiters=("=",), interpolation=None)
    with zipfile.ZipFile(wheel) as zf:
        names = zf.namelist()
        for name in names:
            if name.endswith(".dist-info/entry_points.txt"):
                entry_points.read_string(zf.read(name).decode())
    if f"{package.module}/__init__.py" not in names:
        raise CheckFailed(f"{wheel.name} does not hold the {package.module} package")
    if not entry_points.has_option(BACKEND_GROUP, package.backend):
        raise CheckFailed(f"{wheel.name} has no '{package.backend}' entry point in {BACKEND_GROUP}")


def check_metadata(package: Package, dists: Path) -> None:
    """Fail unless the twine of the upload action accepts the sdist and wheel in `dists`."""
    cmd = ["uvx", "--from", f"twine=={TWINE_VERSION}", "twine", "check", "--strict"]
    run(f"twine check of {package.name}", [*cmd, *map(str, sorted(dists.iterdir()))], dists)


def install(wheels: list[Path], venv: Path) -> None:
    """Install the wheels, with their dependencies, into a fresh virtual environment."""
    cwd = venv.parent
    run(
        "creation of a virtual environment",
        ["uv", "venv", "--python", sys.executable, str(venv)],
        cwd,
    )
    python = str(venv / "bin" / "python")
    names = " and ".join(wheel.name for wheel in wheels)
    run(f"install of {names}", ["uv", "pip", "install", "--python", python, *map(str, wheels)], cwd)


def check_backend(listing: str, package: Package, version: str) -> None:
    """Fail unless `fmql list-backends --format json` shows the backend loaded at `version`.

    fmql leaves out a backend whose entry point fails to import, and warns about it on
    stderr, which the terminal shows above the failure.
    """
    try:
        rows = json.loads(listing)
    except json.JSONDecodeError as e:
        raise CheckFailed(f"the output of fmql list-backends is not JSON: {e}") from None
    entry = next((row for row in rows if row["name"] == package.backend), None)
    if entry is None:
        raise CheckFailed(
            f"the '{package.backend}' backend of the installed {package.name} did not load or "
            "is not registered: fmql does not list it; if it failed to load, fmql's warning "
            "above says why"
        )
    if not entry["loaded"]:
        raise CheckFailed(
            f"the '{package.backend}' backend of the installed {package.name} does not load: "
            f"{entry.get('error')}"
        )
    if entry["version"] != version:
        raise CheckFailed(
            f"the installed {package.name} reports version {entry['version']}, not {version}"
        )


def release_check(package: Package, repo: Path, workdir: Path) -> str:
    """Run every check, stopping at the first failure; return the version checked."""
    package_dir = repo / "packages" / package.name
    version = read_version(package_dir)
    tag = package.tag_prefix + version

    step(f"CHANGELOG entry for {package.name} {version}")
    check_changelog(package_dir / "CHANGELOG.md", version)
    step(f"tag {tag} is not in the clone yet")
    check_no_tag(repo, tag)
    step("lint")
    run("lint", ["make", "lint"], repo)
    step("tests, with CI and GITHUB_ACTIONS set as GitHub Actions sets them")
    run("tests", [*AS_ON_CI, "make", "test"], repo)

    # A plugin installed alone would pull fmql from PyPI: install it with this clone's fmql.
    wheels = []
    for built in [CORE] if package is CORE else [CORE, package]:
        step(f"build {built.name} in {workdir}")
        wheel = build(built, repo, workdir / "dist" / built.name)
        check_wheel(wheel, built)
        check_metadata(built, wheel.parent)
        wheels.append(wheel)

    step("install into a fresh virtual environment")
    venv = workdir / "venv"
    install(wheels, venv)
    step(f"the installed {package.name} reports {version} and its backend loads")
    fmql = str(venv / "bin" / "fmql")
    listing = run("fmql list-backends", [fmql, "list-backends", "--format", "json"], workdir, True)
    check_backend(listing, package, version)
    return version


def release_commands(package: Package, version: str) -> str:
    tag = package.tag_prefix + version
    return f"""
Release check passed: {package.name} {version} is ready to release.

Once this branch is merged to main, a person tags and pushes the release:

    git switch main
    git pull --ff-only
    git tag -a {tag} -m "{package.name} {version}"
    git push origin {tag}

The push starts the publish workflow on GitHub Actions: watch it run, then check
https://pypi.org/project/{package.name}/{version}/"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("package", choices=sorted(PACKAGES), help="the package to check")
    package = PACKAGES[parser.parse_args(argv).package]
    with tempfile.TemporaryDirectory(prefix="fmql-release-check-") as tmp:
        try:
            version = release_check(package, REPO, Path(tmp))
        except CheckFailed as e:
            print(f"\nRelease check failed: {e}", file=sys.stderr)
            return 1
    print(release_commands(package, version))
    return 0


if __name__ == "__main__":
    sys.exit(main())
