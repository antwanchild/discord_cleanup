"""Exercise the real runtime imports alongside tests using stub dependencies."""

import json
from itertools import product
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml


class RuntimeDependenciesTests(unittest.TestCase):
    def test_runtime_dependencies_import_without_project_stubs(self):
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-c",
                "import discord, dotenv, flask, yaml",
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class PythonVersionSelectionTests(unittest.TestCase):
    def _select_versions(self, dockerfile, *, release=False):
        root = Path(__file__).resolve().parents[1]
        filename = "release-prep.yml" if release else "ci.yml"
        job = "prepare" if release else "python-versions"
        step_id = "python" if release else "versions"
        workflow = yaml.safe_load((root / ".github/workflows" / filename).read_text())
        script = next(
            step["run"]
            for step in workflow["jobs"][job]["steps"]
            if step.get("id") == step_id
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "Dockerfile").write_text(dockerfile)
            output = path / "output"
            env = dict(os.environ)
            env["GITHUB_OUTPUT"] = str(output)
            env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env["PATH"]
            result = subprocess.run(
                ["bash", "-e", "-c", script],
                cwd=path,
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            values = dict(
                line.split("=", 1)
                for line in (output.read_text().splitlines() if output.exists() else [])
            )
        return result, values

    def test_ci_follows_docker_minor_upgrades(self):
        for tag, minor in (("3.15", 15), ("3.16", 16), ("3.17", 17), ("3.16.2", 16)):
            with self.subTest(tag=tag):
                result, output = self._select_versions(f"FROM python:{tag}-slim\n")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(output["default"], f"3.{minor}")
                self.assertEqual(
                    json.loads(output["supported"]),
                    [f"3.{minor - 1}", f"3.{minor}"],
                )

    def test_ci_rejects_missing_preview_or_ambiguous_runtime_tags(self):
        for dockerfile in (
            "FROM ubuntu:latest\n",
            "FROM python:3.16-rc-slim\n",
            "FROM python:3.16.0rc1-slim\n",
            "FROM python:3.15-slim\nFROM python:3.16-slim\n",
        ):
            with self.subTest(dockerfile=dockerfile):
                result, output = self._select_versions(dockerfile)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("stable Python 3 tag", result.stderr)
                self.assertEqual(output, {})

    def test_release_preparation_matches_ci_runtime(self):
        for tag in ("3.15", "3.16.2"):
            with self.subTest(tag=tag):
                dockerfile = f"FROM python:{tag}-slim\n"
                ci_result, ci_output = self._select_versions(dockerfile)
                release_result, release_output = self._select_versions(
                    dockerfile, release=True
                )
                self.assertEqual(ci_result.returncode, 0, ci_result.stderr)
                self.assertEqual(release_result.returncode, 0, release_result.stderr)
                self.assertEqual(release_output["version"], ci_output["default"])

    def test_stable_required_test_check_covers_matrix_failures(self):
        root = Path(__file__).resolve().parents[1]
        jobs = yaml.safe_load((root / ".github/workflows/ci.yml").read_text())["jobs"]
        gate = jobs["tests"]
        self.assertEqual(gate.get("name", "tests"), "tests")
        self.assertEqual(gate["if"], "always()")
        self.assertIn("docker", gate["needs"])
        self.assertTrue(
            any("matrix" in jobs[name].get("strategy", {}) for name in gate["needs"])
        )
        statuses = ("success", "failure", "cancelled", "skipped")
        for matrix_status, docker_status in product(statuses, repeat=2):
            with self.subTest(matrix=matrix_status, docker=docker_status):
                result = subprocess.run(
                    ["bash", "-e", "-c", gate["steps"][0]["run"]],
                    env={
                        **os.environ,
                        "MATRIX_RESULT": matrix_status,
                        "DOCKER_RESULT": docker_status,
                    },
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=False,
                )
                self.assertEqual(
                    result.returncode == 0,
                    matrix_status == docker_status == "success",
                )
