# Faculty quality follow-up — 18 November 2026

## Implemented

The reviewer homepage now lists approved reports that the reviewer can open.
Account creation/edit/deletion use AccountService and AccountRepository. Account creation includes email in one transaction. The original layer regression passes.
Account forms and common messages support Arabic and English, with search, role/status filtering and 25 rows per page.
Administrators can edit staffing through a course-level assignment screen. Role-valid active candidates and the full section list are revalidated under the offering lock. Changes are audited and reset sign-offs.
Reports show download progress and reuse unchanged exports for five minutes. Cache keys include current report data and printable staff names. Cache entries are bounded and process-local.
Grade grids support rectangular Excel paste with old/new preview, complete validation, cancel, apply, explicit save, and blank-cell preservation.
Student filters include denied, incomplete and continuing statuses.
Course search covers course code/title, section and instructor with academic-year/semester filters.
Course submission has a review page with section counts, manual grade overrides, outcomes and existing actionable blockers.
The review queue has state filtering and an action link. A post-reopen view shows the reopening reason and latest 100 changes with the total.
Prior-course setup preview now lists copied outcomes and targets.
Blackboard file import has upload, explicit mapping, preview and atomic confirmation for manual question marks and final letter grades, with stale-preview rejection.

## Browser checks

An isolated SQLite copy was used for all local mutations. No live course/account assignments were changed.
Verified Excel paste preview, apply/save, invalid paste rejection, denied-student filtering, Arabic title search, staffing form rendering, English/Arabic account list and editor, account search, a 390-pixel mobile account screen without document overflow, and report download feedback. The Word download completed.
The browser pass found missing default form labels and untranslated active/inactive status, which were fixed and rechecked.
The professor account and private diagram pages were not opened.

## Remaining limits

- Free Render wake-up delays remain. First-time PDF conversion still runs synchronously. Cached outputs improve repeat requests.
- Temporary Blackboard source rows use a process-local cache for the current one-worker deployment. Restart or eviction requires re-upload. Multiple workers require a shared cache.
- An actual anonymized university Blackboard export has not been supplied. Synthetic CSV, TSV and HTTP preview/confirmation cases pass.
- Numeric MCQ scores are rejected by the mapped importer. The current domain calculates MCQ marks from responses. Existing question import handles MCQ responses.
- This work does not establish large concurrent-user performance or visual identity of every exported document. Existing faculty-template regression tests remain in place.
- No security audit was performed. Existing functional role/state protections were retained and regression-tested.
- Faculty feedback still requires a real instructor walkthrough.

## Reproduction

Run pytest excluding tests/test_diagrams.py for the regression set used here. That omission keeps the professor workspace outside this pass.
Run tests/test_performance.py for the 30-section, 2,000-student SQLite report measurement.


## Final automated result

138 tests passed on the final application code, excluding the professor diagram test file.
Combined branch/statement coverage was 84% for this run.
Django system checks passed and no database schema changes were detected.
The instrumented 2,000-student report timings were 0.482, 0.433 and 0.464 seconds with 19 queries.
