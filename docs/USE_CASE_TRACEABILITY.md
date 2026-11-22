# Use-case implementation references

The 44 labels are unchanged. Exact declarations and regression test names are
checked by scripts/check_quality_traceability.py. Tests must still be executed;
symbol existence alone does not prove behavior. The professor workspace remains excluded.

Both OODM inputs are retained: usecases-name-only.txt reproduces the original
name heuristic; usecases-mapped.txt uses documented, validated implementation symbols.
Framework authentication/language/password routes and the excluded workspace remain
unmapped. A higher mapped score reflects corrected traceability as well as code changes.

| Use case | Implementation | Regression evidence | Scope |
| --- | --- | --- | --- |
| Authenticate | `config/urls.py#auth.LoginView` | `tests/test_permissions.py#test_login_required_and_private_cache`; `tests/test_framework_use_cases.py#test_authenticate_through_login_form_and_resume_assigned_section`; `tests/test_framework_use_cases.py#test_framework_use_case_routes_resolve_to_expected_handlers` | Regression referenced |
| Switch language | `config/urls.py#set_language` | `tests/test_requested_features.py#test_language_toggle_persists_and_switches_direction`; `tests/test_framework_use_cases.py#test_switch_language_returns_to_the_same_authenticated_section`; `tests/test_framework_use_cases.py#test_framework_use_case_routes_resolve_to_expected_handlers` | Regression referenced |
| Change own password | `config/urls.py#auth.PasswordChangeView` | `tests/test_requested_features.py#test_password_change_validates_old_password_and_preserves_session`; `tests/test_framework_use_cases.py#test_password_change_mismatch_then_success_and_new_login`; `tests/test_framework_use_cases.py#test_framework_use_case_routes_resolve_to_expected_handlers` | Regression referenced |
| Add subject | `services/subjects.py#SubjectService.create` | `tests/test_requested_features.py#test_subject_creation_with_assignments` | Regression referenced |
| Remove unsaved section assignment | `presentation/static/forms.js#removeSectionAssignment` | `tests/test_requested_features.py#test_subject_form_skips_removed_row_and_validates_semester` | Regression referenced |
| Define outcomes | `services/course.py#CourseService.save_outcome` | `tests/test_teaching.py#test_targets_shared_and_domain_validation` | Regression referenced |
| Add domain | `services/course.py#CourseService.add_domain` | `tests/test_requested_features.py#test_add_domain_save_outcome_and_export` | Regression referenced |
| Reuse approved course setup | `services/setup_reuse.py#SetupReuseService.copy` | `tests/test_pilot.py#test_reuse_setup_copies_links_and_targets_without_students` | Regression referenced |
| View assigned classes and missing marks | `services/reports.py#ReportService.dashboard` | `tests/test_dashboard.py#test_dashboard_counts_and_access` | Regression referenced |
| Import roster Preview and confirm | `services/roster.py#ImportService.confirm` | `tests/test_roster_preview.py#test_preview_http_confirm_and_tampering`; `tests/test_source_imports.py#test_real_biff_roster_format_anonymized`; `tests/test_source_imports.py#test_university_roster_atomic_import_and_repeat`; `tests/test_source_imports.py#test_blackboard_identity_import_preserves_existing_withdrawal` | Regression referenced |
| Manage assessments and questions Manual and MCQ marking | `services/teaching.py#TeachingService.add_assessment`; `services/teaching.py#TeachingService.save_question`; `services/teaching.py#TeachingService.save_marks` | `tests/test_teaching.py#test_optional_assessments_and_required_uniqueness`; `tests/test_teaching.py#test_question_must_have_links_and_positive_max`; `tests/test_teaching.py#test_mcq_saved_response_and_rekey_audit` | Regression referenced |
| Import question marks Preview and confirm | `services/marks_import.py#MarksImportService.confirm` | `tests/test_marks_import.py#test_marks_excel_preview_then_commit` | Regression referenced |
| Link questions and enter marks | `services/teaching.py#TeachingService.save_marks` | `tests/test_teaching.py#test_invalid_mark_batch_atomic` | Regression referenced |
| Automatically suggest grade Instructor override | `services/teaching.py#TeachingService.save_grades`; `domain/grading.py#automatic_grade` | `tests/test_teaching.py#test_automatic_grade_and_instructor_override`; `tests/test_teaching.py#test_automatic_grade_and_instructor_override` | Regression referenced |
| Follow progress | `services/reports.py#ReportService.report` | `tests/test_dashboard.py#test_dashboard_empty_locked_and_bilingual` | Regression referenced |
| Compute actual level | `domain/outcome_levels.py#compute` | `tests/test_domain.py#test_achieved_uses_rounded_course_level` | Regression referenced |
| Notify below target | `services/base.py#BaseService.refresh` | `tests/test_teaching.py#test_notifications_and_persisted_results` | Regression referenced |
| Explain outcome calculation | `services/outcome_explanation.py#OutcomeExplanationService.explain` | `tests/test_views.py#test_outcome_explanation_shows_weighted_result_and_scopes_instructor` | Regression referenced |
| Compare previous offering | `repository/catalog.py#CatalogRepository.previous` | `tests/test_teaching.py#test_previous_offering_approved_only` | Regression referenced |
| Record improvement follow-up | `services/improvement.py#ImprovementService.follow_up` | `tests/test_pilot.py#test_improvement_is_locked_on_approval_and_visible_in_next_offering` | Regression referenced |
| Manage report narratives | `services/course.py#CourseService.save_narratives` | `tests/test_final_workflows.py#test_narrative_conflict_preserves_both_versions_and_outcome_duplicate` | Regression referenced |
| Submit section | `services/workflow.py#WorkflowService.submit_section` | `tests/test_workflow.py#test_workflow_and_reopen_audit` | Regression referenced |
| Submit course report | `services/workflow.py#WorkflowService.submit_course` | `tests/test_workflow.py#test_workflow_and_reopen_audit` | Regression referenced |
| Validate submission | `domain/submission.py#submission_blockers` | `tests/test_workflow.py#test_comments_and_missing_outcome_block` | Regression referenced |
| Stamp submission date automatically | `repository/reports.py#ReportRepository.set_report_date` | `tests/test_workflow.py#test_report_date_is_stamped_only_on_successful_course_submission` | Regression referenced |
| Approve report | `services/workflow.py#WorkflowService.approve` | `tests/test_workflow.py#test_approval_locks_every_write` | Regression referenced |
| Reopen report | `services/workflow.py#WorkflowService.reopen` | `tests/test_workflow.py#test_workflow_and_reopen_audit` | Regression referenced |
| Read report | `services/reports.py#ReportService.report` | `tests/test_permissions.py#test_reviewer_read_only_approved` | Regression referenced |
| Preview PDF | `presentation/report_views.py#report_preview_pdf` | `tests/test_trash_preview.py#test_preview_and_trash_restore_preserve_data` | Regression referenced |
| Export Arabic Word/PDF | `services/exporting.py#ExportService.export`; `services/exporting.py#render_faculty_pdf` | `tests/test_exports.py#test_faculty_word_preserves_template_and_fills_slots`; `tests/test_exports.py#test_faculty_pdf_falls_back_when_converter_missing` | Regression referenced |
| Export faculty Excel charts | `services/faculty_template_export.py#render_template` | `tests/test_faculty_package.py#test_faculty_package_preserved` | Regression referenced |
| Review queue / program outcome map | `services/pilot.py#PilotService.program_map`; `services/pilot.py#PilotService.review_queue` | `tests/test_pilot.py#test_review_queue_and_approved_map_enforce_roles`; `tests/test_pilot.py#test_review_queue_and_approved_map_enforce_roles` | Regression referenced |
| Trash / restore course or semester | `services/trash.py#TrashService.change` | `tests/test_trash_preview.py#test_semester_trash_only_moves_reviewed_drafts` | Regression referenced |
| Undo last trash action | `repository/trash.py#TrashRepository._validate_undo` | `tests/test_trash_preview.py#test_preview_and_trash_restore_preserve_data` | Regression referenced |
| Permanently delete trashed draft | `repository/trash.py#TrashRepository.purge` | `tests/test_trash_preview.py#test_permanent_deletion_requires_trashed_draft_and_keeps_audit_history` | Regression referenced |
| Explore diagrams Zoom / pan / download | `services/diagram_workspace.py#DiagramWorkspaceService.asset` | Not run | Excluded by user |
| Manage staff accounts | `services/accounts.py#AccountService.create` | `tests/test_account_management.py#AccountManagementTests.test_only_admin_can_create_accounts` | Regression referenced |
| Assign course staff | `services/assignments.py#AssignmentService.save` | `tests/test_assignments.py#test_assignments_and_stale_input` | Regression referenced |
| Import Blackboard file Map, preview and confirm | `services/blackboard.py#BlackboardImportService.preview_columns` | `tests/test_blackboard.py#test_blackboard_upload_map_confirm_http`; `tests/test_source_imports.py#test_blackboard_total_requires_explicit_maximum_and_mapping`; `tests/test_source_imports.py#test_blackboard_estimate_http_requires_consent` | Regression referenced |
| Review submission summary | `presentation/report_views.py#submission_review` | `tests/test_dashboard.py#test_course_search_and_submission_review` | Regression referenced |
| Review changes since reopening | `services/reports.py#ReportService.changes_since_reopen` | `tests/test_pilot.py#test_post_reopen_change_summary` | Regression referenced |
| Add student manually | `services/roster.py#ImportService.add_student` | `tests/test_manual_students.py#test_manual_student_http_and_duplicate_preserves_status` | Regression referenced |
| Edit enrollment status | `services/roster.py#ImportService.change_status` | `tests/test_final_workflows.py#test_status_change_is_audited_preserves_marks_and_rejects_stale` | Regression referenced |
| Review conflicting edits | `presentation/conflicts.py#section_conflict` | `tests/test_final_workflows.py#test_stale_marks_and_grades_show_conflict_without_overwrite` | Regression referenced |
| Distribute overall score across questions | `services/proportional.py#ProportionalService.preview`; `services/proportional.py#ProportionalService.confirm` | `tests/test_proportional.py#test_proportional_preview_confirm_and_provenance`; `tests/test_proportional.py#test_three_clos_receive_sixty_percent_without_double_counting` | Regression referenced |
