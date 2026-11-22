# Quality improvement log

## Baseline and scope

Baseline: commit 99c45ce5b02263a812285fee364cdded6fc16e9d, OODM CLI 2.0.1.
Use the same architecture, 44 use-case names and submission-sequence inputs as the
2026-11-20 baseline. Refresh coverage and the generated class diagram when code changes.
Do not change scoring thresholds or exclude difficult application modules to improve a score.
OODM name matching and static pattern checks are not runtime or security verification.
The professor's private workspace tests remain outside this review, as requested.

## Completed: native Excel export and import refactors

- Split workbook assembly, section rendering, overview rendering and template primitives.
- Removed the unused approximate workbook renderer after checking all callers.
- Added six package-equivalence cases captured before the refactor. Every workbook ZIP
  member except volatile core document metadata matches, including formulas and artwork.
- Split faculty import parsing, student mapping, question matching and validation.
  Questions are indexed once per import rather than rescanned for every source row.
- Added 14 native faculty import tests, including rejected-file atomicity and preview/confirm.
- Final regression at this checkpoint: 173 passed, excluding tests/test_diagrams.py.
  Django checks pass; no migrations required. Existing missing-local-staticfiles warnings remain.
- Report performance: 30 sections/2,000 students, 19 queries, 0.436–0.462 seconds in
  the SQLite test client; this excludes network, browser painting and concurrent PostgreSQL.

| Measurement | Baseline | Excel checkpoint |
| --- | ---: | ---: |
| OODM overall | 75/100 | 75/100 |
| Average complexity | 9.88 | 8.46 |
| Maximum complexity | 107 | 54 |
| Line coverage | 87.7% | 94.4% |
| Structural traceability | 93.4% | 94.0% |
| Maintainability index | 42.2 | 42.1 |
| Coupling | 3.78 | 3.79 |
| Lack of cohesion | 5.69 | 6.25 |

The composite score has not improved yet. Coverage growth includes removal of uncalled
code and additional tests; it is not proof of correctness. The new layout coordinate
objects increase the tool's measured lack of cohesion, despite reducing rendering
function complexity. Both favorable and unfavorable measurements remain visible.

## Remaining work, in order

1. Separate the broad repository responsibilities while preserving transactions and queries.
2. Simplify remaining workflow, roster, report-rendering and presentation hotspots.
   Blackboard feature development remains deferred.
3. Strengthen service/domain contracts and meaningful calculation/workflow regression cases.
4. Align implementation sequence diagrams and requirement/use-case traceability with code.
5. Exercise PostgreSQL concurrent writes, approval races and staff reassignment.
6. Measure concurrent instructor use, large imports and fresh/cached exports.
7. Verify backup restoration and deployment recovery in an isolated environment.
8. Review Arabic/English keyboard, mobile, empty-state and error-recovery workflows.
9. Obtain a real faculty walkthrough and record unresolved acceptance issues.

Security audit, real university acceptance and production-scale availability are not
claimed complete. A 100/100 static score is a target, not a promised release guarantee.


## Saved checkpoint — 2026-11-20, repository split

Paused at the user request to deliver current UML diagrams.
Excel checkpoint commit: 23089b9. The following repository checkpoint is saved in Git.
DjangoRepository now composes nine focused repositories; service calls are explicit.
The shared offering lock/transaction remains in DjangoRepository. Two additional tests
verify nine-query detached graph reads and rollback across all participating repositories.
175 tests passed, excluding the professor diagram tests. The 2,000-student report uses
19 queries and takes 0.462–0.488 seconds in the SQLite test client.
Fresh OODM: overall 77/100; LCOM 1.67 (baseline 5.69); line coverage 94.5%;
style 7.67; MI 41.5; average CC 8.50; maximum CC 67 (reference generator).
These are local changes, not deployed. Resume with simplifying the reference generator
and remaining workflow/roster/presentation hotspots, then PostgreSQL concurrency,
traceability, recovery, and role-based UX acceptance. Security and Blackboard remain deferred.


## 2026-11-21 checkpoint

