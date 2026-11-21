# Use-case implementation references

Every label is retained from the current use-case diagram. Composite labels can span several operations. The evidence column identifies the relevant regression suite. The professor workspace suite is excluded from this review at the user's request.

OODM's original unmodified name-only input matches 11 of 44 labels. This matrix uses explicit source references for review. It does not alter that scoring input.

| Diagram use case | Source entry | Regression evidence | Review scope |
| --- | --- | --- | --- |
| Authenticate | `config/urls.py` / `LoginView` | `tests/test_views.py` | Implemented, see suite |
| Switch language | `config/urls.py` / `set_language` | `tests/test_requested_features.py` | Implemented, see suite |
| Change own password | `config/urls.py` / `PasswordChangeView` | `tests/test_requested_features.py` | Implemented, see suite |
| Add subject | `services/subjects.py` / `create` | `tests/test_requested_features.py` | Implemented, see suite |
| Remove unsaved section assignment | `presentation/static/forms.js` / `data-remove-section` | `tests/test_requested_features.py` | Implemented, see suite |
| Define outcomes | `services/course.py` / `save_outcome` | `tests/test_teaching.py` | Implemented, see suite |
| Add domain | `services/course.py` / `add_domain` | `tests/test_requested_features.py` | Implemented, see suite |
| Reuse approved course setup | `services/setup_reuse.py` / `copy` | `tests/test_pilot.py` | Implemented, see suite |
| View assigned classes and missing marks | `services/reports.py` / `dashboard` | `tests/test_dashboard.py` | Implemented, see suite |
| Import roster Preview and confirm | `services/roster.py` / `confirm` | `tests/test_roster_preview.py` | Implemented, see suite |
| Manage assessments and questions Manual and MCQ marking | `services/teaching.py` / `add_assessment` | `tests/test_teaching.py` | Implemented, see suite |
| Import question marks Preview and confirm | `services/marks_import.py` / `confirm` | `tests/test_marks_import.py` | Implemented, see suite |
| Link questions and enter marks | `services/teaching.py` / `save_marks` | `tests/test_teaching.py` | Implemented, see suite |
| Automatically suggest grade Instructor override | `services/teaching.py` / `save_grades` | `tests/test_teaching.py` | Implemented, see suite |
| Follow progress | `services/reports.py` / `report` | `tests/test_views.py` | Implemented, see suite |
| Compute actual level | `domain/calculation.py` / `compute` | `tests/test_domain.py` | Implemented, see suite |
| Notify below target | `services/base.py` / `refresh` | `tests/test_teaching.py` | Implemented, see suite |
| Explain outcome calculation | `services/outcome_explanation.py` / `explain` | `tests/test_views.py` | Implemented, see suite |
| Compare previous offering | `repository/catalog.py` / `previous` | `tests/test_teaching.py` | Implemented, see suite |
| Record improvement follow-up | `services/improvement.py` / `follow_up` | `tests/test_pilot.py` | Implemented, see suite |
| Manage report narratives | `services/course.py` / `save_narratives` | `tests/test_views.py` | Implemented, see suite |
| Submit section | `services/workflow.py` / `submit_section` | `tests/test_workflow.py` | Implemented, see suite |
| Submit course report | `services/workflow.py` / `submit_course` | `tests/test_workflow.py` | Implemented, see suite |
| Validate submission | `domain/rules.py` / `submission_blockers` | `tests/test_workflow.py` | Implemented, see suite |
| Stamp submission date automatically | `services/workflow.py` / `set_report_date` | `tests/test_workflow.py` | Implemented, see suite |
| Approve report | `services/workflow.py` / `approve` | `tests/test_workflow.py` | Implemented, see suite |
| Reopen report | `services/workflow.py` / `reopen` | `tests/test_workflow.py` | Implemented, see suite |
| Read report | `services/reports.py` / `report` | `tests/test_permissions.py` | Implemented, see suite |
| Preview PDF | `presentation/views.py` / `report_preview_pdf` | `tests/test_trash_preview.py` | Implemented, see suite |
| Export Arabic Word/PDF | `services/exporting.py` / `export` | `tests/test_exports.py` | Implemented, see suite |
| Export faculty Excel charts | `services/faculty_template_export.py` / `render_template` | `tests/test_faculty_package.py` | Implemented, see suite |
| Review queue / program outcome map | `services/pilot.py` / `program_map` | `tests/test_pilot.py` | Implemented, see suite |
| Trash / restore course or semester | `services/trash.py` / `change` | `tests/test_trash_preview.py` | Implemented, see suite |
| Undo last trash action | `repository/trash.py` / `_validate_undo` | `tests/test_trash_preview.py` | Implemented, see suite |
| Permanently delete trashed draft | `repository/trash.py` / `purge` | `tests/test_trash_preview.py` | Implemented, see suite |
| Explore diagrams Zoom / pan / download | `services/diagram_workspace.py` / `asset` | `tests/test_diagrams.py` | Excluded by user request |
| Manage staff accounts | `services/accounts.py` / `create` | `tests/test_account_management.py` | Implemented, see suite |
| Assign course staff | `services/assignments.py` / `save` | `tests/test_assignments.py` | Implemented, see suite |
| Import Blackboard file Map, preview and confirm | `services/blackboard.py` / `preview_columns` | `tests/test_blackboard.py` | Implemented, see suite |
| Review submission summary | `presentation/views.py` / `submission_review` | `tests/test_dashboard.py` | Implemented, see suite |
| Review changes since reopening | `services/reports.py` / `reopened_changes` | `tests/test_pilot.py` | Implemented, see suite |
| Add student manually | `services/roster.py` / `add_student` | `tests/test_manual_students.py` | Implemented, see suite |
| Edit enrollment status | `services/roster.py` / `change_status` | `tests/test_final_workflows.py` | Implemented, see suite |
| Review conflicting edits | `presentation/views.py` / `section_conflict` | `tests/test_final_workflows.py` | Implemented, see suite |
