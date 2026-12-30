# Changelog

## [Unreleased]

## [v5.12.4] - 2026-12-30

### Fixed

- Show deep-clean start, periodic progress, and completion or partial-stop details in logs so long-running channel cleanup no longer appears idle.

## [v5.12.3] - 2026-12-29

### Fixed

- Open the Audit page with unwatched channels selected, apply coverage filters with a single click, and provide a clear link back to all channels.

## [v5.12.2] - 2026-12-29

### Changed

- Prepare versions and release notes in the original feature or fix PR, with pre-merge validation, so one merge publishes the release without a second PR.

## [v5.12.1] - 2026-12-29

### Fixed

- Run Dependabot Discord notifications without the blocked pull-request-target trigger, identify updates by PR author, and skip unavailable webhooks with setup guidance.

## [v5.12.0] - 2026-12-29

### Added

- Show watched, excluded, and unwatched text channels by Discord category on the Audit page, with coverage counts and an unwatched-only filter to find cleanup gaps.

### Changed

- Test the Docker image's Python minor version and its predecessor on every PR, including real dependency imports and Docker builds. Development and release tooling follow the Dockerfile, so Dependabot's Python upgrades automatically update compatibility checks.

- Maintain categorized release notes alongside changes and automatically roll them into a dated release during release preparation.

### Fixed

- Preserve the required `tests` check when running multiple Python versions, so pull requests do not wait for a check name that is no longer reported.

- Clean all eligible old messages and count every batch in dry-run previews, including channels with retention longer than two weeks.
- Stop cleanup on deletion failures, preserve partial deletion totals, and report errors accurately instead of retrying indefinitely or showing success.
- Honor blackout dates and weekdays in the next-run display and show when all scheduled runs are paused.

- Format Discord release summaries with readable category labels and bullets, without raw Markdown headings, and truncate long notes at complete lines.

- Publish versioned images and GitHub Releases only when VERSION changes, preventing ordinary merges from republishing stale release notes.

### Docs

- Add shared coding-agent guidance for development checks, changelog entries, releases, and pull request cleanup.

## 5.11.101 - 2026-07-02

### Changes
- Release 5.11.101


## 5.11.100 - 2026-07-02

### Changes
- Remove bot-authored PR creation
- Prepare release v5.11.99
- Clarify workflow lint trigger scope
- Prepare release v5.11.98
- Tweak release prep docs


## 5.11.99 - 2026-07-02

### Changes
- Clarify workflow lint trigger scope
- Prepare release v5.11.98
- Tweak release prep docs


## 5.11.98 - 2026-07-02

### Changes
- Tweak release prep docs


## 5.11.97 - 2026-07-02

### Changes
- Adjust release prep for push-based branch flow
- Refactor release workflow for protected main


## 5.11.96 - 2026-07-02

### Changes
- Document monthly snapshot inspection


## 5.11.95 - 2026-07-02

### Changes
- Prevent stale monthly comparisons


## 5.11.94 - 2026-07-01

### Changes
- Fix monthly report formatting


## 5.11.93 - 2026-07-01

### Changes
- Prune old monthly report snapshots


## 5.11.92 - 2026-07-01

### Changes
- Use month-scoped monthly report snapshots


## 5.11.91 - 2026-07-01

### Changes
- Protect monthly report source comparison


## 5.11.90 - 2026-07-01

### Changes
- Refresh monthly report source on repair


## 5.11.89 - 2026-07-01

### Changes
- Refresh monthly snapshot on repair


## 5.11.88 - 2026-07-01

### Changes
- Fix monthly report snapshot selection


## 5.11.87 - 2026-07-01

### Changes
- Prefer live stats for monthly reports


## 5.11.86 - 2026-07-01

### Changes
- Wrap monthly report test name


## 5.11.85 - 2026-07-01

### Changes
- Keep monthly cache authoritative


## 5.11.84 - 2026-07-01

### Changes
- Keep current monthly report cache


## 5.11.83 - 2026-07-01

### Changes
- Tidy monthly report signature check


## 5.11.82 - 2026-07-01

### Changes
- Wrap monthly report signature check


## 5.11.81 - 2026-07-01