Completed the reference generator, Word renderer, roster parser and trash transaction
refactors started in the previous session. Generator output matched its previous
class/domain/API artifacts in an isolated comparison. Word package equivalence was
checked across 12 synthetic cases. Added a regression for secondary-only narratives.

Fixed three roster defects with explicit regression tests. Stale worksheet dimensions
no longer truncate actual students. Identical direct imports preserve section sign-off.
Imported enrollment status changes now follow the manual edit audit path.
Trash operations read report states in one query after acquiring the offering locks.
Undo validation and recording now have separate responsibilities.

179 tests pass, excluding tests/test_diagrams.py as previously requested.
Line coverage is 94.5%. OODM remains 77/100, with average complexity 7.87,
maximum 48, readability 7.78, cohesion measure 1.67, and maintainability 41.2.
The SQLite 30-section/2,000-student render took 0.721–0.755 seconds with 19 queries.
The fresh reports are outputs/LOMS-OODM-2026-11-20/workflow-report.{json,html}
in the original project workspace.

PostgreSQL concurrency and recovery remain unverified. No local PostgreSQL or Docker
runtime was found. The portable PostgreSQL download request was not executed because
automatic approval review hit a usage limit. This was an approval review failure.
No live deployment was performed. Resume with PostgreSQL provisioning and concurrency,
implementation sequence/use-case traceability, and remaining maintainability hotspots.


## 2026-11-21 — Architecture and PostgreSQL verification

Moved provisioning/seed command adapters into presentation/management, preserving their
Django command names and arguments. The layer import test now includes management
commands. Pure question validation lives in domain/questions.py and remains covered
through the teaching service. Formatting clarified long declarations and control flow
in domain, forms, views, configuration and account persistence.

Added a detailed submission sequence with actual service/repository method calls and
notes showing the domain checks and transaction boundaries. The original whole-lifecycle
sequence is retained in report_lifecycle.puml. OODM verifies all 13 method messages in
the detailed submission sequence. That metric checks this selected scenario and method
existence. The baseline conceptual sequence had 24 messages, so the 16.7% to 100%
change also reflects the move to an implementation-level scenario.

Current OODM score is 81/100. Architecture is 10/10, readability 8.01, maintainability
42.1, average complexity 7.85, maximum 48. Line coverage is 94.5%. The original
44-label use-case scoring input remains unchanged and scores 25%. Added explicit
implementation/test references for all labels in USE_CASE_TRACEABILITY.md.

The portable PostgreSQL 16.16 test runtime was approved and downloaded with its Maven
Central SHA-1 digest verified. It was initialized on localhost port 55432 with isolated
cluster and database files under the original workspace work/tools/pg16-test directory.
No live service data was involved. The full regression suite passed on PostgreSQL,
183 tests, excluding the professor workspace test file. Independent-thread race cases
confirm waiting stale mark writes reject their old revisions after the first writer
commits, and waiting mark writes reject the locked state after approval commits.

The PostgreSQL 30-section/2,000-student report took 0.896–1.172 seconds with 19 queries.
See PERFORMANCE.json. These measurements exclude network, browser painting and
concurrent report readers. Backup/restore, staff reassignment races, concurrency load
and real faculty acceptance remain open. Changes are saved locally, deployment pending.


## 2026-11-21 — Step 1, export availability

Render Events identified the previous post-export outage as an HTTP health check
timeout after five seconds, followed by automatic recovery. The deployed server used
one synchronous Gunicorn worker. Changed to one gthread worker with four threads
and bounded active uncached report rendering to one per process. Overlapping uncached
exports return HTTP 429 with Retry-After and localized feedback. Authorization and
content revision cache lookup precede rendering admission. Cached downloads remain
available while a renderer runs.

184 SQLite tests passed with two PostgreSQL-only skips. All 186 tests then passed on
the isolated PostgreSQL server. The professor workspace test file remains excluded.
Tests cover normal page/health requests during a held PDF render, cached downloads,
permissions during busy rendering, retry responses and capacity after rendering errors.
Native workbook package equivalence tests continue to pass. Live verification follows
deployment and is recorded in the original workspace outputs/export-availability-live.json.


## 2026-11-21 — Step 2, concurrent instructor workflows

