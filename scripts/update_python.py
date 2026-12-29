"""Propose coordinated Python support updates from stable CI-ready releases."""

import argparse
import difflib
import json
import os
from pathlib import Path
import re
import sys
from urllib.request import urlopen

from file_utils import atomic_write_text
from scripts.changelog import section

MANIFEST_URL = "https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json"
DOCS = ("README.md", "AGENTS.md", "SECURITY.md", "docs/SETUP.md")


def minor(value: object) -> tuple[int, int]:
    if not isinstance(value, str) or not re.fullmatch(r"3\.([1-9]\d*)", value):
        raise ValueError(f"Invalid Python minor version: {value!r}")
    major, number = value.split(".")
    return int(major), int(number)


def validate_support(default: str, versions: object) -> list[str]:
    if not isinstance(versions, list) or len(versions) != 2:
        raise ValueError("Python support must contain exactly two minor versions")
    parsed = [minor(version) for version in versions]
    if parsed[1][1] != parsed[0][1] + 1 or minor(default) != parsed[-1]:
        raise ValueError(
            "Support must be consecutive, with the newest version as default"
        )
    return [f"{major}.{number}" for major, number in parsed]


def read_support(root: Path) -> tuple[str, list[str]]:
    default = (root / ".python-version").read_text().strip()
    versions = validate_support(
        default, json.loads((root / ".python-versions.json").read_text())
    )
    if not re.search(
        rf"^FROM python:{re.escape(default)}-slim$",
        (root / "Dockerfile").read_text(),
        re.MULTILINE,
    ):
        raise ValueError("Docker's Python base image must match .python-version")
    return default, versions


def select_versions(manifest: object) -> list[str]:
    """Select the latest two stable CPython series available for Linux x64 CI."""
    if not isinstance(manifest, list):
        raise ValueError("Python release manifest must be a list")
    versions = set()
    for release in manifest:
        if not isinstance(release, dict) or release.get("stable") is not True:
            continue
        version = release.get("version")
        if not isinstance(version, str) or not re.fullmatch(r"3\.\d+\.\d+", version):
            continue
        files = release.get("files")
        if not isinstance(files, list) or not any(
            isinstance(file, dict)
            and file.get("platform") == "linux"
            and file.get("arch") == "x64"
            for file in files
        ):
            continue
        versions.add(minor(".".join(version.split(".")[:2])))
    selected = [f"{major}.{number}" for major, number in sorted(versions)[-2:]]
    if len(selected) != 2:
        raise ValueError("Release manifest must contain two stable CI-ready series")
    return validate_support(selected[-1], selected)


def fetch_manifest() -> object:
    with urlopen(MANIFEST_URL, timeout=30) as response:
        return json.load(response)


def replace_versions(text: str, replacements: dict[str, str]) -> str:
    return re.sub(
        r"(?<![\d.])3\.\d+(?!\d|\.\d)",
        lambda match: replacements.get(match.group(), match.group()),
        text,
    )


def update_changelog(
    text: str, replacements: dict[str, str], versions: list[str]
) -> str:
    start, end, notes = section(text, "## [Unreleased]")
    lines = notes.splitlines()
    found = False
    for index, line in enumerate(lines):
        if line.startswith(
            ("- Support Python ", "- Update supported Python versions to ")
        ):
            lines[index] = replace_versions(line, replacements)
            found = True
    notes = "\n".join(lines)
    if not found:
        entry = (
            f"- Update supported Python versions to {versions[0]} and {versions[1]}, "
            f"with Python {versions[-1]} included in Docker."
        )
        changed = re.search(r"^### Changed$", notes, re.MULTILINE)
        if changed:
            notes = notes[: changed.end()] + f"\n\n{entry}" + notes[changed.end() :]
        else:
            notes = f"### Changed\n\n{entry}\n\n{notes}".strip()
    return text[:start] + f"## [Unreleased]\n\n{notes}\n\n" + text[end:]


def plan_update(root: Path, versions: list[str]) -> dict[str, str]:
    if len(versions) != 2:
        raise ValueError("Python support must contain exactly two minor versions")
    versions = validate_support(versions[-1], versions)
    default, current = read_support(root)
    if minor(versions[-1]) < minor(default):
        raise ValueError("Refusing to downgrade the default Python version")
    if versions == current:
        return {}

    # Read and validate the entire proposal before writing any file.
    paths = ("Dockerfile", *DOCS, "CHANGELOG.md")
    originals = {path: (root / path).read_text() for path in paths}
    previous_floor = f"3.{minor(current[0])[1] - 1}"
    next_floor = f"3.{minor(versions[0])[1] - 1}"
    replacements = dict(zip(current, versions)) | {previous_floor: next_floor}
    changes = {
        ".python-version": versions[-1] + "\n",
        ".python-versions.json": json.dumps(versions) + "\n",
        "Dockerfile": originals["Dockerfile"].replace(
            f"FROM python:{default}-slim\n", f"FROM python:{versions[-1]}-slim\n", 1
        ),
        **{path: replace_versions(originals[path], replacements) for path in DOCS},
        "CHANGELOG.md": update_changelog(
            originals["CHANGELOG.md"], replacements, versions
        ),
    }
    return {
        path: content
        for path, content in changes.items()
        if content != (root / path).read_text()
    }


def emit_outputs(versions: list[str], changed: bool = False) -> None:
    values = {
        "supported": json.dumps(versions),
        "supported-text": " and ".join(versions),
        "default": versions[-1],
        "changed": str(changed).lower(),
    }
    if output := os.environ.get("GITHUB_OUTPUT"):
        with open(output, "a") as stream:
            for name, value in values.items():
                stream.write(f"{name}={value}\n")
    print(f"Supported Python: {values['supported-text']}; default: {values['default']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("matrix", help="Validate and emit the supported CI matrix")
    update = commands.add_parser(
        "update", help="Propose the latest stable Python series"
    )
    update.add_argument("--manifest", type=Path, help="Use an offline release manifest")
    update.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "matrix":
            _, versions = read_support(args.root)
            emit_outputs(versions)
            return 0
        manifest = (
            json.loads(args.manifest.read_text()) if args.manifest else fetch_manifest()
        )
        versions = select_versions(manifest)
        changes = plan_update(args.root, versions)
        for path, content in changes.items():
            if args.dry_run:
                print(
                    "".join(
                        difflib.unified_diff(
                            (args.root / path).read_text().splitlines(keepends=True),
                            content.splitlines(keepends=True),
                            fromfile=path,
                            tofile=path,
                        )
                    ),
                    end="",
                )
            else:
                atomic_write_text(str(args.root / path), content)
        emit_outputs(versions, bool(changes))
        if not changes:
            print("Python support is already current; no upgrade PR is needed.")
        return 0
    except (OSError, ValueError) as error:
        print(f"Python update failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
