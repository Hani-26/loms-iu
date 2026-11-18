# Final professor demonstration review — 18 November 2026

## Changes

- Older marks/grade forms cannot overwrite newer section data. Missing/pre-update revisions and stale revisions return a comparison screen without writing changes.
- Existing outcome and narrative editors also reject stale saves. Duplicate outcome creation cannot replace an existing outcome.
- Staff role removal and deactivation require reassignment of unfinished work. The account editor lists affected courses and links to the staffing screen. Approved assignments remain historical.
- Assigned instructors and administrators can edit individual enrollment status. Marks and manual overrides are retained, status changes are audited, automatic results are recalculated and sign-offs are invalidated when needed.
- Empty-class Continue links target manual student entry. Guidance offers manual entry and import.
- Reviewer and filtered-search empty states explain the actual situation.
- Unchanged marks/grade saves preserve section sign-off.
- PDF export reuses the current cached Word report.

## Verification

151 automated tests passed, excluding the professor diagram test file.
Combined statement/branch coverage was 85%.
Django system checks passed. No database schema migration was needed.
The instrumented report test for 30 sections, 2,000 students and 12,000 marks took 0.465, 0.429 and 0.456 seconds with 19 queries.
An isolated browser copy reproduced the two-tab conflict and showed saved/proposed values without overwriting the saved mark.
The browser also verified an individual status change with retained marks.
Live data was not used for mutating tests. The professor account was not opened.

## Presentation notes

Refresh edit pages opened before this update. An older marks/grade form will intentionally show a conflict instead of saving.
First-time PDF conversion and free-host wake-up can still take time. Repeated unchanged exports reuse the bounded cache.
Blackboard additions and chatbot work were deferred as requested.
This verification does not claim large concurrent PostgreSQL load testing or a security audit.
