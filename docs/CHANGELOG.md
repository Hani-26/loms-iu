# Changelog

## 2026-11-14 — Faculty Excel template export

Replaced the approximate Excel renderer with the supplied faculty workbook's native theme, cell styles, logos and charts. Student and question areas contain only current entries; assessment labels are merged vertically. Hidden formula rows remain hidden, charts and summary references resize with the data, and exports open on the first section. Added regression coverage for 39 students and 14 questions and verified recalculation in Microsoft Excel. Word/PDF exports are unchanged.

Excel retains the requested faculty five-point question formula; website and Word/PDF levels remain SRS-based. See ASSUMPTIONS.md.

## 1.0.0 — 2026-11-01

Initial SRS v1.0 implementation: four layers, Arabic UI, Decimal calculations, imports, workflow locks, audit retention, reports, PlantUML diagrams and executable tests. Production availability, training acceptance remain open verification items.

## 1.1.0 — 2026-11-02

User-requested additions: Arabic/English language switch; authenticated password change; administrator/coordinator subject creation with section assignments; extensible bilingual outcome domains. Added migration 0003, permission/atomicity/lock tests and updated generated class/API documentation. 96 tests pass; combined statement/branch coverage is 93%.

## Faculty template and submission checklist

Use the completed faculty report as the layout authority. The supplied blank form contains a different section sequence. The native template preserves the faculty cover, table of contents, page furniture, table structure, and final sentence. New report fields are stored with the report narratives and follow the existing coordinator and approval restrictions. Imported faculty sample data and its evidence screenshot are excluded from generated reports. PDF uses the same Word source and requires LibreOffice Writer plus the template fonts for close visual fidelity.

Course and section checklists link to the affected editor or read-only section detail according to the caller's role.


## 2026-11-13 — Instructor dashboard
Added bilingual per-class cards with roster totals, missing-mark counts, report/section status and contextual Continue links. Preserved existing home pages for other roles.


## 2026-11-13 — Instructor usability refinements
User-requested design changes, not new SRS requirements: guided section setup, contextual class help, a roster CSV example, unsaved marks/grades indicators and navigation warnings, name/number search and missing/withdrawn/override filters, visible grade-source labels, grouped below-target alerts, and responsive control spacing. Keyboard movement skips filtered rows. Search/filter state is local and does not change stored data. Existing marks-import preview, grade reset-to-automatic, save confirmation and direct submission-issue links remain in use.
Validation: 109 automated tests passed; live browser checks covered instructor cards, search, filters and dirty-state reset. No marks were saved during browser checks. A comprehensive university pilot, backup/restore exercise and dedicated security review remain separate work.


## 2026-11-13 — Roster and operational checks
Roster uploads now preview additions, unchanged rows and status changes before confirmation. Signed previews expire after 30 minutes, are bound to the user and section, and reject stale rosters. Added non-overwriting SQLite snapshot/restore verification tool; production HTTPS redirect defaults on. 111 tests passed.


## Visual refinement — 2026-11-13
Refined shared typography, spacing, card states, forms, responsive controls and status colors. Added course-page jump navigation and a keyboard skip link. Dropdown dismissal, hover/focus feedback and anchor scrolling use short transitions with reduced-motion support. Existing workflow and exports remain unchanged.


## Button help — 2026-11-13
Added bilingual hover and keyboard-focus tooltips for shared button controls. Tooltips preserve existing accessible descriptions, dismiss on Escape/click/scroll, avoid viewport edges, and respect reduced motion.
2026-11-14 — Excel export now follows the faculty workbook section order with marks, outcome mapping, five-point question balance, attainment chart and grade distribution. Student columns and question rows follow live data. The score-band formulas use the faculty cutoffs 90/80/70/60/20 percent. The export remains an adapted layout because the faculty source contains fixed empty student and question slots.


## 2026-11-18

Fixed reviewer course listing, account-layer dependency violations and atomic account creation. Added Arabic account labels, search/filter/pagination, course staffing editor, export progress and content-derived caching, rectangular mark paste preview, student status filters, course search, submission summary, review queue filtering, reopening change summary, and explicit Blackboard export column mapping. Extended setup preview and module/diagram documentation. Verification and remaining limits are recorded in QUALITY_FOLLOWUP.md.

