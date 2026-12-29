# Discord Cleanup Bot

An automated Discord bot that cleans up old messages from configured channels on a schedule. Built for homelab setups running services like Plex, Radarr, Sonarr, and similar tools that generate frequent notifications.

> **Just want to run the bot?** See [SETUP.md](docs/SETUP.md) for a quick start guide.
> **API reference?** See [API.md](docs/API.md) for all endpoints, parameters, and response examples.

---

## Repository Structure

```
/
├── cleanup_bot.py                  # Entry point — bot setup, tasks, events
├── config.py                       # Constants, env loading, file creation, logging
├── stats.py                        # Stats load, save, update, reset, migration
├── utils.py                        # Health, uptime, next run, log setup, env updates
├── notifications.py                # Discord embed notifications
├── cleanup.py                      # Core cleanup logic, channel map, validation
├── commands.py                     # Core slash commands — run, status, reload, logs, etc.
├── commands_stats.py               # Stats slash commands — view, reset
├── config_backups.py               # Backup discovery, env snapshots, restore helpers
├── config_channels.py              # channels.yml reload, preview, save, restore helpers
├── config_settings.py              # Runtime env update helpers for config settings
├── web.py                          # Flask web UI — page routes and server thread
├── api.py                          # Flask Blueprint — read-only /api/* endpoints
├── admin.py                        # Flask Blueprint — mutating /admin/* endpoints
├── file_utils.py                   # Atomic text/JSON file helpers
├── validation.py                   # Shared validation for env values and channels.yml
├── templates/                      # Jinja2 HTML templates for web UI
│   ├── base.html                   # Base layout — nav, theme system, toast
│   ├── index.html                  # Dashboard — status, stats, run controls
│   ├── config.html                 # Config editor — settings and channels.yml
│   ├── schedule.html               # Schedule management
│   ├── stats.html                  # Statistics — summary, detail, grouped views
│   └── logs.html                   # Log viewer
├── tests/                          # Regression coverage for config, schedule, and locks
├── healthcheck.py                  # Docker health check script
├── entrypoint.sh                   # PUID/PGID entrypoint script
├── requirements.txt                # Python dependencies
├── Dockerfile                      # Docker image definition
├── VERSION                         # Current version number
├── LICENSE                         # MIT License
├── SECURITY.md                     # Security policy and vulnerability reporting
├── channels.example.yml            # Example channels.yml configuration
├── discord_cleanup.xml             # Unraid Docker template
├── icon.png                        # Bot icon
├── docs/
│   ├── SETUP.md                    # Setup and configuration guide
│   └── API.md                      # API reference
└── .github/
    ├── dependabot.yml
    ├── pull_request_template.md
    ├── ISSUE_TEMPLATE/
    │   ├── bug_report.yml
    │   └── feature_request.yml
    └── workflows/
        ├── ci.yml                     # Validation on PRs and feature-branch pushes
        ├── release-prep.yml            # Create a release branch and prep VERSION/CHANGELOG
        ├── docker-publish.yml          # Build and publish workflow after merge
        ├── discord-notify.yml          # Build success/failure notifications
        ├── dependabot-notify.yml       # Dependabot PR notifications
        ├── dependabot-automerge.yml    # Auto-merge patch and minor Dependabot PRs
        ├── pr-notify.yml               # PR opened/merged/closed notifications
        └── github-notify.yml           # Stars, forks, and issue notifications
```

---

## CI/CD Pipeline

Dependabot PR notifications use `pull_request` events and require `DISCORD_WEBHOOK_URL` in both repository **Settings → Secrets and variables → Actions** and **Settings → Secrets and variables → Dependabot**. Use the same Discord webhook value in both stores: Dependabot-triggered runs receive Dependabot secrets, while human-triggered merges receive Actions secrets. Missing webhooks produce a warning and skip delivery; HTTP delivery failures fail the notification job. Only PRs authored by `dependabot[bot]` notify when opened or merged. This workflow does not require enabling `pull_request_target` in the repository Actions policy.

Pull requests, reusable release checks, and manual CI runs validate changes by:

1. Running `actionlint` — validates all workflow files for syntax, expressions, and shellcheck compliance
2. Checking Black formatting and Pyright types
3. Running `py_compile` syntax checks — blocks the workflow on syntax errors
4. Running the full `pytest` suite on the Dockerfile's Python minor version and the previous minor, including real runtime dependency imports and jq formatter checks
5. Building the Docker image without publishing it and verifying its Python version and dependency imports with networking disabled
6. Running `ruff` lint and security checks — warns on issues, build continues

Run the suite in an environment matching the Python version in [Dockerfile](Dockerfile).
CI derives its default and supported-version matrix from that image tag:

```sh
python -m pip install -r requirements-test.txt
python -m pytest -q --durations=10
```

Use `release-prep.yml` from the GitHub Actions tab when you are ready to create a release branch. It:

