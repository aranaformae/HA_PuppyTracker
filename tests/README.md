# Puppy Tracker tests

This directory contains the regression test suite for the **Puppy Tracker** Home Assistant custom integration.

The suite is intended to protect the parts of the integration where a regression could silently change stored puppy data, monitoring results, correction history, exports, or timezone handling.

> Pytest uses isolated test storage; the native-runtime check uses a disposable
> configuration directory. Neither reads from or writes to the data of a real
> Home Assistant installation.

## What is tested

The current suite covers the main backend, frontend contract and browser flows.

| Test file | Coverage |
| --- | --- |
| `test_repairs.py` / native runtime check | Integrity/backup issue creation and resolution, ignored-state retention, entry ownership and unload/removal cleanup without extra scans |
| `tests/e2e/section-strategy.spec.mjs` / `tests/e2e/demo.spec.mjs` | Generated public-card sections, stable editor context, isolated demo logging/editing/care/feeding/reset and remote-preview fallback |
| `test_measurements_and_time.py` | Timezone-safe ordering, timestamp normalization, active/deleted/superseded measurements and deterministic sorting |
| `test_metrics.py` | Current/previous weight, weight change, normalized 24-hour growth, monitoring status and per-litter threshold fallback |
| `test_rolling_growth.py` / chart and weighing Playwright specs | 48/72-hour coverage/interpolation, time-weighted averages, correction/deletion isolation, shared anomaly preflight and exact-baseline save confirmation |
| `test_weighing_schedule.py` | Per-litter age bands, boundary ages, disabled/end-of-schedule behavior, monitoring fallback and persistence |
| `test_weight_dose.py` | Latest valid weights, per-puppy amounts, maximum weight age, missing/mother weights, validation, scheduler backup, notifications and admin-only calculation |
| `test_litter_growth_comparison.py` | Age-aligned peers, bounded interpolation, stable cohorts, equally weighted historical litters, sample thresholds, filters and read-only API |
| `test_weight_projection.py` / chart Playwright specs | Broad-window eight-week forecasts, sample-density independence, missing/insufficient data, target age and localized optional display |
| `test_storage_corrections.py` | Non-destructive correction chains, delete/restore behavior and birth-weight synchronization |
| `test_integrity.py` | Safe integrity repairs, duplicate IDs, dangling references and ambiguous correction branches |
| `test_exports.py` / `test_pdf_export_options.py` | CSV filtering, complete JSON history, direct PDF generation and every PDF selection/section contract |
| `test_contract_identity.py` | Puppy and parent registered/call names, dates, breed/type, coat colour, chip and WALA persistence |
| `test_documents.py` / `tests/e2e/documents.spec.mjs` | Template validation/editor, stable block reordering/deletion recovery, explicit field order, unsaved layout previews/draft downloads, local autosave/reload recovery, user/tab isolation and storage failure handling, long-template navigation, buyer/litter financial isolation, missing/stale preview guards, immutable PDF/JSON archives, retry/rollback, full backup restore, admin access and retained mobile input focus |
| `test_config_flow.py` / `test_options_actions.py` / `test_litter_growth_settings.py` | Valid management-form prefills, read-only opening, saving/clearing profile and growth fields, timestamp precision and monitoring/notification setting isolation |
| `test_options_actions.py` / `tests/e2e/puppy-selectors.spec.mjs` | Name/collar labels across HA management forms and frontend selectors, missing/duplicate labels, unchanged puppy IDs and owner/preference selection |
| `test_translations.py` / `test_options_actions.py` | Complete NL/EN key and placeholder coverage, translated management-form fields and selector options, and parent identity labels loaded through Home Assistant |
| `test_handoff.py` / `tests/e2e/handoff.spec.mjs` | Derived assignment, editable per-litter checklist, stable IDs/reordering, rename/remove reconciliation, template conflicts, departure corrections, stale/failed/cancelled writes, real full/partial restore, independent/private PDF output and responsive modal focus/scroll |
| `test_calendar.py` / `test_care_occurrences.py` | Cached entity properties, off-loop/coalesced refresh, unload cancellation, snapshot reuse, bounded occurrence generation and exact calendar overlap across DST/timezones |
| `test_records.py` | Profile-note migration, dossier record CRUD, owner scopes, sorting and integrity checks |
| `test_upcoming.py` | Derived vaccination/deworming follow-ups, due-state classification, filtering and sorting |
| `test_followup_completion.py` | New-entry follow-up completion, owner/date validation, concurrent duplicate prevention, failed-write rollback and real WebSocket routes |
| `test_mother_records_api.py` | Mother follow-ups in current/all-litter history, completion/undo, deleted sources, owner isolation and real WebSocket read permissions |
| `test_recurring_execution.py` | Recurring execution ownership, schedules, retry idempotency, last-record payload, rebuildable completion, atomic undo guards; one-time postponement, fixed-slot bounds, backup/reload, cancel, notification withdrawal/resumption, rollback and real WebSocket entry points |
| `test_runtime_selection.py` | Typed runtime selection, explicit defaults and archived-selection fallback behavior |
| `test_weighing_recovery.py` / weighing-station Playwright specs | Atomic session checkpoints, restart/resume/discard, non-portable operational state, guarded short-lived Undo, progress/summary rollback, concurrency, exact source IDs and stable shared mobile controls |
| `test_dashboard_weighing.py` | Explicit atomic card targets, locked baseline checks, shared duplicate protection and real WebSocket saves under concurrent station selection changes |
| `test_storage_atomicity.py` | Failed/cancelled add/edit/move/delete/restore across litter, mother and puppy ownership; weight history, audit and integrity rollback |
| `test_storage_lock.py` / `test_backup_transaction.py` | Restore write isolation, nested cross-store operations, queued edits, cancellation and coordinated rollback |
| `test_recurring_reminders.py` | Recurring reminder normalization, owner matching, schedule modes, due status and notification lead-time overrides |
| `test_care_programs.py` / `test_care_occurrences.py` / `test_care_results.py` | Age-based care program validation, deterministic occurrences, result recording and protocol locking |
| `test_care_templates.py` / `test_care_program_frontend.py` | Built-in and user template validation, day-specific instructions, JSON import/export and atomic batch saves |
| `test_temperature_frontend.py` / `test_temperature_card.py` | Structured temperature logging, localization and dedicated temperature-card contracts |
| `test_behavior.py` / `test_behavior_frontend.py` | Partial 1-5 observations, puppy-only ownership, longitudinal profiles and Workspace/PDF contracts |
| `test_calculator_frontend.py` / `tests/e2e/calculator-card.spec.mjs` / `test_feeding_settings.py` | Per-kilogram and feeding arithmetic, food methods, independent portions, age/kcal allocation, latest/stale weights, responsive layout and atomic per-litter preference saves; calculations do not log records |
| `test_frontend.py` / Quick and Bulk Playwright specs | Shared dossier category/schema parity, card registration and frontend composition contracts |
| `test_owner_backup.py` / owner Playwright tests | Reusable contact backup/restore, split/legacy address migration, payment validation/calculation, ranked puppy preferences and notes, responsive conflict matrix, puppy links, localized contract CSV fields/delimiters and owner-related frontend contracts |
| `test_age_based_care_notifications.py` / `test_notification_settings_storage.py` | Notification settings, default lead-time fallback, care-program overrides, grouping and delivery contracts |
| `test_notification_lifecycle.py` | Coalesced notification checks, transition-only mobile cleanup, inactive-owner cleanup and global notification shutdown |
| `test_permissions.py` / `tests/e2e/consistency.spec.mjs` | Read/write and export role boundaries, signed backup URLs, trusted automation services and no private frontend reads or late-response disclosure after a role change |
| `test_managed_files.py` / `test_backup_v5_schedulers.py` | Bounded logo uploads, private serving and coordinated backup/restore of branding, stores and schedules |
| `tests/e2e/*.spec.mjs` | Lovelace behavior in Chromium plus targeted WebKit mobile, tablet and cross-browser checks |
| `tests/e2e/dossier-history.spec.mjs` / Dossier specs | Unified record/weight history, exact owner scopes, All creation with mandatory owner selection, full details, behavior category, dates, empty filters, correction versions, batch limits, independent display settings and read-only views |
| `tests/e2e/record-editor.spec.mjs` | Shared saved-item dialogs, exact source-owner routing, aggregate views, care/behavior fields, measurement corrections, delete/move/restore, failed-save drafts and focus/scroll retention |
| `tests/e2e/followup-completion.spec.mjs` | Deworming/vaccination check-and-complete workflows in Dossier and Attention for puppy, mother and litter, optional next date, failed-save retries and unchanged source history |
| `tests/e2e/recurring-execution.spec.mjs` | Execute recurring care from Attention, Today, Mobile and Reminders; exact owners, seen versus performed, validation, filters, last-execution editing, guarded undo, shared postpone/cancel dialog, retained date drafts, bounds, busy/stale/failed saves and responsive layout |
| `tests/e2e/quick-log.spec.mjs` | Exact-owner logging, category drafts, manual selection over remembered owners, initial defaults that do not reset on refresh and queued live updates |
| `tests/e2e/quick-log-reminders.spec.mjs` | Journal/Mobile reminder choice across all owners, Log only opt-out, retained drafts, exact-context writes, stale definitions, response-loss idempotency, loading failures, permissions, undo and missing owners |
| `tests/e2e/form-workflows.spec.mjs` | Changed versus untouched drafts, cancelled discard, failed-save retention across logging/contact/scheduler/profile forms, exact saved-item edit actions, inline validation, busy navigation and hidden drafts during litter changes |