Reproduced two PostgreSQL consistency failures before the changes. A multi-query
report read could combine an old report state with newly committed marks and
section sign-off. A staffing edit could validate a candidate, then assign them
after their instructor role had been removed. Both failing scenarios now pass.

Standalone snapshot reads now use repeatable-read, read-only PostgreSQL transactions.
Staff assignment and account edits lock users before offerings. Non-key user locks
also let a current mark writer finish its audit commit while a role edit waits.
New subject creation revalidates roles under the same user locking discipline.

193 tests pass on PostgreSQL, excluding the professor workspace as requested.
34 focused SQLite compatibility tests pass. Regressions include same-student imports
into competing sections with loser-file rollback, last-section submission racing
with course submission, read consistency, role/assignment races and audit progress.

The untraced eight-client workload uses four instructors and four HTTP report readers
at 30 sections and 2,000 starting students. Report requests took at most 1.776 seconds
with 22 queries. Individual writer actions took at most 5.288 seconds. All four
instructors completed roster preview/confirm, mark entry, grade override and section
submission. Final count was 2,004 students, with original marks preserved.
The same workload under full-suite coverage instrumentation reached 6.930 seconds
for a report request, still below the 10-second budget. Full writer sequences then
took 23.45–25.40 seconds across their multiple commands and reloads.
Both runs are retained in CONCURRENT_PERFORMANCE*.json with their scope identified.
These are local PostgreSQL test-client measurements, excluding network and browser paint.

OODM remains 81/100, with line coverage 94.6%, readability 8.06 and architecture 10/10.
Fresh analysis is in the original workspace outputs/LOMS-concurrency-2026-11-21.
Deployment and live role/export verification follow this checkpoint.
Next open work remains backup restoration, then remaining maintainability and UX findings.

## 2026-11-21 — PostgreSQL recovery checkpoint

Native backup and isolated empty-database restoration passed full row comparisons, account password verification, report reads, sequence continuation and audit-trigger checks. Corrupt metadata/dumps, existing archive destinations and nonempty targets were rejected. Full PostgreSQL regression: 195 passed (professor workspace excluded). Scheduled/offsite retention and live Neon recovery remain pending; no live database was replaced. Operator commands are in BACKUPS.md.

## 2026-11-21 — Reproducible 90-point mapped report

OODM 2.0.1 now reports **90/100 with checked explicit use-case mappings** and
**85/100 with the original name-only input** (previous checkpoint: 81/100).
Both reports retain all 44 baseline labels, unchanged architecture rules and coverage
scope. The mapped input references exact implementations and named regression tests;
40/44 cases match. Three framework-owned routes and the excluded professor workspace
remain unmapped. The name-only check matches 12/44. The five-point difference between
current reports is traceability configuration, not additional functionality.

Actual code improvements: focused HTTP adapters; pure marks-import validation;
separate staffing/account responsibilities; immutable Excel projections; explicit
storage interfaces and dependency injection; preserved JSON translation catalogs;
consistent Python/JavaScript formatting. Contract tests verify all adapter methods
have real compatible overrides, reject incomplete adapters, and exercise non-ORM
injection without database access. All 547 pre-refactor translation pairs match.
Six native Excel package fingerprints still match, including formulas/charts/artwork.
No scoring threshold, test exclusion or coverage configuration was weakened.

Full PostgreSQL regression: **210 passed**; line coverage **94.9%**. Django checks
pass; no schema migration is needed. The professor workspace test suite remains
excluded as requested. Security auditing and real faculty acceptance remain open.

| Metric | Recovery checkpoint | Current |
| --- | ---: | ---: |
| Name-only composite | 81/100 | 85/100 |
| Explicit mapped composite | Not previously scored | 90/100 |
| Cohesion (LCOM, lower is better) | 1.76 | 0.98 |
| Average complexity | 7.87 | 7.42 |
| Maintainability index | 42.0 | 40.7 |
| Polymorphism factor | 0.000 | 0.146 |
| Readability | 8.10/10 | 8.94/10 |
| Test line coverage | 94.7% | 94.9% |

