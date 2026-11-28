# Puppy Tracker architecture

## PDF branding boundary

Breeder identity lives in `settings.breeder`, with a name up to 200 characters,
contact text up to 2000 and a local logo path up to 2000. A dedicated options
flow edits it with validation and rollback on failed writes. Monitoring updates
preserve those fields. Complete backups include this identity; full replacement
restores it, partial/merge imports keep the current identity, and old full backups
default to empty fields. Uploaded images use private managed storage; only the
legacy local-path option keeps its image in HA's `www` directory. Structured
contract fields (representatives, street/postal code/city, phone/email,
registration, UBN, IBAN/account holder) are optional strings up to 300 characters.
The report export WebSocket accepts only bounded `branding.logo_base64`
(up to 700000 encoded characters). Name/contact come from storage at export
time; clients cannot override them. `report/logo` exposes only the stored logo
path, not contact information. The Report
card obtains PNG/JPEG images only from the HA origin, converts them to bounded
RGB JPEGs and closes decoded image resources after use. The backend never
fetches URLs or reads caller-supplied filesystem paths. It validates JPEG
dimensions (maximum 2048 per side), RGB/8-bit frame information and a 512000-byte
limit before embedding; invalid custom input uses the bundled logo.
Logo, breeder name, breeder contact and puppy profile note have separate
section flags. Contacts and profile notes default off. Profile notes require
Identity, and selecting one puppy cannot expose another puppy's note.

This document describes the architectural direction and current pre-1.0 contracts of Puppy Tracker.

The [Security and privacy review](SECURITY_PRIVACY.md) defines the permission
matrix and export trust boundary. Private owner/contact/payment reads, all
exports and custom WebSocket mutations require an administrator. Custom domain
services use HA's admin-service helper, preserving trusted user-less automations.
Native HA entity controls retain HA entity permissions; the shared dashboard
is not a per-owner portal. Private HTTP downloads recheck the HA principal even
for signed links. Diagnostics expose aggregate integrity information, not raw IDs.

User-facing setup and card instructions live outside this document. See the
[documentation index](README.md), [dashboard card reference](DASHBOARD_CARDS.md)
and [notification guide](NOTIFICATIONS.md). Keeping implementation contracts
here prevents the root README from becoming a second architecture manual.

## Goal

Puppy Tracker is a Home Assistant integration for maintaining litter, mother-dog and puppy care data while retaining specialised, high-quality puppy weight tracking.

The architecture separates:

1. reusable profile/owner data;
2. high-frequency specialised measurements;
3. chronological dossier records;
4. derived metrics and dossier follow-up actions;
5. persistent generic recurring-care rules;
6. persistent age-based litter care program definitions;
7. derived care/reminder status and notification delivery state;
8. presentation through Home Assistant devices/entities and custom cards.

A central rule is that persistent scheduling definitions and historical facts are different data classes. A reminder or care program may say what should happen; a dossier record says what actually happened.

## Frontend presentation contracts

Managed binary assets use `managed_files.py` and
`managed_files_http.py`. The main store contains a bounded
`settings.files` manifest (content-addressed SHA-256 ID, display name, MIME and
size), plus `breeder.logo_file_id`. Binary bytes live in the dedicated
`config/puppy_tracker/files` directory, with restrictive directory/file
permissions. Files never use uploaded filenames as paths. Traversal IDs and
symlinks are rejected; content checksums are verified on reads.

The native Home Assistant FileSelector in breeder options consumes temporary
uploads in an executor. Pillow (a Home Assistant core dependency) decodes only
PNG/JPEG within byte/pixel limits, strips metadata and normalizes to bounded
RGB JPEG. Filesystem reads, writes, decoding and cleanup run in the executor.
Metadata saves happen after the new blob is durable; failed writes restore the
previous references. Replacement/removal cleans unreferenced blobs only after
commit. Temporary failures may leave a private orphan, retried by later cleanup.

The authenticated file view serves only the currently linked branding asset;
other registered/future attachments are not exposed by it. Preview/report URLs
are signed for ten minutes. They are bearer links for that duration and must
not be logged or published. Upload/removal uses the administrator-only native
integration options flow. The existing local-path and bundled-logo fallback
remain available without introducing general upload HTTP/WebSocket endpoints.

