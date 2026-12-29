"""Exercise the workflow's shell and jq payload without sending notifications."""

import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest
import yaml

WORKFLOW = (
    Path(__file__).resolve().parents[1] / ".github/workflows/dependabot-notify.yml"
)


@pytest.fixture
def notification_runner(tmp_path):
    if not shutil.which("jq"):
        pytest.skip("jq is required for Discord payload checks")
    step = yaml.safe_load(WORKFLOW.read_text())["jobs"]["notify"]["steps"][0]
    curl = tmp_path / "curl"
    curl.write_text(
        "#!/bin/bash\n"
        'printf "%s\\n" "$@" > "$CURL_ARGUMENTS"\n'
        "while [[ $# -gt 0 ]]; do\n"
        '  if [[ "$1" == "--data-binary" ]]; then\n'
        '    printf "%s" "$2" > "$PAYLOAD_FILE"\n'
        "    break\n"
        "  fi\n"
        "  shift\n"
        "done\n"
        'exit "${CURL_EXIT_CODE:-0}"\n'
    )
    curl.chmod(0o755)
    payload = tmp_path / "payload.json"
    arguments = tmp_path / "curl-arguments"

    def run(**overrides):
        env = {
            **os.environ,
            "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
            "DISCORD_WEBHOOK": "https://example.invalid/webhook",
            "PR_ACTION": "opened",
            "PR_TITLE": 'Update "library"\n$(touch should-not-exist) `echo unsafe` @everyone',
            "PR_URL": "https://github.com/example/repository/pull/123",
            "PAYLOAD_FILE": str(payload),
            "CURL_ARGUMENTS": str(arguments),
            **overrides,
        }
        result = subprocess.run(
            [
                "bash",
                "--noprofile",
                "--norc",
                "-e",
                "-o",
                "pipefail",
                "-c",
                step["run"],
            ],
            env=env,
            cwd=tmp_path,
            text=True,
            capture_output=True,
        )
        return result, payload, arguments

    return run


@pytest.mark.parametrize(
    "action,label,color",
    [("opened", "Opened", 16753920), ("closed", "Merged", 3066993)],
)
def test_notification_payload(notification_runner, action, label, color):
    result, path, arguments = notification_runner(PR_ACTION=action)
    assert result.returncode == 0, result.stderr
    payload = json.loads(path.read_text())
    embed = payload["embeds"][0]
    assert embed["title"].endswith(label)
    assert embed["color"] == color
    assert payload["allowed_mentions"] == {"parse": []}
    assert "$(touch should-not-exist)" in embed["fields"][0]["value"]
    assert not (path.parent / "should-not-exist").exists()
    assert (
        embed["fields"][1]["value"]
        == "[View PR](https://github.com/example/repository/pull/123)"
    )
    assert "--fail-with-body" in arguments.read_text()
    assert "--max-time\n30" in arguments.read_text()


def test_missing_webhook_skips_delivery(notification_runner):
    result, payload, arguments = notification_runner(DISCORD_WEBHOOK="")
    assert result.returncode == 0
    assert "::warning::" in result.stdout
    assert "Actions and Dependabot secrets" in result.stdout
    assert not payload.exists()
    assert not arguments.exists()


def test_http_failure_fails_job(notification_runner):
    result, _, _ = notification_runner(CURL_EXIT_CODE="22")
    assert result.returncode == 22


def test_long_title_fits_discord_field_limit(notification_runner):
    result, path, _ = notification_runner(PR_TITLE="x" * 1100)
    assert result.returncode == 0
    assert len(json.loads(path.read_text())["embeds"][0]["fields"][0]["value"]) == 1024