The maintainability index remains weak and decreased slightly; it is not hidden by
the composite result. Repository interfaces introduce additional declarations, and
the analyzer counts Python Protocols as concrete classes. Explicit interfaces serve
a real substitution/testability boundary rather than adding product features.
Translation values now reside in JSON data resources; their Python lookup behavior
and full-catalog fingerprints are tested. Full source scope remains included.

Reproduction: docs/quality/README.md. Full HTML/JSON reports and fresh coverage are
in the original workspace outputs/LOMS-quality-90-2026-11-21. Deployment and live
verification are recorded separately after this checkpoint.

SQLite compatibility regression also passed: 200 tests passed and 10 PostgreSQL-only
cases skipped. Fresh PostgreSQL single-report render maximum was 0.478 seconds
(19 queries); coverage-instrumented concurrent readers reached 6.350 seconds
(22 queries). These local measurements exclude network and browser paint.

## 2026-11-21 — Use case execution evidence

OODM default discovery now reads the generated root usecases.txt, using the same
checked mapping as the explicit mapped report. Fresh native OODM 2.0.1 output:
40/44 use cases matched (90.9%); overall 90/100. The original name-only input is
unchanged. This is an explicit default-input improvement, not newly implemented
features or a change to OODM matching thresholds.

Added nine tests for actual Django route resolution, form login and rejected login,
returning to the same authenticated section after a language change, password
mismatch handling and successful login after a password change. The source checker
now requires the named URL's actual handler and its correct framework import.
Unused references cannot satisfy framework-route evidence.

Added a JUnit evidence gate requiring every referenced parameterized test result to
pass. Failure, skip and missing execution are not treated as passes. The excluded
professor workspace stays in the 44-case denominator. Full SQLite regression:
212 passed, 10 PostgreSQL-only skips. All 43 non-excluded cases have passing linked
regressions; one case is excluded and none have incomplete linked-test evidence.
This is evidence of passing references, not full branch or browser-interaction
coverage. No professor account was accessed and no application behavior changed.

Fresh SQLite line coverage is 94.8%; the prior PostgreSQL run was 94.9%. The SQLite
run skips PostgreSQL-specific cases, so those percentages have different execution
scope. Native and supplemental reports are saved in the original workspace
outputs/LOMS-use-case-evidence-2026-11-21. No new full PostgreSQL run is claimed.

## 2026-11-21 — Cyclomatic complexity first pass

Baseline is b453f1a with the same OODM CLI 2.0.1, unchanged use-case inputs,
architecture rules and source/coverage scope. No modules or difficult functions
were excluded. Complexity is measured by the tool's original Python analyzer.

| Measurement | Before | After |
| --- | ---: | ---: |
| Average function complexity | 7.50 | 7.00 |
| Maximum function complexity | 48 | 34 |
| Functions above 10 | 90 | 88 |
| Maintainability index | 40.5 | 40.5 |

The average is still above the tool's good-range threshold of 6. Overall remains
90/100; use-case matching remains 90.9%. This is a first pass, not completion of
complexity work. The total number of helper functions increased; the average is
reported alongside maximum and above-threshold counts to expose that effect.

| Function | Before | After |
| --- | ---: | ---: |
| read_export | 48 | 8 |
| BlackboardImportService.preview_columns | 40 | 1 |
| blackboard_import | 37 | 19 |
| CourseService.save_outcome | 37 | 12 |
| pdf_table | 36 | 10 |
| validate_framework_route | 34 | 5 |
| validated_cases | 32 | 8 |

The former import reader now delegates bounded collection, text/Excel reading,
normalization and rectangular-table validation. Mapped-preview rules are pure domain
functions; service authorization, transactions and confirmation stay intact. Outcome
validation is separated from persistence/auditing, and HTTP form/source handling is
separated from the request workflow. Quality-reference checking has focused AST and
evidence validators. These changes preserve error ordering, grade-override semantics,
blank-row limits and source ID strings.

The PDF table renderer now separates geometry, cell shading and row composition.
Normal and long Arabic-narrative PDF fingerprints were captured before changing it;
complete deterministic PDF bytes remain identical. All six existing native Excel
package fingerprints still pass. No export design or template changes were made.