The Python tests protect backend behavior and frontend architecture contracts. Playwright owns observable Lovelace-card behavior. Untagged flows run in desktop Chromium; `@cross-browser` flows also run in iPhone WebKit, and `@mobile` flows run only on iPhone. Tablet coverage targets responsive layout, dialogs, focus, scrolling and representative navigation workflows, rather than repeating every data/owner combination in both orientations. HACS installation and Home Assistant Companion App push behavior still require manual release testing.

## Test ownership

Keep each regression at the lowest useful level and avoid proving the same behavior twice:

- Python behavior tests own storage, calculations, migrations, transactions and Home Assistant service contracts.
- Python source-contract tests are reserved for architecture that cannot be observed reliably in a browser, such as module ownership and forbidden prototype patching.
- Playwright owns rendered content, editor options, interaction flows, focus, scrolling and card registration.
- Use `@cross-browser` for engine-sensitive rendering/input and important end-to-end workflows. Use `@mobile` for phone-only flows and `@tablet` for tablet layout, dialogs, focus, scrolling or representative composition checks. Untagged tests run once in Chromium.
- Keep full owner/category combinations on the relevant engines; use representative combinations on tablets when the form and layout are shared. A tag change must not remove a unique scenario or its last relevant engine check.
- Each browser test must own its context, mock state and output files. Tests run independently, including within a file; do not rely on a previous test or add shared mutable state.