1. Reads the current `VERSION` from `main`
2. Bumps `VERSION` based on the selected patch, minor, or major release type
3. Moves the categorized `[Unreleased]` notes into a dated `[vX.Y.Z]` section and creates a fresh `[Unreleased]` section; empty notes stop release preparation
4. Creates and pushes a `release/<version>` branch for you
5. Adds a direct release PR link to the workflow summary, so the PR comes from your account instead of `github-actions[bot]`

Once that PR changes `VERSION` on `main`, `docker-publish.yml` takes over:

1. Validates that `VERSION` changed, its tag does not already exist, and matching categorized release notes exist in `CHANGELOG.md`
2. Builds and pushes the Docker image to GHCR with `:latest` and `:version` tags
3. Creates a GitHub Release for the merged version
4. Cleans up old GHCR images keeping the last 10
5. Posts a success or failure notification to Discord

Only pushes to `main` that change `VERSION` trigger publishing. Ordinary code and documentation merges accumulate for the next release and run PR checks without republishing the current version. Release tags point to the exact commit built. The last 10 GitHub Releases and GHCR images are retained; `CHANGELOG.md` preserves the full history.

Workflow linting runs in CI using `actionlint`, which validates YAML syntax, expression correctness, and shellcheck compliance across all `.github/workflows/` files.

---

## Local Development Checks

Use the Python minor version selected by [Dockerfile](Dockerfile) for development.
Install that interpreter, create an environment, install the pinned development
dependencies, and install both Git hooks. Recreate the environment when the
Dockerfile moves to a new Python minor version:

```bash
bot_python_version=$(sed -nE 's/^FROM python:(3\.[0-9]+)(\.[0-9]+)?-slim$/\1/p' Dockerfile)
"python${bot_python_version}" -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pre_commit install
```

For checkouts on shared or network filesystems, create the environment on local
disk instead and activate it while working in the checkout. If Ruff cache writes
fail on that filesystem, set `RUFF_CACHE_DIR` to a local directory as well.

Keep that environment active when committing or pushing. The hooks use its Python
and the tool versions pinned in `requirements-dev.txt`; no global tools are needed.
Run the install command again in existing clones to enable the new pre-push hook.
Install `jq` locally as well so the Discord formatter tests run without skips.

Before each commit, hooks trim trailing whitespace, fix final newlines, validate
YAML, format Python with Black, run Ruff's `F` checks, and run Pyright. Markdown's
two-space line breaks are preserved. If a formatter changes files, review and
stage those edits before committing again.

Before each push, the full test suite runs once, including pushes that only change
documentation or templates. It does not run during commits. To run either stage
manually:

```bash
python -m pre_commit run --all-files
python -m pre_commit run --all-files --hook-stage pre-push
```

GitHub Actions verifies formatting, type checks, tests, and the Docker build on
pull requests. These checks can also be started manually from the CI workflow.

The runtime import test uses a fresh interpreter with the installed dependencies,
so tests that stub Discord cannot hide Python compatibility problems in those
libraries. The Docker smoke check bypasses the entrypoint and disables networking;
it verifies imports without starting the bot or touching a Discord server. Keep
the Docker base image as the single source for Python version selection.

### Python version support

The Python 3 minor version in [Dockerfile](Dockerfile) is the default for Docker,
development, and release tooling. Source installs also support the immediately
previous minor version. CI derives both versions from the image tag and runs the
entire regression suite and real dependency import check on each. Older versions
and prerelease interpreters are outside the project's support scope.

Dependabot checks the Python Docker tag weekly. When it proposes a new minor
version, CI automatically tests that version and its predecessor. No separate
version file or custom upgrade workflow needs updating. Existing Dependabot
review and auto-merge rules apply to these PRs.

CI selects the latest available patch in each requested series using
`check-latest: true`. Existing virtual environments and deployed containers do
not upgrade automatically. Major Python changes require reviewing this support
policy and the CI image-tag parser.

The version-specific test jobs feed a stable `tests` check. Branch protection can
require that name without changing rules whenever the supported versions change;
the check requires both the matrix and Docker build/import checks to succeed.
Failures, cancellations, and skipped prerequisites make it fail.

---

## Release Prep Conventions

The release-prep workflow is started manually from GitHub Actions, and you choose the bump type there:

- **Patch** — bug fixes, log improvements, formatting tweaks
- **Minor** — new features, new `.env` variables, new `channels.yml` options, new slash commands
- **Major** — breaking changes that require updates to `.env` or `channels.yml`

Every meaningful PR should include a concise, user-facing entry under `## [Unreleased]` in `CHANGELOG.md`. Describe the behavior and why it matters, rather than copying commit messages. Minor typo corrections do not need an entry.

Use Kometa-style categories: `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`, `Requirements`, `Performance`, and `Docs`. Only include sections with entries, using `- ` bullets. For example:

```markdown
## [Unreleased]

### Fixed

- Restore the previous channel settings when a configuration save fails.
```

Release preparation automatically renames these notes to `## [vX.Y.Z] - YYYY-MM-DD` (UTC date), inserts a fresh `[Unreleased]` section, and updates `VERSION` on the release branch. Review the notes in the release PR before merging. Empty notes and duplicate or non-increasing versions are rejected; commit messages are no longer used as a fallback. Publishing copies that version's section into the GitHub Release and fails if the notes are missing. Existing historical entries retain their original format.

