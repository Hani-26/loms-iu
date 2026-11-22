# Assumptions and interpretations

## Faculty Excel template amendment — 2026-11-14

The user's later request to copy the supplied faculty Excel format and formula governs the Excel export. The original grades each question on a 0–5 scale (90/80/70/60/20 percent boundaries), then averages positive linked question levels. This differs from SRS 5.2–5.3. Preserve that formula in Excel only; do not silently change the website or Word/PDF outcome calculations. Consequently Excel outcome percentages can differ from those reports. Missing marks remain blank and withdrawn/denied students are excluded from attainment. Student grade distributions continue to use DR3–DR4 and stored instructor grade overrides.

The reference assumes a 100-mark assessment total. For other totals, normalize the displayed overall grade mean to 100. No spare student/question slots are emitted. Metadata, grade/status categories and chart space remain because they are part of the reference format. Faculty sample student data is replaced, never included in generated exports. Excel recalculates formulas when opened; workbook readers that do not calculate formulas may initially display empty formula results.

The supplied SRS v1.0 is the requirement authority. These choices resolve omissions; they are not additional requirements.

| Question | Choice | Source |
|---|---|---|
| Why six actors when five users are specified? | Five active actors; student is a passive sixth external subject with no interaction. | Section 2, section 8, section 9; project brief |
| Who finished? | Active enrollment with an A+ through F grade. Every enrollment started. | FR9, DR3–4 |
| Missing mark means zero? | No. Incomplete marks yield no level and block submission. An explicitly saved unanswered MCQ is zero. | FR13–14, FR22 |
| Where is the measurement comment? | One comment per offering outcome, maintained by the coordinator. | FR20, section 5.3 |
| Who imports rosters? | Assigned instructor, within the section. | NFR10, FR3 |
| What does a repeat import do? | Upsert supplied rows, retain omitted rows and marks; reject conflicting global student names and duplicate enrollment in the same offering. | NFR10, FR9 |
| File schema? | UTF-8 CSV or first-sheet XLSX, exact headers number,name,status. IDs should be text; formulas rejected. | NFR10 |
| Role assignments? | One role per user; coordinator per offering, instructor per section; head/reviewer/administrator across offerings. Reviewer opens approved reports only. | FR2–4, section 8 |
| Editing after submission? | Freeze course-submitted data pending approval. Section data edits invalidate affected sign-offs; shared outcome edits invalidate all. Comments/narratives preserve section sign-offs. | FR21–23 |
| Reopen authorization? | Administrator records nonblank reason and authorization reference; no extra approval role is invented. | FR23 |
| Retention calendar? | Retain audit indefinitely, exceeding five academic years. | NFR8 |
| Numeric storage precision? | Marks and targets accept at most two decimal places; domain arithmetic uses Decimal at precision 50 and explicit half-up. | FR14, NFR4, DR2 |
| Mandatory exams? | One midterm and final per section; optional kinds may repeat. Each created assessment must have questions before submission. | FR10, section 8 |
| How are letter grades derived? | Manually entered; no numeric cutoffs are invented. | FR18, DR4 |
| No denominator? | Display no level/percentage instead of zero. Empty section outcome blocks course submission. | Sections 5.2–5.3, DR3 |
| Notification delivery? | Current in-app notices, deduplicated per recipient/outcome/section, removed when resolved. | FR17, UR7 |
| Previous offering matching? | Same course code, latest earlier Hijri year/semester with approved report; match outcome code. | FR24 |
| Hijri conversion? | Store explicit Hijri year and validated YYYY-MM-DD date; date validation uses hijridate's supported Umm al-Qura range. No silent Gregorian conversion. | DR5 |
| Narrative completeness? | Blank narrative allowed except below-target measurement comment; SRS does not require other fields to be nonblank. | FR19–22 |
| Availability and training? | Must be measured in deployment and a real instructor session; automated tests cannot certify them. | NFR3, NFR5 |

Section 9 exclusions remain: no student login, examination-taking screen, automatic essay/oral marking, section-count recommendations, or annual program report generation.

## User-requested scope amendments (CR1–CR4)

| Question | Choice | Source |
|---|---|---|
| What does switching language affect? | Interface labels and application diagnostics; stored content stays as entered and report exports stay Arabic. | CR1, extends NFR7 |
| Who can change a password? | Every authenticated user changes their own password using the current password. | CR2, extends FR1 |
| What is a new subject? | Existing CourseOffering, identified by subject/course code, Hijri year and semester, with section assignments; no separate catalog. | CR3, related FR5/FR8 |
| Who creates subjects? | Administrators and coordinators; coordinator creators assign themselves. Existing users supply assignments. | CR3, related FR2–FR5 |
| Does “field” mean arbitrary metadata? | User clarified it means المجال: add another domain option. | CR4, amends DR1 |
| Category scope and lifecycle? | Shared additive categories, bilingual names, existing three defaults preserved; assigned coordinator adds while course editable. | CR4, DR1/FR6/FR23 |