See the [November 2026 suite review](../docs/TEST_SUITE_REVIEW.md) for measured timings, retained coverage and the rationale for the current matrix.

## Requirements

Use a supported Python version for the Home Assistant version you are
developing against and Node.js 22 or newer. A virtual environment is strongly
recommended.

From the repository root:

```bash
python -m venv .venv
```

Activate it.

### Linux / macOS

```bash
source .venv/bin/activate
```

### Windows PowerShell

```powershell
.venv\Scripts\Activate.ps1
```

Install the test dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements_test.txt
npm ci
npx playwright install chromium webkit
```

`requirements_test.txt` installs:

- `pytest`
- `pytest-timeout`
- `pytest-homeassistant-custom-component` pinned to the tested
  Home Assistant release, 2026.10.4.

The Home Assistant pytest package provides the Home Assistant test harness and fixtures such as `hass` and `enable_custom_integrations`.

Each test, including fixture setup/teardown, has a 60-second thread timeout;
faulthandler dumps thread stacks after 30 seconds. A real hang terminates that
pytest process with a failure instead of keeping CI running indefinitely.
CI additionally bounds each pytest step to three minutes and saves its verbose
log and available JUnit results per Home Assistant version.

Use short explicit `ids` for parametrized binary/large-payload tests. Never let
pytest turn the payload itself into a multi-megabyte test ID or progress line.
Backend CI runs the full Python suite against Home Assistant 2026.9.4 and
2026.10.4, using Python 3.14 and a matching pinned test harness for each. The
supported baseline is 2026.9.4. Local `.venv` uses the pinned 2026.10.4 harness;
reinstall `requirements_test.txt` to replace an older beta harness. Keep a
separate virtual environment if you need to reproduce the baseline job locally.

## Native runtime compatibility (Home Assistant 2026.11)

CI also runs `scripts/check-ha-runtime.py` against the real Home Assistant
2026.11.3 and its matching frontend package. As of 2026-11-24, the published pytest
harness stops at 2026.10.4, so this is an additional runtime check, **not** a
claim that the full pytest suite runs on 2026.11. Do not override the old
harness's pinned Home Assistant dependency or invent a future harness version.
Add the matching harness to the full matrix once it is published and verified.

Keep the native environment and bytecode cache outside the project folder. This
avoids iCloud/OneDrive hydration delays while retaining the existing pytest setup:

```sh
npm run test:ha-runtime -- --setup
npm run test:ha-runtime
```

The first command creates `~/.cache/puppy-tracker/venvs/ha-2026.11.3`, installs
`requirements_ha_runtime.txt` and runs the check. Later runs reuse that environment.
The wrapper uses a three-minute execution limit and an external bytecode cache.
Set `PUPPY_TRACKER_RUNTIME_PYTHON` to use an already installed matching interpreter.
Existing `.venv-ha-*` environments are left untouched but are no longer selected.

This check is separate from `npm run test:all`. On Windows, use the matching
`Scripts/python.exe` paths. The script verifies the exact Home Assistant version
before running, starts native Home Assistant on a temporary loopback-only HTTP
port, creates a synthetic litter/puppy, records a weight and checks native entity
registration. It checks real HTTP delivery of the Workspace and imported
JavaScript modules, an authenticated dashboard WebSocket request, and native
integration unload/reload with unchanged stored measurements. Everything uses
a disposable config directory, including the temporary test user/token.

Core may install additional pinned integration dependencies on the first run;
allow internet access for this setup. Full frontend startup can also report
unrelated camera/FFmpeg performance warnings when optional native libraries are
absent. These are not mocks or failed Puppy Tracker assertions. CI runs this
check separately with a three-minute step limit and uploads its log on failure.

The script does **not** download through Marketplace, migrate a real HACS
installation or render a browser. Verify those installation/upgrade paths
manually on a disposable HA instance; Playwright covers card rendering and
interaction separately. No real litter data or user configuration is touched.

## Run all local checks

From the repository root, run the same functional checks locally as CI:

```bash
npm run test:all
```

This runs Python compilation, all backend tests, JavaScript syntax checks and the complete tiered Playwright matrix. The Playwright web server is started automatically.
The runner prefers the repository's `.venv` interpreter even without shell
activation; install dependencies there rather than in the system Python.
Hassfest and HACS validation run separately in GitHub Actions. CI runs browser
tests in four shards with one worker each. Local runs use half the available
CPU parallelism, bounded to one through four workers; use `--workers=2` when
sharing a busy machine. Timings differ between local and CI runners. CI owns `.github/workflows/browser-tests.yml`; release
publication reuses the same commit's successful CI instead of repeating tests. The job
uses the official Playwright Ubuntu Noble container with browsers and system
dependencies already installed, rather than retrying `apt` inside the job.
It installs npm dependencies from the lockfile and verifies that the Playwright
package version matches the image and that Chromium/WebKit are executable.
When updating Playwright, update `package.json`, `package-lock.json` and the
shared workflow's `playwright_version` default together. Python is installed
separately for the local fixture server. Failed browser runs retain their HTML
report per project within each failed shard. Test-level `fullyParallel` sharding
lets large parametrized files contribute to every shard.
`node scripts/run-browser-shard.mjs 1/4` reproduces the first CI shard: it runs
one quarter of **each** configured browser profile, with isolated output/report
directories. Shards `1/4` through `4/4` together run the complete matrix once.
The runner continues with the other profiles after a failure and returns failure
if any profile fails.
`node --test tests/release-gate.test.cjs tests/browser-shard.test.mjs` checks
release gating, wrong-SHA/failed CI rejection, event ordering, fork/PR exclusion,
idempotency, retries and shard/profile diagnostic isolation.
`scripts/serve-test-fixtures.py` binds only to localhost and provides a larger
connection queue for concurrent module loads. A reset test-server connection
must not be mistaken for an unregistered production card.

Run only the browser suite with:

```bash
npm run test:e2e
```

Playwright is pinned to 1.64.1. After updating the lockfile, reinstall its
matching Chromium/WebKit binaries with `npx playwright install chromium webkit`.
The former 1.62.1 WebKit build could stall around the 64th fresh page on macOS
when the display slept, before sending a navigation request. The
[upstream investigation](https://github.com/microsoft/playwright/issues/42385)
confirmed a browser-build fix. Keep the normal assertion timeouts and do not
mask this fault with navigation retries or global macOS preference changes.

To exercise that browser lifecycle separately from the application, run:

```bash
npm run test:browser-lifecycle
```

This opens 96 fresh contexts in one WebKit process against an isolated local
HTTP server, without retries. It closes every context, browser and server.

## Run the backend suite only

From the repository root:

```bash
pytest
```

Or explicitly:

```bash
python -m pytest
```

The repository's `pytest.ini` automatically uses the `tests/` directory and enables automatic asyncio handling.

## Run a specific group of tests

Only metrics:

```bash
pytest tests/test_metrics.py
```

Only correction-chain tests:

```bash
pytest tests/test_storage_corrections.py
```

Only integrity tests:

```bash
pytest tests/test_integrity.py
```

Only exports:

```bash
pytest tests/test_exports.py
```

Only dossier records:

```bash
pytest tests/test_records.py
```

Only derived upcoming dossier actions:

```bash
pytest tests/test_upcoming.py
```

## Run one specific test

For example, the mixed-timezone regression test:

```bash
pytest tests/test_measurements_and_time.py::test_mixed_timezone_measurements_sort_by_instant
```

Or the correction/delete/restore round-trip:

```bash
pytest tests/test_storage_corrections.py::test_correct_delete_restore_round_trip
```

## Useful pytest options

More detail:

```bash
pytest -v
```

Stop after the first failure:

```bash
pytest -x
```

Show more information for failed assertions:

```bash
pytest -vv
```

Run only tests whose name contains a term:

```bash
pytest -k timezone
pytest -k correction
pytest -k export
```

Re-run only the failures from the previous run:

```bash
pytest --lf
```

## Test fixtures

Shared fixtures live in `conftest.py`.

### `storage`

Creates a `PuppyTrackerStorage` instance with fresh in-memory data. `async_save()` is mocked, so tests do not write a Home Assistant storage file.

### `make_measurement`

Creates a complete measurement-version dictionary with concise overrides for fields such as:

- `deleted`
- `superseded_by`
- `source_measurement_id`
- `kind`
- `note`
- `correction_reason`

### `install_litter`

Creates a minimal valid litter and puppy tree directly in the in-memory store. Tests can override litter or puppy fields when a specific scenario is needed.

## Important regression scenarios

The technical contracts behind these scenarios are documented in
[`docs/ARCHITECTURE.md`](../docs/ARCHITECTURE.md). Card configuration and manual
touch-device checks live in [`docs/DASHBOARD_CARDS.md`](../docs/DASHBOARD_CARDS.md)
and [`docs/ios-ipados-release-checklist.md`](../docs/ios-ipados-release-checklist.md).

### Mixed timezone ordering

A timestamp must be sorted by its actual instant, not by its ISO string.

For example:

```text
2026-08-28 20:35 +02:00 = 18:35 UTC
2026-08-28 19:11 +00:00 = 19:11 UTC
```

The `+02:00` measurement therefore occurred **earlier**, even though its local clock shows a later time.

### Correction history

Corrections are intentionally non-destructive.

```text
A: 400 g
   ↓ correct