Full PostgreSQL regression: 246 passed in 63.04 seconds, excluding the professor
workspace as requested. Line coverage is 95.5%. All 43 non-excluded use cases still
have passing referenced tests. Remaining leading hotspots are the seed operation
(34), question-mark import HTTP adapter (32), PDF document flow (32), and calculation,
question validation and outcome explanation (31). Native HTML/JSON reports and
per-function measurements are in the original workspace outputs/LOMS-complexity-2026-11-21.

SQLite compatibility also passes: 236 passed, 10 PostgreSQL-only skips.

## 2026-11-21 — Maintainability checkpoint

Unmodified OODM CLI 2.0.1: MI **40.5 → 42.7**;
lowest file **2.1 → 14.2**;
files below 20 **18 → 10**. Overall mapped score remains **90**.
This improves the weakest responsibilities substantially but does **not** finish
the project-wide maintainability goal. No scoring weights, thresholds, exclusions
or use-case labels changed. Nonempty scored files increased from 117
to 153 because responsibilities now have explicit module boundaries.

| Former combined file | Original MI | Lowest MI among all successor modules |
| --- | ---: | ---: |
| domain/calculation.py | 12.5 | 45.5 |
| domain/rules.py | 11.9 | 20.6 |
| services/faculty_report.py | 6.8 | 38.7 |
| services/roster.py | 10.5 | 22.7 |
| scripts/generate_reference.py | 2.1 | 19.3 |
| scripts/check_quality_traceability.py | 4.5 | 21.7 |

The full successor lists and remaining weakest files are in
`quality/MAINTAINABILITY_RESULTS.json`; comparing only the compatibility facades
would exaggerate improvement. Remaining priorities include faculty workbook import,
overview rendering, report/dashboard composition, teaching commands and section HTTP
handlers. Cohesive Django models and historical migrations stay in scope.

Verification: **252 PostgreSQL tests passed**, **242 SQLite tests passed** with ten
PostgreSQL-only skips; **95.4% line coverage**.
The unchanged export fingerprints pass, including full normal/long fallback PDF
bytes and six native Excel package cases. One thousand seeded scenarios match the
committed calculation implementation exactly across Decimal precisions 6, 28 and 50.
All 44 use-case labels remain; 40 native mappings and 43 passing regression-linked
cases remain, with the professor workspace excluded from the original review.
The generated class/domain diagrams are unchanged because public classes and
operations are unchanged; API docstrings and relocation references are refreshed.

Average CC improves **7.00 → 6.94**, maximum remains **34**, but functions above 10
increase **88 → 89** following extraction of whole-batch validation. Native style
score changes **8.98 → 8.91**, including its imperfect unused-import heuristic.
These regressions remain visible rather than adjusting the analyzer.
Performance evidence records full server HTTP rendering for 30 sections / 2,000
students; network and browser rendering are excluded. Concurrent instrumented
results are saved separately from the existing untraced baseline.

## 2026-11-21 — Native average cyclomatic complexity below five

The unmodified OODM CLI 2.0.1 reports **6.94 → 4.99**
(unrounded after: 4.991624790619765). The target is the **average**, not a promise
that every function is below five. Maximum: **34 → 14**; functions above ten:
**89 → 32**. Overall mapped OODM score: **90/100**.

Responsibility extraction increases the number of analyzed functions **406 → 597**.
Summed CC therefore changes **2819 → 2980**; each function contributes a base one.
The sum-minus-function-count diagnostic changes **2413 → 2383**. This is primarily
redistribution into smaller, testable responsibilities plus limited removal of
repeated scans/decisions. It is not a claim that the underlying business rules have
been removed. No analyzer modifications, dummy functions, hidden lambda branches,
quality-weight changes or source exclusions were used.

The largest original routines are compared individually in
`quality/COMPLEXITY_UNDER5_RESULTS.json`, which also retains all native metric rows,
remaining hotspots and exact source-function counts. The native MI changes
**42.7 → 41.9** and LCOM **0.98 → 1.06**; those remain open quality trade-offs.
Style/readability improves **8.91 → 9.05**, CBO **4.00 → 3.69**. Existing requirement
and use-case labels remain unchanged; 40/44 native matches and 43/44 passing
regression-linked cases remain, with the professor workspace excluded as before.