These explicitly requested amendments supersede the original SRS-only scope restriction for these four additions.


## 2026-11-18 audit follow-up

- User-requested Blackboard import — No anonymized university Blackboard export was supplied. Explicit column mapping supports UTF-8 CSV, BOM-marked UTF-16 tabular exports, TSV and first-sheet XLSX. Verification uses synthetic samples. Acceptance against the university's actual file remains pending.
- User-requested paste improvement — Blank clipboard cells retain existing marks, and numeric question cells use the configured mark maximum and decimal step. Final grades still recalculate after saving.
- User-requested quality fixes — Free Render wake-up latency is outside application control. Progress feedback and caching improve the running application's exports without buying infrastructure.
- Named Ahmad accounts — No live account or assignment changes were made.

Blackboard scope — The mapped importer accepts numeric marks for manually marked questions and final letter grades. MCQ numeric scores are rejected, because the current MCQ model calculates marks from student responses. Use the existing question import for MCQ responses.

## Final presentation pass — 18 November 2026

- User explicitly deferred further Blackboard features and the chatbot. Existing Blackboard code was retained.
- Role changes treat unapproved, non-trashed offerings as unfinished work that needs reassignment. Approved offerings keep historical staffing references.
- Student-status edits retain existing marks and manual grade overrides, following the existing roster import behavior. Automatic grades and included-student calculations follow the new status.
- Old HTTP mark/grade forms without a revision are rejected with a comparison screen so pre-update pages cannot silently overwrite newer saves.
- Initial PDF conversion and free-host wake-up time remain hosting/runtime limits. No hosting purchase or background-worker service was introduced.
# 2026-11-21 — Complexity target wording

The user requested continuing until cyclomatic complexity was `>5`. Because the
existing average was already 6.94 and lower complexity is better, this was read as
a target **below 5 for the native OODM average**, as stated in the initial progress
update. This is a user-requested quality target and DESIGN DECISION, not a new SRS
requirement. The maximum and remaining high-complexity functions are reported
separately; an average below five does not mean every function is below five.


## User amendment CR-BB-20261122 — Source exports and overall-score estimates

These are explicitly requested additions, not requirements invented from the SRS.

- The supplied university roster is BIFF XLS, with course metadata before the Arabic headers. Identify the header by its column names, not a fixed row number. Read student number/name/status only; contact fields are not imported.
- The supplied Blackboard XLS is actually BOM-marked UTF-16 TSV. Dispatch by content. Arabic and English Blackboard identity headers are supported. Match by Student ID only, preserving text and leading zeroes; do not infer identity from username, names or row order.
- The supplied files have no overlapping populated IDs. Treat them as separate cohorts. A grade import into the wrong roster is rejected atomically. The Blackboard file can itself supply the matching names/IDs through roster import.
- Blackboard availability and last-access fields are not academic enrollment statuses. Preserve an existing student's status when the source lacks status; new Blackboard identities default to active. A university status, when supplied, remains authoritative. Unknown status labels are rejected.
- Recognizable Blackboard rows without both a student ID and score cells are non-student rows. Omit them and show their count in the grade preview. A score-bearing row without an ID is rejected.
- The user explicitly chose proportional question marks: earned/source maximum multiplies each selected question maximum, rounded half-up to two decimals. The scope is all section questions, or an explicitly chosen assessment. Each question remains counted once in totals and fully for every linked CLO. Very small question maxima can cause rounding differences from the requested percentage.
- Aggregate grades do not independently measure each CLO. Persist Mark.source=overall, show estimate labels, and audit the source ratio and previous values. MCQ estimates contain no fabricated response and are not re-marked when the answer key changes. Entering a real response or importing an actual question mark replaces the estimate source.
- A direct numeric MCQ score remains prohibited in ordinary Blackboard question mapping. Explicit assessment-total estimation is a separate instructor choice, requiring agreement and preview/confirmation.
- Empty source score cells preserve stored marks. An assessment-total destination cannot overlap one of its individual-question destinations. Source maxima are read from header text when available and remain visible/editable; never infer maxima from the highest student score.
- Ordinary formula-free XLSX rules remain unchanged. The BIFF reader imports cached literal/cell results and does not execute spreadsheet formulas, macros, or external links. This supports the supplied XLS format; it is not a spreadsheet recalculation engine.
