# Changelog

User-facing changes and important maintenance are recorded here. Categories are
Added, Changed, Fixed, Deprecated, Removed and Security; omit empty categories
from a released entry. Breaking changes must include migration instructions.

This curated log starts with 0.29.5. Earlier releases remain documented in the
[GitHub release archive](https://github.com/aranaformae/HA_PuppyTracker/releases);
they have not been reconstructed as a complete historical changelog.

## [Unreleased]

## [0.42.1] - 2026-11-28

### Fixed

- Avoid slow planned-care calendar state updates by caching entity properties,
  deriving events from detached snapshots in an executor, coalescing refreshes
  and limiting care occurrence generation to the queried date range. Reuse
  owner histories and retain exclusive-end and reminder-completion behavior.
- Keep calendar display end times valid across autumn DST folds without changing
  the scheduled care/reminder instant.

## [0.42.0] - 2026-11-25

### Added

- Prepare puppy handovers with puppy-owned planning status, assignment derived
  from owner links, an editable per-litter checklist and actual departure date. Reuse
  the Nest/Growth views and show a single derived departure milestone in Dossier.
- Customize 1-40 checklist points per litter: add, rename, reorder or remove.
  Keep confirmations when reordering, require fresh checks for renamed points,
  and guard concurrent edits with a checklist revision.
- Add an independent handover/checklist PDF section in Dutch and English, with
  scoped export, portable backup support and guarded concurrent/failed writes.

### Changed

- Describe Puppy Tracker as litter care and management in the README heading,
  reflecting the workflow from birth through handover.

## [0.41.0] - 2026-11-25

### Added

- Add a separate fictional-data practice demo for logging/editing, care, growth
  and feeding, with optional native Home Assistant embed rendering and local fallback.

- Surface failed file backups and unresolved integrity findings in Home Assistant
  Repairs, retaining ignored state across reloads and clearing resolved issues.

- Add a visual Puppy Tracker section strategy for daily care, growth, journal,
  mobile and owner/document layouts in the HA 2026.11 dashboard editor.

### Changed

- Shorten browser validation by removing redundant tablet combinations while
  retaining every unique scenario and existing Chromium/iPhone checks. Balance
  CI shards across every browser profile and bound local parallelism to four workers.

- Show dependent notification and weighing-schedule fields only when enabled on
  HA 2026.11+, retaining saved hidden values and the full forms on older HA.

- Validate native Home Assistant 2026.11.3 with its matching frontend and keep
  the local runtime environment and bytecode cache outside synced project folders.

- Add plain-language Dutch and English guides for everyday tasks and shorten the main
  README. Align the focused guides with current settings menus, care workflows,
  owner payments, template fields, backups and dashboard navigation.

## [0.40.1] - 2026-11-04

### Changed

- Prepare for the Home Assistant Marketplace with the `pets` integration
  category and installation instructions for Marketplace and older HACS.
- Add an isolated Home Assistant 2026.11.0 native-runtime CI/local check for
  setup, weighing/entity registration, HTTP/WebSocket dashboard access and
  reload persistence. Retain full pytest coverage on 2026.9.4 and 2026.10.4
  until a matching 2026.11 pytest harness is published.

## [0.40.0] - 2026-11-04

### Added

- Compare puppies at the same age across the first eight weeks, with a compact
  littermate summary and collapsed charts/weekly tables. Historical references
  weight earlier litters equally, show their sample sizes and support filters
  for the same mother or size class. Missing measurements remain explicit.

### Changed

- Replace the separate nest-position and growth-rate boxes in the advanced
  Analysis panel with one configurable comparison section. Existing monitoring
  and notifications are unchanged; no data migration is required.

## [0.39.0] - 2026-11-04

### Added

- Show configurable per-kilogram amounts in care programs and recurring reminders,
  with a maximum weight age per source, individual litter amounts, expiry warnings
  and updated notification content. Execution records keep the reviewed actual amount.

- Configure an age-based weighing schedule per litter: prefilled 12/24/48/72-hour
  phases ending at 10/28/42/52.5 days, with editable ages and intervals. Planned
  weighing alerts stop after the final phase; actual weight concerns remain.

## [0.38.0] - 2026-11-02

### Added

- Add care-due/cleared and puppy-attention transition events for automations,
  independent of notification delivery, with deduplication, privacy-limited
  payloads and silent startup/import baselines.

- Export a separate mother PDF dossier with selectable identity, temperature
  chart/table, completed care, notes and optional litter context. Choose one
  litter or all linked litters and a period; puppy/buyer data stays excluded.

- Combine care programs, recurring reminders and dossier follow-ups in
  **Carry out care** in both Care and Mobile, with independent source filters,
  owner labels, day navigation and existing review/completion forms. Today also
  includes overdue work; reminder postponement and immediate undo are retained.

### Changed

- Split owner-card internals into contact, placement, finance, preference and
  CSV modules while retaining one card and its shared save/draft lifecycle.

- Use one **Nests and puppies** settings entry for litter details and direct,
  continuous puppy editing/addition, with separate archive/delete confirmation.

- Share notification scheduling, queued rechecks and shutdown handling while
  retaining separate weight/care/reminder rules and existing automation fields.

- Show explicit litter, puppy and buyer selections for reports and documents,
  with separate CSV and full-history JSON scope summaries. Opening Documents
  prefills an untouched form from an individual report selection; whole-litter
  and mother reports require choosing a document puppy. Started documents and
  template drafts retain their own choices across report changes and reopening.

- Use one shared execution editor for ENS/ESI, treatments, reminders and dossier
  follow-ups. Ordinary care programs keep only their configured result fields
  and day instructions, with the same safe save, retry, cancel and focus behavior.

### Fixed

- Count open puppy follow-ups once in nest totals, distinguish disabled one-time
  reminders from completed ones, and withdraw care/reminder mobile notifications
  when their puppy or litter becomes inactive.

- Preserve drafts and block context changes while care results are being saved;
  restore the original disabled state of fields after a failed save.
- Restore the enabled state of retained controls after undoing a reminder
  execution, including in care lists that update without rebuilding the page.

## [0.37.2] - 2026-11-02

### Fixed

- Align Today/Attention care filters, schedule defaults, displayed timestamps and
  charts with Home Assistant's timezone, even on devices in another zone.
- Correct reminder countdowns, care day status and calendar boundaries across
  midnight and daylight-saving changes. Refresh subscribed dashboards at local
  midnight and preserve strict DST checks for treatment courses.
- Use the local birth date and time in document templates, PDF dossiers and
  Owners CSV exports, including births close to UTC midnight.
- After saving a care program or reminder, distinguish a failed overview refresh
  from a failed save and offer a refresh that cannot create a duplicate item.

### Changed

- Use consistent saving progress and explicit retry labels across logging,
  weighing, owner and schedule forms, while retaining input after a failed save.
- Enforce the documented Home Assistant 2026.9.4 minimum in HACS, matching the
  oldest Home Assistant version covered by CI.

## [0.37.1] - 2026-10-30

### Fixed

- Explain blocked Workspace tab, litter and settings changes while saving or
  when an edit remains open, with Dutch and English feedback.
- Use reliable links for integration settings and dashboard navigation. Dashboard
  links support keyboard access; attention actions no longer share a navigation
  click target.

## [0.37.0] - 2026-10-29

### Added

- Choose an optional feeding category, including kibble, fresh meat and
  shelf-stable meat, in the dossier and Quick Log. Existing free-text feeding
  details remain editable; PDF reports show translated category names.
- Log stool, urine, navel, skin and activity observations as structured daily
  care entries from Quick Log, the dossier editor or Bulk Log; see the latest
  feeding and care entry in a compact Journal dossier summary.
- Add an administrator-only Home Assistant action to create a dossier entry for
  an explicit nest, mother or puppy, with optional response IDs for automations.
- Add Home Assistant actions to change, soft-delete and restore a dossier entry
  for an explicit owner, preserving unspecified fields when changing it.
- Emit stable Home Assistant events after a saved weight and when a weighing
  session completes, so automations can react without polling the dashboard.
- Emit a privacy-conscious dossier change event after creating, changing,
  moving, deleting or restoring an item from cards or automations.
- Show pending dossier follow-ups and care-program moments in a read-only Home
  Assistant calendar per litter, without duplicating care history as entities.
- Include each enabled recurring reminder's current due moment in that calendar,
  reflecting completion and postponement without guessing future repetitions.

### Changed

- Replace the Quick Log stool/urine shortcut with Daily care, covering those
  observations plus navel, skin and activity. Existing notes remain available.

## [0.36.0] - 2026-10-29

### Added

- Track test status and reference number, and record separate veterinary
  findings and optional follow-up dates.
- Complete due test and veterinary follow-ups as new linked dossier entries
  without changing the original result or visit.

### Changed

- Show test and veterinary details in compact dossier summaries and PDF reports,
  with translated status labels and validation for incomplete follow-up data.

## [0.35.0] - 2026-10-29

### Added

- Plan finite medication and deworming courses for selected puppies with fixed
  dates and multiple daily times. Record each administration or missed moment
  separately, stop a course with a reason, and follow progress per puppy.
- Reuse treatment templates with relative duration and review possible overlaps
  with care programs, reminders and dossier follow-up dates before saving.

### Changed

- Use consistent action labels across dossier, care, reminder and owner workflows.
- Record course administrations in the dossier editor with editable actual
  product, dose and time. Keep ordinary ENS/ESI result entry unchanged.
- Include completed and missed treatment moments in the puppy PDF and backups.

## [0.34.2] - 2026-10-28

### Added

- Edit the selected puppy's profile directly from Growth Analysis using the
  same form as the litter overview.

### Changed

- Collapse the PDF report and data export sections independently. The PDF
  profile and language options now sit inside the PDF section.
- Compact litter rows no longer appear clickable when details are hidden; the
  explicit pencil remains available for editing.
- The puppy profile form keeps keyboard focus inside the dialog and blocks
  background interaction and scrolling until it closes.

### Fixed

- Confirm saved puppy details even if the subsequent overview refresh fails.

## [0.34.1] - 2026-10-28

### Added

- Add and edit puppy profiles directly from the litter overview. The form uses
  the existing storage operations and warns when the puppy changed while editing.

### Changed

- Explain the default owner scope in the Workspace editor and show the puppy ID
  field only when the default scope is Puppy.
- Reuse per-card option definitions across Workspace presets while preserving
  their desktop and mobile defaults; hide temperature settings that do not apply.
- Separate PDF reports, CSV/JSON data exports and document templates visually
  in the report card. JSON exports are consistently labelled as backups.

## [0.34.0] - 2026-10-27

### Added

- Edit or add several puppies in one litter-scoped configuration session without
  repeatedly selecting the litter. A sole litter is selected automatically.
- Preview storage-integrity findings before explicitly confirming safe repairs.

### Changed

- **Configuration navigation change:** everyday litter and puppy actions stay
  directly accessible; growth and notifications, and data and maintenance, now
  have their own menus. Existing data needs no migration. Update any saved
  instructions or bookmarks that describe the old menu path.
- Litter details use collapsible basic, mother, father and growth sections.
  Archiving and deletion are separate confirmed actions; untouched sections
  retain their stored values. The breeder form identifies the active logo source.
- Backend CI now tests the supported Home Assistant 2026.9.4 baseline and
  2026.10.4 with matching test harnesses on Python 3.14; local test setup uses
  the pinned 2026.10.4 harness.

### Fixed

- A failed platform unload now reports a translated, actionable config-entry
  error while retaining boolean success returns required by supported HA versions.

## [0.33.0] - 2026-10-27

### Added

- Unsaved document templates can be previewed with a selected puppy, buyer and
  recorded payment, with missing required fields shown before saving.
- The template editor supports undo and redo for text, field and block edits
  during the current editing session.
- Used document fields show their data source and whether the selected puppy
  and buyer currently provide a value.

### Changed

- The document editor marks optional fields beside each used field, including
  fields inserted into text, instead of in a separate list.
- The document card keeps document creation and the archive together, with
  template management in a separate collapsed section below the workflow.

## [0.32.6] - 2026-10-26

### Added

- Individual payment receipts can be recorded per owner and litter with amount,
  date, type, method and optional reference. Corrections retain the original
  entry. Existing balances remain manual and are not inferred as past receipts.
- Document templates can use placement date and status, litter and puppy birth
  details, latest valid puppy weight with measurement date, and an optional
  puppy profile note.

### Changed

- The bilingual payment receipt now uses one explicitly selected, active
  payment from the primary buyer's litter dossier. A corrected or withdrawn
  payment cannot be saved from an outdated preview. The recipient signature
  remains a manual confirmation on the PDF.
- Puppy information templates include birth and latest weight details, and
  handover checklists can show the actual placement date. Existing archived
  documents and backups remain readable.

## [0.32.5] - 2026-10-26

### Changed

- Document template editing now offers a simple mode with readable field labels,
  searchable field insertion and section insertion in place. The advanced block
  editor remains available; both modes edit the same template and draft.
- Template layout previews open inside the document card with page and zoom controls
  and a separate PDF download. The preview loads on demand, works as a mobile
  overlay and is invalidated when the template changes.

## [0.32.4] - 2026-10-26

### Added

- Five standard document types in Dutch and English: puppy handover, puppy
  information, payment overview, reservation notes and a printable handover
  checklist. Standard templates are grouped by language and can be copied or
  downloaded; custom templates remain separate. The original Dutch handover
  remains unchanged. Document date/save labels now also suit non-contract forms.

### Fixed

- Browser CI uses matching preinstalled
  Playwright browsers and system dependencies. This avoids slow package-mirror
  downloads timing out and leaving an `apt-get` lock that blocks installation
  retries. Frontend dependencies now install from the exact npm lockfile.

### Changed

- Releases reuse successful CI for the exact commit instead of repeating all
  checks. Publication resumes automatically when CI completes; compact status
  and bounded failure output replace agent polling and full-log dumps.
- Browser CI runs in four parallel shards with the same complete test coverage.
  Release notes come from the curated changelog, and publication is idempotent.

## [0.32.3] - 2026-10-25

### Added

- Template edits are automatically kept as a local concept per HA user/browser,
  including incomplete text, open parts and the original template revision.
  Reloading restores the concept; explicit discard or successful template save
  clears it. Clear status distinguishes local recovery from an HA template save,
  with recovery downloads available on storage failures or another-tab conflicts.

## [0.32.2] - 2026-10-25

### Changed

- Document PDFs have a calmer print layout: title and logo aligned side by side,
  clearer section hierarchy, shaded data labels, more readable text spacing and
  separate seller/buyer signature and initials areas. Small data groups stay
  together; large values paginate without entering the footer. Archived PDFs
  retain their original appearance.
- Document templates can use custom watermark text or the configured breeder
  logo, faintly on every page. Header logos remain independently selectable;
  watermark settings are retained in template downloads, backups and previews.

## [0.32.1] - 2026-10-25

### Fixed

- Document template import, editing and contract saving now work on local HTTP
  Home Assistant connections without the secure-context-only `randomUUID` API.
  File reading, invalid JSON and editor errors are reported separately.

## [0.32.0] - 2026-10-25

### Added

- Report & export now includes document templates and per-puppy contracts, with
  linked buyers, breeder/parent identities and litter-specific payment fields.
  Includes a neutral handover example, a block editor and JSON
  template import/download. Missing required fields and changed source data
  prevent final saving until checked again.
- Template editing includes block navigation, duplication and deletion recovery,
  explicitly ordered data fields, errors linked to their parts, an unsaved PDF
  layout preview and draft JSON downloads.
- Private PDF archive retains exact generated bytes and template/data snapshots.
  Full backup format v7 includes the archive and custom templates; v4/v5/v6
  backups remain readable. Full file-import limit is now 128 MiB. Restoring v7
  requires this or a newer compatible integration version.
- Breeder options now include structured contact/address, representatives,
  registration, UBN and bank details for document fields.

### Changed

- Default PDF branding uses the Puppy Tracker integration icon. Private breeder
  artwork and private contract wording are not bundled; users can upload their
  own logo and import their own document templates.

## [0.31.2] - 2026-10-24

### Added

- Owner management shows visible/total contact counts and clears litter, status
  and search filters without losing sorting or unsaved puppy-link choices.
- A collapsible pickup schedule groups matching dossiers by expected date, with
  owner, litter and linked puppy/collar labels, past-date hints and direct editing.
  Placed/archived dossiers are excluded; long schedules scroll internally.

## [0.31.1] - 2026-10-24

### Added

- Non-blocking duplicate-contact hints compare email/phone values across all
  dossiers, exclude the edited contact and offer explicit reuse with draft-discard
  confirmation. Shared partner details remain allowed; nothing is merged automatically.
- Owner contact details offer call, compose-email, explicit-international-number
  WhatsApp and copy actions, with localized feedback and no automatic messages.
- Owner management sorts by name, next pickup, placement phase or highest
  recorded outstanding balance; unknown dates/amounts sort last and CSV follows.
- Phase-aware owner attention actions open the relevant litter/contact fields
  for missing contact details, missing pickup dates or recorded outstanding payments.
- Collapsed owner rows show pickup dates and explicit outstanding balances per
  visible litter dossier, without treating unknown balances as zero.
- One shared owner status filter for management and the preference matrix:
  active dossiers, all dossiers, each placement status or archived dossiers.

### Changed

- Sold dossiers stay visible in the default active view until the puppy is
  placed. Only placed and archived dossiers start hidden. Status and payments
  remain independent; filtering never changes stored data.
- Owner CSV follows the open view's selection, including matrix litter/status
  and conflict filters. Management search and linked-puppy labels use only the
  matching litter dossiers. Saving a status change reveals the saved dossier
  when it would otherwise fall outside the current status filter.

## [0.31.0] - 2026-10-23

**Breaking API change:** interactive owner updates/deletions now require the
revision returned by the owner API; puppy-link changes require the previously
displayed links. Restart Home Assistant and reload open dashboards after updating.
Custom API clients must send these concurrency fields. Stored owner data and
backups are unchanged from 0.30.0; upgrades from older versions still require
the backup and migration precautions described under 0.30.0 below.

### Added

- Compact owner editing with independently collapsible contact, address,
  placement, puppy-preference, financial and note sections. Contact opens by
  default; section-specific edit actions and the matrix open the relevant fields.
- A localized unsaved-changes indicator updates without rebuilding the form.
  Validation opens the section containing the invalid field before focusing it.

### Fixed

- Owners refresh after changes on other devices and reconnects without replacing
  active forms or focused inputs. Unchanged data does not rebuild the card;
  measurement-only updates do not redraw owner profiles or the preference matrix.
- Stale owner saves, deletions, dossier assignments and puppy-link edits are
  rejected instead of silently overwriting newer changes. Drafts remain available
  until the user explicitly loads the latest data and confirms discarding edits.
- Confirmed owner changes remain visible when their follow-up refresh fails.
  A separate refresh action retries only the read, never the saved operation.
- Late responses and subscriptions cannot reintroduce data after changing user,
  permissions, connection or removing the card. Reconnecting keeps same-user drafts.

### Changed

- Interactive owner updates/deletions now require the revision returned by the
  owner API; puppy-link changes require the previously displayed links. Reload
  open dashboards after updating. Stored owner data and backups are unchanged.

## [0.30.0] - 2026-10-23

**Breaking change:** owner placement/payment data migrates to separate litter
dossiers. Create a full JSON backup before installing. Do not downgrade directly
to an older release after migration; reverting requires restoring the original
backup with the compatible older release. If the litter cannot be identified
unambiguously, the original dossier remains available under **Without litter**
for explicit assignment. See [storage migrations](docs/storage-migrations.md#ownercontact-data-version-2).

### Added

- Owner contacts now have independent litter dossiers for preferences, placement,
  payments, notes and archiving. Litter/search filters and expandable dossiers
  keep multiple litters manageable; assigned puppies are visible in collapsed rows.
- Durable weighing-session checkpoints with explicit restart recovery. Weight,
  progress and completion summary commit together; discarding keeps saved history.
- Shared ordinary/mobile recovery controls with saved progress, explicit
  resume/close, confirmation, permission checks and stable input elements.
- A two-minute Undo action for the last station weighing, including correct
  progress after auto-advance/reweighing, completed-session reopening and tagged
  completion-notification withdrawal. Corrections and history remain intact.

### Changed

- Owner data migrates to version 2. Legacy placement data is assigned only when
  one litter is unambiguous; otherwise it stays under **Without litter** for
  explicit assignment. Take a full JSON backup before upgrading and do not
  downgrade to an older release after migration. CSV now exports the visible
  dossier selection; select all litters and show completed dossiers for everything.
- Updated the pinned browser-test runtime to Playwright 1.64.1, with a separate
  long-run WebKit lifecycle diagnostic.

### Fixed

- Weighing saves target the reviewed puppy and value atomically, even when
  another dashboard changes the shared station controls.
- Backup rollback cannot erase separately acknowledged concurrent edits.
- Failed or cancelled dossier/history writes no longer leak into later saves.
- Active weighing progress follows deleted, restored and corrected measurements.
- Explicit weight automations remain available during interrupted sessions and
  leave unrelated station drafts untouched.
- Invalid operational checkpoints no longer prevent starting/resetting sessions.
- Completion notifications are withdrawn even after session alerts are disabled.
- Background checklist/navigation updates no longer replay stale scroll positions
  after the user has continued scrolling.

## [0.29.6] - 2026-10-22

### Added

- Contributor guide with local setup, test expectations and privacy guidance.
- Bug-report and feature-request forms for reproducible, privacy-conscious issues.
- Maintainer conventions for commits, versioning, release validation and failed
  releases.
- This changelog and links from the documentation index.

### Changed

- Clarified the separation between the completed security review and ongoing
  contributor/release procedures. No user workflows, data formats or permission
  policies change in this documentation release.

## [0.29.5] - 2026-10-22

### Added

- Guided setup checklist for administrators in the Home and Mobile workspaces.
- Clear empty-care states with relevant next actions.
- Daily progress per care program, with missed items counted separately.
- Explicit reuse of a previous feeding or medication entry as an editable draft
  for the selected owner, with a fresh timestamp and visible source. Medication
  doses are copied literally, never calculated; saving remains explicit.

### Changed

- Separated daily execution from schedule management in Care workspace navigation.

[Unreleased]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.42.1...HEAD
[0.42.1]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.42.0...v0.42.1
[0.42.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.41.0...v0.42.0
[0.41.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.40.1...v0.41.0
[0.40.1]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.40.0...v0.40.1
[0.40.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.39.0...v0.40.0
[0.39.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.38.0...v0.39.0
[0.38.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.37.2...v0.38.0
[0.37.2]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.37.1...v0.37.2
[0.37.1]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.37.0...v0.37.1
[0.37.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.36.0...v0.37.0
[0.36.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.35.0...v0.36.0
[0.35.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.34.2...v0.35.0
[0.34.2]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.34.1...v0.34.2
[0.34.1]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.34.0...v0.34.1
[0.34.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.33.0...v0.34.0
[0.33.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.32.6...v0.33.0
[0.32.6]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.32.5...v0.32.6
[0.32.5]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.32.4...v0.32.5
[0.32.4]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.32.3...v0.32.4
[0.32.3]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.32.2...v0.32.3
[0.32.2]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.32.1...v0.32.2
[0.32.1]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.32.0...v0.32.1
[0.32.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.31.2...v0.32.0
[0.31.2]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.31.1...v0.31.2
[0.31.1]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.31.0...v0.31.1
[0.31.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.30.0...v0.31.0
[0.30.0]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.29.6...v0.30.0
[0.29.6]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.29.5...v0.29.6
[0.29.5]: https://github.com/aranaformae/HA_PuppyTracker/compare/v0.29.4...v0.29.5
