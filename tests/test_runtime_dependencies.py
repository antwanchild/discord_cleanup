"""Exercise the real runtime imports alongside tests using stub dependencies."""

import subprocess
import sys
import unittest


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