B: 420 g
```

`A` remains stored as historical data and points to `B` through `superseded_by`.

Deleting `B` should make `A` active again. Restoring `B` should restore the original chain without creating two active branches.

If the chain changed in the meantime, restore must create a new terminal version rather than introduce an ambiguous branch.

### Integrity repairs

The integrity checker follows a conservative rule:

> Repair automatically only when the intended result is unambiguous.

Dangling successor references can therefore be repaired safely, while duplicate IDs or correction branches remain critical issues for manual investigation.

### Export behavior

The intended distinction is:

- **CSV:** effective active measurements only, optionally filtered to one puppy/period.
- **JSON:** complete technical litter backup, including correction/deletion history and litter audit entries.
- **PDF:** user-facing report generated directly by the backend.

Tests should preserve this distinction.

### Measurement timestamp precision

Weight-only corrections must preserve the original measurement instant
exactly. The regression suite includes measurements that differ only by
seconds/fractional seconds, as well as measurements with the exact same
measurement timestamp. This protects current/previous ordering from
datetime-local controls that display a lower precision than Home Assistant
stores.

### Dossier record architecture

Puppy Tracker keeps three kinds of information deliberately separate:

- `profile_note`: one editable summary on the puppy profile;
- `records`: chronological dossier entries such as notes, vaccination, tests,
  treatment, behavior and milestones;
- `measurements`: specialized weight history with correction-chain semantics.

Dossier regressions cover litter, mother and puppy ownership. Every record has
its own UUID and stores `occurred_at` separately from `created_at`. Deletion is
soft-delete, so delete/restore must preserve identity and content. Generic
logging tests also keep Dossier, Quick Log and Bulk Log on the shared record
type and field schema.

Saved-item editing has one shared dialog, not a Dossier-only management mode.
Browser regressions must assert the original source record/owner in the actual
save request, including aggregate/search results, Today/Mobile, Attention,
Temperature and Behavior. Care results retain internal occurrence links while
exposing supported result fields. Weight pencils use the correction API, not
record updates. Verify failed saves retain the draft and closing restores focus
without moving the surrounding page.

Quick Log regressions distinguish a configured initial owner, a browser-local
remembered owner and a deliberate manual choice. Test repeated Note entries
across puppy, mother and litter owners, including updates queued during editing.
A remembered owner must not override a chosen owner, and a refresh must not
reapply `puppy_id` after the user selects a different scope.

## Adding a regression test

When fixing a bug, prefer this sequence:

1. Add a test that reproduces the bug.
2. Verify that the test fails against the broken implementation.
3. Implement the fix or refactor.
4. Verify that the new test passes.
5. Run the complete suite to catch unrelated regressions.

Whenever possible, keep tests deterministic. Freeze the current time with `monkeypatch` instead of relying on the actual clock, and use explicit timezone-aware timestamps.

## Before a release

For a complete local check (reuse completed checks when the code is unchanged):

```bash
npm run test:all
```

This includes compilation, pytest, JavaScript syntax and the tiered Playwright
matrix. Then complete the relevant real-device checks from
[`docs/ios-ipados-release-checklist.md`](../docs/ios-ipados-release-checklist.md)
when frontend interaction, downloading or mobile behavior changed.

A release should not proceed when a test failure is unexplained. If behavior is intentionally changed, update or replace the relevant regression test in the same commit as that behavior change.

Keep `VERSION` in `custom_components/puppy_tracker/const.py` and the manifest
version identical. `frontend.py` derives its cache version from that constant.
The release workflow starts on a `v<version>` tag or `release/v<version>` branch,
checks the ref/version and reuses successful CI for that exact commit. A running
CI returns `pending`; its completion event resumes publication without polling
or rerunning the checks. Backend, browser, syntax, metadata, Hassfest and HACS
remain required in CI. A pushed tag alone is not confirmation of publication.
See [Release conventions](../docs/RELEASING.md) for compact status/error commands.

## Troubleshooting

### `ModuleNotFoundError: No module named 'homeassistant'`

Install the test requirements in the active virtual environment:

```bash
python -m pip install -r requirements_test.txt
```

### Custom integration cannot be imported

Run pytest from the repository root so `custom_components/puppy_tracker` is available at the expected path.

### Async fixture or event-loop errors

Use the repository `pytest.ini` and make sure `pytest-homeassistant-custom-component` is installed. The project sets:

```ini
asyncio_mode = auto
```

### Test unexpectedly depends on real time

Patch `homeassistant.util.dt.now()` in the module under test. Existing metrics and export tests demonstrate this pattern.

---

The goal of this suite is not maximum line coverage. Its priority is protecting
data integrity, correction history, monitoring calculations, timezone
behavior, frontend workflows and exports as Puppy Tracker approaches 1.0.

The all-checks runner excludes `.venv-*`, `.venv`, `venv`, `env` and
`node_modules` from JavaScript discovery. Python compilation/tests use an external
bytecode cache (or `PYTHONPYCACHEPREFIX` when explicitly set), so obsolete synced
virtual environments and cached bytecode are not accidentally inspected.
