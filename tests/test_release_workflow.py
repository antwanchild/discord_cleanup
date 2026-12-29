"""Exercise PR release validation against real local Git history and tags."""

import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
import yaml

from scripts.changelog import prepare

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def repository(tmp_path):
    def git(*args):
        return subprocess.run(
            ["git", *args], cwd=tmp_path, check=True, text=True, capture_output=True
        ).stdout.strip()

    git("init", "--initial-branch=main")
    git("config", "user.email", "tests@example.invalid")
    git("config", "user.name", "Release tests")
    (tmp_path / "scripts").mkdir()
    shutil.copyfile(ROOT / "scripts/changelog.py", tmp_path / "scripts/changelog.py")
    (tmp_path / "VERSION").write_text("1.2.3\n")
    (tmp_path / "CHANGELOG.md").write_text(
        "# Changelog\n\n## [Unreleased]\n\n## [v1.2.3] - 2026-12-01\n\n### Fixed\n\n- Earlier fix.\n"
    )
    git("add", ".")
    git("commit", "-m", "Previous release")
    return tmp_path, git, git("rev-parse", "HEAD")


def validate(repository):
    directory, _, base = repository
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    script = workflow["jobs"]["release"]["steps"][-1]["run"]
    return subprocess.run(
        ["bash", "-e", "-o", "pipefail", "-c", script],
        cwd=directory,
        env={
            **os.environ,
            "BASE_SHA": base,
            "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}",
        },
        text=True,
        capture_output=True,
        timeout=30,
    )


def prepare_fix(directory):
    path = directory / "CHANGELOG.md"
    path.write_text(
        path.read_text().replace(
            "## [Unreleased]\n", "## [Unreleased]\n\n### Fixed\n\n- New fix.\n"
        )
    )
    prepare(directory, "1.2.4", "2026-12-29")


def test_original_pr_with_prepared_release_passes(repository):
    directory, _, _ = repository
    prepare_fix(directory)
    result = validate(repository)
    assert result.returncode == 0, result.stdout + result.stderr


def test_documentation_without_release_passes(repository):
    directory, _, _ = repository
    (directory / "README.md").write_text("Documentation correction.\n")
    result = validate(repository)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "will not publish" in result.stdout


def test_existing_tag_blocks_release(repository):
    directory, git, _ = repository
    prepare_fix(directory)
    git("tag", "v1.2.4")
    result = validate(repository)
    assert result.returncode != 0
    assert "already exists" in result.stdout


def test_changelog_changes_cannot_reuse_current_version(repository):
    directory, _, _ = repository
    path = directory / "CHANGELOG.md"
    path.write_text(path.read_text().replace("Earlier fix.", "Different fix."))
    result = validate(repository)
    assert result.returncode != 0
    assert "changed without a version bump" in result.stdout


def test_release_collision_after_another_merge_requires_update(repository):
    directory, git, _ = repository
    prepare_fix(directory)
    git("add", ".")
    git("commit", "-m", "Another PR released first")
    newer_base = git("rev-parse", "HEAD")
    path = directory / "CHANGELOG.md"
    path.write_text(path.read_text().replace("New fix.", "Our different fix."))
    result = validate((directory, git, newer_base))
    assert result.returncode != 0
    assert "changed without a version bump" in result.stdout


def test_cli_bump_prepares_release_in_place(repository):
    directory, _, _ = repository
    path = directory / "CHANGELOG.md"
    path.write_text(
        path.read_text().replace(
            "## [Unreleased]\n", "## [Unreleased]\n\n### Added\n\n- Feature.\n"
        )
    )
    result = subprocess.run(
        [sys.executable, "scripts/changelog.py", "bump", "minor"],
        cwd=directory,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert (directory / "VERSION").read_text() == "1.3.0\n"
    assert validate(repository).returncode == 0
    # Follow-up commits must not silently create another version without notes.
    result = subprocess.run(
        [sys.executable, "scripts/changelog.py", "bump", "patch"],
        cwd=directory,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode != 0
    assert (directory / "VERSION").read_text() == "1.3.0\n"
