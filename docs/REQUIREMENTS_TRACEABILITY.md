# Requirements traceability

## Faculty workbook amendment — 2026-11-14

| Source | Implementation | Validation | Status |
|---|---|---|---|
| User request: copy faculty Excel template and resize to actual data (extends report exports) | ExportService.export; faculty_template_export.render_template/build_section/chart_copy; templates/faculty.xlsx | test_evidence_excel_has_native_charts_and_exact_student_columns; test_faculty_template_expands_without_spare_students_or_questions; native Excel visual/recalculation check; live HTTP download | Implemented; original theme/logos/chart design and dynamic ranges verified |
| Export-only faculty five-point formula, differs from SRS 5.2–5.3 | faculty_template_export.build_section | Native Excel calculated demo outcome 60%; application outcome remains 70% | Intentional user-requested export amendment; documented in ASSUMPTIONS.md |

Template style copying, literal-string protection, chart anchoring and automatic recalculation settings are supporting design choices, not new SRS requirements. Full suite: 112 passing tests; export tests repeated after final formatting corrections.

Source: supplied LOMS Software Requirements Specification v1.0, 26 September 2026. All 48 IDs are listed. Implemented means code and automated evidence exist; it does not certify deployment acceptance.

| ID | Module/function | Test/evidence | Status |
|---|---|---|---|
| UR1 | `services/reports.py:ReportService.report` | `test_whole_course_roles` | Implemented; automated tests pass |
| UR2 | `services/course.py:CourseService.save_outcome` | `test_targets_shared_and_domain_validation` | Implemented; automated tests pass |
| UR3 | `services/reports.py:ReportService.report` | `test_notifications_and_persisted_results` | Implemented; automated tests pass |
| UR4 | `domain/rules.py:authorize` | `test_instructor_scoped_read_and_write` | Implemented; automated tests pass |
| UR5 | `domain/calculation.py:compute` | `test_weighted_course_level` | Implemented; automated tests pass |
| UR6 | `services/exporting.py:ExportService.export` | `test_arabic_word_order_and_dr6` | Implemented; automated tests pass |
| UR7 | `services/base.py:BaseService.refresh` | `test_notifications_and_persisted_results` | Implemented; automated tests pass |
| UR8 | `services/workflow.py:WorkflowService.approve` | `test_workflow_and_reopen_audit` | Implemented; automated tests pass |
| FR1 | `config/urls.py` | `test_login_required_and_private_cache` | Implemented; automated tests pass |
| FR2 | `repository/models.py:UserRole` | `test_only_assigned_instructor_can_mark` | Implemented; automated tests pass |
| FR3 | `domain/rules.py:authorize` | `test_instructor_scoped_read_and_write` | Implemented; automated tests pass |
| FR4 | `services/reports.py:ReportService.report` | `test_whole_course_roles` | Implemented; automated tests pass |
| FR5 | `repository/models.py:CourseOffering` | `test_provisioning_uniqueness_and_no_student_role` | Implemented; automated tests pass |
| FR6 | `services/course.py:CourseService.save_outcome` | `test_targets_shared_and_domain_validation` | Implemented; automated tests pass |
| FR7 | `services/course.py:CourseService.save_outcome` | `test_coordinator_forms_and_exports` | Implemented; automated tests pass |
| FR8 | `repository/models.py:Section` | `test_report_30_sections_2000_students` | Implemented; automated tests pass |
| FR9 | `repository/models.py:Enrollment` | `test_excluded_statuses` | Implemented; automated tests pass |
| FR10 | `services/teaching.py:TeachingService.add_assessment` | `test_optional_assessments_and_required_uniqueness` | Implemented; automated tests pass |
| FR11 | `services/teaching.py:TeachingService.save_question` | `test_question_must_have_links_and_positive_max` | Implemented; automated tests pass |
| FR12 | `services/teaching.py:TeachingService.save_question` | `test_multi_outcome_question_once_in_exam` | Implemented; automated tests pass |
| FR13 | `domain/calculation.py:auto_mark` | `test_mcq_saved_response_and_rekey_audit` | Implemented; automated tests pass |
| FR14 | `services/teaching.py:TeachingService.save_marks` | `test_invalid_mark_batch_atomic` | Implemented; automated tests pass |
| FR15 | `domain/calculation.py:exam_total` | `test_multi_outcome_question_once_in_exam` | Implemented; automated tests pass |
| FR16 | `services/reports.py:ReportService.report` | `test_login_required_and_private_cache` | Implemented; automated tests pass |
| FR17 | `services/base.py:BaseService.refresh` | `test_notifications_and_persisted_results` | Implemented; automated tests pass |
| FR18 | `domain/calculation.py:grade_table` | `test_srs_sample_grade_denominators` | Implemented; automated tests pass |
| FR19 | `services/course.py:CourseService.save_narratives` | `test_hijri_narratives_and_date_validation` | Implemented; automated tests pass |
| FR20 | `domain/rules.py:submission_blockers` | `test_comments_and_missing_outcome_block` | Implemented; automated tests pass |
| FR21 | `services/workflow.py` | `test_http_workflow` | Implemented; automated tests pass |
| FR22 | `domain/rules.py:submission_blockers` | `test_unmeasured_outcome_blocks` | Implemented; automated tests pass |
| FR23 | `services/workflow.py; services/exporting.py` | `test_approval_locks_every_write; test_arabic_pdf_valid_embedded_font; test_workflow_and_reopen_audit` | Implemented; Word visually inspected; PDF and OOXML tested |
| FR24 | `repository/access.py:DjangoRepository.previous` | `test_previous_offering_approved_only` | Implemented; automated tests pass |
| NFR1 | `services/reports.py; repository/access.py` | `test_report_30_sections_2000_students` | Server test passes; production browser/network acceptance pending |
| NFR2 | `repository/provisioning.py` | `test_report_30_sections_2000_students` | Implemented; automated tests pass |
| NFR3 | `docs/USER_GUIDE.md` | `Manual 60-minute instructor acceptance` | NOT FULLY MET — real-world acceptance pending |
| NFR4 | `domain/calculation.py` | `test_determinism_ignores_decimal_context` | Implemented; automated tests pass |
| NFR5 | `compose.yaml; docs/USER_GUIDE.md` | `Monthly operational measurement` | NOT FULLY MET — real-world acceptance pending |
| NFR6 | `services/exporting.py:report_parts` | `test_arabic_word_order_and_dr6` | Implemented; Word visually inspected; PDF and OOXML tested |
| NFR7 | `presentation/templates; presentation/static` | `test_login_required_and_private_cache` | Implemented; automated tests pass |
| NFR8 | `repository/migrations/0002_audit_retention.py` | `test_all_required_changes_audited; test_audit_database_immutable` | Implemented; automated tests pass |
| NFR9 | `domain/rules.py:authorize` | `test_instructor_scoped_read_and_write` | Implemented; automated tests pass |
| NFR10 | `services/roster.py:ImportService.import_file` | `test_bad_file_atomic; test_database_conflict_rolls_back_earlier_rows` | Implemented; automated tests pass |
| DR1 | `domain/objects.py:OutcomeDomain; repository/models.py:OutcomeCategory` | `test_targets_shared_and_domain_validation; test_add_domain_save_outcome_and_export` | Original defaults retained; fixed-three restriction explicitly amended by CR4 |
| DR2 | `repository/models.py:Outcome` | `test_targets_shared_and_domain_validation` | Implemented; automated tests pass |
| DR3 | `domain/calculation.py:grade_table` | `test_srs_sample_grade_denominators` | Implemented; automated tests pass |
| DR4 | `domain/calculation.py:grade_table` | `test_grade_empty_denominator_and_statuses` | Implemented; automated tests pass |
| DR5 | `services/course.py:CourseService.save_narratives` | `test_hijri_narratives_and_date_validation` | Implemented; automated tests pass |
| DR6 | `services/exporting.py:DR6_SENTENCE` | `test_arabic_word_order_and_dr6` | Implemented; automated tests pass |

