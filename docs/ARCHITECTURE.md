# Architecture

DESIGN DECISION — The user-requested faculty Excel export uses `services/faculty_template_export.py` and the supplied binary template at `services/templates/faculty.xlsx`. Copy theme, cell styles, logos and chart settings; rebuild populated ranges to match the actual roster and questions. This is an export adapter, not a new domain calculation policy. Faculty five-point formulas intentionally remain Excel-only (see ASSUMPTIONS.md); permissions and instructor section scoping are checked before rendering. User-entered strings are explicitly literal cells to prevent formula injection. Original template student records are not copied into output. Native Excel visual and recalculation checks supplement structural tests because XML that openpyxl accepts can still require Excel repair.

Client-server architecture centralizes the single offering-level outcome list and produces one course report. Browser requests enter presentation views; services authorize and coordinate transactions; the pure Python domain computes and validates; repository classes own ORM access. Dependencies point downward. Services call both lower layers; the domain deliberately does not import the ORM. Plain records cross the repository boundary and immutable domain objects carry calculations.

## DESIGN DECISION D1 — Four layers

Presentation contains Arabic templates/forms and HTTP adapters. Application services separate course editing, teaching, workflow, reporting, imports and exports. Domain contains immutable inputs, Decimal arithmetic, authorization predicates and state rules. Repository contains schema, migrations and graph loading. This costs mapping code but allows calculation testing without Django. `test_layer_import_rules` guards forbidden imports. Django management command registration is a composition-root exception: commands import services lazily and contain no business logic.

## DESIGN DECISION D2 — Transactions and snapshots

All ordinary writes acquire the offering row with select_for_update inside transaction.atomic, then authorize, check state, validate and mutate. This serializes approval versus edits on PostgreSQL. SQLite is for development and does not provide equivalent row-lock semantics. Report reads use select_related/prefetch_related and course-list aggregate queries. The report calculation uses a bounded-query immutable snapshot; no query occurs per student. Persisted actual/achieved values are refreshed on writes for comparison with older approved offerings.

## DESIGN DECISION D3 — State and ownership

Section.submitted records each instructor sign-off. Report.state records the course workflow. Editing grades/marks/questions/roster invalidates that section; editing shared outcome definitions invalidates all. Narrative-only changes preserve section sign-offs. No reject or undo-submission state is invented. Course-submitted data is frozen until head approval; then authorized administrative reopening returns the offering to Draft.

## DESIGN DECISION D4 — Framework and infrastructure fields

Django User provides authentication fields, sessions, password hashes and timestamps. UserRole adds only the SRS roles. Foreign keys, surrogate IDs, section.submitted, persisted calculation values, notification recipients and audit before/after JSON are technical representations of required behavior. They are not new product features. Account provisioning remains an operator CLI tool. Offering provisioning also has a user-requested subject-creation screen (D8). No writable Django admin is exposed.

## DESIGN DECISION D5 — Persistence and retention

Unique/check constraints protect identities, enums and simple ranges. Services enforce cross-object scope, nonempty question links, maximum marks and approval locks. Audit changes are transactionally appended with user/time/previous/current. Database triggers reject audit UPDATE/DELETE; no purge is implemented. Server/database administrators remain trusted; direct ORM edits bypass business services and are unsupported. Backups must preserve audit history.

## DESIGN DECISION D6 — UI and export

Bootstrap RTL and Amiri font are bundled locally. No JavaScript application framework or external API is added. Native Unicode Word paragraphs/tables have bidi metadata. PDF wraps logical words before Arabic shaping/bidi reordering and embeds Amiri. A shared report content builder preserves NFR6 order and DR6 wording. Draft exports are visibly marked unapproved; whole-course exports are unavailable to instructors.

## DESIGN DECISION D7 — Bounded inputs and reproducible tools

CSV/XLSX limits (8 MiB uploaded, 40 MiB expanded) prevent accidental memory exhaustion. Mark/target precision is two decimals; intermediate Decimal precision is 50. IDs and maximum string lengths are storage constraints, not SRS product requirements. Tests, seed tools, coverage, diagrams, documentation generation, Docker, dependency pins and local styling support implementation/verification rather than add use cases.