To check the prepared release notes locally, run `python3 scripts/changelog.py notes X.Y.Z`. To preview release preparation in a disposable checkout, run `python3 scripts/changelog.py prepare X.Y.Z`; this edits `VERSION` and `CHANGELOG.md`.

---

## GitHub Notifications

Five separate workflows post to a Discord webhook (`DISCORD_WEBHOOK_URL` secret):

- **`discord-notify.yml`** — fires after `docker-publish.yml` completes, posts build success or failure with version, commit message, author, duration, run link, and commit SHA
- **`dependabot-notify.yml`** — fires when Dependabot opens or merges a PR
- **`dependabot-automerge.yml`** — automatically approves and merges patch and minor Dependabot PRs, comments on major updates for manual review
- **`pr-notify.yml`** — fires when any non-Dependabot PR is opened, reopened, merged, or closed without merging
- **`github-notify.yml`** — fires on stars, forks, new issues, and issue comments


### Required Secret

| Secret | Description |
|--------|-------------|
| `DISCORD_WEBHOOK_URL` | Discord webhook URL for build and PR notifications |

---

## Web UI and API

The web UI can sit behind a reverse proxy such as Authentik, but it still defaults to binding on `0.0.0.0` so the published Docker port works out of the box. Mutating admin routes live under `/admin/*` while read-only routes live under `/api/*`. `channels.yml` backups and stats/last-run backups are pruned automatically after their configured retention windows, which default to 10 days. `channels.yml` backups live under `/config/backups/channels/`, while generated data backups live under `/config/data/backups/stats/` and `/config/data/backups/last-run/`. The Logs page now includes search and level filters for the visible log file.

The Config page supports preview-before-save for `channels.yml`, validate-before-save, per-report grouping controls, a dry run from the preview modal, and restoring `channels.yml` or `.env.discord_cleanup` from recent backups. Schema errors include line and column details when possible. Saving or restoring `channels.yml` creates a backup before replacing the live file, and `.env` backups are created when a `.env` setting is saved or restored. `channels.yml` also supports per-channel report overrides such as `report_group`, `report_individual`, and `report_exclude`, and the shipped [channels.example.yml](channels.example.yml) includes examples of each.

The Stats page includes a per-channel history timeline plus a click-through drilldown, a monthly report snapshot panel for checking the resolved Discord report data, the Schedule page supports blackout dates and weekday skips, and the Audit page provides a read-only retention review of the live cleanup configuration.

The Audit page also lists text channels known to the bot by Discord category, with watched, excluded, and unwatched counts and an **Unwatched only** filter. Watched channels show effective retention and whether configuration is direct or inherited. Coverage refreshes when the page loads; it requires a connected bot and does not include channels absent from its Discord cache, threads, or non-text channels. This view does not change cleanup settings or verify cleanup permissions.

The dashboard also shows the active cleanup run owner when a run is in progress, which makes it easier to tell whether a scheduler, slash command, or web action is holding the cleanup lock. It now also surfaces the most recent startup path-check results and recent notification fallback activity. The Stats page shows the 10 most recent stats backups and the 10 most recent last-run backups, plus `channels.yml` backups, and the API exposes them at `GET /api/backups/stats`, `GET /api/backups/channels`, and `GET /api/monthly-report-source`.

Regression tests cover validation, schedule persistence, config reloads, and run-lock behavior. See the `tests/` directory for the current suite.

---

## Docker Image Labels

The image is built with the following OCI labels:

| Label | Value |
|-------|-------|
| `org.opencontainers.image.version` | Version number e.g. `4.5.0` |
| `org.opencontainers.image.created` | Build timestamp |
| `org.opencontainers.image.title` | `Discord Cleanup Bot` |
| `org.opencontainers.image.description` | `Automated Discord message cleanup bot` |
| `org.opencontainers.image.source` | GitHub repo URL |
| `org.opencontainers.image.authors` | `antwanchild` |

---

## Dependabot

Dependabot is configured to check for updates weekly across three ecosystems:

- `pip` — Python dependencies
- `github-actions` — GitHub Actions versions
- `docker` — Base image updates

Patch and minor updates are automatically merged via `dependabot-automerge.yml`. Major updates open a PR with a comment requesting manual review.

Python base-image updates use the same Docker updater. CI derives Python
compatibility checks from the proposed image tag, so version changes do not need
to be repeated in another file.

---

## Unraid

An Unraid Docker template is included at `discord_cleanup.xml`. To install on Unraid:

1. Go to **Docker → Add Container**
2. Paste the template URL in the **Template URL** field:
   ```
   https://raw.githubusercontent.com/antwanchild/discord_cleanup/main/discord_cleanup.xml
   ```
3. Fill in your bot token and channel IDs
4. Click **Apply**

---

## Version History

See [Releases](../../releases) for full changelog.