Verification: **259 PostgreSQL tests passed**; **249 SQLite tests passed**, with
ten PostgreSQL-only skips; **95.9% line coverage**
and **85.3% branch coverage**. One thousand seeded
scenarios produced **20,062 identical before/after comparisons**, covering outcome
levels, grade tables, automatic grades, ordered submission diagnostics,
authorization decisions, marks previews/errors and question validation/errors.
Baseline source hashes and Decimal precisions 6, 28 and 50 are recorded separately.
Export golden fingerprints remain unchanged. The 30-section / 2,000-student
PostgreSQL HTTP render takes **0.43–0.47 seconds**, with **19 queries**; the concurrent
coverage-instrumented maximum is **5.33 seconds**. These timings exclude network
latency and browser paint. Updated class/domain UML includes new domain operations,
the pure import plan and grade command; PlantUML PNG/SVG output was visually checked.

## 2026-11-22 — Native LCOM below one

Native OODM LCOM improves **1.06 → 0.94**.
ReportRepository and RosterRepository each improve **6 → 0** by sharing their real
injected Django manager dependencies across lifecycle/roster operations. The same
**108 concrete classes** remain. No interface removal, unused field, class-count
inflation, static-method relabeling or analyzer/threshold change is involved.

The adapters retain the same queries, field updates, validation order and caller
transaction boundaries. Default managers remain unchanged; optional keyword-only
stores support tests without database access. New regressions verify report-date
queries, reopen sign-off ordering, textual student identity conflicts, status-only
updates, false-valued store retention and generated constructor documentation.
The class diagram/API reference now includes private stores and keyword-only
constructor parameters; the professor workspace's publication date is refreshed.

**265 PostgreSQL tests passed**; **255 SQLite tests passed** with ten PostgreSQL-only
skips. Line coverage: **95.9%**. Existing export
fingerprints passed unchanged. Average CC remains **4.99**
(raw 4.994991652754591); the small constructor-related increase remains visible.
Overall native mapped score improves **90 → 92/100**. Native MI is
**41.9**; this pass does not claim to
resolve the remaining maintainability issues. Full native rows, before/after
method-field sets and verification evidence are in `quality/COHESION_RESULTS.json`.


## 2026-11-22 — Blackboard/university formats and explicit estimates

User amendment CR-BB-20261122 adds direct reading of university BIFF XLS and
Blackboard UTF-16 text XLS. Actual supplied files passed an isolated end-to-end
acceptance run: 30 university identities, 30 Blackboard identities, one non-student
row omitted, and 53 populated assessment scores imported. The files contain
nonmatching cohorts, which are rejected when combined. No real student identities
or contact values were committed; the BIFF regression fixture is anonymized.

Overall scores can explicitly generate proportional question marks. Each estimate
retains its source and ratio audit; actual question imports can replace estimates,
and source-only changes also invalidate older actual-import previews. Assigned
instructor permissions, approval locks, full-batch atomicity and letter-grade
overrides are preserved. Existing export golden fingerprints passed unchanged.

**298 PostgreSQL tests passed; 288 SQLite tests passed with 10 PostgreSQL-only
skips.** Line coverage is **95.93%**. Native mapped health remains **92/100**.
After the normal static build, CBO is **3.65** (previous 3.69), LCOM **0.94**,
average CC **4.96** (previous 4.99), and MI **41.8** (previous 41.9).
The small MI reduction is disclosed; it is not rounded into an improvement.
Class count is 110 rather than 108 because OverallScore and ProportionalService
implement the requested feature. These averages therefore compare expanded code,
not an identical class/function set. CBO below three remains unachieved.

The initial feature draft raised average CC above five; form factories, mapping
validation and shared preview serializers were separated by responsibility before
release. No analyzer rule, source exclusion, threshold or export golden changed.
The original 44 use-case labels remain frozen; the new distribution action is an
additional tested mapping. Translation checks preserve the original pair hashes
and every original key/value while allowing new requested interface messages.
See `quality/BLACKBOARD_RESULTS.json` for raw values, performance and limitations.