### Changes
- Fix stale monthly report cache


## 5.11.80 - 2026-07-01

### Changes
- Add Docker build cache to publish workflow


## 5.11.79 - 2026-07-01

### Changes
- Repair stale monthly report comparison


## 5.11.78 - 2026-07-01

### Changes
- Fix monthly catchup test expectation


## 5.11.77 - 2026-06-29

### Changes
- Auto bump version to 5.11.76 [skip ci]


## 5.11.76 - 2026-06-29

### Changes
- Bump actions/setup-python from 5 to 6
- Bumps [actions/setup-python](https://github.com/actions/setup-python) from 5 to 6.
- [Release notes](https://github.com/actions/setup-python/releases)
- [Commits](https://github.com/actions/setup-python/compare/v5...v6)
- ---
- updated-dependencies:
- dependency-name: actions/setup-python
- dependency-version: '6'
- dependency-type: direct:production
- update-type: version-update:semver-major
- ...
- Signed-off-by: dependabot[bot] <support@github.com>


## 5.11.75 - 2026-06-23

### Changes
- Remove Black autoformat workflow


## 5.11.74 - 2026-06-23

### Changes
- Add pre-commit hooks


## 5.11.73 - 2026-06-23

### Changes
- Layer sticky breakdown headers above rows


## 5.11.72 - 2026-06-23

### Changes
- Restore sticky breakdown headers


## 5.11.71 - 2026-06-23

### Changes
- Restore drilldown arrow and unstick headers


## 5.11.70 - 2026-06-23

### Changes
- Make breakdown header opaque


## 5.11.69 - 2026-06-23

### Changes
- Simplify drilldown selector arrow


## 5.11.68 - 2026-06-23

### Changes
- Fix sticky breakdown header overlap


## 5.11.67 - 2026-06-23

### Changes
- Fix drilldown selector chevron spacing


## 5.11.66 - 2026-06-23

### Changes
- Add scrollbox breakdown views


## 5.11.65 - 2026-06-23

### Changes
- Polish drilldown dashboard chrome


## 5.11.64 - 2026-06-23

### Changes
- Polish drilldown selector


## 5.11.63 - 2026-06-23

### Changes
- Use iframe for drilldown refresh


## 5.11.62 - 2026-06-23

### Changes
- Use fragment replacement for drilldown


## 5.11.61 - 2026-06-23

### Changes
- Remove unsupported drilldown syntax


## 5.11.60 - 2026-06-23

### Changes
- Serve drilldown as partial


## 5.11.59 - 2026-06-23

### Changes
- Harden drilldown client rendering


## 5.11.58 - 2026-06-23

### Changes
- Render drilldown content client-side


## 5.11.57 - 2026-06-23

### Changes
- Make drilldown update in place


## 5.11.56 - 2026-06-23

### Changes
- Stabilize drilldown updates


## 5.11.55 - 2026-06-23

### Changes
- Make drilldown updates smooth


## 5.11.54 - 2026-06-23

### Changes
- Submit drilldown selection to server


## 5.11.53 - 2026-06-23

### Changes
- Add drilldown selection debug


## 5.11.52 - 2026-06-23

### Changes
- Wire drilldown select listeners


## 5.11.51 - 2026-06-23

### Changes
- Tighten drilldown pane switching


## 5.11.50 - 2026-06-23

### Changes
- Switch drilldown to native select


## 5.11.49 - 2026-06-23

### Changes
- Simplify drilldown click handler


## 5.11.48 - 2026-06-23

### Changes
- Show pre-rendered drilldown panes


## 5.11.47 - 2026-06-23

### Changes
- Bind drilldown selection inline


## 5.11.46 - 2026-06-23

### Changes
- Make drilldown selection client-side


## 5.11.45 - 2026-06-23

### Changes
- Stop drilldown from reselecting on load


## 5.11.44 - 2026-06-23

### Changes
- Restore drilldown link navigation


## 5.11.43 - 2026-06-23

### Changes
- Merge channel history into drilldown


## 5.11.42 - 2026-06-23

### Changes
- Submit drilldown selection as a form


## 5.11.41 - 2026-06-23

### Changes
- Close drilldown dropdown on selection


## 5.11.40 - 2026-06-23

### Changes
- Make drilldown options navigate reliably


## 5.11.39 - 2026-06-23

### Changes
- Make drilldown options reliably clickable


## 5.11.38 - 2026-06-23

### Changes
- Fix stats drilldown dropdown


## 5.11.37 - 2026-06-23

### Changes
- Simplify stats drilldown display


## 5.11.36 - 2026-06-23

### Changes
- Normalize drilldown selection state


## 5.11.35 - 2026-06-23

### Changes
- Make stats drilldown update in place


## 5.11.34 - 2026-06-23

### Changes
- Make stats drilldown actually switch channels


## 5.11.33 - 2026-06-23

### Changes
- Keep stats drilldown preview visible


## 5.11.32 - 2026-06-23

### Changes
- Render stats drilldown preview inline


## 5.11.31 - 2026-06-23

### Changes
- Show default stats drilldown pane


## 5.11.30 - 2026-06-23

### Changes
- Add stats drilldown fallback


## 5.11.29 - 2026-06-23

### Changes
- Align stats backup tables


## 5.11.28 - 2026-06-23

### Changes
- Clarify stats backups and drilldown


## 5.11.27 - 2026-06-22

### Changes
- Bump actions/checkout from 6 to 7
- Bumps [actions/checkout](https://github.com/actions/checkout) from 6 to 7.
- [Release notes](https://github.com/actions/checkout/releases)
- [Changelog](https://github.com/actions/checkout/blob/main/CHANGELOG.md)
- [Commits](https://github.com/actions/checkout/compare/v6...v7)
- ---
- updated-dependencies:
- dependency-name: actions/checkout
- dependency-version: '7'
- dependency-type: direct:production
- update-type: version-update:semver-major
- ...
- Signed-off-by: dependabot[bot] <support@github.com>


## 5.11.26 - 2026-06-18

### Changes
- Fix repo-wide Pylance issues


## 5.11.25 - 2026-06-17

### Changes
- Pin Python dependencies


## 5.11.24 - 2026-06-02

### Changes
- Bump gitleaks/gitleaks-action from 2 to 3
- Bumps [gitleaks/gitleaks-action](https://github.com/gitleaks/gitleaks-action) from 2 to 3.
- [Release notes](https://github.com/gitleaks/gitleaks-action/releases)
- [Commits](https://github.com/gitleaks/gitleaks-action/compare/v2...v3)
- ---
- updated-dependencies:
- dependency-name: gitleaks/gitleaks-action
- dependency-version: '3'
- dependency-type: direct:production
- update-type: version-update:semver-major
- ...
- Signed-off-by: dependabot[bot] <support@github.com>


## 5.11.23 - 2026-06-01

### Changes
- Handle missing monthly comparison safely


## 5.11.22 - 2026-06-01

### Changes
- Queue monthly repost without waiting


## 5.11.21 - 2026-06-01

### Changes
- Backfill monthly comparison from backup


## 5.11.20 - 2026-06-01

### Changes
- Surface monthly repost failures


## 5.11.19 - 2026-06-01

### Changes
- Require comparison snapshot for monthly report replay


## 5.11.18 - 2026-06-01

### Changes
- Prefer pre-reset backup for monthly report replay


## 5.11.17 - 2026-06-01

### Changes
- Freeze monthly report source at rollover


## 5.11.16 - 2026-06-01

### Changes
- Add monthly report repair and repost action


## 5.11.15 - 2026-06-01

### Changes
- Add stats repair button to web UI


## 5.11.14 - 2026-06-01

### Changes
- Fix missed monthly report period label


## 5.11.13 - 2026-05-11

### Changes
- Add report frequency both regression test


## 5.11.12 - 2026-05-04

### Changes
- Restore report config import


## 5.11.11 - 2026-05-04

### Changes
- Make scheduled reports frequency aware


## 5.11.10 - 2026-05-04

### Changes
- Add monthly report catchup notification


## 5.11.9 - 2026-05-01

### Changes
- Clarify channels.yml save flow


## 5.11.8 - 2026-05-01

### Changes
- Make config save toasts human readable


## 5.11.7 - 2026-05-01

### Changes
- Clarify env backup empty state


## 5.11.6 - 2026-05-01

### Changes
- Clarify stats backup wording


## 5.11.5 - 2026-05-01

### Changes
- Fix admin preview test stubs


## 5.11.4 - 2026-04-20

### Changes
- Extract config page script


## 5.11.3 - 2026-04-20

### Changes
- Update module split comment


## 5.11.2 - 2026-04-16

### Changes
- Split config utilities into smaller modules


## 5.11.1 - 2026-04-16

### Changes
- Document report control examples


## 5.11.0 - 2026-04-16

### Changes
- Add per-channel report controls


## 5.10.1 - 2026-04-16

### Changes
- Add schedule exceptions


## 5.10.0 - 2026-04-16

### Changes
- Add channel drilldown to stats page


## 5.9.0 - 2026-04-16

### Changes
- Add log search filters and clarify retention labels


## 5.8.0 - 2026-04-16

### Changes
- Add .env rollback UI and routes


## 5.7.0 - 2026-04-16

### Changes
- Add channels.yml rollback UI


## 5.6.7 - 2026-04-16

### Changes
- Polish dashboard and logs copy


## 5.6.6 - 2026-04-16

### Changes
- Polish modal and help copy


## 5.6.5 - 2026-04-16

### Changes
- Polish config docs and cleanup UI


## 5.6.4 - 2026-04-16

### Changes
- Keep daily cleanup reports per-channel


## 5.6.3 - 2026-04-15

### Changes
- Fix Discord notify artifact name


## 5.6.2 - 2026-04-15

### Changes
- Split backup storage by config and runtime data


## 5.6.1 - 2026-04-15

### Changes
- Trigger builds on dockerignore changes


## 5.6.0 - 2026-04-15

### Changes
- Fix changelog references after markdown migration


## 5.5.15 - 2026-04-15

### Changes
- Fix last-run category rendering on dashboard


## 5.5.14 - 2026-04-15

### Changes
- Automate changelog updates for releases


## 5.5.12 - 2026-04-15

### Changes
- Improve stats recovery and notification resilience.

## 5.5.11 - 2026-04-15

### Changes
- Harden exception handling across cleanup flows.

## 5.5.10 - 2026-04-15

### Changes
- Group daily cleanup notifications by `notification_group`.

## 5.5.9 - 2026-04-14

### Changes
- Add notification grouping for cleanup reports.

## 5.5.8 - 2026-04-13

### Changes
- Dependabot update for `dependabot/fetch-metadata`.

## 5.5.7 - 2026-04-13

### Changes
- Dependabot update for `softprops/action-gh-release`.

## 5.5.6 - 2026-04-09

### Changes
- Clarify deep clean and exclusion behavior.

## 5.5.5 - 2026-04-08

### Changes
- Prune old channel backups.

## 5.5.4 - 2026-04-08

### Changes
- Restore the default Docker web bind behavior.

## 5.5.3 - 2026-04-08

### Changes
- Suppress the Flask startup banner.

## 5.5.2 - 2026-04-08

### Changes
- Harden workflows and webhook payloads.

## 5.5.1 - 2026-04-08

### Changes
- Refresh docs for admin routes and security notes.

## 5.5.0 - 2026-04-08

### Changes
- Add regression coverage for config and lock handling.

## 5.4.1 - 2026-04-08

### Changes
- Fix the atomic write import cycle.

## 5.4.0 - 2026-04-08

### Changes
- Harden admin web routes and proxy defaults.

## 5.3.0 - 2026-04-08

### Changes
- Improve observability and atomic persistence.

## 5.2.0 - 2026-04-08

### Changes
- Add the config editor validation workflow.

## 5.1.0 - 2026-03-19

### Changes
- Add missed-run detection on startup with catch-up support.

## 5.0.0 - 2026-03-13

### Changes
- Major release cut for the 5.x series.

## 4.9.0 - 2026-03-09

### Changes
- Clean up changelog handling and add Ruff security scanning.

## 4.8.0 - 2026-03-06

### Changes
- Add reporting, config view, stats channel, purge, and config export/import commands.