Full backup format v7 carries the manifest and a separate `file_data` mapping
of IDs to base64 bytes; v4/v5/v6 remain readable. Missing/extra blobs, unsafe
metadata and checksum mismatches are refused before restore. Deep image decoding
and immutable-file staging precede the authoritative metadata save. Multi-store
restore pins the original files until commit/rollback is complete, including
cleanup invoked by concurrent breeder edits. Rollback restores the original
metadata and drops newly unreferenced staged files. This is coordinated rollback,
not crash-atomic filesystem/database transactions. Partial imports preserve
destination branding; general attachment links and public serving policies for
puppy/record documents are still future work (issue #19).

### Document templates and immutable contracts

`document_templates.py` owns a versioned, bounded plain-text block schema and
field registry. Substitution accepts only known `{{ group.field }}` tokens;
there is no evaluator, HTML renderer or external include. The built-in neutral
handover example is a packaged JSON resource; users copy it into
`settings.document_templates`. A fixed, cached public catalog contains six
starter types in Dutch/English, including a payment receipt for one selected
active owner/litter payment event; copies
are returned so a caller cannot mutate the cache. All built-in IDs are
protected from template writes/deletion and custom-backup collisions. The
original Dutch handover ID/content remains stable.
Built-ins do not consume custom-template slots. The UI groups standard templates
by language, defaults to the HA language and keeps custom templates separate.
Custom template edits/deletes use revision fingerprints, and identical save
retries are idempotent. Template IDs generated by the editor survive retries.
The document API checks receipt ownership and void state on both preview and
save. The selected event ID participates in the preview fingerprint; a later
correction invalidates the preview. Placement, litter birth, puppy birth and
latest active measurement fields come from the selected litter and puppy.
Profile notes enter archived document snapshots only when the template uses
that field. Existing snapshots remain readable because the schema is unchanged.
The editor's on-demand inline preview uses the existing admin-only template
preview response; it renders one page at a time in the browser with packaged
PDF.js display files and never publishes the PDF through a static path. The
viewer is disposed on edits, exit and disconnect. No preview is stored in the
template, local draft or archive. PDF.js is vendored under
`frontend/vendor/pdfjs/` with its license and provenance.
Private contract wording is never bundled; administrators import their own
JSON templates. PDF fallback branding reuses `brand/icon@2x.png`, converted once
to a bounded JPEG and cached for the PDF writer. Uploaded breeder logos remain
installation-specific and override that fallback.

`document_api.py` registers admin-only `documents/list`, `documents/template/save`,
`documents/template/delete`, `documents/template/preview`, `documents/preview`, `documents/save`,
`documents/download` and `documents/delete`. Context is resolved from the
selected puppy, its actually linked buyers, the primary buyer's exact litter
dossier, mother/father identities and central breeder data. The only manual
values are signing date/place; clients cannot override financial or contact
fields. Missing required data blocks final saving. Multiple buyers' contact
fields are incomplete if any selected buyer lacks that value.

Preview and save take a consistent cross-store snapshot using the exclusive
mutation coordinator. A SHA-256 fingerprint covers the template, values,
parties and logo. Save recalculates it before writing, preventing use of stale
previews. A client request ID makes successful document saves retryable without
duplicates. `document_pdf.py` uses the existing PDF writer in an executor, with
page furniture, bounded logos, labelled fields and signature space. Its document
subclass owns typography, the aligned title/logo header, ruled section headings,
shaded data labels and separate seller/buyer signature and initials areas; the
general report layout is independent. Pagination measures heading and row groups
before drawing, keeps ordinary identities together, and splits oversized values
by line within the body bounds. Decoration and JSON schema options remain
independent of presentation, and archived PDF bytes are never restyled.

Templates can carry optional `watermark_type` (`text`/`logo`) and literal
`watermark_text` (150 characters). Missing keys preserve old normalized template
revisions; the existing `watermark` flag remains the enable switch. The editor
presents a single none/text/logo selector. Backend logo resolution and preview
requests include the branding asset when either the header or logo watermark
requires it. The PDF writer registers an ExtGState for 7.5% opacity; each page's
watermark uses isolated graphics state and is prepended behind its content.
The same image resource is reused for header and watermark, without duplicating
the image bytes or changing report exports that have no graphics states.

The archive in `settings.documents` stores only identity/link metadata and
content-addressed references. Each document has an exact PDF blob and a JSON
snapshot containing the normalized template/revision and resolved string
values. Later source edits, unlinking or deleting live records do not rewrite
the historical contract. No full contract text is carried in dashboard state.
Main-store `_mutation()` rollback protects metadata, and failed file writes
clean unreferenced blobs. This is coordinated rollback, not crash-atomic disk
transactions. Explicit archive deletion removes unreferenced PDF/snapshot
files; deleting a template preserves archived documents.

Managed-file validation now also accepts bounded PDF and validated snapshot
JSON blobs, with checksums, per-file limits and a 32 MB aggregate limit. The
existing HTTP file route still serves only the selected logo. PDFs are returned
as admin WebSocket attachment downloads. Full v7 backups include templates,
metadata and both blob types; partial/merge imports retain destination settings.
The full import upload limit is 128 MiB. Backup formats 4/5/6 remain readable;
archives require v7. Details and format limits: [Document templates](DOCUMENT_TEMPLATES.md).

The Report card mounts `puppy-tracker-documents` lazily as an internal component,
not a new Lovelace card. It retains that DOM subtree across report refreshes,
including active input focus. The component keeps drafts locally, locks only
its own actions while working, clears private state on principal changes and
rejects late responses after disconnect/revocation. PDF report settings and
document selections remain independent. The report supplies an immutable
`{litterId, puppyId}` hint only when opening the document section, after its own
data has loaded. `prefillSelection` queues that hint if the document model is
still loading, validates IDs against that model, and can preselect a primary
buyer only for one valid linked contact. A whole-litter/mother/unknown puppy
leaves the document puppy empty; it never falls back to the first puppy.

Manual document/template/payment/party/detail changes, a checked preview and
opening/restoring a template editor protect document selection from reseeding.
The hint is not a live binding: report refreshes and top-level changes cannot
mutate an open form or its preview/save snapshot. Shared document controls keep
using the same canonical selection and fingerprint endpoints. The context block
uses those IDs to resolve names; updating it after extra-buyer or preview-party
changes does not replace input controls. PDF/CSV and litter/mother JSON each
render a scope summary matching their existing export contracts. The archive
remains global and is labelled independently.

`puppy-tracker-document-draft.js` maintains one bounded (500 kB) local recovery
copy per HA user ID and browser origin. A 600 ms debounce avoids writes and DOM
replacement on each keystroke. `pagehide`, hidden-page visibility and component
disconnect flush pending edits; listeners/timers are removed on disconnect or
principal changes. The copy contains the editor's template, stable ID/original
revision and open-block/inner-scroll state, never the buyer selection or a final
PDF preview. Restore validates the envelope and block shapes before rendering.
The copy remains until explicit discard or successful template save. A stored
value comparison prevents a tab from overwriting/removing another tab's newer
copy; storage failures leave in-memory input and JSON download available. Local
recovery is not an HA store or part of integration backups, and read-only users
cannot activate the document UI. No browser persistence uses an anonymous user
key when HA has not supplied an ID.

`puppy-tracker-document-editor.js` owns block editing as a controller within that
component. Ephemeral block IDs preserve expansion state across reordering and
never enter template JSON. Deletion recovery retains up to 20 removed blocks;
ordered data fields are edited explicitly. Typing updates draft state and
validation feedback without replacing focused inputs. Layout preview validates
an unsaved template server-side and substitutes registry labels, without reading
buyer values or persisting anything. It does not authorize final document saving;
that still requires a fresh actual-data preview and fingerprint.

Document request IDs, template IDs and editor block IDs use the shared
`createUuid()` helper backed by `crypto.getRandomValues`, which also works on
local HTTP origins. They do not depend on secure-context-only `randomUUID`.
Import runs inside the component's guarded asynchronous operation lifecycle;
read/JSON/format errors remain distinct from editor failures.

`storage_lock.py` coordinates all main, owner and scheduling-store writes.
A full restore waits for existing writes (including nested cross-store
executions), then holds an exclusive write barrier through commit or rollback.
New edits wait outside the stores and only run against the final state; a
rollback cannot erase a separately acknowledged edit. Cancellation rolls back
the restore and releases the barrier. Individual stores retain their own locks,
so ordinary unrelated writes remain concurrent. Mother-profile composite writes
participate for their entire operation, including the persistence step.

Main-store mutations use one `_mutation()` context: acquire the coordinated
store lock, snapshot live data and integrity diagnostics, and restore both if
validation, persistence or cancellation fails. Dossier add/edit/move/delete/
restore use this same path for litter, mother and puppy ownership, as do weight
history corrections and profile/settings writes. A rejected write therefore
cannot leak into a later unrelated successful save. Binary-file cleanup retains
its separate best-effort handling for immutable staged files.

`rolling_growth.py` derives 48/72-hour percentage series and a 48-hour
time-weighted mean from effective measurement history. Duplicate instants are
collapsed deterministically; cumulative trapezoidal areas and binary-search
window boundaries avoid a quadratic rescan. Full coverage is required and
window endpoints may be interpolated, never extrapolated. These series are
transient `growth_analysis.rolling_growth` response data, not stored entities.
The existing normalized 24-hour monitoring calculation remains unchanged.
`weight_projection.py` fits a continuous elapsed-time-weighted linear trend
over the latest 14 days for the indicative eight-week weight. Four distinct
measured instants and seven days of coverage are required. Piecewise-linear
integrals make the fit independent of denser sampling on the same curve.
The variation band is descriptive, not a confidence/prediction interval.
`growth_analysis.eight_week_weight` is derived response data; it is neither
persisted nor part of notification thresholds. Existing short-window milestone
projections retain their own settings and behavior.

`puppy_tracker/weight/preview` is an authenticated, read-only WebSocket command
using `weight_change_anomaly`, the same rule used after persistence. It returns
anomaly metadata, the current baseline ID and the session ID/revision.
The shared Weighing surface binds confirmation to litter, puppy, entered value
and baseline ID. A busy guard and disabled controls protect the async preflight
and save path; direct record-weight actions are not changed by this UI prompt.
`puppy_tracker/weight/save` commits the explicit litter, puppy and entered
weight in one administrator-only command. It checks the reviewed session and,
inside the storage lock, the baseline and any anomaly confirmation. The card
does not write the shared number entity before pressing a save button. Native
station buttons and this command share `weighing.py` duplicate protection,
bound to the actual latest measurement. A changed connection/principal cannot
continue a preflight or apply late feedback to a different client context.
Ordinary HA state refreshes with the same connection/principal may replace the
`hass` object without cancelling the save. Atomic saves follow the administrator
data-write policy; reader controls remain disabled with a localized reason.
Busy completion reapplies the latest permissions instead of restoring stale
button states. Native HA entity-control rights are unchanged.
Shared Workspace scroll preservation flushes the synchronous layout update and
restores only changed ancestor/page positions before returning. It never queues
an old position in an animation frame, which could undo a newer user scroll
while checklist completion or navigation updates arrive in the background.

Dossier share `puppy-tracker-dossier-search.js` for accent- and
case-insensitive title/note/result matching and localized search controls.
The query is transient presentation state. Filtering runs over the full loaded
scope, before the Dossier display batch. Input changes replace only the result
list and counts, retaining search DOM nodes. Dossier record actions use
one delegated list listener and authoritative aggregate record keys, so newly
filtered results keep the existing owner-safe edit/delete/move/restore routes.
Background refreshes retain a focused search field. No backend API or storage
migration is added.
Partial updates also synchronize chip state, visibility toggles and search
controls when a pointer action does not blur the search field, as on Safari.

`puppy-tracker-record-editor.js` owns the common saved-item editor and correction
dialog. Dossier, Today's activity list (including Mobile), Temperature
and Behavior history pass an explicit source record ID,
owner scope, puppy ID and litter ID. Display-event IDs are never used as storage
IDs. The editor fetches the canonical record with deleted history included,
checks the returned write permission, and refuses stale/deleted records before
enabling editing. Mother records use the mother API; puppy/litter records use
their exact owner route. Unknown structured fields and internal care links are
preserved. Care result status/result/score and behavior criteria have typed
controls; care/behavior entry types are locked while editing.

The editor is a custom element containing a native modal `dialog`, mounted
outside card rendering. Native modality traps focus and prevents background
interaction; card refreshes cannot remove the form. Its short-lived draft is
never persisted to card state. Failed saves retain the same form, closing a dirty
draft asks for confirmation, and a busy guard prevents duplicate writes. Source
card disconnection closes its dialog; close restores the original focus with
`preventScroll`. Backend admin checks remain the authorization boundary.

Scheduled-care execution uses this same editor in `care` mode and creates a
new fact. `openCareExecutionEditor` snapshots the occurrence and owner context;
`puppy-tracker-care-result-editor.js` now only adapts source-card refresh and
saved-result feedback. It owns no overlay, form state, validation or write loop.
Ordinary age-based programs render compact fields selected by `result_fields`;
clinical courses retain their specialized administration fields. Both use the
same transient FormState, native dialog, validation, busy guard, error/retry,
close and focus restoration lifecycle. Existing saved care results still expose
editable result and score fields. The canonical care endpoint validates the
current program and occurrence, preserves instructions in the fact and rejects
duplicate results. Ordinary completion sends the actual registration timestamp;
no scheduling data or saved dossier record is rewritten. Weight-event pencils fetch the exact active measurement
and call `measurement/correct`, preserving the original version. They never call
`record/update`. Behavior labels and criteria live in
`puppy-tracker-behavior-schema.js`, shared by the specialized observation entry
surface and the common saved-item editor.

`puppy-tracker-form-state.js` owns shared transient form snapshots, changed-value
checks, localized discard prompts, field-error presentation and saved-item
feedback helpers. DOM-owned forms (Owners, Programs, Reminders and profile notes)
restore their raw field values, including invalid input, after a redraw or failed
save. Model-owned forms keep their existing draft model and use the helper for
change tracking and feedback rather than a second editable store. Dynamic
care-instruction rows are retained with their values. Listener groups are
aborted on rebinding/reset; there is no global event hook, autosave timer,
local-storage draft or extra persistent store.

Workspace retains inline drafts when detaching a tab and blocks tab changes
during a save. Cancelable litter requests inspect every retained child before
replacing surfaces, with one confirmation for all changed drafts. Noncancelable
native/entity announcements preserve busy or dirty children under their original
owner context. Once that draft is finished, reopening its tab resynchronizes
with the Workspace litter. Repeated same-litter announcements do not rebuild
surfaces. Backend owner IDs and authorization remain authoritative.
Saving a form is distinct from refreshing its history, and only successful saves
clear its draft. `recordEditorState` exposes the active editor's open/busy/dirty
state to the Care surface and Workspace. This replaces the former care-popup
flags and separate `_careFormState`. Refresh deferral and context navigation use
that shared state; cancelable litter changes request editor closure, while native
announcements preserve dirty/busy source cards. After an unsuccessful save,
controls regain their previous disabled state, including locked categories and
hidden missed-treatment fields. A failure after a confirmed write is reported as
a refresh failure, with the result already saved and no retry-write prompt.

The frontend cards are projections of the same authoritative entities and
WebSocket data; they must not maintain a second measurement or care-result
store. The Weighing surface calculates the pre-save comparison from the
selected puppy's current and previous weight entities and shows the last
weighing timestamp plus elapsed time. The Growth and Mobile presets compose
that same surface with the detail block enabled, so mobile and desktop expose
the same save-context information.
The session progress sensor exposes `litter_id` and a copied
`weighed_puppy_ids` list. The shared Weighing surface uses these IDs to decorate
native select labels without changing option values, order or availability.
Remaining/next sensors also expose ordered `remaining_puppy_ids` and `puppy_id`,
and Puppy Select exposes its label-to-ID `puppy_options` map. The shared
`_weighingPuppies` projection supplies both initial and incremental rendering;
list visibility never removes the selected puppy's data. Legacy label fallback
resolves only unique matches rather than choosing the first duplicate name.
Markers are restricted to active/completed sessions for the selected litter.
Puppy selection retains the local weight draft; saving and explicit litter
selection keep their existing draft-reset behavior. Incremental option updates
retain DOM nodes and refresh only labels/classes when completion changes.
The last-puppy sensor carries the exact saved litter, puppy and measurement IDs
from `mark_weight_recorded`. The compact correction editor fetches that specific
active measurement and submits to the existing admin-only correction API,
omitting timestamp so the original instant is retained. Correcting the tracked
measurement advances its runtime reference to the replacement ID and updates
the last weight without changing weighing progress. Reset/start clears that
reference. Session start/reset is one status-derived command, not a second
frontend session state.

The Litter and Tracker Overview cards share the practical puppy summary fields:
current weight, change from the previous measurement, 24-hour growth, growth
since birth, last weighing and status. Overview-specific growth analysis stays
in its analysis presentation and does not alter the shared summary contract.

The Care Execution surface is an operational projection of open care occurrences.
It supports a selected scheduled date, previous/next date navigation and an
internally scrollable list capped at `60vh`. Date selection changes only the
frontend projection; completion still records the authoritative occurrence by
program, puppy and occurrence ID. The Mobile preset exposes this as a dedicated
Care tab, configured to the current day and without the extra date
navigation so weighing and care execution can happen in one touch surface.

Interactive card rerenders must preserve the surrounding dashboard scroll
position. This includes both the browser viewport and scrollable Home Assistant
view containers. Programmatic focus used when opening editors must use
`preventScroll`, so exposing an input does not unexpectedly move a phone or
tablet dashboard.

Card-owned behavior is implemented by the card itself or by a helper imported
directly by that card. In particular, Attention loads recurring reminders as
part of its normal data cycle before filtering and item limits are applied, the
Recurring Reminders card resolves its mother owner through the mother API, and
the Litter card invokes its profile/detail presentation helper explicitly.
Small reusable helpers such as collar colors are imported by their consumer,
while one-card layout behavior remains on that card. Cross-card modules remain
only where one feature deliberately coordinates several independently defined
card surfaces. Today, Attention and Care Execution import named care load/render
functions and invoke them explicitly in their own lifecycle. Attention does the
same for acknowledgement and mother-action presentation. There is no global
card-hook registry: composition order is visible in each base card, while
neither `frontend.py` nor the Workspace has to encode helper initialization.

`frontend.py` is the authoritative registration order for card elements only.
Imported helpers are ordinary ES-module dependencies of their owning cards.
Every card owns its localization lifecycle; the large
Overview dictionary is a stateless helper imported directly by that card.
Summary and Litter render their localized UI directly. Dossier
render their list actions directly, while the shared saved-item editor owns
the editing dialog and source-owner save routing. Shared care layers
export ordinary functions; their callers determine a fixed, reviewable order.
A new one-card behavior should live in that card or be imported directly by it,
never depend on replacing a prototype later in the sequence.

User-facing setup and daily actions are explained in the
[plain-language Dutch manual](GEBRUIKERSHANDLEIDING.md). This document describes
the implementation contracts rather than replacing that guide.

## Integration identity

```text
Display name: Puppy Tracker
Domain:       puppy_tracker
Package:      custom_components/puppy_tracker
Storage key:  puppy_tracker
WebSocket:    puppy_tracker/*
```

The old prerelease `puppy_weight_tracker` identity is intentionally not retained as a compatibility layer.

### Home Assistant platform boundary

The integration exposes calendar, sensor, binary-sensor, select, number, switch
and button platforms. Per-puppy and per-litter entities are projections of the
same storage and metric functions used by the cards; they are not an
independent state model. The weighing-station controls use runtime selection
and session state, while a saved weight always enters authoritative
measurement storage.

The read-only per-litter calendar derives open dossier follow-ups, unfinished
care-program occurrences and the next open moment of each recurring reminder
from detached data snapshots. It does not copy scheduled items into a new store or expose
historical notes as entity attributes. Reminder completion is projected from
active owner-specific dossier records before calculating its effective due
time, including a bound postponement; it does not create speculative future
slots. The calendar refreshes after dashboard mutations and on a 30-minute
timer. Entity name/availability/device metadata and the next-event list are cached:
Home Assistant's repeated property reads never copy dossier history or rederive
care. At event boundaries the getter advances through the cached list. The current
366-day outlook is refreshed asynchronously (including explicit
`homeassistant.update_entity` requests); date-range queries use independent snapshots and never replace that entity cache.

Snapshot capture participates in the existing cross-store mutation barrier and
copies a litter once, plus its mother and schedule definitions. Owner histories
are reused for follow-ups, care-result indexes and recurring completions. Only
detached copies go to executor jobs; workers do not access live stores or HA
entity APIs. Queries bound age/course occurrence generation conservatively by
local dates, then enforce exact instant overlap and exclusive-end semantics.
Timed calendar blocks normally use 30 elapsed minutes. When an autumn fold would
make the local end clock precede the start (rejected by HA calendar validation),
the display block ends 30 wall-clock minutes after its local start instead. This
changes only the calendar display end, never the scheduled care/reminder instant.
Signals arriving during a calculation request a coalesced rerun; stale results
are not published. Refresh tasks use non-eager start so their tracked handle is
assigned before they can finish. Entity removal cancels pending refresh
publication and ignores dispatcher callbacks already queued before removal. Errors
make the entity unavailable and are logged; a later signal/timer can retry.
This follows the [Home Assistant entity-property guidance](https://contributors.home-assistant.io/core/entities/entity-class/#property-methods).

Eight Home Assistant actions form the supported automation boundary:

```text
puppy_tracker.create_litter
puppy_tracker.add_puppy
puppy_tracker.record_weight
puppy_tracker.backup_to_file
puppy_tracker.add_dossier_record
puppy_tracker.update_dossier_record
puppy_tracker.delete_dossier_record
puppy_tracker.restore_dossier_record
```

Their runtime schemas in `__init__.py` are authoritative. `services.yaml`
mirrors those fields for the Developer Tools action UI and must be updated in
the same change whenever an action schema changes. Litter and puppy arguments
are stable Puppy Tracker UUIDs, not names or entity IDs.

The public automation events `puppy_tracker_weight_recorded` and
`puppy_tracker_weighing_session_completed` are emitted only after a successful
measurement commit by the central weighing-session path. Their names and the
fields documented in `HOME_ASSISTANT.md` are compatibility-sensitive. Internal
dispatcher signals only refresh entities and dashboards and must not be used
as automation contracts. Measurement corrections and deletions are separate
mutations and do not emit `weight_recorded`.
`puppy_tracker_dossier_record_changed` is emitted by the shared litter/puppy
and mother storage mutation paths after a successful save. Its `action` and
identity/owner fields are documented in `HOME_ASSISTANT.md`; no user-written
content is placed on the Home Assistant event bus. No-op soft-delete and
restore calls do not emit duplicate events. The event is independent of the
internal dashboard refresh dispatcher.
`add_dossier_record` requires an explicit `litter`/`mother`/`puppy` scope and
rejects a missing or mismatched puppy ID. Its admin-only service handler calls
the same storage mutation and dossier dispatcher as the WebSocket entry point.
It optionally returns the saved record ID and owner identifiers through Home
Assistant's service response mechanism. The service and response field names
are public automation contracts; changes require documentation and migration
guidance. This action exposes creation only, with no separate state store.

## Core hierarchy

```text
PuppyTrackerStorage
├── mothers[]
│   └── Mother
│       ├── profile fields
│       └── records[]
└── litters[]
    └── Litter
        ├── profile fields
        ├── mother reference/context
        ├── records[]
        ├── last_completed_session
        └── puppies[]
            └── Puppy
                ├── profile fields
                ├── profile_note
                ├── records[]
                └── measurements[]

RecurringReminderStore
└── reminders{}

AgeBasedCareProgramStore
└── programs{}

CareProgramTemplateStore
└── user-owned templates{}

OwnerStore
└── reusable owner/contact profiles{}
    ├── shared contact/address fields and notes
    ├── placements{litter_id}
    │   ├── placement and manual payment fields
    │   ├── puppy_preferences[] -> {puppy_id, note}
    │   ├── payment receipts and void history
    │   └── status_history[] and litter notes
    └── unassigned legacy dossier, when present
```

The recurring-reminder, age-based-care and care-template stores are intentionally separate from the main dossier storage. Owner/contact profiles are also reusable records outside the puppy profile. Dossier records describe facts that happened; scheduling definitions and templates describe future rules or reusable configuration. Derived reminder/care occurrences are projections and are not persisted as a second task database.

## Owner scopes

Care data and recurring reminders use explicit ownership. Current logical scopes are:

```text
litter
mother
puppy
```

A litter-scoped record/action belongs to the whole nest. A puppy-scoped record belongs to one puppy within a known litter. A mother-scoped record belongs to a persistent mother profile and carries litter context where appropriate.

Ownership is not inferred from display names. IDs are authoritative.

### Mother identity

A mother dog is a reusable first-class owner, not merely a string copied into each litter. The same mother can therefore participate in multiple litters while keeping one persistent identity and dossier.

Frontend code must resolve mother identity through the mother-scope API/storage contract. It must not assume that the normal litter dashboard payload contains a directly usable `mother_id`. This rule prevents cards from disagreeing about whether a mother exists.

Mother devices are top-level Home Assistant devices rather than children of one litter because one mother can span multiple litters.

## Why measurements remain separate

Weight measurements are time-series data with behaviour generic dossier records do not need:

- current/previous value selection;
- normalised 24-hour growth calculations;
- correction chains;
- soft-delete/restore semantics;
- birth-weight synchronisation;
- charts;
- frequent updates;
- monitoring thresholds.

### Per-litter growth analysis configuration

Growth monitoring has global defaults, with optional per-litter overrides stored in
the litter record under `growth_analysis`. Missing or empty overrides resolve to
the global integration settings, preserving the behaviour of existing litters.
The initial configuration envelope supports minimum daily growth, maximum time
between weighings, monitoring age, first-day maximum loss, an optional expected
adult-weight range and descriptive `breed_profile`/`size_class` metadata.

The litter options form uses `suggested_value` for clearable growth fields.
Absent overrides have no schema default: `NumberSelector` cannot validate
`None` as a float. Clearing a suggested override restores its fallback on
submission. Milestone percentages, doubling reference age and projection
sample count are exposed in the same form and normalized by storage.

Puppy and parent optional identity fields follow the same clearable suggestion
contract, including dates and birth weight. Notification recipients are also
suggestions, so an omitted picker value clears the list. Monitoring and
notification forms preserve the other form's settings through the shared storage
API. `NotificationSettingsMixin` owns the sole monitoring settings route.
Unchanged puppy birth-time input retains the original timestamp because the
datetime selector only displays whole seconds.

The derived `growth_analysis` summary also compares the latest change with the
recent series. A sufficiently large isolated jump is returned as a data-quality
hint (`possible_input_error`), so the UI can ask for a scale/input check without
pretending to diagnose the puppy.

When at least two active puppies in a litter have a current measurement, the
summary also includes `litter_comparison`: measured sample size, descending
weight rank, litter median, percentage difference from that median and a coarse
`below_median`/`near_median`/`above_median` position. The comparison is a
contextual within-litter signal only. It does not account for sex, birth order,
parent size, breed curve or veterinary condition, and it must not be presented
as a diagnosis. A current measurement is required for every puppy included in
the comparison; missing or stale historical values are not substituted.

The same summary includes `weight_pattern`, which marks `sustained_loss` after
two consecutive negative measurement changes. This is deliberately separate
from the canonical single-step monitoring status: one temporary decrease can be
shown as a normal weight-loss status, while the overview can still identify a
repeated downward pattern for manual review.

The summary also marks `sustained_low_growth` after two consecutive normalized
growth periods fall below the active per-litter minimum, but only while growth
monitoring is active for the puppy. This avoids turning a single noisy interval
or an age outside the configured monitoring window into a persistent warning.

When at least two puppies have a usable normalized daily-growth sample, the
summary also exposes `litter_growth_comparison`. It uses the median daily-growth
percentage, descending tempo rank and the difference in percentage points from
that median. A two-point context tolerance labels the result as below, near or
above the nest tempo. This is a relative monitoring aid and is not a breed
standard, adult-weight prediction or medical threshold.

For puppies with at least three valid growth intervals, `growth_variability`
reports the minimum and maximum normalized daily growth, their spread in
percentage points and the median absolute deviation. These are descriptive
quality/context values; no universal cutoff is used because weighing cadence,
scale precision and neonatal circumstances can materially affect the spread.

`measurement_cadence` describes the valid timestamp intervals in the effective
series, including the median, shortest, longest and latest interval. It is
reported as context for interpreting growth and data quality; it does not alter
the canonical due-weighing calculation.

`birth_weight_recovery` compares the latest effective weight with the puppy's
recorded `birth_weight`, returning the absolute difference, percentage of birth
weight and a boolean `regained` value. It is a factual milestone for the
overview and deliberately has no age-based deadline or breed-specific meaning.

`growth_milestones` contains the configured birth-weight percentage targets,
their target grams, actual first crossing timestamps and an optional
`estimated_at` timestamp. Estimates use only the current normalized positive
growth rate and are omitted when growth is zero, negative or unavailable. The
200% target carries a fixed 14-day reference deadline from `birth_time` as a
monitoring aid; it is not a clinical rule and does not replace the normal
monitoring statuses.

Breed metadata is not a clinical model. In particular, Labradoodle is not treated
as one universal growth curve; `australian_labradoodle` and its miniature/medium/
standard size classes are only labels for later analysis unless validated data is
added explicitly.

Dossier displays weight events beside dossier records, but authoritative weight data remains in `measurements[]`.

The Overview card keeps analysis data available independently of presentation.
Per-card options `show_advanced_analysis`, `show_growth_milestones` and
`show_milestone_chart_annotations` control detail panels, milestone progress
rows and chart annotations respectively. Advanced analysis defaults to hidden;
milestones and their chart annotations default to visible. These are
presentation-only options that do not affect metrics, storage or other card
instances.

## Dossier record envelope

Records use a generic outer structure with type-specific payload data. Important timestamp semantics remain:

- `occurred_at`: when the real-world event happened;
- `created_at`: when it was entered;
- `updated_at`: last edit time;
- `deleted_at`: soft-delete time.

These values must not be conflated because timeline ordering, reports and reminder completion depend on the real occurrence time.

Current record concepts include:

```text
note
feeding
temperature
vaccination
test
deworming
medication
vet_visit
milestone
behavior_observation
other
```

Temperature is a structured dossier event. Its Celsius value belongs in record data rather than being encoded only into title/note text.

Feeding is also a structured dossier event. Its optional `feeding_type`, `amount`, `unit` and `observation` values belong in record data and are available from both Dossier and Quick Log. Legacy free-text feeding notes remain valid and are not migrated automatically.

`behavior_observation` is a puppy-only structured dossier event. Its `data.scores`
mapping uses stable criterion IDs and whole values from 1 through 5; optional
observer, context and derived age-in-days remain part of the same event. The
storage boundary validates the mapping and rejects litter/mother ownership. The
longitudinal profile is derived by `behavior.py`: observations are ordered by
their actual timestamps, each criterion is averaged independently, group scores
average the available criteria and the final profile score averages those
criterion means. No mutable second profile database is stored. Integrity and
restore validation enforce the same puppy-only ownership and score contract.

### Changing dossier ownership

The Dossier card can move a record between the literal `litter`, `mother` and `puppy` scopes within the selected litter. This operation removes the record from its current owner list, updates its scope and owner references, and appends it to the destination owner list in one save operation. It preserves the record identity and audit history, so the action is a move rather than a duplicate. Mother moves require the litter's linked persistent mother; puppy moves require an explicit puppy ID. The storage layer rejects mismatched scope/ID combinations at its boundary. Behavior observations can only move from one puppy to another.

The storage layer remains extensible for future validated lowercase snake_case record types. Scheduling layers must validate record types at their persistence boundary rather than allowing invalid types to enter their own stores.

## Profile note versus dossier record

A puppy has one editable `profile_note` for persistent summary information. Chronological observations are separate dossier records with their own identities and timestamps. This preserves filtering, editing, reporting and future categorisation.

## Derived upcoming dossier actions

`upcoming.py` derives follow-up actions from active vaccination, deworming, test
and veterinary-visit records with a `next_due_date` field. These actions are
transient projections and are not stored as a second task database.

Typical statuses are:

```text
overdue
due_today
upcoming
```

Mother records can participate in the same attention surface when their record type contains a supported follow-up field.
The mother records API derives its action summary from the selected current/all
litter record collection through `dossier_action_summary`, rather than returning
an empty placeholder. Deleted sources and active completion records follow the
same `upcoming.py` rules as puppy and litter dossiers, independently of whether
deleted records are included for history inspection.

These four follow-up categories use the common editor's `followup` mode, not
`edit`. It fetches and checks the source, locks the category, initializes a new
execution timestamp, and proposes only reusable product, test-name, laboratory
or provider details as appropriate. Old doses, weights, batches, notes,
findings, references and results are excluded; the next due date is
initially empty. The existing admin-only `record/add` and `mother/record/add`
commands accept optional `followup_record_id` and `followup_due_date` arguments.
Storage validates source ownership, active state, category, exact due date,
required product/vaccine/test name where applicable, and absence of another active completion under its
mutation lock. Completion saves are serialized and roll back runtime data on a
failed disk write, allowing a safe retry.

The new dossier record stores that provenance in `data`; no task store or schema
migration is needed. `upcoming_actions` builds a linear-time set of active
completion keys (owner, category, source ID and due date), then omits matching
actions. Unrelated care, other owners and changed source due dates do not resolve
an action. Deleting/restoring or moving a completion recomputes the projection.
The source record is never rewritten. Existing dashboard dispatch signals update
counts and notification reconciliation. Backup JSON preserves the provenance;
frontend detail views and PDF output hide its internal keys.

## Generic recurring reminders

Recurring reminders are a separate persistent scheduling mechanism for repetitive or one-time care. They are generic by design and are not specific to temperature, medication or weighing.

Authoritative implementation lives in:

```text
recurring_reminders.py
recurring_reminder_api.py
recurring_notifications.py
```

### Reminder envelope

A normalized reminder contains at least:

```text
id
enabled
title
owner_scope
owner_id
litter_id
record_type
match_title
schedule_mode
interval_minutes
fixed_times
notification_lead_minutes
start_at
due_at
last_completed_at
last_completed_record_id
last_completed_due_at
created_at
updated_at
```

Valid owner scopes:

```text
litter
mother
puppy
```

Valid schedule modes:

```text
interval
fixed_times
once
```

For litter ownership, `owner_id` normalizes to the litter ID. Mother and puppy reminders require an explicit persistent owner ID.

### Completion matching

A dossier record completes a reminder only when all required conditions match:

1. reminder is enabled;
2. record is active/not deleted;
3. record type equals `record_type`;
4. optional `match_title` matches exactly after normalized case handling, or an explicit execution links this reminder ID;
5. litter context matches;
6. owner scope matches;
7. owner ID matches;
8. the record has a valid, non-future execution timestamp.

This exact-owner rule is a critical invariant. A puppy temperature cannot complete a mother temperature reminder and neither can complete a whole-litter reminder.

Reconciliation derives the latest completion from active owner history instead
of only moving a stored cursor forward. Editing, deleting, restoring or moving
an execution therefore recomputes the projection. Older manual completion state
without a linked record ID is retained. Explicit `recurring_reminder_id` links
only match that reminder. Historical unlinked records and unflagged records from
other entry points retain category/title matching. New Quick Log records without
an explicit selection carry `data.recurring_completion = "none"`; matching always
rejects this marker, even after edits or backup/restore. Dossier and PDF details
hide it. Explicit execution removes an incoming opt-out marker before linking
the new fact to the selected reminder.

The admin-only `recurring_reminder/record` command uses the shared record editor
in `reminder` mode. The server resolves owner/category from the definition, checks
the expected definition timestamp and due instant, validates execution time and
required category values, and serializes execution against definition changes.
The optional `expected_context` also checks the intended litter, owner scope,
puppy ID and category before either saving or returning an idempotent retry.
The list response's `owner_available` flag excludes definitions whose owner is
no longer linked to the litter from Quick Log choices.
It writes one authoritative dossier fact with `recurring_reminder_id` and
`recurring_due_at`. There is no two-store transaction: reminder completion is a
rebuildable projection, so projection-write failure never requires another care
fact. Repeated requests for the same active execution return its existing ID and
an `already_completed` flag. Failed main-store writes roll back runtime state.
Dashboard signals trigger reconciliation and notification withdrawal as before.
Backups preserve links and the fixed-slot cursor; PDF/detail views hide internal
keys. `puppy-tracker-recurring-surfaces.js` shares Today/Mobile rendering, direct
actions and exact saved-record feedback; Attention and the Reminders management
surface use the same editor and action helper. Seen acknowledgements remain
independent of execution.

The list response includes `last_execution`, resolved by the reconciled record
ID within the exact owner history, cached once per owner per request. It never
substitutes another recent item from the same category. Legacy manual timestamps
without a record ID remain timestamps only. The shared recurring-surfaces module
renders expandable details and schema-labelled values; expansion state is local
to the card and survives its background renders without changing the URL.

The admin-only `recurring_reminder/undo` command accepts the reminder ID, exact
record ID and expected record revision. It serializes against definition changes
and resolves ownership server-side. A synchronous deletion validator runs under
the main storage lock, checking the active execution link, litter/scope, revision
and latest matching execution before soft-deletion. This closes the race with
ordinary dossier edits/moves and newer direct or unlinked executions.
Older manual-only completion
dates are retained separately as `manual_completed_at` during normalization, so
undo/deletion after reconciliation cannot erase this historical baseline.
Failed main-store writes roll back runtime data, including audit entries. Completion
remains a rebuildable projection, with ordinary update signals recalculating
planning and notifications. The UI offers undo only for a new successful save,
not an idempotent retry; its transient confirmation is not backed up or restored.

### One-time postponement

The admin-only `recurring_reminder/postpone` command takes the expected revision
and effective due instant, plus `until` (a future ISO timestamp, or `null` to
cancel). Under the same reminder-store lock as execution and definition edits,
it validates current owner/history and rejects stale projections or moments.
The save rolls back in-memory state on persistence failure; it creates no dossier
record and does not change recurrence fields or completion time.

An additive, normalized `postponement` object persists the original
`scheduled_at`, effective `until`, and completion baseline (`completed_at` and
`completed_record_id`). `scheduled_due_at` calculates the unchanged schedule;
`next_due_at` applies the override only when both the original slot and baseline
still match. The list response exposes `scheduled_due_at`, `postponed` and
`postpone_before`. Fixed-time postponement must end strictly before the next
clock slot, including across midnight. If the next slot already passed, the
overdue moment must be resolved instead of postponed across later turns.

While an active override is in the future, derived status is `postponed`, not
`due_soon`, regardless of notification lead time. The existing notification
coordinator therefore withdraws both tracked delivery types and remains quiet
until the new deadline. At/after that instant normal due/overdue delivery resumes.
Today/Mobile and management retain the item with postponed labeling; Attention
only includes eligible due/overdue items.

An explicit execution retains its effective due instant in `recurring_due_at`
for idempotent retries and records the original slot in `recurring_scheduled_at`.
Reconciliation uses that original slot for `last_completed_due_at`. All internal
keys remain hidden in generic dossier/PDF fields; Last execution labels both
planned times. The dormant override does not affect subsequent occurrences but
can apply again after execution undo/deletion restores its baseline. Definition
changes to owner, matching, enabled state or schedule clear it. Title-only edits
do not. Backup/restore and restart preserve the override without a storage-version
increase or separate task/timer database.

The shared record editor owns a focused `postpone` mode, outside card rendering,
with the same singleton, focus, draft, busy and navigation protections as record
editing. It does not route through dossier save validation. Shared recurring
action helpers render clock/complete controls across the four surfaces.

### Interval schedules

For `interval`, the next due time is:

```text
(last_completed_at OR start_at) + interval_minutes
```

This deliberately makes the schedule follow the actual completion time. A late action shifts the next interval instead of accumulating artificial lateness from an old planned time.

### Fixed-time schedules

`fixed_times` contains normalized `HH:MM` local-clock values. Fixed schedules preserve the timezone represented by the caller/Home Assistant local time. They must not be silently converted through an unrelated process-default timezone before constructing the wall-clock candidate.

The first unconsumed slot after `start_at`, the latest execution and any explicitly
consumed `last_completed_due_at` remains due, even after its time passes. Early
execution consumes the selected slot rather than presenting it again. An actual
late execution advances past missed earlier slots without creating fictitious
logbook executions for them.

### One-time schedules

`once` uses `due_at`. Once a matching dossier record sets `last_completed_at`, there is no next due occurrence.

### Derived reminder status

Reminder status is calculated, not persisted as authoritative state:

```text
completed
disabled
upcoming
postponed
due_soon
overdue
```

`due_soon` represents the configured notification lead-time window before the deadline. A reminder-level `notification_lead_minutes` value overrides the integration default; an empty value uses the global fallback from main storage settings. Valid lead times are 0 through 10080 minutes.

### Recurring-reminder store integrity

The reminder store uses conservative persistence semantics:

- record types and schedule timestamps are validated during normalization;
- unreadable/future definitions are preserved in quarantine instead of silently deleted;
- unchanged records retain their existing `updated_at` values when loaded;
- create/update/delete mutations roll back in-memory state if the Home Assistant store write fails.

Diagnostics expose aggregate reminder and quarantine counts without exposing reminder contents.

## Age-based litter care programs

Age-based care programs schedule actions from each puppy's age. They are different from interval reminders because completion timing must never shift the age calendar.

The same store also supports finite `course` programs for selected pups. Their
occurrence IDs include revision, pup, local date and time; existing age-based
IDs are unchanged. Courses validate timezone transitions, retain plans after a
stop with reason, and write actual medication/deworming data to normal dossier
records. Duplicate active occurrence results are rejected inside the dossier
mutation lock. The Programs API derives per-pup progress from dossier records,
including for stopped courses. Treatment templates use relative duration and
omit pup IDs and absolute dates. See [Care programs](CARE_PROGRAMS.md) and
[treatment workflow design](TREATMENT_WORKFLOW_DESIGN.md).

Authoritative implementation lives in:

```text
care_programs.py
care_occurrences.py
care_status.py
care_results.py
care_program_api.py
care_notifications.py
```

The full contract is documented in [`CARE_PROGRAMS.md`](CARE_PROGRAMS.md).

The execution surface requests `care_occurrences` with `include_execution: true`
and a bounded `days_ahead` (0–365). Other clients retain the original response
by default. The optional `execution` projection in `care_execution.py` adds
follow-ups from `upcoming_actions`, reconciled reminder items from the same
`async_reminder_items` builder in `recurring_reminder_view.py` as reminder
management, minimal litter/puppy identity and the authenticated `can_manage_records` permission. It creates no
new task store and exposes no buyer/contact data. Inactive owners and mother
records belonging to another litter are excluded. Failure to derive the added
reminder/follow-up sources fails the refresh visibly rather than presenting a
partial list as complete. Skipped program schedules
retain their existing explicit warning.

The frontend keys rows by source plus ID, retains source/date filters and DOM
nodes on refresh, and defers refresh while a completion editor is open. Program
completion keeps the care result flow; follow-ups and reminders call the shared
record editor and canonical write endpoints. Reminder undo restores the prior
disabled state of retained controls. Today's action list includes overdue work;
program progress still describes only the selected scheduled day. Future
reminder slots are not synthesized.

### Persistent definition, derived occurrence, dossier fact

The model is:

```text
persistent care program definition
        ↓
derived occurrence per puppy and age day
        ↓
structured puppy dossier result
```

Only the program definition is stored in the dedicated care-program store. Concrete occurrences are re-derived from puppy `birth_time`, program revision and schedule fields. Completion/missed state is derived by exact dossier `care_occurrence_id` matching.

### Schedule semantics

Supported modes are:

```text
once
range
```

A range is inclusive from `start_age_days` through `end_age_days` with `interval_days`. The optional `time_of_day` is Home Assistant local wall-clock time on the target age date. Target-date timezone/DST rules apply.

A clocked same-day occurrence remains `upcoming` before its configured time, becomes `due_today` at that time and becomes `overdue` only after the scheduled local date/time has passed. An unclocked occurrence is due for its whole local calendar day.

### Revision-aware occurrence identity

Program definitions have a positive `revision`.

Revision 1 keeps the original v0.17.0 identity:

```text
program_id:puppy_id:age_days
```

Later revisions use:

```text
program_id:rREVISION:puppy_id:age_days
```

This preserves historical v0.17.0 result matching while isolating genuinely changed protocols.

Fields that define occurrence/result meaning include title, record type, schedule mode/ages/interval, local time and enabled result fields. Before results exist, changing identity fields increments the revision. Once any active result exists, identity-changing edits are rejected and a new program must be created instead. Operational `enabled`/notification toggles and presentation description remain editable because they do not redefine historical occurrences.

### Result semantics

A care result is a normal puppy dossier record. Its structured data includes the originating program/revision, exact occurrence ID, puppy age day, planned `care_scheduled_at`, status and configured result fields.

`care_scheduled_at` is the planned schedule instant. `occurred_at` is the actual execution/registration instant. The latter must not be rewritten merely to make a late result look on time.

A second active result for the same occurrence is rejected. Soft-deleted results no longer complete the occurrence.

The result WebSocket endpoint re-derives the occurrence from authoritative backend state rather than trusting arbitrary schedule metadata from the client.

### Missing source data

An active puppy whose occurrence cannot be derived, for example because `birth_time` is missing, must not disappear silently. The API returns a stable reason code and Today/Attention presents a warning.

### Care-program store integrity

Age-based program persistence follows the same conservative pattern as recurring reminders:

- invalid definitions are rejected at the storage boundary;
- old definitions without revision migrate to revision 1;
- unreadable/future definitions are quarantined rather than deleted;
- unchanged timestamps are preserved during load;
- failed writes roll in-memory state back.

Diagnostics expose aggregate program and quarantine counts.

### Care-program templates

`CareProgramTemplateStore` contains only user-owned templates. Built-in ENS, ESI,
deworming and neonatal-check templates are code-defined read-only starters and
are merged into the list returned to the frontend. A template contains the
program fields needed to create a litter care program, including optional
`instructions_by_age` for day-specific guidance.

The frontend can save a program as a template, download templates as a
`puppy_tracker_care_templates` JSON document and import a complete template
batch. Imported definitions pass the same normalization as care programs before
they are persisted. Batch persistence is all-or-nothing; invalid input or a
failed Home Assistant Store write leaves the previous template set unchanged.
Creating a program copies template values, so later template changes do not
rewrite existing programs.

User templates are included in full backup format v5 and restored as part of the
coordinated scheduler transaction. Partial litter/puppy transfers omit them.

### Reusable owner/contact profiles

`OwnerStore` contains reusable contact records. Puppies store an `owner_ids`
reference list rather than embedding personal data, which allows contacts to be
created and edited before a puppy is selected for placement. The owner-store
envelope has `version: 2` independently of HA Store version 1 and main schema 9.
Each contact stores identity, split address, role, contact preference, shared
contact notes and timestamps once. `placements` maps litter IDs to independent
dossiers. `unassigned_placement` is either null or a preserved dossier without
a known litter. A litter dossier stores placement status, actual placement date,
expected pickup date, payment status, total amount, registration
fee, deposit amount/date, actual outstanding amount, final-payment date/method,
an ordered `puppy_preferences` shortlist, status history, `placement_notes` and
an `archived` flag. No payment/preference fields remain on the shared contact.
Each dossier also has a bounded `payment_events` list. Every new receipt stores
a stable request ID, cent-exact amount, date, type, method, optional reference
and note, plus creation time. Corrections set `voided_at` and `void_reason`
without deleting the original. The admin-only add/void commands check the full
owner revision inside the store lock; duplicate add requests with the same ID
return the existing event. Event history is part of the owner backup and stays
within its original litter. Older dossiers normalize to an empty event list
without inferring receipts from agreed instalments or manually entered balances.
The event total is explicitly the sum of active *newly recorded* receipts;
legacy `payment_balance` and `payment_status` remain separately editable. A
payment event does not silently change those historical fields or create a PDF.
The shortlist
contains at most three unique `{puppy_id, note}` entries; list order is the rank
and each optional note is limited to 240 characters. It is explicitly separate
from a puppy's authoritative `owner_ids` placement links. The scheduled
final-payment amount is derived as
`total - registration fee - deposit` by the shared backend helper and is never
persisted as a second source of truth. Monetary values are normalized as
non-negative decimal strings; registration fee plus deposit cannot exceed a
known total. Updating one dossier leaves all others unchanged; contact-only
updates never create or reset a dossier. Dossiers are keyed by contact and litter,
not per puppy: multiple puppy links in one litter share that placement's finances.

Startup and full-backup normalization migrate flat legacy records using the
union of litter IDs identified by puppy links and preferences. Exactly one
matching litter receives the original dossier. Zero or several matches preserve
it unassigned, without copying payments. Existing version-2 dossiers are never
inferred again. Invalid stored data aborts without overwriting the source.
Moving an unassigned dossier is explicit (`move_unassigned: true`) and rejects
an already populated target. The source is removed only after a successful save.
This is a one-way data migration: unsupported older releases must not be used
against the upgraded store.

`puppy_tracker/owners/save` requires an explicit `litter_id` whenever placement
fields are submitted (`null` means unassigned), so a cached old form cannot
silently update the wrong dossier. New preferences must belong to that litter;
unchanged unavailable references remain preservable. The owner list API returns
canonical contacts with their dossiers. Linking a contact to a puppy creates an
empty litter dossier if absent, without borrowing an unassigned balance. The
cross-store link operation uses the shared exclusive mutation barrier and rolls
the owner store back if writing the puppy link fails. Contact deletion is refused
while puppy links remain, avoiding orphan references; archiving affects just one
litter dossier and preserves all links.

Interactive concurrency is enforced at the storage boundary. Owner API list/save
responses add a transient `revision`: SHA-256 of the canonical, sorted JSON contact
(including every litter dossier). Existing-contact saves, explicit dossier moves
and deletions must send `expected_revision`; the check runs under the owner-store
lock, before any mutation. Missing, deleted or changed snapshots return
`owner_conflict`. The check deliberately covers the whole contact because forms
also submit shared contact fields, even when editing one litter. Linking sends
`expected_owner_ids`; its set comparison runs inside the existing exclusive
cross-store barrier before creating membership or updating puppy links. Internal
store operations remain usable without an interactive revision. Revisions are
response metadata only: owner data version 2, migrations, backups, CSV and PDF
schemas do not change. Cached older interactive clients must reload rather than
fall back to unguarded writes.

The Owners card captures connection, user ID and administrator status separately
from HA's frequently replaced `hass` object. Request sequence and context checks
guard both stages of the all-litter load, subscriptions and write callbacks.
Loads publish a complete snapshot only after every read succeeds. Subscription
notifications coalesce, retaining a rerun when a signal arrives during a read.
Connection `disconnected`/`ready` listeners handle recovery on the same websocket
connection object; removal or identity changes unsubscribe settled and pending
subscriptions and invalidate old replies. Same-user drafts survive reconnects;
different users or permissions clear contact, draft and status data.

Background refresh defers while the editor, dirty linking controls or focused
inputs are active, checking again before publishing a response. Leaving the
input or cancelling flushes deferred refresh. Unchanged snapshots do not rebuild
the DOM; puppy data retains only identity/link fields and litter summaries omit
growth projections, so weighing does not redraw owner content. Rendering retains
native disclosure state and synchronous ancestor/list scroll offsets. An editor
holds its original contact/revision until an explicit reload; a failed conflict
reload keeps the draft. Confirmed write responses update the local view first.
`SavedRecordRefresh` handles failed follow-up reads without converting confirmed
success into a save error or repeating the mutation; late retries cannot replace
a new draft. Controlled browser tests cover two cards, stale reads/subscriptions,
permission changes, deferred updates and read-only retries; real HA websocket
tests verify concurrent-client and store-lock conflict rejection.

`payment_status: full` canonically forces `payment_balance: "0"` during
save/load/restore normalization. The agreed final-payment calculation is
unchanged; partial-payment balances remain explicit. Normalization never
invents a historical payment date. The Owners financial shortcut only prepares
an editable draft; the normal owner save and rollback path remains authoritative.

The Owners detail view groups the same fields into native `details` disclosures
for contact, address, placement, puppy preferences, finance, notes and history.
The editor uses the same section vocabulary but keeps separate card-local
`_editorGroups` state. Its single form retains every control in the DOM, including
closed sections, so `FormData` and concurrency guards are unchanged. The litter
selector remains outside the disclosures; shared and litter-specific notes keep
distinct labels in the notes section. Section metadata defines titles, direct-edit
labels and focus targets. Category pencils pass the displayed litter explicitly;
history stays read-only. The matrix targets preferences, new litter dossiers
target placement and the full-payment shortcut targets finance without saving.
Contact is the default for ordinary editing/creation; a targeted action initially
opens only its requested section. Group states are captured synchronously before
redraw and survive failed saves, conflict reloads and same-user reconnects.
Input/change events update a reserved-height dirty indicator from `FormState`
without replacing DOM nodes or moving focus. The shared form error renderer
opens enclosing native details within its root before focusing an invalid field
with `preventScroll`. Owner preference validation uses this same inline path.
Disclosure choices are card-local per owner, not stored in `OwnerStore` or backups.
Native toggles do not rerender or call the API. Before another action rebuilds
the view, current open states are captured; entries for deleted owners are pruned.
Full-width notes retain their complete text. The create/edit form, CSV and PDF
views use the chosen dossier, while contact/address fields stay shared. The
management list defaults to the first active litter and supports all/unassigned
filters and contact/puppy search. One card-local placement filter is shared by
management and the matrix. Its active default excludes only placed/archived
dossiers, not sold ones; alternatives select all dossiers, one exact status
(including archived matches), or only archived dossiers. One predicate handles
all dossier inclusion, including management CSV and the matrix model. Search
and linked-puppy row labels use only visible litter dossiers. Saving retains the
filter when the saved dossier still matches, otherwise selects its status/archive
view so confirmation never silently hides the saved dossier. This is presentation
state only; neither status changes nor filters alter payments or puppy links. Explicit
nest changes keep the linking section and matrix aligned and protect dirty link
drafts. The 600px list retains its scroll offset across row redraws; search
updates the result regions, keeping its input focused. Ancestor scroll restoration is
synchronous through the shared helper.

Collapsed rows derive pickup/balance summaries separately for each visible
dossier. Amounts are the explicit `payment_balance`, never an inferred final
payment; null stays unknown and recorded zero stays zero. Currency uses HA's
configured currency or EUR. Reserved/sold dossiers expose section-targeted
attention actions for missing contact or positive outstanding balance; a missing
pickup date is actionable only once sold. Placed/archived dossiers do not get
these hints. Opening an action edits the explicit litter snapshot through the
existing FormState/revision path, without automatic saves or notifications.

Management sorting is card-local and defaults to locale-aware name ordering.
Filtering precedes key derivation. Pickup uses the earliest visible date, status
uses the earliest visible placement phase, and balance uses the sum of known
visible balances. Unknown dates/balances sort last; names and IDs break ties.
Sort changes replace only list content, keeping input/linking controls intact.
Management CSV consumes that same order; matrix rows retain their own ordering.

Management filter counts compare unique visible contacts with all loaded contacts.
Clear filters sets scope/status to all and empties search, leaving sort, selected
link litter/puppy and dirty link drafts unchanged. Search/reset refresh the list,
count and agenda without replacing input or link controls. The matrix keeps its
existing litter-bound selection and summary semantics.
The collapsible pickup agenda projects the same visible dossier set, excluding
placed/archived dossiers and missing dates. One row represents one contact/litter,
with actual puppy links only. Date-only values sort lexically and today is derived
in HA's configured zone, falling back to the browser zone. Labels refresh on the
next render; a shared backend signal at HA local midnight refreshes subscribed
cards, without a separate midnight timer per card. Agenda actions use the existing placement
editor/revision path. Open state and agenda scroll survive whole-card renders;
filter changes refresh agenda results within the existing details element.
This is presentation only: no new storage fields, services, exports or migrations.

Contact icon actions use strict phone/email link validation, encoded mailto
addresses and explicit international numbers for WhatsApp. No region is guessed
and no message is sent by rendering. Copy uses the raw stored value and changes
only a reserved local feedback region after checking the current admin context;
clipboard failure never triggers a DOM-selection fallback or a whole-card render.

Duplicate hints are advisory frontend projections, not a uniqueness constraint.
A WeakMap caches normalized email/phone indexes per loaded owner-array snapshot,
so typing performs indexed lookups instead of scanning the full contact list.
Old snapshot indexes can be collected; identity/permission changes replace the
cache explicitly. Email case and phone separators/explicit `00` prefixes are
normalized for comparison only. The edited contact is excluded, names/addresses
are not keys, and matching both fields lists a contact once. Warning DOM changes
only when the match signature changes; inputs, focus and FormState remain intact.
Opening an existing match goes through discard confirmation and selects an
existing appropriate litter dossier. Explicit duplicate saves remain possible;
loaded-snapshot hints do not promise cross-device uniqueness.

`puppy_tracker/owners/save` accepts the complete ordered list. Sending `[]`
clears that dossier's shortlist, while omission preserves its existing list.
Structural validation is authoritative,
but a preference is allowed to outlive current puppy availability. This keeps a
restore or later puppy removal lossless; the card renders such a reference as
unavailable and never exposes its internal ID. Final placement still requires
the separate `puppy_tracker/owners/link` command.

The Owners card derives its preference matrix entirely from `OwnerStore`
shortlists, litter puppy metadata and each puppy's authoritative `owner_ids`.
No matrix, conflict or aggregate count is persisted. A conflict means more than
one currently visible contact has the same puppy as first choice. Membership
requires that litter's dossier or an actual puppy link; an empty global
shortlist no longer adds candidates to every litter. Placed and archived
dossiers are excluded by the default active status filter; sold dossiers remain
visible. Wide cards render a scrollable
owner-by-puppy table with sticky headers. At 1000px card width, a fixed side
column holds selected details without resizing the table. A container query
replaces the table at 620px or less with compact lists by puppy or by owner,
derived from the same filtered model. Perspective and selected owner are local
presentation state, not configuration or stored data. Cell selection updates
only selection attributes and the desktop/inline mobile detail regions,
avoiding a full card render and retaining existing list and table DOM nodes.

Full v5 backups include the owner store; partial transfers omit it because
references cannot be remapped safely without an explicit owner-transfer flow.
The owner's microchip value is a separate puppy `chip_number` text field and is
not part of owner/contact storage.

Owner normalization accepts the former free-form `address` field only as a
legacy input. When split fields are still empty, that value is retained
verbatim in `street`; parsing postal codes or cities from arbitrary historical
text is deliberately avoided.

### Contract identity

Puppies store `registered_name`, call-name `name`, `birth_time`, `sex`,
`coat_color`, `collar_color`, `chip_number` and `breed` as distinct fields.
Persistent mother profiles and litter-owned `father_details` store
`registered_name`, call name, `birth_date`, `breed`, `wala_number` and
`chip_number`. Parent chip numbers use the same optional text normalization as
puppy chip numbers, preserving leading zeroes. Normal load migration backfills
missing fields without changing the schema or backup envelope. The
display `litter.mother` and `litter.father` values remain the canonical call
names, while mother identity remains reusable across litters. Missing breed
values normalize to `Multi-generation Australian Labradoodle`; user-entered
values remain editable and authoritative.

The Owners-card presentation CSV follows the open view. Management uses its
litter/search/status filters; the matrix uses its filtered owner model and
selected litter, including conflicts-only membership, never hidden management
search/scope state. The mobile perspective selector focuses one comparison but
does not change matrix dossier membership. Export enumerates those dossiers and
joins their puppy links at export time.
Each row uses its own dossier's payment/preferences/history. An unlinked dossier
retains the litter name with empty puppy fields; an unassigned contact has a
single blank-litter row. Litter notes and archive state are separate columns.
`owner_for_litter` supplies the equivalent selected-dossier view for PDF, never
falling back to unassigned or another litter's payments. Puppy and parent contract identity comes from the
authoritative main profiles, not `OwnerStore`. This keeps exported identity data
current without duplicating it. The download awaits a forced reload of owners,
litters and litter payloads; a failed reload aborts the download instead of
serializing cached identities. Preference labels are resolved from those same
profiles at export time and emitted with their notes; internal puppy IDs are
never exposed. The configured comma or semicolon delimiter changes serialization
only, never stored data.

## Notification architecture

Notification delivery is a projection over authoritative monitoring/reminder/care state. Delivery state must never become scheduling truth.

Dossier notification preferences are exposed by the central notification
options flow and the original number/switch entities, backed by the same
`CareReminderStore`. Its atomic `async_update_preferences` operation supports
both a complete form save and partial entity updates, preserves delivery state
and rolls runtime data back on a failed save. Entity listeners use
`SIGNAL_DASHBOARD_UPDATE` and unregister on removal, keeping form and entity
controls synchronized. These category/day-window preferences are distinct from
care-program and recurring-reminder minute-window settings.

The shared recurring notification coordinator:

- reconciles generic reminder completion before evaluating status;
- checks periodically (currently every 10 minutes);
- reacts to Puppy Tracker dashboard update signals;
- creates Home Assistant persistent notifications for actionable states;
- optionally sends content to configured `notify.*` entities;
- dismisses stale persistent notifications and clears compatible tagged mobile
  notifications when an item is no longer actionable;
- coalesces dashboard signals received during an active check into one immediate
  follow-up run, so state transitions do not wait for the periodic interval.

Generic recurring reminders and age-based care share the same coordinator lifecycle and shared `notification_delivery.py` helper rather than creating a second polling engine.

### Generic reminder notification settings

Automatic generic recurring-reminder delivery is controlled by the independent `recurring_reminder_notifications_enabled` setting rather than the general `notifications_enabled` switch. The key is part of the official main-storage settings contract and older stores receive the default during normal load migration without changing reminder data or the storage schema version.

Notification controls are presented centrally through the options flow. Monitoring thresholds remain under monitoring settings; notification preferences contain the general Puppy Tracker notification toggle, the default notification lead time, recurring-reminder delivery toggle, recovery/session-complete preferences and shared `notify.*` targets.

The default `notification_lead_minutes` setting is part of the main-storage settings contract and is backfilled for older stores without a schema-version bump. Scheduler definitions can optionally carry their own `notification_lead_minutes`; `None` means the integration default applies.

### Age-based care notifications

Age-based care delivery requires both the general Puppy Tracker notification setting and the program's own `notifications_enabled` setting.

Open `due_soon`, `due_today` and `overdue` age-based occurrences are actionable for care delivery. Clocked upcoming occurrences enter `due_soon` when their scheduled local time falls inside the program-specific lead time, or the integration default when the program value is empty. Related puppy occurrences are grouped by program/age context instead of producing one push per puppy.

The notification message includes the occurrence's resolved `instructions` value.
This means an `instructions_by_age` entry is shown in both the Home Assistant
persistent notification and the configured mobile `notify.*` delivery for that
day. When grouped puppy occurrences carry the same instruction, it is rendered
only once.

Mobile care-delivery deduplication is currently runtime-only. An unresolved occurrence may be delivered again after integration/Home Assistant restart; reboot-persistent delivery deduplication is not currently an architectural guarantee.

Within one care-notification pass, dossier records are loaded once per puppy and
reused across all enabled programs for that puppy. This keeps storage reads tied
to the number of puppies instead of the number of program/puppy combinations.

### Delivery helper and test notifications

`notification_delivery.py` provides the shared `notify.*` delivery path. Automatic delivery remains best-effort so one unavailable target does not interrupt reconciliation. Explicit test notifications use strict delivery so service/target failures are surfaced to the initiating options flow.

Dashboard due-state calculation must remain useful when notifications are disabled. Notification delivery must never be required for scheduling or completion.

A test notification:

- uses the configured targets and shared delivery helper;
- is clearly identified as a test;
- can be sent on demand without waiting for a reminder;
- is allowed even when automatic recurring-reminder notifications are disabled;
- bypasses normal delivery deduplication;
- does not create, complete or alter a reminder/action;
- does not change schedule state;
- reports delivery/configuration errors back to the initiating flow.

## Runtime state

Per-config-entry state is held in typed `ConfigEntry.runtime_data` using `PuppyTrackerRuntimeData`.

`runtime.py` is the canonical lookup boundary for this state. WebSocket and
download modules use `get_runtime_data`, `get_runtime_storage` or
`require_runtime_data` instead of importing private helpers from another API
module. Composite entity/dashboard refreshes are likewise centralized in
`updates.py`, so dossier and measurement mutations cannot silently omit one of
their required dispatcher signals.

The Home Assistant config-flow handler is defined once in `config_flow.py`.
That module composes the feature mixins with
`PuppyTrackerManagementOptionsFlow`; it does not replace classes or globals in
the management module at import time. This keeps fresh installation and options
setup on the same explicit class graph.

The options root keeps direct create/edit routes for litters and puppies. Its
nest-scoped puppy session stores the selected litter on the flow instance,
returns to the same puppy selector after each save, and checks the submitted
litter context before adding a puppy. A single litter is selected
automatically; the add form omits its redundant litter selector. Growth and
notification settings share one
menu; data management, measurement correction and integrity checks share an
advanced menu. Nest editing uses Home Assistant form sections for basic,
mother, father and growth fields. Omitted collapsed sections retain their
stored values; a submitted section can still clear an individual optional
field. Archive and deletion are separate actions, with a confirmation step.
The integrity flow runs `repair=False` for its preview and dispatches updates
only after an explicitly confirmed `repair=True` run. The breeder form states
which logo source is currently active; an uploaded logo takes precedence over
the optional local path.

Persistent rule stores attached to runtime data include:

```text
puppy_tracker_recurring_reminders  (Store version 1)
puppy_tracker_care_programs        (Store version 1)
puppy_tracker_care_program_templates (Store version 1)
puppy_tracker_owners               (Store version 1)
puppy_tracker_onboarding           (Store version 1, non-portable UI preferences)
```

The main `PuppyTrackerStorage` remains authoritative for profiles, litters, measurements, dossier records and settings.

The optional main-store `weighing_session` checkpoint is versioned operational
state, not a new measurement history or a separate store. A station save commits
the measurement, checkpoint and (on completion) summary in one storage write,
with in-memory rollback on failure. Station transitions are serialized and
check session ID/revision under the storage lock. Old databases need no new
required field or schema migration. Both native station buttons and the public
record-weight action use this path.
Explicit `puppy_tracker.record_weight` actions only participate in an active
session when their puppy belongs to its cohort. During interruption, outside
that cohort or for another litter they save an ordinary measurement without
resuming/discarding the station, advancing its selector or clearing its input.
Station-only commands still require explicit recovery. Both paths reject
archived litter/puppy targets.

Every persisted mutation reconciles an active checkpoint with effective
measurement chains and the surviving active cohort. Ordinary dossier deletion
therefore removes its checkmark; correction/restoration follow the effective
version. Removing the last unweighed puppy can finish the remaining cohort,
while an empty/inactive litter clears the operational checkpoint. History
updates refresh the runtime mirror and invalidate stale undo/confirmation
tokens, without implicitly resuming an interrupted session. Previously
completed litter summaries remain historical data.

On load, an active checkpoint becomes `interrupted`: saved IDs are reconciled
against current active puppies and effective measurement chains. It requires
explicit resume or discard; the input weight and duplicate confirmation are
never restored. Native Start resumes an interrupted session, while Reset
discards its checkpoint without deleting measurements. JSON backups omit this
local operational state, and imported candidates strip it; a full replacement
also clears the live station. Completed summaries remain portable litter data.
One shared envelope validator guards loading, live reconciliation and revision
checks. Unknown or malformed operational checkpoints are discarded without
changing measurement history; loading records the discard in the audit log.
An idle recovery fallback can always start/reset instead of getting stuck on
the rejected checkpoint's old ID.
The shared weighing surface updates an inline recovery region in place, without
replacing the input DOM or automatically opening a dialog. Its admin-only
`weighing_session/resolve` WebSocket action checks the displayed session ID and
revision. Failed/stale requests retain the choice; busy controls prevent double
submissions. Native HA Start/Reset remain governed by HA entity-control rights.

`weighing_undo` is a single runtime-only, server-issued two-minute token, never a
backup field, browser preference or undo stack. It captures the exact new
measurement, before/after checkpoint and prior completed summary. The admin-only
`weighing_session/undo` command accepts only token and measurement IDs, not
caller-supplied history. Under the session and storage locks it rechecks expiry,
checkpoint revision, active ownership, unchanged measurement and latest appended
version. It reuses `async_delete_weight` with its correction/history semantics,
committing soft-deletion, progress and summary rollback together. Runtime state
and token are changed only after success; a failed save leaves a retry possible.
Successful undo consumes the token and cannot delete twice. A completed-session
notification is tagged and cleared once when the session reopens. Session
notifications are also cleared once when their notification setting
is disabled: that setting suppresses creation, never lifecycle cleanup. Restored
completed checkpoints do not produce new notification events. The frontend
uses one expiry timeout (cleared on disconnect); expiry disables rather than
removes the action, preserving geometry and input nodes.

Global one-time registration flags may live in `hass.data` when they represent Home Assistant instance state rather than entry-owned domain data. Ephemeral notification-delivery deduplication may also live in runtime/instance state but must not be mistaken for persistent scheduling data.

The config-entry setup and unload handlers return `True` on success because
Home Assistant 2026.9.4 and 2026.10.4 still require boolean results. Unload
uses `async_unload_platforms` for compatibility with those versions. If a
platform refuses to unload, the handler raises a translated `ConfigEntryError`
and leaves the runtime, frontend and services in place rather than presenting
a generic failure or claiming cleanup completed. Revisit `None` success returns
only when the supported Home Assistant baseline accepts them.

## Metrics layer

Weight calculations and monitoring status belong to shared domain logic, not sensor classes. Sensors, binary sensors, notifications, WebSocket APIs and reports consume canonical metric functions.

## Time handling

Storage timestamps are timezone-aware. Ordering is based on actual instants, with deterministic tie-breakers where needed.

User interfaces must preserve timestamp precision. Weight-only corrections must not modify the original measurement timestamp.

Generic fixed-time reminders and age-based care `time_of_day` values represent local wall-clock intent. They must use the intended Home Assistant/caller timezone and target-date DST rules rather than being reconstructed through an unrelated process timezone or a stale source-date UTC offset.

Date-only dossier follow-up fields remain local calendar dates and must not shift by accidental UTC conversion.

Dashboard day filters, shared timestamp labels, chart ticks and calendar query
days use the Home Assistant zone. Browser-local time is only the fallback when
HA has not supplied a zone. Calendar overlap, interval
reminders and minutes remaining compare actual UTC instants, including both
folds of an autumn clock change. Care results sort by parsed instants rather
than offset strings. Date-only values remain dates; age and growth windows
continue to measure elapsed time.

Document-template birth dates/times and latest-weight times, PDF dossier dates
derived from timestamps and Owners CSV puppy birth dates also use HA local time.
Date-only parent/litter/payment/contract fields retain their original date.

For general fixed-time reminders and age-based clock schedules, a nonexistent
spring clock time moves forward by the DST gap; an ambiguous autumn clock time
runs once at its first occurrence. Resolved slots are ordered by instant.
Treatment courses retain their stricter validation: ambiguous/nonexistent
dose times require review. Occurrence IDs and stored timestamps are unchanged.

`day_rollover` registers one local-midnight listener per integration entry,
using HA's timezone-aware scheduler. It sends the existing dashboard signal,
so existing draft/save guards remain effective, and unregisters on unload.
Tests cover 23/25-hour days and cleanup; native datetime input controls still
use the browser's local input convention and are converted to instants on save.

## Frontend API

Custom cards consume `puppy_tracker/*` WebSocket APIs rather than re-deriving domain relationships from Home Assistant entity names.

Frontend resources are served under a path containing the integration
`VERSION`. Relative ES-module imports inherit that path, so a release cannot
combine a newly loaded card with a cached shared module from an older release.
The manifest and `const.py` version therefore form one release/cache contract.

The backend remains source of truth for monitoring state, effective measurements, dossier data, mother identity, recurring reminder definitions/status, care program definitions, care occurrence status and completion.

Frontend composition layers may enrich presentation, but must not invent a second persistence model.

Behavior owned by one card should live in that card instead of a late prototype
patch. Shared stateless presentation rules may remain importable utilities. The
collar-color mapper follows that model: weighing and overview import the same
function, while chart series receive their color during normal rendering.
Puppy identity labels use `puppySelectorLabel` from `card-common` in selectors,
activity/history items, chart legends and action feedback. It appends the collar
colour unless the name already equals that colour or ends with the same colour
suffix (case-insensitive). `puppyDisplayLabel` resolves a puppy by ID from a card's
snapshot for occurrence/reminder owners; it does not match by name or mutate data.
Care occurrence and skipped-puppy payloads include raw `collar_color` alongside
`puppy_name`, allowing the standalone Care surface to render the same label
without extra data requests. Stored names, service option values and separate
CSV name/collar columns remain unchanged.
The Overview card also owns its registry-refresh subscription directly, so an
imported or newly created puppy is discovered before history is reloaded.
Its horizontally scrollable chart navigation is an imported helper invoked by
the card during its normal metric, render and event lifecycles; it is not a
separately registered module and does not replace Overview prototype methods.
Cross-surface utilities remain appropriate where one feature deliberately
spans several internal surfaces. Such utilities should export named operations
that the owning cards call explicitly during load or render, rather than
registering global hooks or replacing methods on a card prototype.

The Report card owns its complete selection and export model directly: whole
litter, individual puppy and mother are explicit states in the card. Inactive
puppies remain available because deactivation ends operational tracking but
does not erase reportable history. Mother-history scope and its PDF/JSON export
paths are direct card states, rather than late selector or method patches. This keeps export behavior
independent of frontend module load order and gives WebKit an explicit download
filename for signed mother exports. Runtime labels, export progress and
Lovelace editor choices are also localized by the card itself.

The Weighing card owns its interaction-safe rendering and localization. It
normalizes the Dutch session/status sensor contract into the active Home
Assistant language while leaving litter and puppy names untouched.

Overview performs one synchronous, card-owned localization pass immediately
after replacing its shadow DOM. Its imported helper has no observer, global DOM
scan or constructor patch, so localization cannot trigger an extra render or
depend on frontend registration order.

The unified Dossier owns the sole general history surface. The old Timeline
card and its duplicate scope/filter/render implementation are removed.
`puppy-tracker-dossier-history.js` merges canonical records and measurements for
presentation, preserving exact owner keys and measurement IDs. It never writes
data or converts measurements to ordinary care records. Categories derive from
actual record types, including behavior observations.

Dossier captures litter/scope at load start and publishes its complete snapshot
only when the load generation is still current. Missing owners disable creation
instead of falling back to the litter. Whole-litter scope means litter-owned
records only; All includes litter, current-litter mother and all puppy histories.
Measurement versions are fetched only for relevant puppies when an administrator
enables history and has measurement permission. The normal view uses active
measurements already provided by the litter API.
The existing litter records endpoint also returns puppy follow-ups. The history
helper admits follow-ups only when their source ID exists in the exact owner's
returned record set. Aggregation then combines each owner once, preserving the
source owner and showing an explicit owner label in To do.

Native disclosures show full details without requesting data or rebuilding the
card. Expansion and scroll state survive updates, and unchanged markup retains
the existing DOM. Profile notes and advanced filters have separate disclosures.
Date/category/search filters run before the bounded display batch; Show more
extends that batch. `show_history`, `show_weights`, `show_details`, `max_items`
and `max_height` form one presentation contract, inherited through Workspace.
The shared editor requires an explicit owner for new entries opened from All.
The choice uses stable scope/puppy keys, survives failed validation and cannot be
saved after the source litter changes. The backend/storage/export contracts are
unchanged.

The Dossier card owns its four scopes directly. Its aggregate records keep
private source-owner metadata for edit, move, delete and restore operations,
while mother records use the dedicated mother endpoints. Mother profile notes
and current/all-litter history are part of the normal Dossier state and render
flow. No separate mother-dossier or aggregate-scope patch module is loaded.

Quick Log owns its complete single-owner workflow directly. Litter, mother and
puppy selection, remembered owners per preset, structured type fields and the
corresponding owner-specific save endpoint are handled in the base card. The
owner selection is resolved once per configuration context: a configured mother
or puppy, a manual choice, or the first preset's remembered owner takes
precedence over later preset history. Data refreshes do not reapply `puppy_id`,
and presentation-only configuration updates retain both owner and draft.
Its presets and Bulk Dossier's type selector both derive from the same
`RECORD_TYPES` and `TYPE_FIELDS` schema used by Dossier; no surface-specific
category subset is maintained. The former Stool / urine shortcut is a
`daily_care` record with a structured area and required observation. Existing
titled `note` records remain readable. There is no
temperature compatibility module and `mother-surfaces.js` exports the mother
load/render operations invoked explicitly by Attention.

Quick Log's explicit previous-entry action reads the selected owner's existing
`records` or current-litter `mother/records` endpoint, not a second recent-log
store. It picks the newest nonfuture, nondeleted, nonmissed record with suitable
structured fields for Feeding or Medication. A narrow allowlist copies only
`feeding_category`/`feeding_type`/`amount`/`unit` or `medication`/`dose`; care IDs, reminder matching,
observations and course schedules cannot propagate through that action. The
source label lives in the unsaved per-preset draft, not localStorage or exports.
No write is made until normal Save, which still uses the selected owner route.
Generation, draft identity, connection/user and permission guards reject stale
read successes/errors. Comparing the captured draft prevents newer typing from
being overwritten; only field values and the reuse feedback region update, not
the form DOM. Save/cancel/detach invalidate pending reuse reads. There is no
automatic dose scaling and no automatically stored reuse provenance metadata.
Connection/principal values are captured separately from the mutable HA client.
Returned owner scope/identity is checked against the requested owner, including
the canonical mother ID, before any fields are replaced.

Bulk Dossier owns a fixed save snapshot: the Home Assistant client, litter ID,
selected puppy IDs/display names, category, timestamp and shared data are read
before the first write. Both the shared FormState UI lock and action-handler
guards prevent navigation or mutation during saving; each sequential write
uses the snapshot rather than the current selection. Failed puppies alone
remain selected for retry, and successful-record edit links retain their source
litter ID. No parallel bulk record model is stored.
Its read lifecycle separates context generations (litter changes/detach) from
per-request ordering. Late results and errors cannot replace a newer context
or finish its loading state. Background refreshes are coalesced and check draft,
review and save state again after asynchronous reads, not only before them.
Blocked reads are deferred until the card is idle; saving invalidates an older
data read and requests a fresh pass afterwards. Litter changes clear stale
puppy data and write permissions while loading; reconnect starts a current
read without accepting responses from the previous lifecycle. These guards
also apply to Behavior and Report through their own explicit load lifecycles.
Both discard stale successes and failures, clear old owner data on litter changes,
and retain a usable litter selector after a failed read. Behavior rechecks editor
state after background reads and defers replacement while a draft is open. Report
also invalidates outstanding responses when administrator access is revoked.

Temperature, Behavior, Care Programs and Reminders separate confirmed writes from subsequent overview reads.
The shared `SavedRecordRefresh` feedback keeps the saved-record owner/ID intact,
shows a localized refresh warning without reporting a write failure, and offers
a read-only retry. A true write failure retains the draft and shows no success.
Retry results are scoped to the originating owner/lifecycle and cannot replace
a new draft. The helper stores transient UI state only; it adds no write retries.

`bindSaveFeedback` supplies the same localized Saving/Try again button states
and `aria-busy` feedback for Quick Log, Temperature, Behavior, Care Programs,
Reminders, profile notes, owner/puppy editors, weighing and the shared record and
care-result editors. Call sites
retain their own mutation guards, validation and draft lifecycle. Write failures
keep the draft; retry is an explicit user action. Bulk Log already retains only
failed puppies for retry and displays progress/partial success; the feeding
calculator keeps its existing queued autosave state and explicit retry control.

Report has one export lifecycle for puppy/litter PDF, mother PDF, CSV, litter JSON and mother JSON. Before
the first await it snapshots the client, context, litter/subject, range, language,
normalized sections and copies of source/category arrays. Logo loading cannot
read a later selection. The busy guard disables controls and rejects handler
mutations/double exports; configuration changes and background refreshes defer
until completion. Export failures are separate from read failures so a successful
background read cannot erase them. Download side effects recheck lifecycle and
administrator access after awaits. JSON retains its complete-backup semantics.

Workspace composes `WorkspaceSetup` in Home and Mobile without registering a
fourth public card or changing preset tabs. Its administrator-only
`puppy_tracker/onboarding` command derives the five step states from current
storage and accepts only an optional litter ID and visibility preference. User
identity always comes from the authenticated connection. Existing litters are
opt-in; a new empty installation's automatic preference survives setup until
completion. Manual reopening remains possible after completion.
Configuration steps use a real link to the integration page, matching the care
workspace shortcut and remaining reliable when Home Assistant does not handle a
custom card's navigation event.

`OnboardingStore` stores user visibility and per-litter timestamps of generated
full/litter JSON backups separately from breeding data. It is not included in
portable backups or diagnostics. `async_backup_export` is shared by existing
authenticated HTTP downloads and `puppy_tracker/onboarding/backup`; signed-link
creation alone never records evidence. Successful file writes and report JSON
exports also record evidence. A metadata-save failure cannot fail an already
successful backup, and progress is not a backup-health or browser-save guarantee.

The frontend owns context generations, coalesced refreshes and subscriptions only
while visible. Background progress renders only its own stable region and never
remounts the Workspace. The native dialog reuses the existing weighing element,
retains its draft between closes and refuses closing during weight writes. A
pending backup download is ignored after context, user, connection or lifecycle
changes. No global dashboard paths or private HA frontend dialog imports are used.

Quick Log loads recurring choices with its litter data, filtered by exact owner
and type, without automatic selection. A draft stores a snapshot of the chosen
definition revision and due instant. Explicit refresh never upgrades that
snapshot to another occurrence; an outdated choice remains visible separately
until the user replaces it. Background updates stay deferred while typing.
Owner/category changes retain input but clear the link; changing litter retains
the existing discard confirmation. Missing owners in an active draft are not
replaced by litter scope. The shared record-editor helpers build the execution
request and saved-entry/undo feedback for both Quick Log and direct execution;
there is no second scheduling or completion engine. Log-only writes use the
normal owner-specific add endpoints and retain the opt-out marker in generic
record data. Failed writes roll back runtime data just like linked executions.

## Frontend surfaces

The supported public element namespace is deliberately small:

```text
custom:puppy-tracker-workspace-card
custom:puppy-tracker-owner-card
custom:puppy-tracker-report-card
```

The Workspace owns five presets (`home`, `growth`, `journal`, `care` and
`mobile`) and composes the established feature elements as internal surfaces.
Those elements are loaded for composition but are not advertised in
`window.customCards` and are not a supported dashboard-YAML API from 0.25.0.
This intentional breaking change removes the public compatibility obligation
that previously made load order and prototype patches part of the card API.

Workspace surfaces are created once per configuration, but only Summary and the
active tab are attached to the DOM. Switching tabs detaches the old surface and
attaches the retained element for the new one. Standard custom-element
`connectedCallback` and `disconnectedCallback` lifecycles therefore start and
stop subscriptions without discarding local form state. A preset only creates
surfaces it can expose; Home may additionally mount Summary and Journal may
mount the Bulk action. `tab_config` is the explicit escape hatch for advanced
surface options without growing the top-level workspace schema for every
specialist setting.

The Workspace visual editor is preset-aware. Its base fields describe shared
identity and navigation, while each preset contributes grouped fields for only
the surfaces it can display. Editor values are normalized back into the same
top-level and `tab_config` structure consumed by YAML; changing presets must
remove invalid tabs and defaults instead of preserving inaccessible surface
configuration as active navigation.

Care navigation partitions the enabled tabs into Daily (`care`, `calculator`)
and Management (`programs`, `reminders`), omitting empty groups. Groups share a
single tablist and the same retained surface lifecycle; they are not new routes
or surfaces. The mobile select uses native optgroups. Enabled tabs are normalized
to daily-first order, preserving configured order within each group, so focus,
remembered selection and panel order agree. Translations update navigation nodes
in place; grouping does not remount forms. Existing YAML tab keys remain intact.
The administrator-only litter-settings shortcut is a real link to the integration
page, so navigation also works when Home Assistant does not handle a custom
card's navigation event. It checks rights at click time and protects pending
writes and unsaved forms. It does not duplicate integration configuration in
the card.

Summary and Attention expose configured dashboard destinations as native links
with keyboard access. Summary forwards clicks outside interactive controls to
its footer link. Attention has a separate dashboard link, so record editing,
care completion and acknowledgement never share a navigation click target.

Workspace navigation guards expose a localized live status message when a
pending write or an open editor prevents a tab, litter or settings change.
Successful navigation clears that message; keyboard focus stays on the active
tab when a requested switch is refused.

The Workspace owns the shared litter context. Internal surfaces request a
litter change through one composed event; the Workspace updates the other
surface configurations instead of allowing each tab to drift independently.
The top-level `show_litter_selector` value is propagated to every tab surface,
including Puppies, Weighing, Analysis and Temperature. Each surface owns its
conditional rendering so hiding the nest control cannot accidentally hide
unrelated owner, puppy, metric, period or day controls. Summary follows the
shared context and intentionally has no duplicate nest selector.
The weighing surface announces the actual litter device identifier after a
successful Home Assistant select action. It is retained as the event source so
an in-progress weight entry is not rebuilt. Filter state for Quick Log and Dossier
is namespaced by Workspace and surface; `state_key` can distinguish
otherwise identical Workspace instances.

Mother scope is expected on Dossier, Quick Log, Attention, Report/export and Recurring Reminders where the workflow logically supports a single owner. Bulk Dossier remains puppy-oriented because its purpose is one event applied to multiple puppies.

The Temperature surface is a focused temperature workflow. It reads structured
`temperature` dossier records, supports litter, mother and puppy scope, offers
a configurable history range, renders a compact SVG trend view and writes new
readings through the same dossier APIs as the other cards. It is an additional
presentation surface, not a separate temperature store. Selectors, latest
reading, chart, visual threshold lines, history and editor are independently
configurable. Chart height, history order, history height and row limit are
also presentation options so one card can be compact while another remains a
complete temperature workstation.

The Behavior surface is a focused puppy-only observation workflow. Journal and
Mobile expose it as a retained Workspace tab. It writes structured
`behavior_observation` records through the dossier API, supports partial scoring
and derives the current profile from active records. The frontend and PDF use
the same criterion grouping and neutral 1-5 visibility semantics; scores do not
encode good/bad behavior. `show_profile`, `show_history` and `max_items` are
presentation options. Mobile hides the longer history by default.

The Calculator surface is available in Care and Mobile. Its per-kg variant is
a read-only projection.
For each selected-litter puppy it reads the canonical
`summary.current_weight`, multiplies kilograms by the user-entered amount per
kilogram and derives a litter total. It does not persist a dose, feeding amount
or dossier event. Missing weights are excluded, stale weights are marked, and
the card defers subscription-driven refreshes while an input, slider or selector
has focus so live updates cannot interrupt entry. Result updates change text
nodes only and retain slider controls and list scroll position. Explicit mode
switches blur the previous control and focus the selected mode without scrolling.

The same Calculator surface offers `default_mode: feeding`. A pure module,
`puppy-tracker-feeding-calculator.js`, calculates brand-neutral food profiles.
It is dependency-free and can also run outside Home Assistant; the input model,
equations and acceptance examples for an owner-facing website are documented in
[FEEDING_CALCULATOR_STANDALONE.md](FEEDING_CALCULATOR_STANDALONE.md).
Each food independently supports `linear` (coefficient x kg + offset),
`table` (piecewise interpolation), `per_kg` (kg x fixed daily rate), or
`age_table` (the applicable age stage's weight table).
Each food's full daily ration is multiplied by its selected share before sums
and portions of each food are calculated using their independent counts.
Neither food is added at full quantity when
the other food is also selected. This is proportional ration planning, not
energy or nutrient matching in the default `allocation_mode: ration`.
`allocation_mode: energy` instead derives daily kcal from weight x `kcal_per_kg`
and converts each food's kcal share to grams using its `kcal_per_100g` density.
No target or density is assumed: both default to zero, and energy mode requires
a positive target and densities for included foods. Ration methods and their
weight/age boundaries are not used in energy mode. It does not balance nutrients.
Formulas respect their configured weight range;
tables respect the first/last row without extrapolation. Zero-share foods do
not impose a range restriction. Validation returns explicit missing-weight,
invalid-settings, missing-age, before-first-stage or out-of-range states, which
are excluded from litter totals.
Feeding preferences are persisted per litter as `feeding_settings` with
`allocation_mode`, `kcal_per_kg`, `meat_percent`, `kibble_portions_per_day`, `meat_portions_per_day` and nested
`kibble`/`meat` profiles. Counts are whole numbers up to 12, positive for an
included food; zero is allowed for an excluded food. Feeding moments are derived
from included-food counts, never multiplied by the number of puppies.
Each profile contains `method`, `grams_per_kg`, `coefficient`, `offset`,
`min_kg`, `max_kg`, `kcal_per_100g`, a `table` of [kg, daily grams] rows and
`age_tables` of `{from_day, table}` stages. At most 24 stages use strictly
increasing whole start days (0–3650), each with a normal validated weight table.
Age uses completed 24-hour periods from puppy `birth_time`, falling back to
litter `birth_date`; missing/future dates do not silently become zero. Stage
selection is inclusive of its start day; the last applicable stage persists,
without interpolation between ages or extrapolation beyond table weights.
Unselected
method values are retained when switching. `feeding.py` validates finite
non-negative formula values, positive rates, ordered weight ranges, whole
portions and 2–100 strictly increasing positive table weights/positive rations.
Old nested profiles gain zero density and empty stages without altering their
existing calculations. Invalid drafts are neither saved nor automatically replaced.
The original flat `kivo_grams_per_kg`/`kibble_formula` preferences normalize
to these profiles. An old shared `portions_per_day` count splits by ration
share, rounding half upward and retaining at least one moment per included
food. If both foods were given in one mixed portion, two separate moments are
needed. Daily rations are unchanged; per-food portions follow the new counts.
The frontend uses the same conversion, and no combined per-portion total is
returned or displayed. Zero-share foods impose neither weight-range nor meal
count contributions. Converted profiles are validated in backups as well;
the admin-only `puppy_tracker/feeding_settings/update` websocket endpoint saves
atomically, audits changes and dispatches a dashboard update. Calculated amounts
and feeding events are not persisted by the calculator. Older litters use the
50% meat/one kibble portion/two meat portions, the original kibble table and a
45 g/kg meat rate.
Full and litter backups carry
and validate the preferences; puppy-only imports preserve the destination plan.

Input events calculate immediately; completed changes queue serial saves per
litter, retaining the newest draft. Failed writes retain the draft with retry
feedback. Revision guards prevent stale reads from overwriting edits or saved
values, and replies for another litter cannot replace current controls. Save
feedback changes text without rebuilding the form. The selected variant uses
browser-local card state; per-kg amount and unit remain session-only.

The recurring-reminder card must resolve the linked mother through the mother scope rather than requiring `litter.mother_id` in the ordinary litter payload.

Presentation density is configured per Lovelace card instance. The Overview
card exposes independent switches for advanced analysis, growth milestones and
chart annotations. Advanced analysis defaults to hidden while milestone rows
and annotations remain visible. The Litter card uses `show_details` to control
secondary growth columns and expandable per-puppy metadata and defaults to its
detailed presentation.

Milestone projection is derived presentation data. The per-litter `milestone_projection_measurements` setting selects 2 to 8 recent valid growth periods, with 4 as the default. The backend returns the mean daily growth, an uncertainty range, a confidence level and an irregular-cadence flag; the original single-date estimate remains available for clients that only understand `estimated_at`.

### Configurable initial workspace scope

Dossier, Temperature and Quick Log receive a presentation-only
`default_selected` workspace option with
the values `all`, `litter`, `mother` and `puppy`. The option controls the scope
used during the initial load; the interactive scope selector remains available
and changing it does not change persisted data. A configured `puppy_id` selects
that puppy when `default_selected` is `puppy`; it is ignored for the other
initial scopes. The aggregate
`all` view combines litter, mother and puppy records where supported. Existing
items in that combined Dossier view keep an internal source scope and source
puppy id, so edit, delete, restore and owner-change actions are sent to the
correct owner API. The add action is also available in aggregate Dossier scope, but opens an
explicit owner chooser before saving; a new item never receives an implicit
aggregate owner. Quick Log deliberately keeps an
explicit single owner selection because applying an aggregate default to a new
log entry could store the action under the wrong owner.

Today and Attention consume backend-derived age-based occurrence status. Recording a care result must refresh occurrences and render the refreshed state immediately; a completed row must not remain stale until another dashboard event.

Today's weighing counters use current session progress while that session is
active. Otherwise `todayWeighingInfo` counts active puppies with at least one
effective measurement on the current Home Assistant calendar day, using the same
timezone/date-key and measurement validity rules as Today's activity history.
Duplicate weighings count once per puppy; deleted/superseded measurements and
inactive puppies do not count. Completion, session reset and reload therefore
retain the daily result without carrying yesterday's completed session forward.

Today, Attention and Care Execution open the same care-result editor. The
shared flow resolves the occurrence once and owns status, result, score, note
and day-specific instruction handling, so a direct completion button cannot
bypass fields that another surface would save. Care Execution subscribes while
visible and coalesces updates that arrive during a load; a refresh is deferred
while the result editor is open so typed text is not replaced.
Its persistent frame, list container, delegated actions and occurrence-ID keyed
rows avoid replacing unchanged controls or the complete list during refreshes.
`max_items` is a presentation batch size with a shown/total counter and Show more;
the selected date and expanded limit survive refreshes. Context changes reset
the list position/limit, and completing a selected future day's last item keeps
that date selectable. Skipped planning warnings are shared by all three surfaces.
Normal `hass` assignments do not request data again; domain subscriptions and
reconnection load changes. Responses from a previously selected litter are ignored.

The Dossier card presents care-result records with their user-facing metadata:
care day, scheduled time, status, result, score, resolved day-specific
instruction and additional care data. Editing an existing care-result record
allows status, result and score changes through the normal record-update path;
the occurrence and program identifiers remain preserved but are not rendered as
user-facing fields.

### Shared category filtering and list presentation

Dossier, Today and Attention surfaces use type/category chips as a presentation
filter over the already-derived backend data. The filter is inclusive: selecting
`All` selects every type currently available on that surface, and clearing every
type is a valid state that renders no matching items. The filter must not delete,
acknowledge, complete or otherwise mutate records or occurrences. Temperature and
age-based care types must be offered when present, so they cannot disappear merely
because they are not part of an older static type list.

Attention keeps its item list internally scrollable with a maximum height of
`60vh`. Today caps its combined activity area at 520px. Dossier's `max_height`
defaults to 520px. Its history starts visible; `show_history` can start it
collapsed without removing the toggle. Advanced category/date/deleted-version
filters are inside the history under Filters. These presentation choices never
change saved data or completion state.

## Export philosophy

- CSV is an analysis-friendly view of effective measurement data.
- JSON is the complete technical backup/transfer format.
- PDF is a user-facing report.
- Mother dossier JSON export preserves persistent mother identity and can be filtered by litter context.
- Care-result reporting reads structured dossier records, not notification state or a parallel result database.
- PDF periods filter measurements, chart samples, care results, behavior
  observations and ordinary litter/puppy dossier records. Care and behavior
  records are excluded from the generic dossier section and have independent
  report sections; internal reference IDs are not printed. Dossier source
  and category filters apply only to that section; an empty list selects none.
  PDF static labels use the selected Dutch/English language while user data is
  preserved verbatim. The dependency-free layout queues headings and short
  section introductions until the next paragraph or table can be measured.
  Nested puppy/section headings stay with the first content; compact identity
  tables can explicitly request whole-block placement. Tables reserve a header
  plus the first row and move ordinary rows intact to the next page. Oversized
  rows still continue without truncation, with repeated headers. Weight charts
  use regular rounded gram ticks, horizontal/vertical gridlines and local date
  labels (plus times for periods shorter than two days). Plot and legend space
  is measured before placement; single chart measurements render as points.
- The first in-period weight difference uses the most recent earlier effective
  measurement, while that earlier row remains outside the report period.
- PDF section switches are independent except that contact details require
  owners and weight-alert status requires attention. Summary, weight-attention
  and owner sections remain current-state context. Owner contact data is
  emitted only when both the owner and explicit contact sections are enabled.
  The owner section reports expected pickup and the normalized payment fields;
  its final-payment value is calculated from the same helper used by storage
  tests and is not read from a stale persisted total.
  Identity output uses separate registered/call names, coat and collar colours,
  chip number and breed/type for each puppy, plus both parent identity profiles.
  Owner contact output uses split street, postal-code and city fields.

Recurring-reminder, age-based-care and user-owned care-template definitions,
as well as reusable owner/contact profiles, are stored outside the main Puppy
Tracker database. Their backup/restore compatibility is explicit: backup format
v5 carries snapshots of these stores, while older backups rely on normalization
and leave stores that did not exist in the backup untouched. Full restore
coordinates the stores and rolls back already-written stores when a later save
fails. Built-in templates remain code-defined.

Adding a normal preference to the existing main `settings` dictionary does not by itself change the backup envelope: full backups already carry that settings dictionary and normal storage loading backfills missing defaults. Changes to external scheduling stores remain a separate compatibility decision.

## Soft deletion, quarantine and integrity

Measurement history and dossier records favour soft deletion. Historical data remains available for restore/audit/technical backup.

External scheduling stores use quarantine for unreadable/future definitions instead of silently deleting them on load. Quarantine is preservation, not automatic repair: those definitions remain inactive until a compatible reader or explicit migration can understand them.

Automatic integrity repair follows the rule:

> Repair automatically only when the intended result is unambiguous.

Duplicate IDs, ambiguous measurement branches, uncertain ownership and ambiguous external-store definitions must be reported/preserved rather than guessed.

## Diagnostics

Diagnostics must remain privacy-safe while exposing enough health information to diagnose storage/runtime problems.

In addition to main storage counts/integrity information, scheduler diagnostics expose aggregate counts for:

```text
care programs
quarantined care programs
recurring reminders
quarantined recurring reminders
```

Names, notes, result contents and notification targets are not exposed merely to report these health counts.

## Puppy handover

`handoff.py` defines optional `puppy.handoff` state: `stage` (available/option/
reserved), `departure_date` (canonical ISO date or null) and a boolean `checks`
map keyed by stable item IDs. `litter.handoff_checklist` contains a revision and
1-40 ordered `{id, label}` definitions. A null label selects the built-in NL/EN
label for an unchanged standard item; custom labels are bounded literal text. Old puppies/backups need no rewrite. `assigned` is derived from existing
owner links; `departed` takes precedence when a departure date exists. There is
no mirrored owner status, copied contact data or additional call-name field.
Manual confirmations are not inferred from clinical records, archive files or
PDF downloads. Link changes preserve the checklist; users review it explicitly.

Admin-only `puppy_tracker/handoff/save`, registered with the puppy-profile API,
uses `async_save_handoff` under the storage mutation lock. The shared puppy
`updated_at` token and required `expected_checklist_revision` reject concurrent
profile/link/checklist edits. `handoff/checklist/save` checks its own expected
revision under the same mutation lock and updates the litter definition plus all
stored puppy confirmations atomically. Unchanged IDs/labels preserve checks;
reordering preserves checks; new or renamed points become false, and removed
points are pruned. Departure history is not erased. A new UUID revision also
invalidates open forms for puppies without a saved handoff yet. Validation,
state, timestamps and audit updates roll back together on failed/cancelled writes.
Departure dates are bounded by birth/today on writes; incomplete departure needs
an explicit confirmation. Archiving, weighing schedules and notifications remain
independent. No dossier-created automation event is emitted for this state edit.

`get_records` derives a stable `handoff:<puppy_id>` milestone when departure exists,
with `generated=handoff_departure`. Local noon anchors sorting without DST-midnight
ambiguity; UI/PDF display a date only. It is not stored or separately mutable.
Dossier routes its action back to the shared native-dialog handover editor,
which is outside card renders and restores the explicit trigger's focus without
scrolling (including WebKit). Nest and Growth use that same module.

PDF `sections.handoff` defaults false and is independent of Identity/Owners;
Full and Owner handover frontend presets opt in. The selected-puppy scope applies;
current handover state ignores the historical range, while the generated Dossier
milestone obeys normal milestone/range filters. NL/EN check labels never print
internal checklist keys. Backup v7's existing puppy envelope carries optional
handover state in full/partial exports; parsing and restore-candidate validation
reject malformed definitions, unknown confirmation IDs and invalid state before
mutations. Puppy exports carry the source nest definition too. Existing-litter
transfers require matching item-ID/label maps (order may differ); mismatches
fail preflight with guidance to import into a new litter. New-litter transfers
retain the source definition. Remapped imports derive the milestone
from the new puppy ID. See [Handover](HANDOVER.md).

## Testing strategy

Regression tests should protect data meaning and cross-surface contracts, including:

- timezone ordering and timestamp precision;
- measurement correction chains and birth-weight synchronisation;
- monitoring metrics;
- dossier ownership/CRUD and mother identity resolution;
- shared saved-item editing across aggregate/search views, Today/Mobile,
  Attention, Temperature and Behavior; source-owner routing, care metadata,
  partial behavior scores, measurement corrections and draft/focus retention;
- puppy name/collar labels in frontend and native HA selectors without changing
  option IDs or export values;
- Quick Log's manual-owner precedence, one-time remembered defaults and stable
  selection through save/cancel, refresh and presentation-only configuration;
- owner/contact CRUD, puppy links and full-backup inclusion;
- temperature structured-data rendering;
- behavior score validation, partial observations, longitudinal profile
  derivation and PDF output;
- per-kilogram calculator parsing, latest-weight selection, stale-weight
  presentation and non-persistence;
- feeding formulas/tables/age tables, kcal allocation, independent portions and
  atomic per-litter preferences without recording calculated doses or meals;
- shared Dossier, Quick Log and Bulk Log category/schema parity;
- upcoming action derivation;
- recurring-reminder normalization, interval/fixed-time/once scheduling and exact owner matching;
- reminder fixed-time timezone behaviour;
- age-based once/range derivation, revision compatibility and protocol locking;
- age-based local-time/DST and same-day before-due behaviour;
- missing puppy source-data warnings;
- dossier-backed care completion/duplicate prevention;
- scheduling-store quarantine, timestamp stability and failed-write rollback;
- care-template validation, day-specific instructions, JSON batch import/export and failed-write rollback;
- notification settings/default migration, deduplication, state isolation and error propagation;
- explicit frontend composition order without global hooks or prototype patches;
- Workspace preset/editor contracts, shared litter context and inactive-tab
  subscription lifecycle;
- real browser care-result flow from row to dialog to WebSocket save to immediate row removal;
- export selection, care PDF output and runtime selection;
- administrator-only writes/exports/private owner reads, signed URL checks and
  trusted automation services; see [Security and privacy](SECURITY_PRIVACY.md);
- diagnostics scheduler health counts.

Manual release testing should additionally cover Marketplace/HACS upgrade, browser refresh/cache behaviour, phone/tablet interaction, mother selection, reminder completion from real dossier logging, age-based care completion, notification-off production testing, explicit test-notification delivery and restart behaviour.

CI is the single validation authority for a commit. Its browser matrix uses
four shards in matching preinstalled Playwright containers, with one worker
per shard. Each shard runs a quarter of each browser profile; independent tests
use test-level sharding. Tablet runs target layout, focus, scrolling and
representative workflows, while the complete unique scenario set and existing
Chromium/iPhone checks remain. See the [suite review](TEST_SUITE_REVIEW.md). Release
publication reuses a successful same-repository, same-SHA push/manual CI run;
pending CI resumes publication through `workflow_run` rather than a waiting job
or agent poll loop. The privileged gate executes only trusted default-branch
code, rejects PR/fork authorization, validates immutable refs/metadata, and uses
curated changelog notes. Event ordering, retries and duplicate publication are
covered by executable Node tests. See [Release conventions](RELEASING.md).

## Future modules and extension rules

The generic dossier envelope, recurring-reminder engine and care-program model
support age-based programs and finite medication/deworming courses. Further
feeding, veterinary follow-up, test and milestone workflows should extend one
of these patterns instead of creating parallel per-feature task engines.

New care features should prefer one of these established patterns:

```text
structured dossier record
        +
optional generic recurring reminder
        +
derived attention/notification projection
```

or, when the schedule is tied to puppy age:

```text
age-based care program
        +
derived per-puppy occurrence
        +
structured dossier result
        +
derived attention/notification projection
```

over feature-specific persistent reminder/result databases.

Type-specific schemas should be added only when the corresponding feature is implemented and tested.

## Pre-1.0 rule

The pre-1.0 period is the time to correct naming and architecture. Once 1.0 is released, domain names, entity identities, storage contracts, owner-scope semantics, WebSocket message shapes, occurrence identity rules and dashboard element names should be treated as compatibility-sensitive public interfaces.

### Shared notification check lifecycle and status contracts

`notification_runner.py` owns signal/timer subscriptions, one pending task,
coalesced reruns, cancellation and restart for both notification managers.
Managers retain delivery state, notification IDs/tags and their own business
rules; stopping the runner precedes persistent/mobile cleanup. Start/stop are
idempotent. A signal arriving while a check runs is evaluated again; a failed
check cannot leave the scheduler permanently busy. Stopping suppresses queued
reruns and unsubscribes before cancellation, so no orphan timer/check survives.

`due_status.py` centralizes stable status names, not deadline calculations.
`upcoming.py`, `care_status.py` and `recurring_reminders.py` retain their distinct
calendar-day, age/clock and instant-based rules. Program notification lead status
is a delivery projection. Disabled one-time reminders report disabled rather
than completed. Inactive owner eligibility is separate from retained historical
ownership: recurring and grouped program notices are retracted for inactive
litters/pups without discarding their definitions or facts.

Canonical dashboard aggregation uses `open_count` once across litter/active-pup
records. `dossier_open_count` and `dossier_has_open_actions` expose that meaning;
legacy due-soon aliases retain it for existing clients. Published enum values,
entity unique IDs, tags and events are preserved. See
[status/count semantics](HOME_ASSISTANT.md#derived-care-counts-and-compatibility-names).

### Mother PDF projection

`mother_pdf.py` builds a read-only mother report from a main-storage snapshot
through `mother_context_payload`. The admin-only `puppy_tracker/mother/pdf`
WebSocket command captures storage and breeder branding before executor work.
It accepts `litter_id`, `history_scope` (`all`/`current`), optional `range_hours`,
`language`, `dossier_types`, allowed boolean `sections` and optional logo data.
It returns filename, PDF MIME type and base64 content. The signed mother JSON
route is unchanged.

The projection includes canonical non-deleted mother records only. It separates
temperature readings, completed care/reminders and ordinary dossier entries,
then applies period/category filters to their relevant sections. Temperature
values are keyed by record ID so equal timestamps do not overwrite readings.
Shared PDF layout/chart primitives support Celsius labels without changing
weight-chart defaults. Independent mother controls persist separately from puppy
profiles. No buyer or puppy data enters this projection; current/all litter
scope is explicit both in the selection summary and the PDF.

### Litter and puppy management context

The integration options expose one `manage_litter` entry (Nests and puppies).
A single litter opens directly; multiple litters use one context selector with
a new-litter choice. `choose_litter_puppy` is the context hub for direct puppy
editing/addition, litter details, separate archive/delete confirmation, changing
context and returning to settings. Saves reuse this hub; no second quick-edit
or batch-selection flow is maintained. Profile editors in the dashboard retain
their existing direct API paths. Failed option forms retain suggested draft
values, including grouped parent/growth inputs. No storage migration is needed.

### Owner frontend module ownership

`puppy-tracker-owner-card.js` remains the only owner card registered with
Home Assistant. It owns canonical contact/puppy/litter snapshots, request and
subscription lifecycles, permission checks, mutation/conflict handling, active
selection and both FormState instances. There is no storage or API migration.

Internal ES modules expose named functions that receive that controller
explicitly; they retain no owner state, register no cards/listeners at import,
and never replace prototypes:

| Module | Responsibility |
| --- | --- |
| `puppy-tracker-owner-common.js` | Localized labels, input formatting and shared markup primitives |
| `puppy-tracker-owner-placements.js` | Contact-to-litter projection, linked pups, scope/status filtering and assignment controls |
| `puppy-tracker-owner-contacts.js` | Owner list, grouped details, editor sections, duplicate feedback and row event binding |
| `puppy-tracker-owner-finance.js` | Financial fields, payment history and local balance/date feedback |
| `puppy-tracker-owner-preferences.js` | Top-three preferences and desktop/mobile matrix models and rendering |
| `puppy-tracker-owner-csv.js` | CSV projection and authenticated download lifecycle |

Read helpers use the same per-litter placement projection for contact details,
finance, matrix and CSV. Mutations continue through the controller's one busy
guard and confirmed-write/refresh handling. Drafts, expanded groups, focus and
scroll use their existing per-card owners, avoiding independent module state
or duplicate subscriptions. The dependencies are acyclic and relative imports
inherit the release-versioned static route; helpers are not extra frontend
entrypoints in `CARD_FILES`. Load-order and two-card tests supplement existing
editing, payment, cross-litter privacy, matrix, export and lifecycle tests.

### Derived automation transitions

`DerivedAutomationEventManager` owns runtime-only due/attention baselines and
uses the coalescing check runner for confirmed update signals and a one-minute
time fallback. It starts with a silent baseline before API setup and stops
through both entry cleanup and explicit unload. Unlike notification delivery,
its projections do not depend on notification enablement or lead windows.

`project_automation_state` reuses care occurrence/status, recurring scheduling
and record-completion, upcoming follow-up and canonical weight status functions.
Histories and care-result indexes are shared per owner in a pass; observing
reminder completion is a pure projection, not a scheduler write. Program
`counts_for_attention` affects attention only. Existing entity contracts remain
unchanged; the new aggregate is explicitly documented in the events guide.

`MutationCoordinator.snapshot()` drains all active cross-store operations and
uses the existing exclusive barrier while a synchronous projection and event
diff run. No intermediate write/restore state enters the baseline. Successful
outer restores increment `restore_generation`; failed/cancelled restores do not.
Generation changes and backward UTC clock corrections silently rebaseline, as
does startup. DST is compared in UTC. The manager updates its baseline before
queuing event callbacks; repeated checks and today/overdue status changes do not
reannounce the same due identity. Stop cancels queued checks without clear events.

The two new stable event contracts are documented in
[AUTOMATION_EVENTS.md](AUTOMATION_EVENTS.md). Payloads are assembled from an
explicit identifier/code/count allowlist; names, notes, clinical data and buyer
information are never copied into event data. There is no persistent event log,
new task store or storage migration. Existing weight/session/dossier events are
unchanged.

### Age-based planned weighing

`weighing_schedule.py` validates four per-litter phases (`until_age_days`,
`interval_hours`) and an enable flag under `growth_analysis.weighing_schedule`.
Absent/disabled profiles retain fixed-interval behavior. Invalid manually edited
profiles or unknown birth time fall back to the fixed interval; import candidates
reject invalid profiles before mutation. New optional configuration groups retain
collapsed values and drafts without rewriting unrelated settings.

Canonical `calculate_puppy_status` selects the phase using elapsed UTC birth
age and suppresses only missing/due weighing conditions after its final end.
Weight-loss and configured growth checks remain independent. Metrics, native
Status attributes, litter counts, notifications and derived automation events
therefore share the same boundary rules. API summaries add
`weighing_schedule_mode`, `weighing_schedule_phase`,
`weighing_schedule_finished` and the effective `max_hours_between_weighings`
(null when finished). There is no new status code, task store, timer or schema
version; each existing monitoring refresh recomputes from canonical facts.

### Shared weight-based care amount projection

`weight_dose.py` owns optional `weight_dose` normalization and calculation for
care programs, their templates and recurring reminders. The value contains
`amount_per_kg`, `unit` and `max_weight_age_hours`; absent/null disables it.
`dose` is a derived API projection with amount, individual measurement ID,
weight/time, freshness and configuration. Litter reminders contain per-puppy
items. Mother/no-history cases are explicitly unavailable. Effective positive
non-future measurements are selected through canonical metric history; no
aggregate weight, prescription or unit conversion is inferred.

Notification projections and the admin-only `puppy_tracker/weight_dose` read
command use the shared committed snapshot barrier. The read command accepts
only a stored program/reminder identity and a validated target puppy, never a
client formula. Notification fingerprints include basis, formula and freshness
without continually changing age, so a new weight/expiry can update a tagged
notice without sending on every check. Existing public automation-event
payloads remain identifier/code-only.

Frontend `puppy-tracker-weight-dose.js` owns shared form fields and an internal
amount view. Each view schedules only its expiry boundary and removes that
timer on disconnection. Relative ES imports own registration; there is no new
Lovelace card, global observer or extra polling. Execution editors update only
the hint after a fresh read, preserving focus and drafts. Actual quantities
are entered and stored through the existing dossier fields. Calculation hints
do not affect occurrence identity or rewrite completed records. Scheduler
backup/template normalization preserves the optional object without a schema
bump.

### On-demand nest-period growth comparison

`litter_growth_comparison.py` derives daily ages 0–56 from canonical effective
measurement series, independently of status/notification metrics. It uses a
positive recorded birth weight at age zero, ignores future/nonpositive weights,
and interpolates only between observations at most 72 elapsed hours apart.
There is no extrapolation. Curve gaps remain missing values and separate SVG
segments; original measurement precision is retained for calculations.

Every puppy's relative weight uses the median of the other available puppies
at the same elapsed age. The seven-day position change requires identical
littermate membership at both ends; seven-day gram-rate comparisons require
matching endpoints and a positive reference rate. The weekly payload retains
both individual age points and peer comparisons, so a singleton can still be
compared historically without inventing littermates. Inactive puppies remain
in their historical cohort. A lower index is descriptive, not an attention rule.

`puppy_tracker/growth_comparison` is an authenticated read-only WebSocket
command, available to ordinary/read-only users like the existing growth data.
Its projection runs under `storage.mutations.snapshot()` and never writes state.
The default request reads only the selected litter. `include_history: true`
adds earlier litters (by earliest known puppy birth), optionally filtered by
`reference_filter: all|same_mother|same_size`. Missing stable mother identity
or unknown size does not match. Historical normalized age points require two
puppies per litter/day; the median of per-litter medians gives equal influence
to each nest. A 25th–75th percentile band requires five contributing litters
at that age. Counts accompany the reference; this is not a confidence interval.
No migrations, breed standards or new persisted reference datasets are added.

The internal `puppy-tracker-growth-comparison` element is owned by Analysis;
it is not a new registered Lovelace card. `show_litter_comparison` is independent
of advanced metrics and is exposed through the dynamic Workspace editor.
The default UI shows only relative weight and weekly movement. The full graph,
weekly table and optional historical comparison are disclosed progressively.
The parent reuses the same element across renders, preserving mode, filter,
disclosure and table position. It shares the parent's accepted history revision
and update subscription; it owns no polling timers or global listeners.
Historical reads occur only on selection; puppy selection and unchanged
contexts reuse the loaded litter response. Request tokens reject stale responses
after a changed litter, revision or filter. Async results patch read-only regions
without replacing native selectors. A failed read offers an explicit retry.
The older separate nest-position/tempo boxes were removed from the Analysis
advanced panel; their backend summary attributes remain available to existing
consumers. PDF output is unchanged in this increment.

### Marketplace packaging and native-runtime compatibility

The integration remains one HACS-compatible repository, with `hacs.json` at the
root, the versioned manifest and runtime files under
`custom_components/puppy_tracker/`, and local icons in `brand/`. The manifest
uses the optional `pets` category for Marketplace discovery. The minimum
supported Home Assistant release remains 2026.9.4; using Marketplace from
2026.11 does not itself require raising that baseline. Finished NL/EN
translations ship with the integration. Cards remain bundled, automatically
served ES modules, not separately installed Marketplace plugins.

Marketplace replaces the integration directory during an update. Persistent
records use Home Assistant Store; managed files use
`<config>/puppy_tracker/files`, outside the integration directory, so no
`persistent_directory` entry or file migration is needed for these stores.
The README distinguishes Marketplace installation on 2026.11+ from HACS on
older supported releases. Existing HACS installations/custom repositories are
adopted by Marketplace; users should not remove or recreate their litter data.
See the [official publisher guide](https://contributors.home-assistant.io/marketplace/guides/integrations/).

CI retains matching pytest harnesses for 2026.9.4 and 2026.10.4. The PyPI
pytest-homeassistant-custom-component harness has not yet published a 2026.11
match, so a separate `runtime-compatibility` job installs pinned 2026.11.3 and
its native frontend package from `requirements_ha_runtime.txt`. It executes
`scripts/check-ha-runtime.py` using a disposable config and loopback HTTP
server, without mocked HA APIs or an overridden/mismatched fixture package.
Native config-flow setup, platform/entity registration, service-based data
creation/weighing, HTTP module serving, authenticated dashboard WebSocket access
and unload/reload persistence must pass. Version assertions prevent accidentally
running this check against another runtime. Runtime diagnostics are uploaded
and any failure fails the normal CI/release gate.

This supplements the full pytest/browser suites, not substitutes for them.
It does not test a Marketplace catalog/download, an actual HACS migration,
file replacement during an update, a browser render or a complete HA process
restart. Those manual checks remain part of release verification. Once a
matching fixture package is published, validate it before adding 2026.11 to
the full pytest matrix and updating the default local fixture pin. See
[local runtime instructions](../tests/README.md#native-runtime-compatibility-home-assistant-202611).

### Conditional options forms

`flow_fields.required_when` uses native HA 2026.11 visible markers when available;
it distinguishes them from the older module's `typing.Required` export. Older
HA keeps ordinary required fields. Hidden notification preferences and saved
weighing phases are retained by the handler when HA omits them; no UI-only
visibility is used as validation or permission enforcement. The native runtime
check exercises the options manager's filtering as well as the serialized schema.

### Generated dashboard sections

The Workspace entry point imports `puppy-tracker-section-strategy.js` once.
It registers `ll-strategy-section-puppy-tracker` and section metadata, not new
public cards. Generation is pure configuration: no writes, private reads or
subscriptions. The editor loads public litter names per user/connection context,
rejects stale responses and retains its native form/schema during ordinary HA
updates. Generated sections reuse the existing Workspace, Owners and Report
permission/lifecycle contracts. Older dashboards remain manual and unchanged.

### Technical Repairs lifecycle

`repairs.py` observes cached integrity reports and file-backup outcome changes.
It does not run integrity scans or duplicate medical/care alert delivery.
Fingerprints avoid unchanged registry writes. Stable entry-scoped IDs preserve
ignored issues across reloads. Backup failure is persistent until an actual file
backup succeeds; a fresh runtime's unknown status cannot clear it. Native
`config_entry_id` ownership is used on HA 2026.11+, with explicit removal cleanup
for the supported older API. Subscriptions detach on unload without deleting
issues. Integrity previews use a technical-only dispatcher signal so they do not
force dashboard rerenders. Registry placeholders contain counts only.

### Isolated practice demo

`demo/` is a separate static practice page, never registered by `frontend.py`.
It imports production card modules and uses a synthetic, network-free in-memory
backend. Unknown commands fail explicitly; there is no real-server fallback.
Default local rendering has no remote dependencies. Optional HA embed rendering
registers the same handlers through the official provider's `mockWS` API; a
bounded remote-load attempt falls back locally. Demo records do not use persistent
storage. Existing browser fixtures test this same model rather than a second
demo implementation. Native embed assets remain external and are not vendored.
