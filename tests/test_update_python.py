"""Regression coverage for coordinated, reviewable Python upgrade proposals."""

import io
import json
from urllib.error import URLError
from unittest.mock import patch

import pytest

from scripts.update_python import (
    DOCS,
    main,
    plan_update,
    read_support,
    replace_versions,
    select_versions,
)

HISTORY = "## [v1.0.0] - 2025-01-01\n\n### Changed\n\n- Support Python 3.13.\n"


def release(version, *, stable: object = True, platform="linux", arch="x64"):
    return {
        "version": version,
        "stable": stable,
        "files": [{"platform": platform, "arch": arch}],
    }


def seed(root, *, notes="### Fixed\n\n- Preserve message retention."):
    (root / ".python-version").write_text("3.15\n")
    (root / ".python-versions.json").write_text('["3.14", "3.15"]\n')
    (root / "Dockerfile").write_text("FROM python:3.15-slim\nCOPY *.py .\n")
    for path in DOCS:
        destination = root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            "Support 3.14 and 3.15; 3.13 and older are unsupported.\n"
            "Use python3.15 -m venv .venv.\n"
        )
    (root / "CHANGELOG.md").write_text(
        f"# Changelog\n\n## [Unreleased]\n\n{notes}\n\n{HISTORY}"
    )
    (root / "VERSION").write_text("1.0.0\n")


def snapshot(root):
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }


def test_select_versions_ignores_previews_old_security_patches_and_missing_ci_builds():
    manifest = [
        release("3.15.1"),
        release("3.9.99"),
        release("3.16.0-rc.1"),
        release("3.17.0", stable=False),
        release("3.18.0", stable="true"),
        release("3.19.0", platform="darwin"),
        release("3.20.0", arch="x64-freethreaded"),
        release("3.14.9"),
        release("3.15.2"),
        {"stable": True, "version": "3.21.0", "files": None},
        None,
    ]
    assert select_versions(manifest) == ["3.14", "3.15"]


@pytest.mark.parametrize(
    "manifest",
    [None, {}, [], [release("3.15.0")], [release("3.14.0"), release("3.16.0")]],
)
def test_incomplete_or_inconsistent_release_metadata_is_rejected(manifest):
    with pytest.raises(ValueError):
        select_versions(manifest)


def test_proposal_updates_all_version_references_without_changing_release_history(
    tmp_path,
):
    seed(tmp_path)
    original = snapshot(tmp_path)
    changes = plan_update(tmp_path, ["3.15", "3.16"])
    assert snapshot(tmp_path) == original
    assert changes[".python-version"] == "3.16\n"
    assert json.loads(changes[".python-versions.json"]) == ["3.15", "3.16"]
    assert changes["Dockerfile"] == "FROM python:3.16-slim\nCOPY *.py .\n"
    for path in DOCS:
        assert "Support 3.15 and 3.16; 3.14 and older" in changes[path]
        assert "python3.16 -m venv" in changes[path]
    assert (
        "Update supported Python versions to 3.15 and 3.16" in changes["CHANGELOG.md"]
    )
    assert "Preserve message retention." in changes["CHANGELOG.md"]
    assert changes["CHANGELOG.md"].endswith(HISTORY)
    assert "VERSION" not in changes


def test_existing_unreleased_python_note_is_updated_in_place(tmp_path):
    seed(
        tmp_path, notes="### Changed\n\n- Support Python 3.14 and 3.15 in Docker 3.15."
    )
    notes = plan_update(tmp_path, ["3.15", "3.16"])["CHANGELOG.md"]
    assert "- Support Python 3.15 and 3.16 in Docker 3.16." in notes
    assert "Update supported Python versions" not in notes
    assert notes.endswith(HISTORY)


def test_patch_releases_do_not_open_a_minor_upgrade_proposal(tmp_path):
    seed(tmp_path)
    versions = select_versions([release("3.14.999"), release("3.15.999")])
    assert plan_update(tmp_path, versions) == {}


@pytest.mark.parametrize(
    "versions", [["3.13", "3.14"], ["3.15", "3.17"], ["3.16"], ["3.16", "3.15"]]
)
def test_downgrades_and_invalid_support_ranges_cannot_change_files(tmp_path, versions):
    seed(tmp_path)
    original = snapshot(tmp_path)
    with pytest.raises(ValueError):
        plan_update(tmp_path, versions)
    assert snapshot(tmp_path) == original


@pytest.mark.parametrize(
    ("path", "content"),
    [
        ("Dockerfile", "FROM python:3.14-slim\n"),
        (".python-version", "3.15; echo unexpected\n"),
        (".python-versions.json", '["3.13", "3.15"]'),
        ("CHANGELOG.md", "# Changelog\nNo Unreleased section\n"),
    ],
)
def test_configuration_drift_is_rejected_before_any_file_is_written(
    tmp_path, path, content
):
    seed(tmp_path)
    (tmp_path / path).write_text(content)
    original = snapshot(tmp_path)
    with pytest.raises(ValueError):
        plan_update(tmp_path, ["3.15", "3.16"])
    assert snapshot(tmp_path) == original


def test_version_replacement_is_simultaneous_and_preserves_patch_numbers():
    assert (
        replace_versions(
            "3.14, 3.15, python3.15, and historical patch 3.15.3",
            {"3.14": "3.15", "3.15": "3.16"},
        )
        == "3.15, 3.16, python3.16, and historical patch 3.15.3"
    )


def test_cli_preview_and_apply_are_idempotent(tmp_path, monkeypatch, capsys):
    root = tmp_path / "checkout"
    root.mkdir()
    seed(root)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps([release("3.15.3"), release("3.16.0")]))
    output = tmp_path / "github-output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    args = ["--root", str(root), "update", "--manifest", str(manifest)]
    original = snapshot(root)
    assert main([*args, "--dry-run"]) == 0
    assert snapshot(root) == original
    assert "FROM python:3.16-slim" in capsys.readouterr().out
    assert "changed=true" in output.read_text()
    assert main(args) == 0
    assert read_support(root) == ("3.16", ["3.15", "3.16"])
    applied = snapshot(root)
    assert main(args) == 0
    assert snapshot(root) == applied
    assert output.read_text().endswith("changed=false\n")
    assert main(["--root", str(root), "matrix"]) == 0
    assert 'supported=["3.15", "3.16"]' in output.read_text()


@pytest.mark.parametrize("failure", [URLError("offline"), b"not JSON"])
def test_release_fetch_failures_leave_files_untouched(
    tmp_path, monkeypatch, capsys, failure
):
    seed(tmp_path)
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    original = snapshot(tmp_path)
    with patch("scripts.update_python.urlopen") as fetch:
        if isinstance(failure, Exception):
            fetch.side_effect = failure
        else:
            fetch.return_value = io.BytesIO(failure)
        assert main(["--root", str(tmp_path), "update"]) == 1
    assert "Python update failed" in capsys.readouterr().err
    assert snapshot(tmp_path) == original