## Views and patterns

Course list -> course progress/report -> section roster/assessment/marks/grades. Coordinator outcome and narrative forms are subordinate editors. Login and error pages support FR1 and FR22. Repository pattern isolates Django; service layer centralizes permissions; immutable snapshots prevent accidental mutation; explicit transition function replaces an unnecessary state-framework dependency. Synchronous exports simplify deployment but large exports occupy a worker; NFR1 applies to the report screen, not export time.

Official implementation references: [Django transactions](https://docs.djangoproject.com/en/5.2/topics/db/transactions/) and [PlantUML command line](https://plantuml.com/command-line). These are implementation references, not requirement sources.

## DESIGN DECISION D8 — User-requested additions (CR1–CR4)

The subsequent explicit user request authorizes these additions beyond SRS v1.0. CR1 uses Django LocaleMiddleware, its CSRF-protected language endpoint and a small presentation-only Arabic/English catalog. Language is stored in a cookie; direction changes with language. Entered course content is not automatically translated, and exports remain Arabic. CR2 uses Django's password-change views and validators, including current-password verification and session preservation.

CR3 interprets subject as the existing CourseOffering, avoiding a second subject model. Administrators and coordinators can create offerings with at least one numbered section and an existing instructor. Coordinators assign themselves; administrators may choose an existing coordinator. SubjectService validates permissions and assignments before transactional provisioning. Accounts remain provisioned by operators.

CR4 explicitly extends DR1's three choices: the original knowledge, skills and values domains remain built in; OutcomeCategory stores additional Arabic/English names and an opaque generated code. Categories are shared across offerings and additive (no rename/delete screen). Assigned coordinators can add them only while their offering is editable. Both names are required for the bilingual selector. Adding a category preserves the unsaved outcome draft; saving the outcome is a separate action. Arabic reports group outcomes under each category's Arabic name. Storage lengths, generated codes, formset bounds and duplicate-name validation are implementation decisions, not SRS requirements.


DESIGN DECISION — Instructor home dashboard (user-requested enhancement, 2026-11-13): summarize assigned sections with four aggregate repository queries, permission-checked in ReportService.dashboard. Counts exclude withdrawn/denied students only for missing marks, not roster totals. No student identities or other instructors’ sections are returned. Continue links select roster, questions, marks, or submission; zero missing marks does not imply submission readiness.


## 2026-11-13 — Instructor usability refinements
DESIGN DECISION — User-requested design changes, not new SRS requirements: guided section setup, contextual class help, a roster CSV example, unsaved marks/grades indicators and navigation warnings, name/number search and missing/withdrawn/override filters, visible grade-source labels, grouped below-target alerts, and responsive control spacing. Keyboard movement skips filtered rows. Search/filter state is local and does not change stored data. Existing marks-import preview, grade reset-to-automatic, save confirmation and direct submission-issue links remain in use.
Validation: 109 automated tests passed; live browser checks covered instructor cards, search, filters and dirty-state reset. No marks were saved during browser checks. A comprehensive university pilot, backup/restore exercise and dedicated security review remain separate work.


## 2026-11-13 — Roster and operational checks
DESIGN DECISION — Roster previews reuse the signed, expiring confirmation pattern used by marks imports. Confirmation rechecks service permissions and the current roster inside an offering transaction. Existing direct import service remains available for internal commands; the instructor UI requires preview. Backup tooling is an operator script, not a student-data download endpoint.


DESIGN DECISION — User-requested aesthetic refinement: shared CSS tokens, logical RTL properties and local system fonts keep the interface consistent without external font dependencies. Reduced-motion preferences disable animated transitions. Course anchor navigation uses native links; the account menu retains native details/summary keyboard semantics.


## 2026-11-18 faculty usability changes

- DESIGN DECISION — AccountService owns administrator and role validation. AccountRepository owns transactional persistence. Presentation forms translate messages and manage HTTP/session behavior. Account creation, including email, uses one transaction.
- DESIGN DECISION — Administrators can reassign the existing coordinator and section instructors on editable reports. The full section list is validated under the offering lock, changes are audited, and changed staffing invalidates section sign-offs and regenerates notifications.
- DESIGN DECISION — Reviewers see approved reports on the homepage, matching their readable report states.
- DESIGN DECISION — Five-minute content-derived export caching includes the authorized snapshot and printable staff names. Report and import caches are separate, process-local, bounded to eight entries. Reports over 4 MiB are generated without caching. The initial render still takes time. A restart clears caches. Multiple workers would need a shared cache for temporary Blackboard uploads.
- DESIGN DECISION — Blackboard CSV/TSV/XLSX uploads require explicit student-column and question/letter-grade mappings. Numeric assessment totals are not expanded into fictional question marks. The first XLSX sheet is read. Preview expires after 30 minutes and rejects a changed section revision. Blank cells preserve values. Letter grades are explicit manual overrides.
- DESIGN DECISION — Excel multi-cell paste previews the rectangle and applies it only after validation and confirmation. The existing Save marks action commits it. Browser number inputs validate ranges, while domain calculations remain Decimal.
- DESIGN DECISION — The reopening summary shows the latest 100 audited changes and the total count to keep rendering bounded.

Blackboard scope — The mapped importer accepts numeric marks for manually marked questions and final letter grades. MCQ numeric scores are rejected, because the current MCQ model calculates marks from student responses. Use the existing question import for MCQ responses.

DESIGN DECISION — Manual student entry reuses the validated RosterRow import path under the offering lock. It adds an enrollment and rejects an existing enrollment instead of treating Add as an update.

2026-11-18 user update — Manual student entry is also available to application administrators, including the professor's existing administrator account. Course/section assignment changes are unnecessary. Locked reports remain protected. Bulk roster import retains its existing instructor scope.

## Final faculty demonstration fixes — 18 November 2026

- DESIGN DECISION — Mark and final-grade HTTP forms require a section-content revision. The service compares it under the existing offering lock. A stale or pre-update form gets HTTP 409 with current and proposed values. Internal command callers retain the existing optional-revision API. Imports retain their separate preview/version checks.
- DESIGN DECISION — Existing-outcome and narrative editors use focused content revisions to prevent lost edits. Adding an existing outcome code is rejected instead of updating it.
- DESIGN DECISION — Removing instructor/coordinator roles or deactivating an account with unfinished, non-trashed assignments requires reassignment first. The editor lists affected courses and links to the existing assignment screen. Submitted reports must complete their workflow before staffing can change. Approved assignments remain historical references. Affected offerings are locked during validation to coordinate with staffing changes.
- DESIGN DECISION — Assigned instructors and administrators can change individual enrollment status. Marks are retained, overrides remain explicit, status changes are audited, automatic grades/results are refreshed and section sign-off is invalidated.
- DESIGN DECISION — Unchanged mark/grade saves preserve sign-off.
- DESIGN DECISION — PDF export reuses the current cached Word document. First-time office conversion remains synchronous on the existing free deployment.

DESIGN DECISION — Course cards show distinct enrolled student counts and the coordinator's full name, falling back to username. Counts use a scoped subquery so search joins do not shrink totals. Instructor section cards retain section-specific counts and add coordinator names. Administrators can reversibly archive section-submitted courses without changing their report state; course-submitted/approved courses and bulk-semester rules retain their protections.


## DESIGN DECISION — Faculty export composition (2026-11-20)

The native Excel renderer is composed from `faculty_template_export` (workbook lifecycle),
`faculty_template_section` (section tables), `faculty_template_overview` (course tables),
and `faculty_template_layout` (native styles and chart copying). Immutable layout objects
carry the snapshot and worksheet context instead of passing each row coordinate separately.
Derived row positions keep the tables aligned as student, question and outcome counts change.
Assessment question ordering and kind lookup are cached only within one export.
This is an implementation decision supporting the user-requested native faculty workbook;
it adds no feature or alternate calculation rule. The faculty formula/SRS distinction in
ASSUMPTIONS.md still applies.

The former `services/report_workbook.py` approximation has no callers and was removed.
ExportService still calls `render_template`; authorization, report cache keys and file routes
are unchanged. Six pre-refactor package fingerprints compare every workbook part except
volatile core document timestamps, alongside the semantic export tests. These protect
formatting and formula preservation; they do not establish that every existing formula is
mathematically correct or replace Excel visual/recalculation acceptance.


Faculty imports now use a typed FacultyMarkRow and a single per-import question index.
Parsing, explicit student-column mapping, matching and numeric validation are separate
functions. This DESIGN DECISION preserves existing validation and the standard atomic
preview/confirm service, while avoiding a full question scan for each input row.


## DESIGN DECISION — Focused repositories

DjangoRepository composes identity, catalog, snapshots, outcomes, improvements, teaching,
reports, roster and audit repositories. Services call the relevant component explicitly.
All use the same Django connection and offering transaction; rollback remains atomic
across components. This reduces unrelated persistence responsibilities in one class
without adding features or changing database schema.


## DESIGN DECISION — Command adapters and question validation

Django operator commands belong to presentation/management because they translate
trusted operator input into service calls. Their names and arguments remain available
through manage.py. Repository modules now depend entirely downward, including the
management-command boundary enforced by test_layer_import_rules.
Question command invariants belong to domain/questions.validate_question. The service
provides an authorized snapshot inside the offering transaction, then persists validated
changes and their audit records.


## DESIGN DECISION — Export availability on the current deployment

Render recorded a failed five-second HTTP health check during the 2026-11-21
export verification. The previous one-process synchronous Gunicorn configuration
served one request at a time. Long PDF conversion and workbook generation could
delay the database-backed health endpoint enough to remove the instance from routing.

The production command now loads config/gunicorn.py with one gthread worker and
four request threads. ExportService uses a nonblocking process-local rendering lock
after authorization and cache lookup. Exactly one uncached report renders per process.
Other requests can read pages and cached reports. Overlapping uncached exports return
HTTP 429 with Retry-After and an Arabic/English retry message. The renderer releases
the lock on success, fallback, or failure. This applies to PDF preview as well as downloads.

The one-process choice keeps the existing import preview and report caches shared by
the request threads. More workers or instances require shared caches and a shared
rendering admission mechanism. This decision supports NFR1 and the user's reliable
export workflow. It does not add a background job system.

References: [Gunicorn worker design](https://gunicorn.org/design/) and
[Render health checks](https://render.com/docs/health-checks).


## DESIGN DECISION — Consistent concurrent course reads

Standalone SnapshotRepository.snapshot reads use one PostgreSQL read-only
REPEATABLE READ transaction for all nine graph queries. This keeps report state,
section sign-off, enrollment status, links and marks at the same committed version
even when an instructor commits during prefetch. The graph is fully detached before
the transaction ends. Existing service write transactions retain their offering lock
and read their own changes. SQLite standalone reads use an atomic transaction.
The standalone HTTP report now includes transaction-control queries and uses 22
queries in the concurrent PostgreSQL test. Reads inside an existing write transaction
retain nine graph queries.

## DESIGN DECISION — Staff locks before assignment locks

Staffing edits lock candidate users in primary-key order before locking course
offerings. Account role/status edits lock their target user before affected offerings.
Course creation locks all selected users and rechecks active roles before inserting
assignments, including after a stale form supplied previously valid choices.
FOR NO KEY UPDATE protects role edits while allowing audit and enrollment foreign-key
checks to acquire KEY SHARE locks. This avoids an account edit waiting on an offering
from preventing the current mark writer's audit transaction from committing.
These decisions support the existing role, assignment and reliable grading behavior.

## DESIGN DECISION — Native PostgreSQL recovery CLI

The operator script scripts/postgres_backup.py wraps native pg_dump/pg_restore to preserve schema, data, sequences and audit triggers. Checksummed archives and explicit empty recovery targets support the user-requested reliability improvements without introducing application screens. Database ownership/grants and backup scheduling remain operator responsibilities. See BACKUPS.md for the tested procedure.

## DESIGN DECISION — Explicit storage contracts

repository/contracts.py declares the focused identity, catalog, snapshot, outcome,
improvement, teaching, report, roster and audit ports plus their shared unit of work.
BaseService accepts the Repository contract; DjangoRepository remains the production
adapter. Protocol methods are abstract interface declarations, with real overrides
in every production adapter. They are not unfinished feature implementations.
Contract tests reject missing methods, compare call signatures and read service
snapshots using injected in-memory identity/snapshot storage without database access.
This makes the existing dependency-injection boundary explicit; it adds no screens
or business requirements. Coarse dict payloads remain a typing limitation.

## DESIGN DECISION — Cohesive adapters and immutable export projections

HTTP adapters are grouped by responsibility in views.py (selection/progress),
course_editors.py, section_views.py, report_views.py, subject_views.py, review_views.py
and trash_views.py. http_errors.py owns error translation/cache policy; conflicts.py
preserves proposed edits. URL names and public behavior are unchanged.
StaffingRepository owns staff choices/assignment locking; AccountRepository owns
account lifecycle operations through one injected user-model manager. The existing
lock order and transactions are retained.
The faculty Excel section coordinator delegates marks, outcomes and grades to focused
modules. SectionRows, SectionLayout and OverviewLayout calculate immutable geometry
once; questions are indexed by assessment once. Six package-fingerprint scenarios
verify that formulas, style XML, charts and images are preserved.
Pure marks-import row validation is in domain/mark_import.py; the application service
continues to own authorization, transactions, stale-preview detection and auditing.
These internal modules support existing FR13–16/NFR4/NFR10 and user-requested account,
export and usability features; they introduce no new product features.

## DESIGN DECISION — Translation resources and checked scoring inputs

The 496 interface and 51 account translation entries live in UTF-8 JSON catalogs,
loaded once by presentation lookup functions. Fingerprints captured from the previous
Python catalogs verify every final key/value pair, including historical overrides.
JavaScript and Python formatting changes retain existing behavior.
The 44 baseline use-case labels remain unchanged. docs/quality/use_cases.json records
exact source declarations and named regression evidence. A validator rejects stale
symbols or arbitrary scoring aliases. Two OODM reports must be kept: original name-only
matching and explicit mapped matching. Framework-owned auth/language/password routes
and the excluded professor workspace are left unmapped. Mapping changes are reported
separately from code improvements; neither report is a security or acceptance audit.

## DESIGN DECISION — Executed use case evidence

The operator-only use_case_evidence.py joins exact test references to pytest JUnit
results, requiring every parameterized variant to pass. It reports missing, failed,
skipped and excluded evidence separately. The native OODM matching metric remains
separate. Generated root usecases.txt gives OODM's default discovery the same reviewed
mapping as the explicit mapped report. The original name-only baseline remains intact.
Framework references validate the actual named route, handler and Django import,
with independent HTTP behavior tests. These checks support traceability and do not
add product features or extend the professor-account review scope.

## DESIGN DECISION — Separate validation from control flow

Existing mapped-file imports use services/tabular_reader.py for bounded source
reading and domain/column_mapping.py for pure selection and grade validation.
The service retains authorization, the offering transaction, stale-preview binding,
mark validation and audit writes. The HTTP adapter delegates source retrieval and
form construction to focused helpers. Existing limits, diagnostics and validation
order remain unchanged.
Outcome identity/revision and field checks live in domain/outcomes.py. CourseService
continues to own persistence, target auditing and sign-off invalidation. The stale
revision check still precedes rejecting a foreign existing outcome ID.
The PDF fallback separates grid geometry, cell shading and row composition from
table assembly. Deterministic normal and long-narrative PDF fingerprints preserve
complete output bytes during this refactor. Existing worksheet package fingerprints
continue to protect the Excel renderer.
The quality checker separates AST route recognition, import resolution and regression
reference checks. These are cohesive internal design choices supporting existing
behavior, not new screens, requirements or scoring exclusions.

## DESIGN DECISION — Professor diagram publication version

The private diagram page displays its publication date and derives an asset URL
version from the actual source, SVG and PNG files. This helps the professor load
and download the published set after an update. Responses remain private and
non-cacheable, and every asset still passes the existing dedicated permission check.
The lifecycle sequence is now included in the existing diagram inventory. This
supports the user-requested diagram workspace and adds no account privileges.

## DESIGN DECISION — Maintainability boundaries, 2026-11-21

The calculation and rule entry points remain stable import facades. Decimal
arithmetic (`decimal_math`), question marking (`marking`), outcome aggregation
(`outcome_levels`) and grade distributions (`grading`) now have distinct modules.
Authorization (`permissions`), submission diagnostics (`submission`) and report
state rules (`report_state`) share exception identities from `errors`. These are
internal boundaries for existing requirements, not new requirements or features.
Decimal operation order and precision remain unchanged. Grade distributions count
each population once; missing-mark diagnostics count missing pairs without storing
them all. `mark_batches.changed_marks` validates a complete command before the
service writes any row, retaining changed MCQ responses even when the score is unchanged.

Word XML editing, cover fields, grade/outcome rows and optional narratives are
separate responsibilities (`word_xml`, `faculty_cover`, `faculty_results`,
`faculty_narratives`). `faculty_report` retains package assembly and compatibility
imports. `pdf_layout` owns Arabic paragraphs and table layout; `report_pdf` owns
package reading and page composition. Native package parts, styles and text order
remain unchanged and are protected by export fingerprints.

Roster decoding (`roster_reader`) releases workbook handles even after parse
failure; `roster_parser` validates the complete file; `roster_validation` shares
student validation with manual entry. `ImportService` retains authorization,
transactions, stale-preview checking, auditing and sign-off invalidation.
`section_readmodel` receives an already-authorized group and partitions questions
by assessment once per section. `ReportService` retains every access check before
calling it. No repository access is introduced into the pure domain.

Forms are grouped by workflow: `form_base`, `assessment_forms`, `report_forms`,
`roster_forms` and `account_forms`. Existing view imports through `forms` and
`accounts` continue working. This keeps staff-account validation independent of
the HTTP command handlers and separates report inputs from enrollment inputs.

The reference generator separates framework-free declaration inspection
(`reference_source`), Django diagram assembly (`reference_diagrams`) and API prose
(`reference_api`). The quality checker separates source verification
(`traceability_sources`), catalog validation (`traceability_catalog`) and generated
outputs (`traceability_artifacts`). The executable entry points, all 44 use-case
labels and all 40 validated mappings remain unchanged. Moved declarations receive
updated source paths, rather than relaxing verification to accept stale imports.

Trade-off: these focused modules increase import navigation and file count. The
facades preserve callers while keeping dependencies explicit and acyclic. This
pass does not mechanically split cohesive Django models or historical migrations.
OODM's unchanged MI calculation includes these files and penalizes their size;
Python docstrings do not receive its line-comment bonus. MI is reported alongside
the weakest files and behavioral evidence, rather than treated as a correctness score.

## DESIGN DECISION — Cyclomatic complexity below five, 2026-11-21

Large workflows now delegate named stages with distinct inputs and outputs:
question membership/links/saved-mark validation; ordered submission checklists;
Word body-node rendering; worksheet headings/data/totals; cached export rendering;
staffing validation/audit planning; account command handling; and detached ORM
record serialization. The boundaries describe existing responsibilities. They do
not add features or change supported actions, format rules, limits or privileges.

`MarkImportPlan` is a one-use pure validation plan containing authorized lookup
indexes, duplicate-cell tracking and proposed changes. It replaces loose local
parser state and keeps blank-cell duplicate detection and validation order intact.
`GradeUpdate` is an immutable internal command containing an existing learner,
the resolved letter grade and its existing override flag. A complete grade batch
is validated before the service applies the reviewed commands and audits them.
Neither object adds database fields, roles, screens or persisted requirements.

Read-only methods on `Learner`, `Group` and `Snapshot` centralize completeness,
aggregate-local lookups, assessment-kind indexing and empty-draft setup policy.
These methods inspect only detached values. Services still reload the actor,
authorize the effective role and section, acquire existing locks, check revisions
and enforce report state before changing storage. Notification and audit-payload
planning is separated from the repository writes; exact Decimal JSON strings,
notice recipients and sign-off invalidation rules remain unchanged.

HTTP adapters share the existing signed-preview ownership/expiry check. The
section command registry dispatches the same five actions and rejects unknown
actions. File decoding, form errors, stale-edit responses, renderer fallback and
cache locking retain their original order. No Blackboard integration feature or
security-audit scope was added by refactoring the existing upload adapter.

Trade-off: responsibility extraction increases function count and call boundaries.
The quality evidence therefore reports function count, maximum complexity and the
number above ten alongside the average. No empty wrappers, generated dummy
functions, lambda-hidden branches, scoring changes or source exclusions are used
to meet the target. Both native OODM source discovery and the existing exclusions
remain unchanged. The full API index and the class/domain diagrams are regenerated
from current declarations, including private plan fields and new operations.

## DESIGN DECISION — Explicit repository stores, 2026-11-22

`ReportRepository` now receives report and section managers as keyword-only
constructor dependencies. `RosterRepository` receives student, section and
enrollment managers in the same way. Defaults bind the original Django managers;
all production queries, validation calls, update fields and service transaction
boundaries are unchanged. Explicit `None` checks retain false-valued injected
stores without evaluating them or falling back to live database access.

These adapters already represent cohesive report-lifecycle and roster operations.
Their shared storage resources were previously hidden behind module-global model
access. Making those real dependencies explicit supports isolated non-database
tests and accurately exposes their shared state to the native LCOM analysis. No
unused cohesion field, class-count inflation, static-method relabeling, interface
removal or analyzer change is involved. The same 108 analyzed concrete classes
remain; both affected adapters now have LCOM zero under the unchanged CK formula.

Trade-off: constructors expose optional persistence dependencies and retain manager
references for each adapter's lifetime. They do not evaluate queries, cache rows,
pin database aliases or change the shared Django transactional connection. These
are internal design choices supporting existing requirements, not product fields
or new SRS requirements. The API/UML generator now includes keyword-only parameters
in its existing typed operation representation, so the injected stores appear in
the class diagram and module reference.


## DESIGN DECISION — Blackboard source adapters and proportional estimates, 2026-11-22

CR-BB-20261122 is a user-requested extension to roster/mark entry (FR8–15), not an original SRS requirement. `legacy_tables.py` detects genuine BIFF versus text XLS and uses pinned xlrd 2.0.2 for read-only BIFF extraction. `source_rosters.py` recognizes explicit source headers and status labels; existing identity conflict checks and atomic roster confirmation remain shared. No new role, account provisioning, Blackboard login or network connector is introduced.

Pure `proportional_marks.py` validates an OverallScore command and builds question marks with local Decimal precision 50 and explicit half-up rounding. `assessment_columns.py` validates source mappings, duplicate destinations, assessment/question overlap and complete estimate plans. The original CLO aggregation, grade denominators and exclusion rules are unchanged.

Application services authorize assigned instructors and hold the existing offering write lock during preview validation and confirmation. Signed previews expire after 30 minutes and are bound to user/course/section (and student for manual distribution). Confirmation recomputes or validates the planned changes against the current snapshot, then persists marks, provenance audits, automatic grades and invalidated sign-offs atomically. Explicit letter-grade overrides survive automatic recalculation.

`Mark.source` is a required provenance field for the requested estimation method. Its migration defaults existing marks to entered and constrains values to entered/overall. Detached Learner snapshots carry estimated question IDs, adding no queries to the prefetched graph. The UI labels estimates and keeps an untouched blank estimated-MCQ response from becoming a zero on an unrelated save. Actual MCQ responses continue using the existing answer-key calculation. Re-keying ignores estimates because they contain no observed answer. Word/PDF/Excel formats remain unchanged.

Trade-offs: two-decimal question storage can introduce small proportional rounding differences; estimates are not independent CLO evidence. The instructor must explicitly review replacements, including MCQ responses. Files remain bounded, source identity/name conflicts remain rejected, and the source workbooks are never edited. The committed BIFF regression fixture replaces all student identities/contact values with synthetic data; real-file acceptance ran only in a disposable test database.

Quality evidence preserves the unmodified OODM tool, source scope, original 44 baseline use cases and professor-workspace exclusion. The newly requested distribution action is an additional validated use case. Translation regression checks retain the original pair hashes and verify every baseline key/value while allowing authorized new UI messages. Neither the original translation hashes nor export golden fixtures were regenerated.