Added bilingual manual student entry for assigned instructors using the existing transactional roster rules. Duplicate additions preserve existing enrollment status. Read-only viewers see why roster controls are unavailable.

2026-11-18 user update — Manual student entry is also available to application administrators, including the professor's existing administrator account. Course/section assignment changes are unnecessary. Locked reports remain protected. Bulk roster import retains its existing instructor scope.

## Final professor-demonstration pass — 18 November 2026

Added stale-edit conflict screens for marks, final grades, outcomes and narratives. Prevented duplicate outcome creation from overwriting saved outcomes. Added assignment-impact review before removing teaching roles or deactivating staff. Added audited student-status edits with retained marks. Corrected empty-class navigation and reviewer/search empty states. Unchanged marks/grade saves preserve section sign-off. PDF export reuses a cached Word document.

Added student totals and coordinator names to course cards, plus coordinator labels to instructor section cards. Administrator trash can reversibly archive a section-submitted course while preserving its sign-off/report history.


## 2026-11-20 — Quality improvement, first refactor

Separated native Excel workbook assembly, section tables, course overview, and template
layout helpers. Removed the unused approximate workbook renderer. Added six immutable
pre-refactor workbook-package regression cases covering mixed statuses, all assessment
kinds, 39 students/18 outcomes, and empty students/questions/outcomes/sections.
Workbook formulas, styles, drawings, images and print settings are preserved.
See QUALITY_IMPROVEMENT.md for evidence, scope and outstanding work.


## 2026-11-21 — Roster consistency and maintainability

Roster imports read actual worksheet rows, preserve sign-off on unchanged data and audit
status changes. Refactored native Word population, reference generation and recoverable
trash operations. Added regression cases and refreshed API/class documentation.
179 tests pass with the professor workspace excluded from this review.


## 2026-11-21 — Downward dependency enforcement and PostgreSQL races

Moved operator command adapters into presentation. Extracted pure question validation,
added method-level submission sequence and explicit use-case references. Verified
183 tests on isolated PostgreSQL including competing mark saves and approval races.
OODM overall score is 81/100, with architecture at 10/10.


## 2026-11-21 — Keep exports from blocking health checks

Use four request threads in one Gunicorn worker. Bound uncached report rendering to
one job per process with clear HTTP 429 retry responses for overlapping exports.
Cached exports still follow authorization before download. Added concurrent-export,
page/health availability, error recovery, and production configuration regression cases.


## 2026-11-21 — Consistent concurrent reads and staffing

Prevent report snapshots from mixing old report state with newer marks or section
sign-off. Serialize staff assignment and role edits with a consistent user/course
lock order, compatible with audit foreign-key checks. Recheck active roles during
subject creation. Added real PostgreSQL regressions and an eight-client workload
at 30 sections and 2,000 students.

## 2026-11-21 — Native PostgreSQL recovery drill

Added an operator backup/restore CLI, exclusive backup filenames, archive checksum validation and transactional restoration into an explicit empty database. Two native PostgreSQL integration tests verify complete row recovery, password hashes, report reads, sequences, audit triggers and rejection without target-data changes. Live scheduled/offsite backup setup remains pending.

## 2026-11-21 — Quality and explicit traceability checkpoint

Split HTTP adapters and faculty worksheet rendering into focused modules; extracted
pure mark-import validation; separated staffing persistence; added explicit storage
contracts and non-ORM service injection tests. Immutable export projections preserve
all six native workbook package fingerprints. All 547 translation pairs are preserved
in JSON resources. Formatted Python and JavaScript without adding product features.
210 PostgreSQL tests pass with 94.9% line coverage. OODM 2.0.1 scores 85/100 with
original name-only matching and 90/100 with checked explicit use-case mappings.
Both inputs/reproduction instructions are retained; maintainability index remains
40.7. Professor workspace tests remain excluded; security review remains deferred.