## Section 8 interactions

Define outcomes → CourseService.save_outcome; link questions/enter marks → TeachingService; follow progress → ReportService; submit section/course and approve/reopen → WorkflowService; read report → ReportService. Each is covered by tests/test_views.py or tests/test_workflow.py. The passive student actor has no use case.

## Code without a direct SRS requirement

These are DESIGN DECISION implementation supports, not additional requirements. No other product features are claimed.

| Code | Justification |
|---|---|
| config/*, manage.py, dependency files, Dockerfile, compose.yaml | D1/D4/D7 composition, authentication and requested deployment stack |
| scripts/*, tests/*, docs/* | D7 requested verification and documentation tooling |
| domain/objects.py DTOs, services/base.py | D1/D2 immutable mapping and transaction orchestration |
| repository/provisioning.py, services/provisioning.py, management commands | D4/D7 trusted setup and required performance seed |
| Surrogate IDs, FKs, schema constraints, migrations | D4/D5 storage implementation |
| Bootstrap, loms.css, Amiri font and license | D6 Arabic presentation and export rendering |
| __init__.py, .gitignore, .dockerignore | D7 package/build hygiene |

## Acceptance limits

NFR3 and NFR5 require real users and elapsed operational observation. PostgreSQL and Docker were configured but not executed on this host; SQLite tests do not validate PostgreSQL concurrency. Word exports pass native-Unicode and bidi structural checks; both pages of a representative Arabic export were inspected in Microsoft Word after correcting alignment and Latin grade direction. These limitations must not be represented as completed acceptance.
## Explicit user-requested amendments (not SRS requirements)

| ID | Request / code | Test | Status |
|---|---|---|---|
| CR1 | Language switch: config/settings.py, config/urls.py, presentation/i18n.py, templatetags/ui.py, base and translated templates/forms | test_language_toggle_persists_and_switches_direction; test_language_on_login_and_forms | Implemented |
| CR2 | Password change: Django auth views in config/urls.py and registration templates | test_password_change_validates_old_password_and_preserves_session; test_password_change_requires_authentication_and_csrf | Implemented |
| CR3 | Add subject: services/subjects.py, repository/provisioning.py assignment_choices, SubjectForm/SectionAssignmentForm, subject_new view/template, static/forms.js | test_subject_creation_with_assignments; test_subject_service_permissions; test_subject_assignments_validate_atomically | Implemented |
| CR4 | Add domain: OutcomeCategory, migration 0003, repository domains/add_domain, CourseService.add_domain/save_outcome, OutcomeForm, outcome view, report/export domain map | test_add_domain_save_outcome_and_export; test_domain_creation_form_preserves_outcome_draft; test_domain_duplicate_permissions_and_lock | Implemented; authorized amendment to DR1 |

Supporting code for these amendments is justified by DESIGN DECISION D8; it is not attributed to the original SRS.


| User-requested enhancement | Implementation | Validation | Status |
|---|---|---|---|
| Instructor dashboard (2026-11-13); supports FR16 and section access | ReportService.dashboard; DjangoRepository.instructor_dashboard; instructor_dashboard.html | test_dashboard_counts_and_access; test_dashboard_empty_locked_and_bilingual | Implemented |

| User-requested usability refinements (2026-11-13), supports FR9–16 and FR18–21 | ReportService.section, section.html, section-ux.js, mark-grid.js, course.html, loms.css | Existing integration suite; live filter and dirty-state checks | Implemented UI refinements; roster preview remains unavailable (marks preview exists) |


## 2026-11-13 — Roster and operational checks
| Roster preview (user enhancement; NFR10) | ImportService.preview/confirm; roster_import.py | test_preview_confirm_stale_and_permissions; test_preview_http_confirm_and_tampering | Implemented |
| Operational backup enhancement | scripts/sqlite_backup.py; scripts/postgres_backup.py | Local SQLite drill; tests/test_postgres_backup.py | SQLite and isolated PostgreSQL verified; live scheduling/offsite retention pending |


## 2026-11-18 user-authorized audit improvements

| Request or supporting requirement | Implementation | Verification | Status |
| --- | --- | --- | --- |
| Reviewer dead ends / FR16 role workflow | DjangoRepository.offerings approved filter | test_reviewer_dashboard_lists_only_openable_reports | Implemented |
| Required layer architecture / account atomicity | AccountService, AccountRepository, account_navigation | test_layer_import_rules, test_creation_email_failure_rolls_back_whole_account | Implemented |
| Account Arabic/search/pagination | accounts.py, account_i18n.py, account templates | test_account_filters_pagination_and_arabic_labels | Implemented |
| Assignment management | AssignmentService, assignments view/repository | test_assignments_and_stale_input | Implemented |
| Export feedback and reuse / NFR1 | ExportService content revision cache, report-export.js | test_export_cache_invalidates_when_data_changes, existing exports | Implemented; initial conversion and free-host wake-up remain |
| Excel paste and status filters | mark-grid.js, section-ux.js | Isolated browser paste/save/reject and filter checks | Implemented |
| Course/semester search | offerings filters, index/course_filters | test_course_search_and_submission_review, Arabic-title browser search | Implemented |
| Submission review | submission_review view/template, existing WorkflowService validation | test_course_search_and_submission_review, test_http_workflow | Implemented |
| Queue filters and post-reopen summary | review_queue, ReportService.changes_since_reopen | test_post_reopen_change_summary | Implemented |
| Prior setup review | SetupReuseService.preview outcome_details | Existing setup copy tests | Implemented |
| Blackboard file import / NFR10 atomicity | BlackboardImportService, blackboard_import view | test_mapped_marks_and_grades, test_bad_mapping_preserves_marks, test_utf16_tsv_preserves_leading_zeroes, test_blackboard_upload_map_confirm_http | Synthetic files verified; actual university export pending |
| Browser interactions and mobile layout | Existing browser UI | Browser review documented in QUALITY_FOLLOWUP.md | See verification limits |

New code implements the user's audit-follow-up request and the original supporting calculation, workflow and import rules. It introduces no new account role or database field.

| Manual student entry (user request 2026-11-18; supports FR9) | StudentForm, student_add, ImportService.add_student | test_manual_student_http_and_duplicate_preserves_status; test_manual_student_rejects_conflicts_and_locked_reports | Implemented |

## Final presentation fixes requested 2026-11-18

| User request / supporting requirement | Implementation | Verification | Status |
| --- | --- | --- | --- |
| Prevent stale marks and grade overwrite / FR14, FR18 | domain.revisions, TeachingService expected_revision, section_conflict | test_stale_marks_and_grades_show_conflict_without_overwrite | Implemented |
| Prevent stale narrative/outcome edits / FR7, FR19 | CourseService revisions, editor_conflict | test_narrative_conflict_preserves_both_versions_and_outcome_duplicate; test_outcome_stale_edit_does_not_replace_new_target | Implemented |
| Preserve teaching assignments on role change | AccountRepository.update, AccountService.assignments, edit_account template | test_role_removal_requires_reassignment_but_preserves_history; test_assigned_user_deactivation_requires_reassignment | Implemented |
| Individual student status / FR9 | ImportService.change_status, student_status form/view | test_status_change_is_audited_preserves_marks_and_rejects_stale; test_status_editor_scope_lock_and_override_preservation | Implemented |
| Empty-class/manual-entry and reviewer messaging | dashboard next_anchor and templates | test_reviewer_and_empty_class_guidance | Implemented |
| Preserve sign-off on unchanged saves / FR21 | TeachingService changed-marks/grades filtering | test_unchanged_marks_save_does_not_remove_section_signoff | Implemented |
| Reuse generated Word for PDF / NFR1 | ExportService shared content revision cache | test_pdf_reuses_already_generated_word | Implemented |

| Course-card student counts and coordinator (user request 2026-11-18) | DjangoRepository.offerings/instructor_dashboard, ReportService, card templates | test_course_cards_show_counts_and_coordinator_independent_of_search | Implemented |
| Remove old section-submitted demo reversibly (user request 2026-11-18) | TrashRepository.change, course template | test_admin_can_archive_section_submitted_course_without_resetting_it | Implemented |


## Internal quality improvement (2026-11-20)

| Source | Implementation | Verification | Status |
| --- | --- | --- | --- |
| User-requested native faculty Excel template; DR3/DR4 grade inputs; NFR1 maintainable export implementation | faculty_template_export.render_template; faculty_template_section.build_section; faculty_template_overview.write_overview; faculty_template_layout helpers | test_faculty_package_preserved (six cases); test_evidence_excel_has_native_charts_and_exact_student_columns; test_faculty_template_expands_without_spare_students_or_questions | Preserved during refactor |
| Internal code not itself an SRS requirement | SectionLayout and OverviewLayout coordinate objects | Package equivalence cases above; documented DESIGN DECISION in ARCHITECTURE.md | Justified implementation detail |
| Internal obsolete code removal | services/report_workbook.py removed; no production callers | Repository-wide caller search; full regression suite | Complete |

| Native faculty marks import (user-requested); FR14 mark validation and atomic preview/confirm | faculty_workbook.faculty_marks and helpers; MarksImportService | tests/test_faculty_import.py (14 cases) | Preserved and additionally verified |


| Requirement or user request | Implementation | Verification | Status |
| --- | --- | --- | --- |
| Atomic roster import / NFR10, enrollment status / FR9 | roster.parse_roster, ImportService._apply_changes | tests/test_roster_consistency.py | Verified |
| Audit of imported status changes, user-requested consistency | ImportService._apply_changes and BaseService.audit | tests/test_roster_consistency.py | Verified |
| Native faculty report formatting, user request | faculty_report.populate_document/render_faculty_word | test_word_retains_secondary_narratives_without_primary_text, tests/test_exports.py | Verified |
| Internal refactor supporting module reference and diagrams | scripts/generate_reference.py | Isolated artifact equivalence comparison | Verified |


| Requirement / requested improvement | Implementation | Verification | Status |
| --- | --- | --- | --- |
| Downward architecture dependencies, user architecture instruction | presentation.management command adapters | test_layer_import_rules; tests/test_operator_commands.py | Verified |
| Question mark/link validation, FR14–15 | domain.questions.validate_question; TeachingService.save_question | tests/test_teaching.py; tests/test_workflow.py | Verified |
| Preserve competing edits, user-requested reliability | DjangoRepository.locked; TeachingService.save_marks revisions | test_competing_mark_save_waits_then_rejects_stale_revision on PostgreSQL | Verified |
| Approval freeze, FR23 | WorkflowService.approve and BaseService.writing | test_approval_commits_before_waiting_mark_save_rechecks_state on PostgreSQL | Verified |
| Course report performance, NFR1 | SnapshotRepository and report service | test_report_30_sections_2000_students on PostgreSQL | Verified at stated test-client scope |

All 44 diagram use cases have explicit source and regression-suite references in
USE_CASE_TRACEABILITY.md. The professor workspace remains excluded from the current run.


| Source | Implementation | Verification | Status |
| --- | --- | --- | --- |
| NFR1, user request for dependable exports | config/gunicorn.py; ExportService rendering admission; handled ExportBusy response; report-export.js | tests/test_export_availability.py | Automated regression and live export/page/health checks verified (c102ebe) |
| Internal runtime design supporting the preceding requirement | Single process rendering lock and four request threads | test_production_server_reserves_request_threads; test_failed_renderer_releases_capacity_for_next_export | DESIGN DECISION in ARCHITECTURE.md |


| Source | Implementation | Verification | Status |
| --- | --- | --- | --- |
| NFR4 deterministic report inputs, FR16 progress consistency | SnapshotRepository.snapshot/_load | test_report_snapshot_keeps_one_committed_version_during_mark_save | PostgreSQL verified |
| FR2–5 staff/assignment validity, user-requested multi-user consistency | AccountRepository.locked_staff/update, AssignmentService.save, ProvisionRepository.offering | test_staff_assignment_serializes_with_loss_of_instructor_role; test_new_subject_rechecks_staff_roles_after_its_choices_were_loaded | Verified |
| Audit retention during concurrent account and mark writes, NFR8 | AccountRepository user locks and BaseService audit | test_account_edit_waiting_for_mark_save_does_not_block_its_audit_commit | PostgreSQL verified |
| NFR10 atomic roster import | ImportService.preview/confirm and offering lock | test_two_sections_cannot_commit_the_same_new_student | PostgreSQL verified |
| FR20–23 validated submission | WorkflowService and offering lock | test_course_submission_waits_for_last_section_signoff | PostgreSQL verified |
| NFR1, concurrent instructor usability requested by user | ReportService, roster/teaching/workflow services | test_four_instructors_write_while_four_readers_render_2000_student_report; docs/CONCURRENT_PERFORMANCE.json | Verified at stated local PostgreSQL test-client scope |

| Source | Implementation | Verification | Status |
| --- | --- | --- | --- |
| User-requested quality/recovery improvement; operational DESIGN DECISION | scripts/postgres_backup.py | tests/test_postgres_backup.py | Isolated native PostgreSQL recovery verified; live scheduling/offsite retention pending |

| Source | Implementation | Verification | Status |
| --- | --- | --- | --- |
| FR13–15, NFR10 | domain/mark_import.py; MarksImportService | tests/test_marks_import.py; tests/test_faculty_import.py | Pure row validation extracted; workflow preserved |
| NFR4/NFR6, user-requested native Excel export | faculty_section_context/marks/outcomes/grades and faculty_template_section/overview | test_faculty_package_preserved, six pre-refactor package fingerprints | No layout/formula/chart changes |
| User-requested account/assignment consistency | AccountRepository; StaffingRepository | account-management and PostgreSQL concurrent-consistency suites | Existing locking preserved |
| Internal DESIGN DECISION supporting four-layer architecture | repository/contracts.py; BaseService constructor injection | tests/test_storage_contracts.py | Explicit storage contracts and non-ORM injection verified |
| User-requested maintainability/score improvement | focused presentation adapters, JSON translation catalogs, scripts/check_quality_traceability.py, docs/quality/* | test_layer_import_rules; tests/test_quality_traceability.py; existing role/workflow HTTP suites | Code and traceability changes reported separately |

| Source | Implementation | Verification | Status |
| --- | --- | --- | --- |
| Existing Authenticate, Switch language and Change own password use cases | Configured Django built-in handlers in config/urls.py | tests/test_framework_use_cases.py, nine cases | Actual route resolution and HTTP behavior verified |
| User-requested use-case coverage improvement; internal DESIGN DECISION | Root usecases.txt, scripts/check_quality_traceability.py, scripts/use_case_evidence.py | tests/test_use_case_evidence.py, tests/test_quality_traceability.py, full-suite JUnit output | 40/44 native matches; 43/44 passing linked regressions; professor workspace excluded |

| Source | Implementation | Verification | Status |
| --- | --- | --- | --- |
| Existing target/outcome editing, FR6–7 | domain/outcomes.py; CourseService.save_outcome | tests/test_edit_validation.py; existing target/stale/audit suites | Pure validation extracted with original checks/order preserved |
| Existing mapped-file import, user-requested amendment | tabular_reader.py; domain/column_mapping.py; BlackboardImportService and HTTP helpers | tests/test_tabular_reader.py; tests/test_blackboard.py; tests/test_edit_validation.py | Existing behavior preserved; no new integration features |
| Arabic PDF export, NFR6–7 | report_pdf table geometry/shading/row helpers | tests/test_pdf_equivalence.py, normal and long narrative; tests/test_exports.py | Full deterministic fallback PDF bytes preserved |
| User-requested cyclomatic complexity improvement; internal DESIGN DECISION | Focused validators, parsers and request/render helpers | OODM 2.0.1 before/after, full regression | Average 7.50 to 7.00; max 48 to 34; above-10 count 90 to 88 |

| Source | Implementation | Verification | Status |
| --- | --- | --- | --- |
| User request to publish latest diagrams in the professor account | DiagramWorkspaceService inventory, diagram_revision, diagrams workspace template/JS | tests/test_diagrams.py; task-specific live professor-workspace checks | Eight diagrams available; existing dedicated access restriction preserved |

### Maintainability relocation references — 2026-11-21

These internal modules implement existing behavior. Their organization is a
DESIGN DECISION, not an additional SRS requirement. Earlier checkpoint tables above
remain historical; the current declarations and tests are listed below.

| Source | Current implementation | Verification | Status |
| --- | --- | --- | --- |
| SRS 5.2/5.3, FR13–18, DR3–4, NFR4 | domain/decimal_math.py, marking.py, outcome_levels.py, grading.py; calculation.py compatibility API | tests/test_domain.py; 1,000 deterministic before/after scenarios in MAINTAINABILITY_EQUIVALENCE.json | Existing arithmetic, populations and rounding preserved |
| FR3–4, FR20–23, NFR9 | domain/errors.py, permissions.py, report_state.py, submission.py; rules.py compatibility API | tests/test_domain.py, test_permissions.py, test_workflow.py, test_final_workflows.py | Existing authorization, diagnostics and lock rules preserved |
| FR13–15, NFR10 and existing manual-student request | domain/mark_batches.py, roster_validation.py; services/roster_reader.py, roster_parser.py, roster.py, teaching.py | tests/test_mark_batches.py, test_import.py, test_manual_students.py, test_roster_consistency.py, test_roster_preview.py | Whole-batch validation precedes persistence |
| FR16 and NFR1 | services/section_readmodel.py and ReportService.section | tests/test_views.py, test_performance.py, test_concurrent_load.py | Questions partitioned once per section; service still authorizes |
| NFR6–7 and user-requested faculty format | services/word_xml.py, faculty_cover.py, faculty_results.py, faculty_narratives.py, faculty_report.py, pdf_layout.py, report_pdf.py | tests/test_exports.py, test_faculty_narratives.py, test_pdf_equivalence.py, test_faculty_package.py | Native layout and deterministic output fingerprints preserved |
| Existing bilingual input screens and account-management request | presentation/form_base.py, assessment_forms.py, report_forms.py, roster_forms.py, account_forms.py; forms.py and accounts.py compatibility imports | tests/test_views.py, test_requested_features.py, test_account_management.py, test_final_workflows.py | No field, screen or permission added |
| Internal DESIGN DECISION supporting requested UML/API documentation and quality measurement | scripts/reference_source.py, reference_diagrams.py, reference_api.py, traceability_sources.py, traceability_catalog.py, traceability_artifacts.py; existing CLI entry points | scripts/generate_reference.py, scripts/check_quality_traceability.py; tests/test_quality_traceability.py, test_use_case_evidence.py | Generated diagrams unchanged; API index and moved references refreshed |

### User-requested complexity target — 2026-11-21

All additions below are internal DESIGN DECISIONS supporting existing behavior.
No SRS requirement, product field, screen, role or supported action is added.

| Existing source | Refactored implementation | Verification | Status |
| --- | --- | --- | --- |
| SRS 5.2/5.3; FR13–18; DR3–4; NFR4 | domain/questions.py, outcome_levels.py, grading.py, marking.py, decimal_math.py; aggregate-local methods in domain/objects.py | tests/test_domain.py, test_domain_commands.py, test_edit_validation.py; COMPLEXITY_EQUIVALENCE.json | Arithmetic, populations, rounding and error results preserved |
| FR20–23 and existing section/course submission workflow | domain/submission.py, permissions.py; ReportService, BaseService and named report/checklist builders | tests/test_workflow.py, test_permissions.py, test_final_workflows.py; ordered diagnostic/authorization comparison | Service authorization, locking and state enforcement preserved |
| FR13–15, NFR8/NFR10 and existing grade/roster amendments | MarkImportPlan, GradeUpdate, domain/grade_updates.py, mark_batches.py, mark_import.py; roster/status audit planning and TeachingService | tests/test_domain_commands.py, test_mark_batches.py, test_marks_import.py, test_manual_students.py, test_roster_consistency.py | Complete plans precede writes; audit contents and atomicity preserved |
| NFR6–7 and requested faculty export format | Named Word/XML/PDF render stages; worksheet cover/data/formula/totals helpers; ExportService cache/render helpers | tests/test_exports.py, test_pdf_equivalence.py, test_faculty_package.py, test_faculty_narratives.py | Native layout and golden output fingerprints preserved |
| Existing section editors, account management, staffing, recoverable trash and setup-reuse amendments | Focused presentation command/form/conflict helpers; signed_previews.py; section command registry; account/staffing/trash/reuse repository and service helpers | tests/test_views.py, test_account_management.py, test_requested_features.py, test_final_workflows.py, PostgreSQL concurrency tests | Existing actions, failure responses and lock order preserved |
| NFR1 and original four-layer architecture | Bounded repository serializers/aggregate query helpers and shared section indexes | tests/test_performance.py, test_concurrent_load.py, test_architecture.py, test_storage_contracts.py | Measured on 30 sections and 2,000 students; no upward dependencies |
| Internal documentation/quality/operations DESIGN DECISIONS | reference_source/api/diagrams helpers, use_case_evidence aggregation and native PostgreSQL client/environment helpers | scripts/generate_reference.py, scripts/check_quality_traceability.py; tests/test_quality_traceability.py, test_use_case_evidence.py, test_postgres_backup.py | Original quality inputs retained; diagrams/API regenerated; isolated native recovery checked |

### User-requested LCOM below one — 2026-11-22

| Existing source | Implementation / internal DESIGN DECISION | Verification | Status |
| --- | --- | --- | --- |
| FR20–23, DR5: report state, sign-off and preparation date persistence | ReportRepository._reports and _sections; unchanged lifecycle queries with optional injected stores | tests/test_repository_stores.py; test_workflow.py; PostgreSQL consistency/concurrency suites | Shared report storage is explicit; no state-rule or transaction change |
| FR8–9, NFR9–10 and existing roster/status amendments | RosterRepository._students, _sections and _enrollments; unchanged identity/conflict/import/status operations | tests/test_repository_stores.py; test_import.py; test_roster_consistency.py; test_manual_students.py; PostgreSQL concurrency suite | Existing ID handling, validation, field updates and atomicity preserved |
| Internal documentation DESIGN DECISION supporting requested UML/API artifacts | reference_source.signature includes keyword-only parameters; regenerated class diagram/API; diagram publication date | test_generated_constructor_reference_includes_keyword_only_storage_parameters; PlantUML fail-fast render | Real private stores and constructor parameters documented; no new screen or permission |


### User amendment CR-BB-20261122 — Original source files and overall-score distribution

| Source / supporting requirement | Implementation | Regression evidence | Status |
| --- | --- | --- | --- |
| Requested university/Blackboard student names and IDs; FR8–9, NFR9–10 | legacy_tables.xls_rows; source_rosters.university_roster/blackboard_roster; roster_parser.parse_roster; ImportService.preview/confirm | test_real_biff_roster_format_anonymized; test_blackboard_xls_is_utf16_and_can_supply_roster; test_university_roster_atomic_import_and_repeat; test_blackboard_identity_import_preserves_existing_withdrawal | Implemented; supplied files accepted in isolated database; mismatched cohorts rejected |
| Requested Blackboard assessment score import; FR13–15, NFR8/10 | BlackboardImportService.preview_columns/confirm_columns; assessment_columns mapping/overlap/plan validation | test_blackboard_total_requires_explicit_maximum_and_mapping; test_unmatched_or_missing_student_with_score_is_rejected; test_total_question_overlap_foreign_assessment_and_forgery_rejected; test_blackboard_estimate_http_requires_consent | Implemented with explicit mapping, source maxima, consent, review, and confirmation |
| Requested proportional overall-score option; FR15, SRS 5.2/5.3, NFR4 | OverallScore; proportional_marks.proportional_marks; ProportionalService.preview/confirm; presentation.proportional.proportional_marks | test_proportional_preview_confirm_and_provenance; test_three_clos_receive_sixty_percent_without_double_counting; test_proportional_decimal_context_and_half_up | Implemented as estimated question marks; original aggregation unchanged |
| Provenance DESIGN DECISION supporting the requested estimate; NFR8, FR13 | Mark.source + migration 0011; Learner.estimated_marks; TeachingService._save_mark; MCQ re-key exclusion; labels in section.html | test_mcq_estimate_is_not_fabricated_response_or_rekeyed; test_actual_import_same_value_replaces_estimate_source; test_blank_estimated_mcq_input_retains_estimate_when_other_marks_saved | Implemented; previous values, ratio and source audited; existing marks migrate as entered |
| Existing permission/approval/atomicity requirements; FR2–4, FR20–23, NFR10 | Existing BaseService.writing/locked boundary; signed and revision-bound previews | test_estimate_permission_scope; test_estimate_blocks_approved_foreign_and_unlinked_data; test_estimate_rollback_on_second_write; existing PostgreSQL concurrency suites | Preserved |
| Arabic/English UI; NFR7 and existing language amendment | New translated literals, existing ui_text; blackboard_forms; proportional preview; blackboard-import.js | test_blackboard_estimate_http_requires_consent; test_proportional_http_preview_confirm_and_token_scope; baseline translation-pair regression | Implemented; old message pairs retained |
| Internal quality/documentation DESIGN DECISIONS | use_cases_extensions.json; original 44-case baseline retained; generated class/domain/use-case diagrams; exact original translation snapshot | test_quality_traceability.py; native OODM report; existing export fingerprint suites | Additional user action tracked explicitly; no tool exclusions/settings changed |