## 2026-11-21 — Use case evidence gate

Made the validated mapping OODM's default discovered use-case input while retaining
the original name-only comparison. Strengthened framework-route binding validation,
added nine real HTTP/route regression cases, and added a JUnit gate for missing,
failed and skipped linked tests. All 43 non-excluded cases have passing referenced
tests; the professor workspace remains excluded. 212 SQLite tests pass with ten
PostgreSQL-only skips. Native OODM use-case coverage remains 90.9%, overall 90/100.
No application features or OODM scoring thresholds changed.

## 2026-11-21 — Complexity refactor first pass

Separated bounded grade-file reading, pure mapped-preview/outcome validation,
import-screen form/source handling and quality-checker AST operations. Split PDF
table geometry, shading and row composition with pre-refactor deterministic output
fingerprints. Average OODM complexity falls from 7.50 to 7.00, maximum from 48 to 34,
and functions above 10 from 90 to 88. Overall remains 90/100. 246 PostgreSQL tests
pass with 95.5% line coverage; professor workspace tests remain excluded.

## 2026-11-21 — Publish the latest professor diagram set

Synced the maintained assets with the latest delivered UML package. Added the
report-lifecycle sequence to the private workspace selector alongside the detailed
submission and calculation sequences. The page shows the publication date and
uses a content-derived version in image/download URLs. Existing professor-workspace
permissions remain unchanged. Focused publication checks cover all eight diagrams
in SVG, PNG and PlantUML formats, changed-file versioning and private access.
These task-specific checks were requested for the professor workspace; the prior
broader quality-review exclusion remains documented in its original checkpoint.

## 2026-11-21 — Maintainability and behavior-preserving module boundaries

Separated calculation, permissions/state, roster decoding/validation, Word/PDF
layout, form workflows and documentation/quality tooling into focused modules.
Kept public compatibility imports and service-layer authorization/transactions.
Counted grade populations once, removed missing-pair allocation and partitioned
assessment questions once per section. Added pure batch-boundary regression tests.
252 PostgreSQL tests pass; 1,000 before/after calculation scenarios match. Native
MI improves from 40.5 to 42.7, lowest file 2.1 to 14.2; the overall goal remains open.
No migrations, product fields or permissions were added.

## 2026-11-21 — Average cyclomatic complexity below five

Refactored existing validation, import, report, account/staffing, snapshot and
rendering stages into cohesive functions, and centralized shared completeness,
lookup, preview-binding and assessment-index rules. Native average CC is
4.99 (previously 6.94); maximum 34 to 14; above-ten count
89 to 32. Function count and summed-CC trade-offs are reported explicitly.
259 PostgreSQL tests and 20,062 deterministic comparisons pass; line coverage
95.9%. Existing export fingerprints pass. Regenerated
class/domain diagrams and API reference. No schema or product-feature changes.

## 2026-11-22 — LCOM below one with explicit repository stores

Report and roster repositories now expose their real persistence dependencies as
optional keyword-only constructor stores. Defaults and all queries/transactions
are preserved. Added database-free store and constructor-documentation regressions.
Native LCOM improves 1.06 to 0.94; both adapters 6 to 0; class count unchanged.
Average CC remains 4.99. 265 PostgreSQL tests pass, with updated API/class diagrams.
No database migration or product feature was added.


## 2026-11-22 — University/Blackboard source files and explicit proportional estimates

Added read-only BIFF XLS and Blackboard UTF-16 text-XLS import support. University Arabic roster statuses map explicitly; Blackboard identity imports preserve existing statuses. Grades match student IDs and reject mismatched/duplicate identities atomically. Assessment-total mappings require a source maximum, explicit consent and preview/confirmation.

Added an instructor action to distribute an overall score across all questions or one assessment. Each mark uses Decimal half-up rounding, retains estimated provenance and a source-ratio audit, and follows existing CLO/grade/workflow rules. MCQ estimates do not fabricate responses. Existing Word/PDF/Excel layout fixtures remain unchanged. Updated bilingual guidance, requirements/assumptions, use-case traceability and generated diagrams.
